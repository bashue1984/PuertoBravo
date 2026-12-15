"""Canal firmado propio de la edición separada; ningún retroceso al canal del autor."""
import base64
import hashlib
import io
import json
import sys
import zipfile

import pygame
import pytest

from juego import VERSION, VERSION_BASE, actualizador as A, componentes as C, comunidad, config, ed25519
from juego import edicion_comunidad as E, fuentes_oficiales as F, menus_actualizar as MA, rutas


SEMILLA = bytes(range(32))                         # clave de pruebas, jamás la clave privada de publicación
PUBLICA = ed25519.publica(SEMILLA).hex()


def _marca():
    return dict(formato=1, edicion=E.ID, repositorio=E.REPOSITORIO, canal=E.CANAL,
                version=VERSION, version_base=VERSION_BASE)


def _edicion(monkeypatch, tmp_path):
    (tmp_path / "data").mkdir(exist_ok=True)
    monkeypatch.setattr(rutas, "DATA", str(tmp_path / "data"))
    monkeypatch.setattr(rutas, "base", lambda: str(tmp_path))
    monkeypatch.setattr(E, "CLAVES_PUBLICAS", (PUBLICA,))
    (tmp_path / "data" / E.MARCADOR).write_text(json.dumps(_marca()), encoding="utf-8")


def _firmar(d, semilla=SEMILLA):
    d = dict(d)
    d[A.CAMPO_FIRMA] = base64.b64encode(ed25519.firmar(semilla, A.serializar_canonico(d))).decode()
    return d


def _version(contenido=b"paquete"):
    url = "https://github.com/bashue1984/PuertoBravo/releases/download/cheats-v9.0.0/cheats.zip"
    return _firmar(dict(edicion=E.ID, version="9.0.0", file="cheats.zip", size=len(contenido),
                       sha256=hashlib.sha256(contenido).hexdigest(), url=url, espejos={"github": url}))


@pytest.mark.parametrize("fuente", ("servidor", "github", "ambas", "personalizada"))
def test_fuente_heredada_solo_consulta_fork_y_firma_propia(monkeypatch, tmp_path, fuente):
    _edicion(monkeypatch, tmp_path)
    pedidos = []
    def abrir(url, *a, **kw):
        pedidos.append(url)
        return io.BytesIO(json.dumps(_version()).encode())
    info = A.comprobar(fuente, A.URL_SERVIDOR, abrir=abrir)
    assert info.version == "9.0.0" and pedidos == [E.BASE_URL + "version.json"]
    assert info.urls == [_version()["url"]]
    assert all("bashue1984/PuertoBravo" in u for u in pedidos + info.urls)


def test_error_del_fork_no_consulta_fuente_oficial_ni_personalizada(monkeypatch, tmp_path):
    _edicion(monkeypatch, tmp_path)
    pedidos = []
    def abrir(url, *a, **kw):
        pedidos.append(url)
        raise OSError("canal no disponible")
    with pytest.raises(A.ErrorActualizacion):
        A.comprobar("ambas", A.URL_SERVIDOR, abrir=abrir)
    assert pedidos and set(pedidos) == {E.BASE_URL + "version.json"}


def test_descarga_firmada_propia_comprueba_bytes_y_no_prueba_otros_sitios(monkeypatch, tmp_path):
    _edicion(monkeypatch, tmp_path)
    contenido = b"paquete de pruebas firmado, sin datos personales"
    firmado = _version(contenido)
    pedidos = []
    def abrir(url, *a, **kw):
        pedidos.append(url)
        return io.BytesIO(json.dumps(firmado).encode() if url.endswith("version.json") else contenido)
    info = A.comprobar("ambas", abrir=abrir)
    ruta = A.descargar(info, carpeta=str(tmp_path / "correcta"), abrir=abrir)
    with open(ruta, "rb") as f:
        assert f.read() == contenido
    assert pedidos == [E.BASE_URL + "version.json", firmado["url"]]
    pedidos.clear()
    def roto(url, *a, **kw):
        pedidos.append(url)
        return io.BytesIO(b"X" + contenido[1:])
    with pytest.raises(A.ErrorFirma):
        A.descargar(info, carpeta=str(tmp_path / "incorrecta"), abrir=roto)
    assert pedidos and set(pedidos) == {firmado["url"]}
    assert not (tmp_path / "incorrecta" / info.archivo).exists()
    info.urls = [A.URL_GITHUB]
    pedidos.clear()
    with pytest.raises(A.ErrorFirma):
        A.descargar(info, carpeta=str(tmp_path / "ajena"), abrir=roto)
    assert not pedidos and not (tmp_path / "ajena").exists()


def test_no_acepta_otra_clave_ni_manifiesto_sin_identidad(monkeypatch, tmp_path):
    _edicion(monkeypatch, tmp_path)
    otra = bytes(reversed(range(32)))
    ajena = ed25519.publica(otra).hex()
    monkeypatch.setattr(A, "CLAVES_PUBLICAS", (ajena,))
    falso = dict(_version())
    falso.pop(A.CAMPO_FIRMA)
    with pytest.raises(A.ErrorFirma):
        A.verificar_firma(_firmar(falso, otra), claves=(ajena,))
    falso.pop("edicion")
    with pytest.raises(A.ErrorFirma):
        A.verificar_firma(_firmar(falso))
    valido = _version()
    A.verificar_firma(valido)
    valido["size"] += 1
    with pytest.raises(A.ErrorFirma):
        A.verificar_firma(valido)


@pytest.mark.parametrize("estado", ("ausente", "roto", "otra_edicion"))
def test_edicion_compilada_sin_marcador_valido_falla_antes_de_red(monkeypatch, tmp_path, estado):
    _edicion(monkeypatch, tmp_path)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(E, "__file__", str(tmp_path / "lib/juego/edicion_comunidad.pyc"))
    ruta = tmp_path / "data" / E.MARCADOR
    if estado == "ausente":
        ruta.unlink()
    elif estado == "roto":
        ruta.write_text("{", encoding="utf-8")
    else:
        d = _marca()
        d["edicion"] = "otra"
        ruta.write_text(json.dumps(d), encoding="utf-8")
    pedidos = []
    with pytest.raises(A.ErrorFirma):
        A.comprobar(abrir=lambda url, *a, **kw: pedidos.append(url))
    assert E.activa() and not pedidos
    with pytest.raises(A.ErrorFirma):
        C.consultar(abrir=lambda url, *a, **kw: pedidos.append(url))
    assert not pedidos


def test_componentes_consultan_autor_y_lista_comunidad_conserva_nuestro_canal(monkeypatch, tmp_path):
    _edicion(monkeypatch, tmp_path)
    pedidos = []
    def abrir(url, *a, **kw):
        pedidos.append(url)
        d = dict(edicion=E.ID, componentes=[]) if url.endswith("componentes.json") else dict(edicion=E.ID, datos={"revision": 1})
        return io.BytesIO(json.dumps(_firmar(d)).encode())
    assert C.consultar("ambas", A.URL_SERVIDOR, abrir=abrir) == {}
    assert comunidad.descargar("servidor", abrir=abrir)["datos"]["revision"] == 1
    assert pedidos == [E.BASE_URL + "componentes.json", C.URL_GITHUB, C.URL_SERVIDOR, E.BASE_URL + "comunidad.json"]


def test_fuentes_oficiales_no_pueden_arrancar_descarga_en_esta_edicion(robot, monkeypatch, tmp_path):
    _edicion(monkeypatch, tmp_path)
    pedidos = []
    app = robot.app
    app.cfg["fuentes_auto"] = True
    app.fuentes_pendientes = True
    assert not F.pendiente(app)
    F.paso(app)
    assert app.fuentes_pendientes is False
    F.abrir_menu(app)
    assert "data/source" in robot.dicho()
    with pytest.raises(F.ErrorFuentes):
        F.sincronizar(abrir=lambda *a, **kw: pedidos.append(a))
    assert not pedidos


@pytest.mark.parametrize("act_auto", [False, True])
@pytest.mark.parametrize("act_instalar", [False, True])
@pytest.mark.parametrize("comp_auto", [False, True])
@pytest.mark.parametrize("comp_instalar", [False, True])
def test_migracion_conserva_cuatro_preferencias_y_eleccion_posterior(monkeypatch, tmp_path,
        act_auto, act_instalar, comp_auto, comp_instalar):
    _edicion(monkeypatch, tmp_path)
    archivo = tmp_path / "config.json"
    preferencias = dict(act_auto=act_auto, act_instalar_solo=act_instalar,
                        comp_auto=comp_auto, comp_instalar_solo=comp_instalar)
    archivo.write_text(json.dumps(dict(act_fuente="ambas", act_url=A.URL_SERVIDOR, fuentes_auto=True,
                                      comp_sin_interes=["mod"], **preferencias)), encoding="utf-8")
    cfg = config.Config(str(archivo))
    assert cfg["edicion_actualizaciones"] == E.ID and not cfg["fuentes_auto"]
    assert {k: cfg[k] for k in preferencias} == preferencias
    assert cfg["act_fuente"] == "github" and not cfg["act_url"]
    assert cfg["comp_sin_interes"] == ["mod"]
    primera_recarga = config.Config(str(archivo))
    assert {k: primera_recarga[k] for k in preferencias} == preferencias
    posteriores = {k: not v for k, v in preferencias.items()}
    for k, v in posteriores.items():
        cfg[k] = v
    cfg.guardar()
    recargada = config.Config(str(archivo))
    assert {k: recargada[k] for k in posteriores} == posteriores
    assert recargada["edicion_actualizaciones"] == E.ID and not recargada["fuentes_auto"]
    assert recargada["act_fuente"] == "github" and not recargada["act_url"]
    assert recargada["comp_sin_interes"] == ["mod"]


def test_perfil_nuevo_conserva_valores_de_serie_sin_activar_instalacion(monkeypatch, tmp_path):
    _edicion(monkeypatch, tmp_path)
    archivo = tmp_path / "config-nueva.json"
    assert not archivo.exists()
    cfg = config.Config(str(archivo))
    for k in ("act_auto", "act_instalar_solo", "comp_auto", "comp_instalar_solo"):
        assert cfg[k] == config.POR_DEFECTO[k]
    assert not cfg["act_instalar_solo"] and not cfg["comp_instalar_solo"]
    assert cfg["edicion_actualizaciones"] == E.ID and cfg["act_fuente"] == "github"
    assert not cfg["act_url"] and not cfg["fuentes_auto"]


def test_menu_y_instalacion_automatica_son_opcion_real_no_forzada(robot, monkeypatch, tmp_path):
    _edicion(monkeypatch, tmp_path)
    app = robot.app
    E.migrar_config(app.cfg)
    MA.opciones(app)
    menu = app.pila[-1]
    textos = [o.texto for o in menu.opciones]
    assert any("solo de bashue1984/PuertoBravo" in t for t in textos)
    assert not any(t.startswith(("Actualizar desde:", "Dirección personalizada:", "Guardar las fuentes oficiales")) for t in textos)
    menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto.startswith("Si hay una versión nueva al arrancar"))
    assert not app.cfg["act_instalar_solo"]
    robot.tecla(pygame.K_RIGHT)
    assert app.cfg["act_instalar_solo"]
    robot.tecla(pygame.K_ESCAPE)
    info = A._info(_version(), E.BASE_URL + "version.json", "github", False)
    llamadas = []
    monkeypatch.setattr(A, "puede_instalar", lambda: True)
    monkeypatch.setattr(A, "problema_para_descargar", lambda *a, **kw: "")
    monkeypatch.setattr(MA, "descargar", lambda app, i: llamadas.append(i))
    app.act_aviso, app.act_comprobando = info, False
    MA.paso(app)
    MA.paso(app)
    assert llamadas == [info]
    app.cfg["act_instalar_solo"] = False
    app.act_aviso = info
    MA.paso(app)
    assert llamadas == [info] and "Para instalarla entra" in robot.dicho()
    MA.a_mano(app)
    pasos = [o.texto for o in app.pila[-1].opciones]
    assert any("No lo copies en la instalación oficial" in t for t in pasos)
    assert any("bashue1984/PuertoBravo" in t for t in pasos)


def test_paquete_propio_requiere_marcador_y_preserva_datos_personales(monkeypatch, tmp_path):
    _edicion(monkeypatch, tmp_path)
    archivo = tmp_path / "actualizacion.zip"
    def escribir(marca):
        with zipfile.ZipFile(archivo, "w") as z:
            z.writestr("PuertoBravo.exe", b"fixture de extraccion")
            z.writestr("data/config/config.json", "no debe instalarse")
            if marca:
                z.writestr("data/" + E.MARCADOR, json.dumps(_marca()))
    escribir(False)
    with pytest.raises(A.ErrorFirma):
        A.extraer(str(archivo), str(tmp_path / "nueva"))
    escribir(True)
    nueva = A.extraer(str(archivo), str(tmp_path / "nueva"))
    assert not (tmp_path / "nueva/data/config").exists()
    assert E.validar(nueva)["edicion"] == E.ID
    with pytest.raises(A.ErrorFirma):
        A.escribir_instalador(nueva, programa=str(tmp_path / "oficial"))


def test_urls_de_otro_editor_y_redirecciones_ajenas_se_rechazan(monkeypatch, tmp_path):
    _edicion(monkeypatch, tmp_path)
    for url in (A.URL_GITHUB, A.URL_SERVIDOR, "https://github.com/bashue1984/otro/releases/download/v1/a.zip",
                "https://ejemplo.invalid/a.zip"):
        with pytest.raises(A.ErrorFirma):
            E.url(url)
        with pytest.raises(A.ErrorFirma):
            E.url(url, redireccion=True)
    E.url(E.BASE_URL + "version.json")
    E.url("https://release-assets.githubusercontent.com/github-production-release-asset/a", redireccion=True)


def test_fuente_sin_marcador_conserva_canales_y_claves_originales(monkeypatch, tmp_path):
    (tmp_path / "data").mkdir()
    monkeypatch.setattr(rutas, "DATA", str(tmp_path / "data"))
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    assert not E.activa()
    assert A.fuentes_a_consultar("ambas") == [("servidor", A.URL_SERVIDOR), ("github", A.URL_GITHUB)]
    assert C.fuentes("github") == [("github", C.URL_GITHUB)]
    assert A.CLAVES_PUBLICAS == ("2793c73fefcdb5518570569e41e9ae291373c41126b30d4b3fb99359b09ca23f",)



def test_opciones_comunidad_cambiadas_restablecen_preferencias_no_identidad(robot):
    from juego import asistente, menus_juego
    from juego.menus import Menu

    app, cfg = robot.app, robot.app.cfg
    # Se neutralizan las preferencias del robot antes de comparar estos cambios explícitos.
    for clave in ("confirmar_robo", "contrato_boda"):
        cfg[clave] = config.POR_DEFECTO[clave]
    privadas = {"ngplus_preferencias": {"nombre": "Perfil privado", "voz": "dani"},
                "fuentes_version": VERSION_BASE, "fuentes_ruta": "copia/oficial/privada",
                "edicion_actualizaciones": E.ID}
    for k, v in privadas.items():
        cfg[k] = v.copy() if isinstance(v, dict) else v
    cfg["velocidad_edad"], cfg["fuentes_auto"], cfg["dificultad"] = 12.0, True, "dificil"
    lista = {k: (mio, serie) for k, mio, serie, _ in asistente.cambiadas(app)}
    assert set(lista) == {"velocidad_edad", "fuentes_auto", "dificultad"}
    assert lista["velocidad_edad"] == ("Velocidad de envejecimiento: 12.0 días de edad por día del calendario",
                                       "Velocidad de envejecimiento: 1.0 días de edad por día del calendario")
    assert lista["fuentes_auto"] == ("Guardar las fuentes oficiales de cada versión: sí",
                                    "Guardar las fuentes oficiales de cada versión: no")
    assert all(k not in lista for k in privadas)
    assert cfg["velocidad_edad"] == 12.0 and cfg["fuentes_auto"] is True

    def elegir(prefijo):
        m = app.pila[-1]
        assert isinstance(m, Menu)
        m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith(prefijo))
        robot.tecla(pygame.K_RETURN)

    menus_juego.opciones(app)
    elegir("Lo que has cambiado")
    elegir("Velocidad de envejecimiento")
    elegir("No, dejar la mía")
    assert cfg["velocidad_edad"] == 12.0
    elegir("Velocidad de envejecimiento")
    elegir("Sí, la de serie")
    assert cfg["velocidad_edad"] == config.POR_DEFECTO["velocidad_edad"]
    assert cfg["fuentes_auto"] is True and cfg["dificultad"] == "dificil"
    elegir("Guardar las fuentes oficiales de cada versión")
    elegir("Sí, la de serie")
    assert cfg["fuentes_auto"] == config.POR_DEFECTO["fuentes_auto"]
    assert {k for k, *_ in asistente.cambiadas(app)} == {"dificultad"}
    assert {k: cfg[k] for k in privadas} == privadas


def test_opciones_comunidad_exportacion_e_importacion_real_excluyen_estado_privado(robot, tmp_path, monkeypatch):
    from juego import asistente, menus_juego
    from juego.menus import Menu

    app, cfg = robot.app, robot.app.cfg
    monkeypatch.setattr(asistente, "carpeta", lambda: str(tmp_path))
    privadas = {"ngplus_preferencias": {"nombre": "Perfil privado", "voz": "dani"},
                "fuentes_version": VERSION_BASE, "fuentes_ruta": "copia/oficial/privada",
                "edicion_actualizaciones": E.ID}
    for k, v in privadas.items():
        cfg[k] = v.copy() if isinstance(v, dict) else v
    cfg["velocidad_edad"], cfg["fuentes_auto"] = 12.0, True

    def elegir(prefijo):
        m = app.pila[-1]
        assert isinstance(m, Menu)
        m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith(prefijo))
        robot.tecla(pygame.K_RETURN)

    menus_juego.opciones(app)
    elegir("Exportar e importar tus opciones")
    elegir("Exportar tus opciones")
    archivos = list(tmp_path.glob("*.json"))
    assert len(archivos) == 1
    archivo = archivos[0]
    exportado = json.loads(archivo.read_text(encoding="utf-8"))
    assert exportado["puerto_bravo_opciones"] == 1 and exportado["version"] == VERSION
    assert exportado["opciones"]["velocidad_edad"] == 12.0 and exportado["opciones"]["fuentes_auto"] is True
    assert not set(privadas).intersection(exportado["opciones"])
    # Un archivo compartido no puede sustituir el perfil, la ruta local ni el marcador del canal firmado.
    exportado["opciones"].update(ngplus_preferencias={"nombre": "Otro perfil"}, fuentes_version="otra",
                                 fuentes_ruta="otra/copia", edicion_actualizaciones="otra_edicion")
    archivo.write_text(json.dumps(exportado), encoding="utf-8")
    cfg["velocidad_edad"] = config.POR_DEFECTO["velocidad_edad"]
    cfg["fuentes_auto"] = config.POR_DEFECTO["fuentes_auto"]
    elegir("Importar opciones")
    elegir(archivo.name)
    elegir("No, dejar las mías")
    assert cfg["velocidad_edad"] == config.POR_DEFECTO["velocidad_edad"] and not cfg["fuentes_auto"]
    elegir(archivo.name)
    elegir("Sí, ponerlas")
    assert cfg["velocidad_edad"] == 12.0 and cfg["fuentes_auto"] is True
    assert {k: cfg[k] for k in privadas} == privadas
    assert "Opciones importadas: 2 cambiadas." in robot.dicho()
    assert "4 no se han puesto" in robot.dicho()
