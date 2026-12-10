"""Deferred components keep signed provenance and the whole pre-update tree."""
import json
from pathlib import Path
import ast
import io
import os
import sys
import pytest

from juego import componentes as C, componentes_reinicio as R
from juego import actualizador as A, ed25519, edicion_comunidad as E, menus_componentes as MC
from pruebas.test_cheats_actualizaciones import _edicion, _firmar
from pruebas.test_cheats_componentes_origen import AUTOR, _pack, _red


def _plan(monkeypatch, tmp_path, archivos):
    _edicion(monkeypatch, tmp_path)
    monkeypatch.setattr(A, "CLAVES_PUBLICAS", (ed25519.publica(AUTOR).hex(),))
    m, datos = _pack(archivos, tipo="voces")
    red = _red(m, datos)
    c = C.consultar(abrir=red)["prueba-origen"]
    plan = R.preparar([c], abrir=red)
    return c, plan


def _lote(monkeypatch, tmp_path, filas, *, comunitaria=True, origen="autor"):
    """Manifiestos y ZIP reales de prueba; ninguna sustitución de la verificación."""
    _edicion(monkeypatch, tmp_path)
    monkeypatch.setattr(A, "CLAVES_PUBLICAS", (ed25519.publica(AUTOR).hex(),))
    if not comunitaria:
        monkeypatch.setattr(E, "activa", lambda: False)
    componentes, paquetes = [], {}
    for cid, tipo, version, archivos in filas:
        m, datos = _pack(archivos, version=version, tipo=tipo, origen=origen)
        fila = m["componentes"][0]
        fila["id"], fila["file"] = cid, cid + ".zip"
        fila["url"] = fila["url"].rsplit("/", 1)[0] + "/" + fila["file"]
        componentes.append(fila)
        paquetes[fila["file"]] = datos
    m = dict(componentes=componentes)
    if origen == "comunidad":
        m["edicion"] = E.ID
        m = _firmar(m)
    else:
        m = _firmar(m, AUTOR)
    manifiestos = _red(m, b"", origen=origen)
    pedidos = []
    def abrir(url, *args, **kwargs):
        pedidos.append(url)
        nombre = url.rsplit("/", 1)[-1]
        return io.BytesIO(paquetes[nombre]) if nombre in paquetes else manifiestos(url, *args, **kwargs)
    publicados = C.consultar("github", abrir=abrir)
    return list(publicados.values()), abrir, pedidos


def _leer_plan(plan):
    return json.loads(Path(plan).read_text(encoding="utf-8"))


def _terminar_tarea(app):
    tarea = app.pila[-1]
    tarea._correr()
    app.cerrar(tarea)
    tarea.al_terminar(tarea.resultado, tarea.error)
    return tarea


def test_componente_no_toca_archivos_antes_de_salir(monkeypatch, tmp_path):
    c, plan = _plan(monkeypatch, tmp_path, [("data/voces/prueba.bin", b"nuevo")])
    assert not (tmp_path / "data/voces/prueba.bin").exists()
    assert c.id not in C.instalados()
    assert R.aplicar(plan, esperar=lambda *x: True)
    assert (tmp_path / "data/voces/prueba.bin").read_bytes() == b"nuevo"
    assert C.instalados()[c.id] == 1


def test_esperar_no_cierra_no_escribe(monkeypatch, tmp_path):
    c, plan = _plan(monkeypatch, tmp_path, [("data/voces/prueba.bin", b"nuevo")])
    assert not R.aplicar(plan, esperar=lambda *x: False)
    assert not (tmp_path / "data/voces/prueba.bin").exists()
    assert c.id not in C.instalados()


def test_componente_firma_no_cambia(monkeypatch, tmp_path):
    c, plan = _plan(monkeypatch, tmp_path, [("data/voces/prueba.bin", b"nuevo")])
    d=json.loads(Path(plan).read_text())
    d["componentes"][0]["firma"][0]["componentes"][0]["version"]=99
    Path(plan).write_text(json.dumps(d))
    assert not R.aplicar(plan, esperar=lambda *x: True)
    assert not (tmp_path / "data/voces/prueba.bin").exists()
    assert c.id not in C.instalados()


def test_componente_no_cambia_el_zip(monkeypatch, tmp_path):
    c, plan = _plan(monkeypatch, tmp_path, [("data/voces/prueba.bin", b"nuevo")])
    d=json.loads(Path(plan).read_text())
    (Path(plan).parent/d["componentes"][0]["archivo"]).write_bytes(b"otra")
    assert not R.aplicar(plan, esperar=lambda *x: True)
    assert not (tmp_path / "data/voces/prueba.bin").exists()
    assert c.id not in C.instalados()


def test_componente_no_reinicia_si_el_padre_no_se_ha_cerrado(monkeypatch, tmp_path):
    c, plan = _plan(monkeypatch, tmp_path, [("data/voces/prueba.bin", b"nuevo")])
    assert not R.aplicar(plan, esperar=lambda *a: False)
    assert not (tmp_path / "data/voces/prueba.bin").exists()
    assert not R.bloqueados([c])
    assert c.id not in C.instalados()
    identidad = _leer_plan(plan)["identidad"]
    monkeypatch.setattr(R, "_identidad", lambda pid: identidad + 1)
    monkeypatch.setattr(R, "_REINICIO", frozenset())
    assert R.bloqueados([c]) == [c]  # Otro inicio independiente sí puede reintentar.


def test_componente_reinicio_aplica_despues_del_cierre(monkeypatch, tmp_path):
    c, plan = _plan(monkeypatch, tmp_path, [("data/voces/prueba.bin", b"nuevo")])
    assert R.aplicar(plan, esperar=lambda *a: True)
    assert (tmp_path / "data/voces/prueba.bin").read_bytes() == b"nuevo"
    assert not R.aplicar(plan, esperar=lambda *a: True)


def test_componente_reinicio_rolls_back(monkeypatch, tmp_path):
    c, plan = _plan(monkeypatch, tmp_path, [("data/voces/a.bin", b"nuevo"),("data/voces/b.bin",b"nuevo")])
    original = R._reemplazar
    def falla(src, dst, esperado):
        if R._normal(src).is_relative_to(Path(plan).parent / "trabajo") and R._normal(dst) == tmp_path / "data/voces/b.bin":
            raise OSError('locked')
        return original(src, dst, esperado)
    monkeypatch.setattr(R, "_reemplazar", falla)
    assert not R.aplicar(plan, esperar=lambda *a: True)
    assert not (tmp_path / "data/voces/a.bin").exists()
    assert not (tmp_path / "data/voces/b.bin").exists()
    assert c.id not in C.instalados()


@pytest.mark.parametrize("comunitaria,origen", [(False, "autor"), (True, "autor"), (True, "comunidad")])
def test_lote_firmado_preparado_usa_abridor_y_conserva_canal(monkeypatch, tmp_path, comunitaria, origen):
    cuales, abrir, pedidos = _lote(monkeypatch, tmp_path,
        [("voces-prueba", "voces", 1, [("data/phonon/prueba.dll", b"dll de prueba inerte")])],
        comunitaria=comunitaria, origen=origen)
    pedidos.clear()
    plan = R.preparar(cuales, abrir=abrir)
    assert pedidos == [cuales[0].urls[0]]
    assert not (tmp_path / "data/phonon/prueba.dll").exists()
    assert _leer_plan(plan)["estado"] == "preparado"
    assert R.aplicar(plan, esperar=lambda *a: True)
    assert (tmp_path / "data/phonon/prueba.dll").read_bytes() == b"dll de prueba inerte"
    assert C.instalados()[cuales[0].id] == 1


@pytest.mark.parametrize("comunitaria", [False, True])
def test_archivo_preparado_no_puede_eludir_hash_ni_firma(monkeypatch, tmp_path, comunitaria):
    cuales, abrir, _ = _lote(monkeypatch, tmp_path,
        [("voces-prueba", "voces", 1, [("data/voces/a.bin", b"original")])], comunitaria=comunitaria)
    c = cuales[0]
    archivo = C._reinicio_descargar(c, str(tmp_path / "descarga"), abrir=abrir)
    datos = Path(archivo).read_bytes()
    Path(archivo).write_bytes(b"X" + datos[1:])
    with pytest.raises(A.ErrorFirma):
        C.instalar(c, _archivo=archivo)
    assert not (tmp_path / "data/voces/a.bin").exists() and not C.instalados()
    Path(archivo).write_bytes(datos)
    c._componente_firmado[0]["componentes"][0]["version"] = 9
    with pytest.raises(A.ErrorFirma):
        C.instalar(c, _archivo=archivo)
    assert not (tmp_path / "data/voces/a.bin").exists() and not C.instalados()


@pytest.mark.parametrize("campo,valor", [("urls", ["https://ajeno.invalid/a.zip"]),
    ("borra", ["data/voces/local.wav"]), ("archivo", "otro.zip"), ("requiere", "99.0")])
def test_preparacion_rechaza_metadatos_mutados_antes_de_red(monkeypatch, tmp_path, campo, valor):
    cuales, abrir, pedidos = _lote(monkeypatch, tmp_path,
        [("voces-prueba", "voces", 1, [("data/voces/a.bin", b"voz")])])
    setattr(cuales[0], campo, valor)
    pedidos.clear()
    with pytest.raises((A.ErrorActualizacion, ValueError)):
        R.preparar(cuales, abrir=abrir)
    assert pedidos == [] and not (tmp_path / "data/voces/a.bin").exists()


def test_escape_durante_descarga_no_cambia_instalacion(monkeypatch, tmp_path):
    cuales, abrir, _ = _lote(monkeypatch, tmp_path,
        [("voces-prueba", "voces", 1, [("data/voces/a.bin", b"nuevo")])])
    local = tmp_path / "data/voces/a.bin"
    local.parent.mkdir()
    local.write_bytes(b"anterior")
    cancelada = [False]
    def progreso(*args):
        cancelada[0] = True
    with pytest.raises(A.Cancelado):
        R.preparar(cuales, progreso=progreso, cancelado=lambda: cancelada[0], abrir=abrir)
    assert local.read_bytes() == b"anterior" and not C.instalados()
    assert not list((tmp_path / "data/actualizacion/componentes_reinicio").glob("*/plan.json"))


def test_interfaz_prepara_con_abridor_y_pruebas_no_cierran(robot, monkeypatch, tmp_path):
    cuales, abrir, pedidos = _lote(monkeypatch, tmp_path,
        [("voces-prueba", "voces", 1, [("data/phonon/prueba.dll", b"inerte")])])
    monkeypatch.setattr(A, "puede_instalar", lambda: True)
    app = robot.app
    app.act_abrir = abrir
    lanzados = []
    monkeypatch.setattr(R, "lanzar", lambda plan: lanzados.append(plan))
    pedidos.clear()
    MC.instalar(app, cuales)
    tarea = _terminar_tarea(app)
    assert tarea.error is None and pedidos == [cuales[0].urls[0]]
    assert lanzados == [] and app.activo
    assert not (tmp_path / "data/phonon/prueba.dll").exists() and not C.instalados()
    assert "En las pruebas no se ejecuta" in robot.dicho()


def test_interfaz_de_pruebas_sin_abridor_propio_no_sale_a_la_red(robot, monkeypatch, tmp_path):
    cuales, abrir, pedidos = _lote(monkeypatch, tmp_path,
        [("voces-prueba", "voces", 1, [("data/voces/a.bin", b"voz")])])
    monkeypatch.setattr(A, "puede_instalar", lambda: True)
    def prohibido(*args, **kwargs):
        pytest.fail("Las pruebas sin abridor propio no pueden usar la red real")
    monkeypatch.setattr(A, "abrir_red", prohibido)
    monkeypatch.setattr(R, "lanzar", prohibido)
    app = robot.app
    app.act_abrir = None
    pedidos.clear()
    MC.instalar(app, cuales)
    tarea = _terminar_tarea(app)
    assert isinstance(tarea.error, A.ErrorActualizacion)
    assert pedidos == [] and app.activo and not C.instalados()
    assert not (tmp_path / "data/voces/a.bin").exists()


def test_interfaz_escape_tras_preparar_no_lanza_ni_cierra(robot, monkeypatch, tmp_path):
    cuales, abrir, _ = _lote(monkeypatch, tmp_path,
        [("voces-prueba", "voces", 1, [("data/voces/a.bin", b"voz")])])
    monkeypatch.setattr(A, "puede_instalar", lambda: True)
    app = robot.app
    app.act_abrir = abrir
    lanzados = []
    monkeypatch.setattr(R, "lanzar", lambda plan: lanzados.append(plan))
    MC.instalar(app, cuales)
    tarea = app.pila[-1]
    tarea._correr()
    assert tarea.error is None
    tarea.cancelada = True
    app.cerrar(tarea)
    tarea.al_terminar(tarea.resultado, tarea.error)
    assert app.activo and not lanzados and not C.instalados()
    assert _leer_plan(tarea.resultado["plan"])["estado"] == "cancelado"
    assert "cancelada" in robot.dicho().lower()


def test_fallo_al_lanzar_conserva_juego_abierto_y_permite_reintento(robot, monkeypatch, tmp_path):
    cuales, abrir, _ = _lote(monkeypatch, tmp_path,
        [("voces-prueba", "voces", 1, [("data/voces/a.bin", b"voz")])])
    monkeypatch.setattr(A, "puede_instalar", lambda: True)
    app = robot.app
    app.act_abrir = abrir
    def fallo(plan):
        raise OSError("No se pudo crear el proceso")
    monkeypatch.setattr(R, "lanzar", fallo)
    MC.instalar(app, cuales)
    tarea = app.pila[-1]
    tarea._correr()
    app.cerrar(tarea)
    with monkeypatch.context() as real:
        real.setattr(app, "pruebas", False)
        tarea.al_terminar(tarea.resultado, tarea.error)
    assert app.activo and not C.instalados()
    assert "El juego sigue abierto" in robot.dicho()
    assert _leer_plan(tarea.resultado["plan"])["estado"] == "cancelado"
    otro = R.preparar(cuales, abrir=abrir)
    assert otro != tarea.resultado["plan"] and _leer_plan(otro)["estado"] == "preparado"


@pytest.mark.parametrize("instalar,fuera", [(False, []), (True, ["voces"])])
def test_lote_voces_respeta_instalacion_y_categorias_guardadas(robot, monkeypatch, tmp_path, instalar, fuera):
    from juego import config
    cuales, abrir, pedidos = _lote(monkeypatch, tmp_path,
        [("voces-prueba", "voces", 1, [("data/voces/a.bin", b"voz")])])
    monkeypatch.setattr(A, "puede_instalar", lambda: True)
    app = robot.app
    app.cfg.archivo = str(tmp_path / "opciones.pbc")
    E.migrar_config(app.cfg)
    app.cfg["comp_instalar_solo"], app.cfg["comp_sin_interes"] = instalar, fuera
    config.Config.guardar(app.cfg)
    app.cfg = config.Config(app.cfg.archivo)
    assert app.cfg["comp_instalar_solo"] == instalar and app.cfg["comp_sin_interes"] == fuera
    app.act_abrir = abrir
    app.comp_publicados, app.comp_aviso, app.act_aviso = {c.id: c for c in cuales}, 1, None
    pedidos.clear()
    base = app.pila[-1]
    MC.paso(app)
    assert pedidos == [] and app.pila[-1] is base and app.activo
    assert not list((tmp_path / "data/actualizacion/componentes_reinicio").glob("*/plan.json"))


def test_un_lote_conserva_mod_desactivado_y_fusion_json_local(monkeypatch, tmp_path):
    rel, apoyo = "data/mods/prueba.pbm", "data/idiomas/en/prueba.json"
    anteriores, abrir, _ = _lote(monkeypatch, tmp_path,
        [("mod-prueba", "mod", 1, [(rel, b"base"), (apoyo, '{"local":1,"autor":1}')])])
    C.instalar(anteriores[0], abrir=abrir)
    apagado = Path(str(tmp_path / rel) + ".desactivado")
    (tmp_path / rel).rename(apagado)
    apagado.write_bytes(b"mod local apagado")
    (tmp_path / apoyo).write_text('{"local":2,"autor":1}', encoding="utf-8")
    cuales, abrir, _ = _lote(monkeypatch, tmp_path,
        [("mod-prueba", "mod", 2, [(rel, b"mod nuevo"), (apoyo, '{"local":1,"autor":3}')]),
         ("voces-prueba", "voces", 1, [("data/phonon/prueba.dll", b"inerte")])])
    plan = R.preparar(cuales, abrir=abrir)
    assert apagado.read_bytes() == b"mod local apagado"
    assert R.aplicar(plan, esperar=lambda *a: True)
    assert not (tmp_path / rel).exists() and apagado.read_bytes() == b"mod local apagado"
    assert json.loads((tmp_path / apoyo).read_text(encoding="utf-8")) == {"local": 2, "autor": 3}
    assert C.instalados() == {"mod-prueba": 2, "voces-prueba": 1}
    informes = list(Path(R._fs(tmp_path / "data/actualizacion/componentes_conflictos")).rglob("conflictos.json"))
    assert len(informes) == 1
    assert json.loads(informes[0].read_text(encoding="utf-8")) == {
        "componente": "mod-prueba", "version": 2, "archivos": [rel]}
    assert (informes[0].parent / rel).read_bytes() == b"mod nuevo"


def test_fallo_de_lote_suspende_solo_reintento_automatico_y_manual_sigue_disponible(robot, monkeypatch, tmp_path):
    cuales, abrir, _ = _lote(monkeypatch, tmp_path,
        [("voces-prueba", "voces", 1, [("data/voces/a.bin", b"voz")])])
    plan = R.preparar(cuales, abrir=abrir)
    assert not R.aplicar(plan, esperar=lambda *a: False)
    assert not R.bloqueados(cuales)
    app = robot.app
    app.cfg["comp_instalar_solo"], app.cfg["comp_sin_interes"] = True, []
    app.comp_publicados, app.comp_aviso, app.act_aviso = {c.id: c for c in cuales}, 1, None
    llamados = []
    monkeypatch.setattr(MC, "instalar", lambda app, lote, publicados=None: llamados.extend(lote))
    MC.paso(app)
    MC.paso(app)
    assert not llamados and app.activo and "No se reintentan solos" in robot.dicho()
    assert MC.pendientes(app, app.comp_publicados) == cuales
    otro = R.preparar(cuales, abrir=abrir)
    assert otro != plan and _leer_plan(otro)["estado"] == "preparado"


def test_un_lote_varios_componentes_lanza_una_vez_y_pide_cierre_normal(robot, monkeypatch, tmp_path):
    cuales, abrir, pedidos = _lote(monkeypatch, tmp_path,
        [("voces-prueba", "voces", 1, [("data/phonon/prueba.dll", b"inerte")]),
         ("docs-prueba", "documentacion", 1, [("data/docs/prueba.txt", b"manual")])])
    monkeypatch.setattr(A, "puede_instalar", lambda: True)
    app = robot.app
    app.act_abrir = abrir
    pasos = []
    def lanzar(plan):
        assert app.activo and _leer_plan(plan)["estado"] == "preparado"
        assert len(_leer_plan(plan)["componentes"]) == 2
        pasos.append("lanzar")
    salir = app.salir
    def cerrar():
        pasos.append("salir")
        salir()
    monkeypatch.setattr(R, "lanzar", lanzar)
    monkeypatch.setattr(app, "salir", cerrar)
    pedidos.clear()
    MC.instalar(app, cuales)
    tarea = app.pila[-1]
    tarea._correr()
    assert tarea.error is None
    app.cerrar(tarea)
    with monkeypatch.context() as real:
        real.setattr(app, "pruebas", False)
        tarea.al_terminar(tarea.resultado, tarea.error)
        tarea.al_terminar(tarea.resultado, tarea.error)
    assert pasos == ["lanzar", "salir"] and not app.activo
    assert pedidos == [c.urls[0] for c in cuales]
    assert not C.instalados() and not (tmp_path / "data/docs/prueba.txt").exists()
    assert "volverá a abrirse si la instalación o la recuperación se verifica correctamente" in robot.dicho()


def test_lote_datos_ordinarios_mantiene_instalacion_directa(robot, monkeypatch, tmp_path):
    cuales, abrir, pedidos = _lote(monkeypatch, tmp_path,
        [("docs-prueba", "documentacion", 1, [("data/docs/prueba.txt", b"manual")])])
    monkeypatch.setattr(A, "puede_instalar", lambda: True)
    def no_preparar(*args, **kwargs):
        pytest.fail("Los datos sin motor de voz mantienen la instalación directa")
    monkeypatch.setattr(R, "preparar", no_preparar)
    app = robot.app
    app.act_abrir = abrir
    pedidos.clear()
    MC.instalar(app, cuales)
    tarea = _terminar_tarea(app)
    assert tarea.error is None and app.activo
    assert pedidos == [cuales[0].urls[0]]
    assert (tmp_path / "data/docs/prueba.txt").read_bytes() == b"manual"
    assert C.instalados()["docs-prueba"] == 1


@pytest.mark.parametrize("argumentos,resultado", [([R.ARG], 2), ([R.ARG, "plan", "extra"], 2), ([R.ARG, "plan"], 37)])
def test_despacho_worker_precede_cerrojo_app_audio_y_voz(monkeypatch, argumentos, resultado):
    # Se comprueba la función real sin ejecutar la inicialización normal. La prueba del EXE es independiente.
    ruta = Path(__file__).resolve().parents[1] / "main.py"
    arbol = ast.parse(ruta.read_text(encoding="utf-8-sig"))
    principal = next(n for n in arbol.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    ambito = {"sys": sys}
    def prohibido():
        pytest.fail("El trabajador no debe crear el cerrojo ni abrir el juego")
    ambito["ya_abierto"] = prohibido
    exec(compile(ast.Module(body=[principal], type_ignores=[]), str(ruta), "exec"), ambito)
    llamados = []
    monkeypatch.setattr(R, "entrada", lambda plan: llamados.append(plan) or 37)
    monkeypatch.setattr(R, "inicio_seguro", prohibido)
    monkeypatch.setattr(sys, "argv", ["PuertoBravo.exe", *argumentos])
    assert ambito["main"]() == resultado
    assert llamados == (["plan"] if resultado == 37 else [])
    importaciones = [n for n in arbol.body if isinstance(n, (ast.Import, ast.ImportFrom))]
    assert all(isinstance(n, ast.Import) and all(a.name in ("os", "sys") for a in n.names) for n in importaciones)


@pytest.mark.parametrize("argumentos", [[], ["--probar-motor-voz", "prueba"], ["--relanzar-servidores", "prueba"]])
@pytest.mark.parametrize("error", [False, True])
def test_inicio_inseguro_detiene_entrada_antes_de_motor_voz_y_cerrojo(monkeypatch, argumentos, error):
    ruta = Path(__file__).resolve().parents[1] / "main.py"
    principal = next(n for n in ast.parse(ruta.read_text(encoding="utf-8-sig")).body
                     if isinstance(n, ast.FunctionDef) and n.name == "main")
    def prohibido():
        pytest.fail("El inicio inseguro no debe cargar el motor ni crear el cerrojo")
    ambito = {"sys": sys, "ya_abierto": prohibido}
    exec(compile(ast.Module(body=[principal], type_ignores=[]), str(ruta), "exec"), ambito)
    llamados = []
    def comprobar():
        llamados.append(True)
        if error:
            raise OSError("diario inaccesible")
        return False
    monkeypatch.setattr(R, "inicio_seguro", comprobar)
    monkeypatch.setattr(sys, "argv", ["PuertoBravo.exe", *argumentos])
    assert ambito["main"]() == 5 and llamados == [True]


@pytest.mark.parametrize("argumentos,valido,resultado", [
    (["--componentes-reiniciados"], False, 2),
    (["--componentes-reiniciados", "plan", "token", "extra"], False, 2),
    (["--componentes-reiniciados", "plan", "token"], False, 2),
    (["--componentes-reiniciados", "plan", "token"], True, 5)])
def test_entrada_reinicio_valida_token_antes_del_motor(monkeypatch, argumentos, valido, resultado):
    ruta = Path(__file__).resolve().parents[1] / "main.py"
    principal = next(n for n in ast.parse(ruta.read_text(encoding="utf-8-sig")).body
                     if isinstance(n, ast.FunctionDef) and n.name == "main")
    def prohibido():
        pytest.fail("El rechazo debe ocurrir antes del cerrojo y del motor")
    ambito = {"sys": sys, "ya_abierto": prohibido}
    exec(compile(ast.Module(body=[principal], type_ignores=[]), str(ruta), "exec"), ambito)
    pasos = []
    monkeypatch.setattr(R, "registrar_reinicio", lambda plan, token: pasos.append((plan, token)) or valido)
    monkeypatch.setattr(R, "inicio_seguro", lambda: pasos.append("guardia") or False)
    monkeypatch.setattr(sys, "argv", ["PuertoBravo.exe", *argumentos])
    assert ambito["main"]() == resultado
    assert pasos == ([] if len(argumentos) != 3 else [("plan", "token"), "guardia"] if valido else [("plan", "token")])


def _actualizacion_dos_archivos(monkeypatch, tmp_path):
    anteriores, abrir, _ = _lote(monkeypatch, tmp_path,
        [("voces-prueba", "voces", 1, [("data/phonon/a.dll", b"anterior a"), ("data/phonon/b.dll", b"anterior b")])])
    C.instalar(anteriores[0], abrir=abrir)
    cuales, abrir, _ = _lote(monkeypatch, tmp_path,
        [("voces-prueba", "voces", 2, [("data/phonon/a.dll", b"nuevo a"), ("data/phonon/b.dll", b"nuevo b")])])
    plan = R.preparar(cuales, abrir=abrir)
    return cuales, plan


def test_escritura_temporal_parcial_revierte_lote_y_recibos(monkeypatch, tmp_path):
    cuales, plan = _actualizacion_dos_archivos(monkeypatch, tmp_path)
    recibo = (tmp_path / "data/componentes.json").read_bytes()
    bases = (tmp_path / "data/componentes_bases_comunidad.json").read_bytes()
    original = R.shutil.copyfileobj
    fallos = []
    def copia(entrada, salida, *args, **kwargs):
        destino = R._normal(salida.name)
        if destino.parent == tmp_path / "data/phonon" and destino.name.startswith(".b.dll.") and not fallos:
            fallos.append(str(destino))
            salida.write(b"copia parcial")
            raise OSError("disco lleno a mitad de la copia temporal")
        return original(entrada, salida, *args, **kwargs)
    monkeypatch.setattr(R.shutil, "copyfileobj", copia)
    assert not R.aplicar(plan, esperar=lambda *a: True)
    assert fallos and (tmp_path / "data/phonon/a.dll").read_bytes() == b"anterior a"
    assert (tmp_path / "data/phonon/b.dll").read_bytes() == b"anterior b"
    assert (tmp_path / "data/componentes.json").read_bytes() == recibo
    assert (tmp_path / "data/componentes_bases_comunidad.json").read_bytes() == bases
    assert _leer_plan(plan)["estado"] == "fallo" and _leer_plan(plan)["utilizable"]
    assert not list((tmp_path / "data/phonon").glob("*.nuevo"))


@pytest.mark.parametrize("recupera", [False, True])
def test_worker_fallo_reabre_solo_tras_recuperacion_verificada(monkeypatch, tmp_path, recupera):
    cuales, plan = _actualizacion_dos_archivos(monkeypatch, tmp_path)
    original = R._reemplazar
    def copiar(src, dst, esperado):
        src, dst = R._normal(src), R._normal(dst)
        if dst == tmp_path / "data/phonon/b.dll":
            if src.is_relative_to(Path(plan).parent / "trabajo"):
                original(src, dst, esperado)
                raise OSError("fallo después del segundo archivo")
            if src.is_relative_to(Path(plan).parent / "anterior") and not recupera:
                raise OSError("fallo de restauración")
        return original(src, dst, esperado)
    monkeypatch.setattr(R, "_reemplazar", copiar)
    monkeypatch.setattr(R, "_esperar", lambda *a: True)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / A.EJECUTABLE))
    from types import SimpleNamespace
    lanzados = []
    monkeypatch.setattr(R.subprocess, "Popen", lambda args, **kw: lanzados.append((args, kw)) or SimpleNamespace(pid=421))
    assert R.entrada(plan) == 1
    assert _leer_plan(plan)["utilizable"] == recupera
    assert _leer_plan(plan)["estado"] == ("fallo" if recupera else "restauracion_incompleta")
    juegos = lambda: [args for args, kw in lanzados if args[0] == str(tmp_path / A.EJECUTABLE)]
    assert len(juegos()) == int(recupera)
    if not recupera:
        assert len(lanzados) == 1
        informe = Path(plan).parent / "resultado.txt"
        assert Path(lanzados[0][0][0]).name.lower() == "notepad.exe" and lanzados[0][0][1] == str(informe)
        assert "no se vuelve a abrir" in informe.read_text(encoding="utf-8")
    if recupera:
        assert lanzados[0][0][:3] == [str(tmp_path / A.EJECUTABLE), R.ARG_REINICIO, str(plan)]
        assert len(lanzados[0][0]) == 4 and len(lanzados[0][0][3]) == 64
        assert (tmp_path / "data/phonon/a.dll").read_bytes() == b"anterior a"
        assert (tmp_path / "data/phonon/b.dll").read_bytes() == b"anterior b"
        assert C.instalados()[cuales[0].id] == 1
    assert not R.bloqueados(cuales)
    assert R.entrada(plan) == 1 and len(juegos()) == int(recupera)


def test_worker_espera_padre_aplica_lote_y_reabre_una_vez(monkeypatch, tmp_path):
    cuales, abrir, _ = _lote(monkeypatch, tmp_path,
        [("voces-prueba", "voces", 1, [("data/phonon/prueba.dll", b"inerte")]),
         ("docs-prueba", "documentacion", 1, [("data/docs/prueba.txt", b"manual")])])
    plan = R.preparar(cuales, abrir=abrir)
    d = _leer_plan(plan)
    pasos = []
    def esperar(pid, identidad):
        assert (pid, identidad) == (d["pid"], d["identidad"])
        assert not C.instalados() and not (tmp_path / "data/phonon/prueba.dll").exists()
        pasos.append("esperar")
        return True
    monkeypatch.setattr(R, "_esperar", esperar)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / A.EJECUTABLE))
    monkeypatch.setattr(R, "_REINICIO", frozenset())
    from types import SimpleNamespace
    def reabrir(args, **kwargs):
        assert pasos == ["esperar"]
        assert C.instalados() == {"voces-prueba": 1, "docs-prueba": 1}
        assert (tmp_path / "data/phonon/prueba.dll").read_bytes() == b"inerte"
        assert (tmp_path / "data/docs/prueba.txt").read_bytes() == b"manual"
        assert args[:3] == [str(tmp_path / A.EJECUTABLE), R.ARG_REINICIO, str(plan)] and kwargs["cwd"] == str(tmp_path)
        assert len(args) == 4 and len(args[3]) == 64 and all(c in "0123456789abcdef" for c in args[3])
        assert R.registrar_reinicio(plan, args[3])
        assert not R.registrar_reinicio(plan, args[3])
        pasos.append("reabrir")
        return SimpleNamespace(pid=422)
    monkeypatch.setattr(R.subprocess, "Popen", reabrir)
    assert R.entrada(plan) == 0 and pasos == ["esperar", "reabrir"]
    assert _leer_plan(plan)["reabrir_intentado"] and _leer_plan(plan)["pid_reabierto"] == os.getpid()
    assert _leer_plan(plan)["reinicio_consumido"]
    assert R.entrada(plan) == 1 and pasos == ["esperar", "reabrir"]
    assert "instalado y verificado" in R.aviso()
    assert R.aviso() is None


@pytest.mark.parametrize("momento", ["terminal", "reapertura"])
def test_fallo_de_diario_terminal_avisa_sin_lanzar_juego(monkeypatch, tmp_path, momento):
    cuales, plan = _actualizacion_dos_archivos(monkeypatch, tmp_path)
    original = R._json
    def diario(path, datos):
        if R._normal(path) == Path(plan) and (
            momento == "terminal" and datos.get("estado") in ("terminado", "fallo", "restauracion_incompleta")
            or momento == "reapertura" and datos.get("reabrir_intentado")):
            raise OSError("diario bloqueado al registrar el resultado")
        return original(path, datos)
    monkeypatch.setattr(R, "_json", diario)
    monkeypatch.setattr(R, "_esperar", lambda *a: True)
    from types import SimpleNamespace
    lanzados = []
    monkeypatch.setattr(R.subprocess, "Popen", lambda args, **kw: lanzados.append(args) or SimpleNamespace(pid=423))
    assert R.entrada(plan) == 1
    informe = Path(plan).parent / "resultado.txt"
    assert len(lanzados) == 1 and Path(lanzados[0][0]).name.lower() == "notepad.exe"
    assert lanzados[0][1] == str(informe)
    assert "diario bloqueado" in informe.read_text(encoding="utf-8")
    assert (Path(plan).parent / "aviso-fatal.txt").is_file()
    assert R.entrada(plan) == 1 and len(lanzados) == 1
    esperada = b"anterior a" if momento == "terminal" else b"nuevo a"
    assert (tmp_path / "data/phonon/a.dll").read_bytes() == esperada
    assert C.instalados()[cuales[0].id] == (1 if momento == "terminal" else 2)


@pytest.mark.parametrize("estado", ["esperando", "preparando", "aplicando"])
def test_inicio_interrumpido_no_carga_motor_ni_repite_aviso(monkeypatch, tmp_path, estado):
    c, plan = _plan(monkeypatch, tmp_path, [("data/phonon/prueba.dll", b"inerte")])
    d = _leer_plan(plan)
    d.update(estado=estado, utilizable=True)
    R._json(plan, d)
    from types import SimpleNamespace
    lanzados = []
    monkeypatch.setattr(R.subprocess, "Popen", lambda args, **kw: lanzados.append(args) or SimpleNamespace(pid=424))
    assert not R.inicio_seguro()
    assert not R.inicio_seguro()
    assert len(lanzados) == 1 and Path(lanzados[0][0]).name.lower() == "notepad.exe"
    informe = Path(plan).parent / "resultado.txt"
    assert lanzados[0][1] == str(informe)
    assert "se interrumpió" in informe.read_text(encoding="utf-8")
    assert _leer_plan(plan)["estado"] == "restauracion_incompleta"
    assert _leer_plan(plan)["estado_interrumpido"] == estado and not _leer_plan(plan)["utilizable"]
    assert not (tmp_path / "data/phonon/prueba.dll").exists() and not C.instalados()
    assert not R.bloqueados([c])


def test_zip_firmado_llamado_cero_no_pisa_otro_componente(monkeypatch, tmp_path):
    _edicion(monkeypatch, tmp_path)
    monkeypatch.setattr(A, "CLAVES_PUBLICAS", (ed25519.publica(AUTOR).hex(),))
    cuales, paquetes = [], {}
    for i in range(2):
        m, datos = _pack([(f"data/voces/prueba{i}.bin", f"voz {i}".encode())], tipo="voces")
        fila = m["componentes"][0]
        fila.update(id=f"voces-{i}", file="0.zip")
        url = C.URL_GITHUB.replace("/componentes/componentes.json", f"/prueba-{i}/componentes.json")
        fila["url"] = url.rsplit("/", 1)[0] + "/0.zip"
        m.pop(A.CAMPO_FIRMA)
        m = _firmar(m, AUTOR)
        c = C._reinicio_componente([m, url, "github", "autor", fila["id"]])
        cuales.append(c)
        paquetes[c.urls[0]] = datos
    pedidos = []
    def abrir(url, *args, **kwargs):
        pedidos.append(url)
        return io.BytesIO(paquetes[url])
    plan = R.preparar(cuales, abrir=abrir)
    assert pedidos == [c.urls[0] for c in cuales]
    d = _leer_plan(plan)
    assert [r["archivo"] for r in d["componentes"]] == ["0.zip", "1.zip"]
    assert R.aplicar(plan, esperar=lambda *a: True)
    assert (tmp_path / "data/voces/prueba0.bin").read_bytes() == b"voz 0"
    assert (tmp_path / "data/voces/prueba1.bin").read_bytes() == b"voz 1"
    assert C.instalados() == {"voces-0": 1, "voces-1": 1}


def test_estado_desconocido_bloquea_motor_sin_reescribir_diario(monkeypatch, tmp_path):
    c, plan = _plan(monkeypatch, tmp_path, [("data/phonon/prueba.dll", b"inerte")])
    d = _leer_plan(plan)
    d.update(estado="estado-desconocido", utilizable=True)
    R._json(plan, d)
    anterior = Path(plan).read_bytes()
    from types import SimpleNamespace
    lanzados = []
    monkeypatch.setattr(R.subprocess, "Popen", lambda args, **kw: lanzados.append(args) or SimpleNamespace(pid=426))
    def prohibido(*args, **kwargs):
        pytest.fail("Un diario desconocido no autoriza cargar el juego, copiar ni repetir la transacción")
    monkeypatch.setattr(R, "_reemplazar", prohibido)
    monkeypatch.setattr(R, "_transaccion", prohibido)
    ruta = Path(__file__).resolve().parents[1] / "main.py"
    principal = next(n for n in ast.parse(ruta.read_text(encoding="utf-8-sig")).body
                     if isinstance(n, ast.FunctionDef) and n.name == "main")
    ambito = {"sys": sys, "ya_abierto": prohibido}
    exec(compile(ast.Module(body=[principal], type_ignores=[]), str(ruta), "exec"), ambito)
    monkeypatch.setattr(sys, "argv", ["PuertoBravo.exe"])
    assert ambito["main"]() == 5
    assert ambito["main"]() == 5
    assert Path(plan).read_bytes() == anterior
    assert len(lanzados) == 1 and Path(lanzados[0][0]).name.lower() == "notepad.exe"
    informe = Path(plan).parent / "resultado.txt"
    assert lanzados[0][1] == str(informe)
    assert "no se vuelve a abrir" in informe.read_text(encoding="utf-8")
    assert not (tmp_path / "data/phonon/prueba.dll").exists() and not C.instalados()
    assert not R.bloqueados([c])


def test_token_de_reinicio_suspende_solo_ese_arranque_y_no_se_reutiliza(monkeypatch, tmp_path):
    cuales, plan = _actualizacion_dos_archivos(monkeypatch, tmp_path)
    original = R._reemplazar
    def copiar(src, dst, esperado):
        if R._normal(src).is_relative_to(Path(plan).parent / "trabajo") and R._normal(dst) == tmp_path / "data/phonon/b.dll":
            raise OSError("fallo recuperable")
        return original(src, dst, esperado)
    monkeypatch.setattr(R, "_reemplazar", copiar)
    monkeypatch.setattr(R, "_esperar", lambda *a: True)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / A.EJECUTABLE))
    monkeypatch.setattr(R, "_REINICIO", frozenset())
    from types import SimpleNamespace
    lanzados = []
    monkeypatch.setattr(R.subprocess, "Popen", lambda args, **kw: lanzados.append(args) or SimpleNamespace(pid=425))
    assert R.entrada(plan) == 1 and _leer_plan(plan)["utilizable"]
    assert len(lanzados) == 1 and lanzados[0][:3] == [str(tmp_path / A.EJECUTABLE), R.ARG_REINICIO, str(plan)]
    token = lanzados[0][3]
    identidad = _leer_plan(plan)["identidad"]
    monkeypatch.setattr(R, "_identidad", lambda pid: identidad + 1)
    assert R.bloqueados(cuales) == cuales
    falso = ("a" if token[0] != "a" else "b") + token[1:]
    assert not R.registrar_reinicio(plan, falso)
    assert R.registrar_reinicio(plan, token)
    assert not R.registrar_reinicio(plan, token)
    assert not R.bloqueados(cuales)
    monkeypatch.setattr(R, "_REINICIO", frozenset())
    assert R.bloqueados(cuales) == cuales and R.inicio_seguro()
    assert C.instalados()[cuales[0].id] == 1


@pytest.mark.parametrize("error", [RuntimeError, AssertionError])
def test_error_inesperado_de_copia_recupera_y_conserva_la_traza(monkeypatch, tmp_path, error):
    cuales, plan = _actualizacion_dos_archivos(monkeypatch, tmp_path)
    original = R._reemplazar
    def copiar(src, dst, esperado):
        original(src, dst, esperado)
        if (R._normal(src).is_relative_to(Path(plan).parent / "trabajo")
                and R._normal(dst) == tmp_path / "data/phonon/b.dll"):
            raise error("fallo de programación después de copiar")
    monkeypatch.setattr(R, "_reemplazar", copiar)
    monkeypatch.setattr(R, "_esperar", lambda *a: True)
    lanzados = []
    monkeypatch.setattr(R.subprocess, "Popen", lambda *a, **kw: lanzados.append((a, kw)))
    with pytest.raises(error, match="fallo de programación después de copiar"):
        R.entrada(plan)
    d = _leer_plan(plan)
    assert d["estado"] == "fallo" and d["utilizable"] is True
    assert not d.get("reabrir_intentado") and lanzados == []
    assert (tmp_path / "data/phonon/a.dll").read_bytes() == b"anterior a"
    assert (tmp_path / "data/phonon/b.dll").read_bytes() == b"anterior b"
    assert C.instalados()[cuales[0].id] == 1


@pytest.mark.parametrize("error", [RuntimeError, AssertionError])
def test_error_inesperado_de_recuperacion_no_autoriza_reabrir(monkeypatch, tmp_path, error):
    cuales, plan = _actualizacion_dos_archivos(monkeypatch, tmp_path)
    original = R._reemplazar
    def copiar(src, dst, esperado):
        if R._normal(dst) == tmp_path / "data/phonon/b.dll":
            if R._normal(src).is_relative_to(Path(plan).parent / "anterior"):
                raise error("fallo de programación al recuperar")
            if R._normal(src).is_relative_to(Path(plan).parent / "trabajo"):
                original(src, dst, esperado)
                raise OSError("copia interrumpida")
        return original(src, dst, esperado)
    monkeypatch.setattr(R, "_reemplazar", copiar)
    monkeypatch.setattr(R, "_esperar", lambda *a: True)
    lanzados = []
    monkeypatch.setattr(R.subprocess, "Popen", lambda *a, **kw: lanzados.append((a, kw)))
    with pytest.raises(error, match="fallo de programación al recuperar"):
        R.entrada(plan)
    d = _leer_plan(plan)
    assert d["estado"] == "restauracion_incompleta" and d["utilizable"] is False
    assert error.__name__ in d["error_recuperacion"]
    assert not d.get("reabrir_intentado") and lanzados == []
    assert (tmp_path / "data/phonon/b.dll").read_bytes() == b"nuevo b"


@pytest.mark.parametrize("defecto", ["fila", "firma"])
def test_plan_no_validado_no_autoriza_escrituras_ni_reinicio(monkeypatch, tmp_path, defecto):
    cuales, plan = _actualizacion_dos_archivos(monkeypatch, tmp_path)
    d = _leer_plan(plan)
    if defecto == "fila":
        d["componentes"][0] = {}
    else:
        d["componentes"][0]["firma"][0]["componentes"][0]["version"] += 1
    Path(plan).write_text(json.dumps(d), encoding="utf-8")
    monkeypatch.setattr(R, "_esperar", lambda *a: pytest.fail("Un plan inválido no autoriza esperar al padre"))
    monkeypatch.setattr(R, "_comando", lambda: pytest.fail("Un plan inválido no autoriza iniciar el juego"))
    lanzados = []
    monkeypatch.setattr(R.subprocess, "Popen", lambda *a, **kw: lanzados.append((a, kw)))
    anterior = {str(p.relative_to(tmp_path)): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    assert R.entrada(plan) == 1
    assert lanzados == []
    assert {str(p.relative_to(tmp_path)): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == anterior
    assert C.instalados()[cuales[0].id] == 1


def test_zip_alterado_con_plan_firmado_reabre_version_anterior_intacta(monkeypatch, tmp_path):
    cuales, plan = _actualizacion_dos_archivos(monkeypatch, tmp_path)
    d = _leer_plan(plan)
    (Path(plan).parent / d["componentes"][0]["archivo"]).write_bytes(b"archivo alterado")
    monkeypatch.setattr(R, "_esperar", lambda *a: True)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / A.EJECUTABLE))
    from types import SimpleNamespace
    lanzados = []
    monkeypatch.setattr(R.subprocess, "Popen", lambda args, **kw: lanzados.append((args, kw)) or SimpleNamespace(pid=426))
    anterior = {str(p.relative_to(tmp_path)): p.read_bytes() for p in tmp_path.rglob("*")
                if p.is_file() and not p.is_relative_to(tmp_path / R.CARPETA)}
    assert R.entrada(plan) == 1
    d = _leer_plan(plan)
    assert d["estado"] == "fallo" and d["utilizable"] is True
    assert d["reabrir_intentado"] is True and len(d["reinicio_token"]) == 64
    assert len(lanzados) == 1
    assert lanzados[0][0] == [str(tmp_path / A.EJECUTABLE), R.ARG_REINICIO, str(plan), d["reinicio_token"]]
    assert lanzados[0][1]["cwd"] == str(tmp_path)
    assert {str(p.relative_to(tmp_path)): p.read_bytes() for p in tmp_path.rglob("*")
            if p.is_file() and not p.is_relative_to(tmp_path / R.CARPETA)} == anterior
    assert C.instalados()[cuales[0].id] == 1
