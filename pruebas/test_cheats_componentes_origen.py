"""Dos firmas de componentes, un canal de programa y fusión conservadora real."""
import hashlib
import io
import json
import os
from pathlib import Path
import zipfile

import pytest

from juego import actualizador as A, componentes as C, componentes_comunidad as CC, ed25519
from juego import edicion_comunidad as E, rutas
from pruebas.test_cheats_actualizaciones import _edicion, _firmar, SEMILLA

AUTOR = bytes(reversed(range(32)))


def _base(monkeypatch, tmp_path):
    _edicion(monkeypatch, tmp_path)
    monkeypatch.setattr(A, "CLAVES_PUBLICAS", (ed25519.publica(AUTOR).hex(),))
    monkeypatch.setattr(A, "carpeta_trabajo", lambda: str(tmp_path / "trabajo"))


def _pack(archivos, version=1, tipo="sonidos", borra=(), origen="autor"):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for nombre, contenido in archivos:
            z.writestr(nombre, contenido)
    datos = b.getvalue()
    repo = A.REPOSITORIO_GITHUB if origen == "autor" else E.REPOSITORIO
    fila = dict(id="prueba-origen", tipo=tipo, version=version, file="paquete.zip",
                size=len(datos), sha256=hashlib.sha256(datos).hexdigest(),
                url=f"https://github.com/{repo}/releases/download/componentes/paquete.zip", borra=list(borra))
    m = {"formato": 1, "componentes": [fila]}
    if origen == "comunidad":
        m["edicion"] = E.ID
    return _firmar(m, AUTOR if origen == "autor" else SEMILLA), datos


def _red(m, datos, pedidos=None, origen="autor"):
    vacio = _firmar(dict(edicion=E.ID, componentes=[]))
    def abrir(url, *args, **kwargs):
        if pedidos is not None:
            pedidos.append(url)
        if url.endswith(".zip"):
            return io.BytesIO(datos)
        correcto = (E.REPOSITORIO in url) == (origen == "comunidad")
        d = m if correcto else vacio if E.REPOSITORIO in url else _firmar(dict(componentes=[]), AUTOR)
        return io.BytesIO(json.dumps(d).encode())
    return abrir


def _instalar(m, datos, **kwargs):
    abrir = _red(m, datos, origen=kwargs.pop("origen", "autor"))
    c = C.consultar("ambas", abrir=abrir)["prueba-origen"]
    return C.instalar(c, abrir=abrir, **kwargs)


def _escribir(tmp_path, rel, datos):
    p = tmp_path / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(datos if isinstance(datos, bytes) else datos.encode())
    return p


@pytest.mark.parametrize("origen", ["autor", "comunidad"])
def test_componentes_firmados_de_ambos_editores_instalan_solo_su_paquete(monkeypatch, tmp_path, origen):
    _base(monkeypatch, tmp_path)
    m, datos = _pack([("data/sonidos/prueba/sonido.wav", b"sonido")], origen=origen)
    pedidos = []
    abrir = _red(m, datos, pedidos, origen)
    c = C.consultar("personalizada", "https://ajeno.invalid/", abrir=abrir)["prueba-origen"]
    assert pedidos == [u for _, u, _ in CC.fuentes()]
    C.instalar(c, abrir=abrir)
    assert (tmp_path / "data/sonidos/prueba/sonido.wav").read_bytes() == b"sonido"
    esperado = E.BASE_URL + "paquete.zip" if origen == "comunidad" else m["componentes"][0]["url"]
    assert pedidos[-1] == esperado
    assert A.fuentes_a_consultar("ambas") == [("github", E.BASE_URL + "version.json")]
    with pytest.raises(A.ErrorFirma):
        A.verificar_firma(_firmar(dict(version="9.0.0", edicion=E.ID), AUTOR))


def test_servidor_oficial_y_redirecciones_solo_permiten_origenes_nativos(monkeypatch, tmp_path):
    _base(monkeypatch, tmp_path)
    m, datos = _pack([("data/voces/prueba/voz.wav", b"voz")], tipo="voces")
    m.pop(A.CAMPO_FIRMA)
    m["componentes"][0]["url"] = C.URL_SERVIDOR.rsplit("/", 1)[0] + "/paquete.zip"
    m = _firmar(m, AUTOR)
    _instalar(m, datos)
    assert (tmp_path / "data/voces/prueba/voz.wav").read_bytes() == b"voz"
    for url in (C.URL_GITHUB, C.URL_SERVIDOR):
        CC.validar_url(url, "autor")
    CC.validar_url("https://release-assets.githubusercontent.com/asset", "autor", redireccion=True)
    for url in (A.URL_SERVIDOR, A.URL_GITHUB, "https://github.com/otro/PuertoBravo/releases/download/componentes/a.zip",
                "https://xebolax.synology.me/PuertoBravo/componentes/../version.json", "http://xebolax.synology.me/PuertoBravo/componentes/a.zip"):
        with pytest.raises(A.ErrorActualizacion):
            CC.validar_url(url, "autor", redireccion=True)


def test_firma_de_otro_editor_y_componente_mutado_no_llegan_a_instalar(monkeypatch, tmp_path):
    _base(monkeypatch, tmp_path)
    m, datos = _pack([("data/sonidos/prueba/a.wav", b"a")])
    with pytest.raises(A.ErrorFirma):
        CC._firma(m, "comunidad")
    ajeno = dict(m)
    ajeno.pop(A.CAMPO_FIRMA)
    with pytest.raises(A.ErrorFirma):
        CC._firma(_firmar(ajeno), "autor")
    c = C.consultar(abrir=_red(m, datos))["prueba-origen"]
    c.urls = [E.BASE_URL + "paquete.zip"]
    pedidos = []
    with pytest.raises(A.ErrorFirma):
        C.instalar(c, abrir=lambda u: pedidos.append(u))
    assert pedidos == [] and not (tmp_path / "trabajo").exists()


@pytest.mark.parametrize("ruta", ["PuertoBravo.exe", "lib/juego/trucos.pyc", "data/source/juego/trucos.py",
    "data/edicion_comunidad.json", "data/sonidos/prueba/../../source/juego/trucos.py",
    "data/sonidos/prueba/CON.wav", "data/sonidos/prueba/a.wav.", "data/sonidos/prueba/a.wav:otra",
    "data/sonidos/prueba/edicion_comunidad.json", "data/sonidos/prueba/./a.wav"])
def test_paquete_firmado_no_puede_tocar_programa_fuentes_identidad_ni_alias(monkeypatch, tmp_path, ruta):
    _base(monkeypatch, tmp_path)
    marca = (tmp_path / "data" / E.MARCADOR).read_bytes()
    m, datos = _pack([("data/sonidos/prueba/permitido.wav", b"no instalar a medias"), (ruta, b"rechazar")])
    with pytest.raises(A.ErrorFirma):
        _instalar(m, datos)
    assert not (tmp_path / "data/sonidos/prueba/permitido.wav").exists()
    assert (tmp_path / "data" / E.MARCADOR).read_bytes() == marca


def test_alias_por_mayusculas_y_retiradas_ajenas_rechazan_antes_de_copiar(monkeypatch, tmp_path):
    _base(monkeypatch, tmp_path)
    for archivos, borra in [([("data/sonidos/prueba/a.wav", b"a"), ("data/sonidos/prueba/A.wav", b"b")], []),
                            ([("data/sonidos/prueba/a.wav", b"a")], ["data/source/README.md"])]:
        m, datos = _pack(archivos, borra=borra)
        with pytest.raises(A.ErrorFirma):
            _instalar(m, datos)
    assert not (tmp_path / "data/sonidos/prueba/a.wav").exists()


def test_enlace_en_zip_firmado_no_se_instala(monkeypatch, tmp_path):
    _base(monkeypatch, tmp_path)
    enlace = zipfile.ZipInfo("data/sonidos/prueba/enlace")
    enlace.create_system = 3
    enlace.external_attr = 0o120777 << 16
    m, datos = _pack([(enlace, "../../source")])
    with pytest.raises(A.ErrorFirma):
        _instalar(m, datos)
    assert not (tmp_path / "data/sonidos/prueba").exists()


def test_partes_nativas_del_motor_de_voz_permanecen_dentro_de_su_carpeta(monkeypatch, tmp_path):
    _base(monkeypatch, tmp_path)
    m, datos = _pack([("data/phonon/motor/voice.dll", b"fixture de biblioteca de voz"),
                     ("data/phonon/motor/voice.exe", b"fixture inerte; nunca se ejecuta")], tipo="voces")
    _instalar(m, datos)
    assert (tmp_path / "data/phonon/motor/voice.dll").read_bytes() == b"fixture de biblioteca de voz"
    assert not (tmp_path / "voice.exe").exists()


def test_actualizar_binarios_conserva_edicion_local_desconocida_y_borra_solo_base(monkeypatch, tmp_path):
    _base(monkeypatch, tmp_path)
    base = [("data/sonidos/prueba/normal.wav", b"base"), ("data/sonidos/prueba/editado.wav", b"base"),
            ("data/sonidos/prueba/retirar.wav", b"base"), ("data/sonidos/prueba/retener.wav", b"base")]
    _instalar(*_pack(base))
    _escribir(tmp_path, base[1][0], b"edicion local")
    _escribir(tmp_path, base[3][0], b"retener local")
    _escribir(tmp_path, "data/sonidos/prueba/desconocido.wav", b"archivo sin base")
    m, datos = _pack([(base[0][0], b"nuevo"), (base[1][0], b"nuevo"), ("data/sonidos/prueba/desconocido.wav", b"nuevo")],
                     version=2, borra=[base[2][0], base[3][0]])
    texto = _instalar(m, datos)
    assert (tmp_path / base[0][0]).read_bytes() == b"nuevo"
    assert (tmp_path / base[1][0]).read_bytes() == b"edicion local"
    assert not (tmp_path / base[2][0]).exists()
    assert (tmp_path / base[3][0]).read_bytes() == b"retener local"
    assert (tmp_path / "data/sonidos/prueba/desconocido.wav").read_bytes() == b"archivo sin base"
    assert "3" in texto and "componentes_conflictos" in texto
    informes = list(Path(CC._ruta_fs(tmp_path / "trabajo/componentes_conflictos")).rglob("conflictos.json"))
    assert len(informes) == 1 and len(json.loads(informes[0].read_text())["archivos"]) == 3


def test_json_tres_vias_combina_cambios_y_conserva_conflictos_y_borrados_locales(monkeypatch, tmp_path):
    _base(monkeypatch, tmp_path)
    rel = "data/idiomas/en/prueba.json"
    anterior = dict(comun="base", cambiar="base", borrar="base", local="base", anidado=dict(a=1, b=1))
    _instalar(*_pack([(rel, json.dumps(anterior))], tipo="idioma"))
    local = dict(anterior, comun="mi texto", local="personal", anidado=dict(a=2, b=1))
    local.pop("borrar")
    _escribir(tmp_path, rel, json.dumps(local))
    nueva = dict(anterior, comun="texto nuevo", cambiar="corregido", agregado="nuevo", anidado=dict(a=1, b=3))
    nueva.pop("local")
    texto = _instalar(*_pack([(rel, json.dumps(nueva))], version=2, tipo="idioma"))
    resultado = json.loads((tmp_path / rel).read_text())
    assert resultado == dict(comun="mi texto", cambiar="corregido", local="personal", agregado="nuevo", anidado=dict(a=2, b=3))
    assert "1" in texto and "componentes_conflictos" in texto


def test_mod_desactivado_repara_ausentes_y_actualiza_sin_reactivarse(monkeypatch, tmp_path):
    _base(monkeypatch, tmp_path)
    rel, apoyo = "data/mods/prueba.pbm", "data/idiomas/en/prueba.json"
    m, datos = _pack([(rel, b"mod original"), (apoyo, '{}')], tipo="mod")
    _instalar(m, datos)
    original = tmp_path / rel
    apagado = original.with_name(original.name + ".desactivado")
    original.rename(apagado)
    apagado.write_bytes(b"mod propio desactivado")
    (tmp_path / apoyo).unlink()
    _instalar(m, datos)
    assert not original.exists() and apagado.read_bytes() == b"mod propio desactivado" and (tmp_path / apoyo).is_file()
    _instalar(*_pack([(rel, b"version nueva"), (apoyo, '{}')], version=2, tipo="mod"))
    assert not original.exists() and apagado.read_bytes() == b"mod propio desactivado"
    assert C.instalados()["prueba-origen"] == 2


def test_base_publica_permite_actualizar_original_y_protege_overlay_comunitario(monkeypatch, tmp_path):
    _base(monkeypatch, tmp_path)
    rel, mod = "data/docs/manual_en.html", "data/docs/manual_es.html"
    filas = {n: {"sha256": hashlib.sha256(b"oficial").hexdigest()} for n in (rel, mod)}
    _escribir(tmp_path, "data/" + CC.BASE, json.dumps({"archivos": filas}))
    _escribir(tmp_path, rel, b"oficial")
    _escribir(tmp_path, mod, b"manual de nuestros trucos")
    _instalar(*_pack([(rel, b"oficial nuevo"), (mod, b"oficial nuevo")], tipo="documentacion"))
    assert (tmp_path / rel).read_bytes() == b"oficial nuevo"
    assert (tmp_path / mod).read_bytes() == b"manual de nuestros trucos"


def test_conflictos_largos_guardan_propuesta_e_informe_sin_perder_edicion_local(monkeypatch, tmp_path):
    _base(monkeypatch, tmp_path)
    trabajo = tmp_path / ("a" * 60) / ("b" * 60)
    monkeypatch.setattr(A, "carpeta_trabajo", lambda: str(trabajo))
    rel = "data/sonidos/prueba/sonido.wav"
    _instalar(*_pack([(rel, b"base firmada")]))
    _escribir(tmp_path, rel, b"edicion local")
    _instalar(*_pack([(rel, b"propuesta firmada")], version=2))
    carpeta = trabajo / "componentes_conflictos" / hashlib.sha256(b"prueba-origen").hexdigest() / "2"
    propuesta = carpeta / rel
    assert len(str(propuesta)) > 300
    with open(CC._ruta_fs(propuesta), "rb") as f:
        assert f.read() == b"propuesta firmada"
    with open(CC._ruta_fs(carpeta / "conflictos.json"), encoding="utf-8") as f:
        assert json.load(f) == dict(componente="prueba-origen", version=2, archivos=[rel])
    assert (tmp_path / rel).read_bytes() == b"edicion local"
    assert C.instalados()["prueba-origen"] == 2
    assert CC._ruta_fs(CC._ruta_fs(propuesta)) == CC._ruta_fs(propuesta)
    assert not any(".nuevo-" in n for _, _, nombres in os.walk(CC._ruta_fs(trabajo)) for n in nombres)


@pytest.mark.skipif(os.name != "nt", reason="Unión nativa de directorios de Windows")
@pytest.mark.parametrize("operacion", ["copiar", "poner"])
def test_ruta_extendida_no_atraviesa_union_hacia_otra_instalacion(tmp_path, operacion):
    from pruebas.test_cheats_instalador import _enlace
    enlace = tmp_path / "enlace"
    _enlace(tmp_path, enlace)
    original = tmp_path / "origen.bin"
    original.write_bytes(b"propuesta")
    destino = enlace / "nuevo.bin"
    with pytest.raises(A.ErrorActualizacion):
        if operacion == "copiar":
            CC._copiar(CC._ruta_fs(destino), original)
        else:
            CC._poner(CC._ruta_fs(destino), b"propuesta")
    assert (tmp_path / "fuera/intacto.txt").read_text() == "inalterado"
    assert not (tmp_path / "fuera/nuevo.bin").exists()


def _bucle_componentes(robot, monkeypatch, tmp_path, *, comunitaria=True, principal="actual",
                       instalar=True, consultar=True, fuera=(), desactivado=False):
    """Red firmada y opciones guardadas; el trabajo lo despacha App.paso, no MC.paso."""
    from juego import VERSION, config
    _base(monkeypatch, tmp_path)
    # Selecciona la edición oficial incluso en la batería del ejecutable comunitario.
    # No sustituye ni la comprobación de firmas ni la descarga ni la instalación.
    if not comunitaria:
        monkeypatch.setattr(E, "activa", lambda: False)
    app = robot.app
    app.cfg.archivo = str(tmp_path / "opciones.pbc")
    E.migrar_config(app.cfg)
    opciones = dict(act_auto=principal != "apagada", act_instalar_solo=False,
                    comp_auto=consultar, comp_instalar_solo=instalar,
                    comp_sin_interes=list(fuera), act_fuente="github", fuentes_auto=False)
    for k, v in opciones.items():
        app.cfg[k] = v
    config.Config.guardar(app.cfg)
    app.cfg = config.Config(app.cfg.archivo)
    assert all(app.cfg[k] == v for k, v in opciones.items())
    app.act_claves = (ed25519.publica(AUTOR).hex(),)
    archivo = tmp_path / "data/mods/prueba-bucle.json"
    if desactivado:
        anterior, datos = _pack([("data/mods/prueba-bucle.json", '{"nombre":"Antes"}')], tipo="mod")
        abrir = _red(anterior, datos)
        c = C.consultar("github", abrir=abrir, claves=app.act_claves)["prueba-origen"]
        C.instalar(c, abrir=abrir)
        archivo.rename(str(archivo) + ".desactivado")
    m, datos = _pack([("data/mods/prueba-bucle.json", '{"nombre":"Después"}')], version=2, tipo="mod")
    pedidos = []
    componentes = _red(m, datos, pedidos)
    version = dict(version="99.0.0" if principal == "nueva" else VERSION, file="principal.zip", size=1,
                   sha256=hashlib.sha256(b"x").hexdigest(),
                   url=(E.BASE_URL + "principal.zip") if comunitaria else "https://ejemplo.invalid/principal.zip")
    if comunitaria:
        version["edicion"] = E.ID
    version = _firmar(version, SEMILLA if comunitaria else AUTOR)
    def abrir(url, *args, **kwargs):
        if url.endswith("version.json"):
            pedidos.append(url)
            if principal == "fallo":
                raise OSError("fallo aislado del manifiesto principal")
            return io.BytesIO(json.dumps(version).encode())
        return componentes(url, *args, **kwargs)
    app.act_abrir = abrir
    return archivo, pedidos


@pytest.mark.parametrize("comunitaria", [False, True])
@pytest.mark.parametrize("principal", ["actual", "fallo", "apagada", "nueva"])
def test_bucle_real_instala_componentes_sin_actualizacion_principal(robot, monkeypatch, tmp_path, comunitaria, principal):
    from juego import menus_actualizar as MA
    from juego.menus import Menu
    archivo, pedidos = _bucle_componentes(robot, monkeypatch, tmp_path, comunitaria=comunitaria, principal=principal)
    app = robot.app
    base = app.pila[-1]
    assert isinstance(base, Menu) and len(app.pila) == 1
    MA.comprobar_arranque(app)
    assert app.comp_aviso == 1 and not archivo.exists()
    assert (getattr(app, "act_aviso", None) is not None) == (principal == "nueva")
    robot.frames(4)
    assert json.loads(archivo.read_text(encoding="utf-8")) == {"nombre": "Después"}
    assert C.instalados()["prueba-origen"] == 2
    assert app.comp_aviso == 0 and app.activo and app.pila == [base]
    assert sum(u.endswith("paquete.zip") for u in pedidos) == 1
    assert not any(u.endswith("principal.zip") for u in pedidos)
    if principal == "apagada":
        assert not any(u.endswith("version.json") for u in pedidos)
    antes = list(pedidos)
    robot.frames(5)
    assert pedidos == antes


@pytest.mark.parametrize("comunitaria", [False, True])
@pytest.mark.parametrize("motivo", ["consulta_apagada", "instalacion_apagada", "categoria_excluida"])
def test_bucle_real_respeta_opciones_guardadas_de_componentes(robot, monkeypatch, tmp_path, comunitaria, motivo):
    from juego import menus_actualizar as MA
    archivo, pedidos = _bucle_componentes(robot, monkeypatch, tmp_path, comunitaria=comunitaria,
        consultar=motivo != "consulta_apagada", instalar=motivo != "instalacion_apagada",
        fuera=["mod"] if motivo == "categoria_excluida" else [])
    app = robot.app
    base = app.pila[-1]
    MA.comprobar_arranque(app)
    robot.frames(4)
    assert app.activo and app.pila == [base] and not archivo.exists()
    assert "prueba-origen" not in C.instalados()
    assert not any(u.endswith(".zip") for u in pedidos)
    if motivo == "consulta_apagada":
        assert not any(u.endswith("componentes.json") for u in pedidos)
    elif motivo == "instalacion_apagada":
        assert "Hay componentes nuevos" in robot.dicho()


@pytest.mark.parametrize("partida", [False, True])
def test_bucle_componentes_espera_menu_principal_sin_perder_cola(robot, monkeypatch, tmp_path, partida):
    import pygame
    from juego import menus_actualizar as MA
    from juego.menus import Menu, Opcion
    p = robot.nueva_partida() if partida else None
    archivo, pedidos = _bucle_componentes(robot, monkeypatch, tmp_path)
    app = robot.app
    modal = Menu(app, "Comprobación de espera", [Opcion("Volver", lambda: app.cerrar())])
    app.abrir(modal)
    MA.comprobar_arranque(app)
    robot.frames(2)
    assert app.pila[-1] is modal and app.comp_aviso == 1
    assert not archivo.exists() and not any(u.endswith(".zip") for u in pedidos)
    robot.tecla(pygame.K_ESCAPE)
    if p is not None:
        assert app.pila[-1] is p
        robot.frames(2)
        assert not archivo.exists() and app.comp_aviso == 1
        app.volver_al_menu()
    robot.frames(3)
    assert app.partida is None and len(app.pila) == 1
    assert json.loads(archivo.read_text(encoding="utf-8")) == {"nombre": "Después"}
    assert sum(u.endswith("paquete.zip") for u in pedidos) == 1


@pytest.mark.parametrize("comunitaria", [False, True])
def test_bucle_auto_actualiza_mod_desactivado_sin_activarlo(robot, monkeypatch, tmp_path, comunitaria):
    from juego import menus_actualizar as MA
    archivo, pedidos = _bucle_componentes(robot, monkeypatch, tmp_path, comunitaria=comunitaria, desactivado=True)
    MA.comprobar_arranque(robot.app)
    robot.frames(3)
    assert not archivo.exists()
    assert json.loads(Path(str(archivo) + ".desactivado").read_text(encoding="utf-8")) == {"nombre": "Después"}
    assert C.instalados()["prueba-origen"] == 2
    assert sum(u.endswith("paquete.zip") for u in pedidos) == 1


@pytest.mark.parametrize("instalar", [False, True])
def test_bucle_actualizacion_principal_auto_prepara_y_cierra_sin_confirmacion(robot, monkeypatch, tmp_path, instalar):
    from juego import config, menus_actualizar as MA
    from pruebas.test_actualizador import _zip, _manifiesto, _red, PUBLICA
    _base(monkeypatch, tmp_path)
    monkeypatch.setattr(E, "activa", lambda: False)
    monkeypatch.setattr(A, "puede_instalar", lambda: True)
    programa = tmp_path / "programa"
    programa.mkdir()
    monkeypatch.setattr(A, "carpeta_programa", lambda: str(programa))
    app = robot.app
    app.cfg.archivo = str(tmp_path / "opciones.pbc")
    for k, v in dict(act_auto=True, act_instalar_solo=instalar, comp_auto=False, fuentes_auto=False, act_fuente="servidor").items():
        app.cfg[k] = v
    config.Config.guardar(app.cfg)
    app.cfg = config.Config(app.cfg.archivo)
    assert app.cfg["act_instalar_solo"] is instalar
    app.act_claves = (PUBLICA,)
    datos = _zip()
    m = _manifiesto(datos=datos)
    app.act_abrir = _red({A.URL_SERVIDOR: json.dumps(m).encode(), m["url"]: datos})
    base = app.pila[-1]
    MA.comprobar_arranque(app)
    assert app.act_aviso.version == m["version"]
    robot.frames(3)
    assert app.activo is (not instalar) and app.pila == [base]
    preparada = getattr(app, "act_preparacion", None)
    assert bool(preparada) is instalar
    raiz = tmp_path / "trabajo"
    trabajo = Path(preparada["trabajo"]) if instalar else raiz / "juego"
    assert trabajo.parent == raiz
    nueva = trabajo / "nueva" / A.EJECUTABLE
    assert nueva.exists() is instalar
    if not instalar:
        assert not list(raiz.glob("*/nueva/" + A.EJECUTABLE))
    assert (m["url"] in app.act_abrir.pedidas) is instalar
    if instalar:
        assert nueva.read_bytes() == b"MZ falso"
        bat = (trabajo / "instalar_actualizacion.bat").read_text(encoding="utf-8")
        assert "--tras-actualizar" in bat and str(os.getpid()) in bat
        assert "se actualiza y vuelve a abrirse" in robot.dicho()


def test_bucle_despacha_fuentes_pendientes_sin_aviso_de_version_ni_componentes(robot, monkeypatch, tmp_path):
    from juego import fuentes_oficiales as F
    from pruebas.test_fuentes_oficiales import servidor, COMMIT
    _base(monkeypatch, tmp_path)
    monkeypatch.setattr(E, "activa", lambda: False)
    app = robot.app
    app.cfg.archivo = str(tmp_path / "opciones.pbc")
    app.cfg["fuentes_auto"] = True
    app.cfg["fuentes_version"] = ""
    app.act_aviso, app.comp_aviso = None, 0
    app.act_abrir = servidor(version=F.VERSION)
    app.fuentes_pendientes = F.pendiente(app)
    assert app.fuentes_pendientes
    robot.frames(3)
    carpeta = Path(app.cfg["fuentes_ruta"])
    assert app.cfg["fuentes_version"] == F.VERSION and app.fuentes_error is None
    assert json.loads((carpeta / F.RECIBO).read_text(encoding="utf-8"))["commit"] == COMMIT
    assert (carpeta / "source/main.py").read_bytes() == b"# game entry\n"
    assert not app.fuentes_pendientes and not F.pendiente(app)
    pedidos = list(app.act_abrir.pedidos)
    robot.frames(3)
    assert app.act_abrir.pedidos == pedidos
