"""Lo que contaron los jugadores tras la 1.8.2 (versión 1.8.3): la voz que no arrancaba con JAWS, el piloto que decía ir
con prisa en modo normal, el paseo que se paraba sobre las vías, el seguro que no reponía el coche, las manzanas de los
mods que no cambiaban de suelo y los trucos en un servidor."""
import glob
import json
import os
import shutil
import sys
import tempfile

import pytest

from juego import mundo as M
from ayudas.menus import cambiar_opciones


def _partida(robot, dinero=5000):
    p = robot.nueva_partida()
    for k, v in dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada").items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.j.dinero = dinero
    p.personas[:] = []
    for v in list(p.vehiculos):
        p.quitar_vehiculo(v)
    return p


def _dicho(robot, n):
    return " | ".join(robot.app.voz.registro[n:])


# ============================================================================ 1. la salida de voz y la caché de COM
class _Falla(Exception):
    pass


def _clase(nombre, fallos, registro):
    """Una salida de voz falsa que falla al abrirse las primeras `fallos` veces, como JAWS con la caché estropeada."""
    class Salida:
        name = nombre
        cuenta = 0

        def __init__(self):
            type(self).cuenta += 1
            if type(self).cuenta <= fallos:
                raise AttributeError("module 'win32com.gen_py.F152C4EF-B92F-4139-A901-E8F1E28CC8E0x0x1x0' has no attribute 'CLSIDToClassMap'")
            registro.append(nombre)

        def is_active(self):
            return True

        def speak(self, texto, interrupt=False):
            registro.append(("dice", nombre, texto))

        def braille(self, texto):
            pass
    return Salida


@pytest.fixture
def cache_com(monkeypatch):
    from juego import lector
    ruta = os.path.join(tempfile.mkdtemp(), "cache_com")
    monkeypatch.setattr(lector, "ruta_cache_com", lambda: ruta)
    lector.preparar_cache_com(ruta)
    yield ruta
    shutil.rmtree(os.path.dirname(ruta), ignore_errors=True)


def test_la_cache_de_com_es_la_del_juego_y_borrarla_no_falla_aunque_no_exista(cache_com):
    from juego import lector
    import win32com
    assert win32com.__gen_path__ == cache_com and sys.modules["win32com.gen_py"].__path__ == [cache_com]
    open(os.path.join(cache_com, "F152C4EF-B92F-4139-A901-E8F1E28CC8E0x0x1x0.py"), "w").write("# a medias\n")
    lector.borrar_cache_com(cache_com)
    assert os.listdir(cache_com) in ([], ["__init__.py"]) or "F152C4EF" not in " ".join(os.listdir(cache_com))
    shutil.rmtree(cache_com)                                         # ya no existe: como la carpeta del jugador
    lector.borrar_cache_com(cache_com)                               # antes: FileNotFoundError en shutil.rmtree
    assert os.path.isdir(cache_com)


def test_jaws_con_la_cache_estropeada_se_borra_y_se_reintenta(cache_com):
    from juego import lector
    marca = os.path.join(cache_com, "roto.py")
    open(marca, "w").write("x")
    hecho, avisos = [], []
    salida = lector.crear_salida(avisar=lambda *a: avisos.append(a), clases=[_clase("jaws", 1, hecho), _clase("sapi5", 0, hecho)])
    assert hecho == ["jaws", "sapi5"] and len(salida.outputs) == 2 and not salida.fallidas
    assert not os.path.exists(marca) and avisos and avisos[0][0] == "jaws"
    salida.speak("Hola")
    assert ("dice", "jaws", "Hola") in hecho


def test_si_jaws_no_va_por_com_se_usan_las_demas_salidas(cache_com):
    from juego import lector
    hecho, avisos = [], []
    salida = lector.crear_salida(avisar=lambda *a: avisos.append(a), clases=[_clase("jaws", 9, hecho), _clase("nvda", 0, hecho), _clase("sapi5", 0, hecho)])
    assert salida.fallidas == ["jaws"] and [type(o).name for o in salida.outputs] == ["nvda", "sapi5"]
    assert any("demás salidas" in a[1] for a in avisos)
    salida.speak("Sigo hablando")
    assert ("dice", "nvda", "Sigo hablando") in hecho


def test_una_salida_que_falla_al_hablar_pasa_a_la_siguiente(cache_com):
    from juego import lector
    hecho = []
    rota = _clase("jaws", 0, hecho)
    rota.speak = lambda self, t, interrupt=False: (_ for _ in ()).throw(_Falla())
    salida = lector.crear_salida(clases=[rota, _clase("sapi5", 0, hecho)])
    salida.speak("Aquí estoy")
    assert ("dice", "sapi5", "Aquí estoy") in hecho


@pytest.mark.skipif(sys.platform != "win32", reason="COM solo en Windows")
def test_com_seguro_borra_la_cache_y_reintenta(cache_com, monkeypatch):
    from juego import lector
    from win32com.client import gencache
    real = gencache.EnsureDispatch
    gencache.EnsureDispatch("Scripting.FileSystemObject")             # una caché de verdad, en la carpeta del juego
    assert glob.glob(os.path.join(cache_com, "*", "__init__.py"))
    veces = []

    def falla_una_vez(nombre):
        veces.append(nombre)
        if len(veces) == 1:                                          # lo que veía el jugador con la caché a medias
            raise AttributeError("module 'win32com.gen_py.F152C4EF-B92F-4139-A901-E8F1E28CC8E0x0x1x0' has no attribute 'CLSIDToClassMap'")
        return real(nombre)
    monkeypatch.setattr(gencache, "EnsureDispatch", falla_una_vez)
    o = lector.com_seguro("Scripting.FileSystemObject")
    assert len(veces) == 2 and o.FolderExists(cache_com)
    assert os.path.isdir(cache_com)


def test_la_voz_del_juego_y_la_del_editor_usan_la_salida_segura(monkeypatch):
    from juego import lector, voz
    from editor.accesibilidad import voz as voz_editor
    hecho = []

    class Vacia:
        outputs = []
    llamadas = []
    monkeypatch.setattr(lector, "crear_salida", lambda avisar=None, clases=None: (llamadas.append(avisar), Vacia())[1])
    v = voz.Voz.__new__(voz.Voz)
    v._ajustes = (0, 0, 100)
    iniciados = []
    real = voz.Voz._iniciar

    def iniciar(self, sapi):
        iniciados.append(sapi)
        if sapi:
            self.salida, self.sapi = "sapi", True
            return
        real(self, sapi)
    monkeypatch.setattr(voz.Voz, "_iniciar", iniciar)
    v._iniciar(False)
    assert llamadas and iniciados == [False, True] and v.salida == "sapi"      # sin ningún lector, la voz de Windows
    monkeypatch.setattr(voz_editor, "_salida_intentada", False)
    monkeypatch.setattr(voz_editor, "_salida", None)
    assert voz_editor._obtener_salida() is not None and len(llamadas) == 2


# ============================================================================ 2. el modo de conducción del piloto
def test_en_normal_el_piloto_no_tiene_prisa_aunque_la_mision_vaya_contra_el_reloj(robot):
    p = _partida(robot)
    p.cfg["piloto_estilo"] = "normal"
    p.mision = {"limite": 120, "def": {"pasos": []}, "paso": 0}
    p.trabajo = None
    assert p.piloto_ritmo() == (False, False, False)
    p.trabajo = {"tipo": "taxi", "limite": 60}
    assert p.piloto_ritmo() == (False, False, False)                # un trabajo contra el reloj tampoco le mete prisa
    p.cfg["piloto_estilo"] = "prisa"
    assert p.piloto_ritmo() == (True, False, False)                 # con prisa corre, pero para en rojo
    p.cfg["piloto_estilo"] = "mucha_prisa"
    assert p.piloto_ritmo()[:2] == (True, True)
    p.mision = None
    p.trabajo = None


def test_en_una_carrera_va_sin_parar_solo_si_la_opcion_lo_deja(robot):
    p = _partida(robot)
    p.cfg["piloto_estilo"] = "normal"
    p.trabajo = {"tipo": "carrera"}
    assert p.cfg["piloto_carreras_sin_parar"] is True
    assert p.piloto_ritmo() == (True, True, True)
    p.cfg["piloto_carreras_sin_parar"] = False
    assert p.piloto_ritmo() == (False, False, False)
    p.trabajo = None


def test_al_volante_en_normal_dice_que_para_en_los_semaforos(robot):
    p = _partida(robot)
    for k, v in dict(conduccion="asistida", piloto_gps=True, piloto_estilo="normal").items():
        p.cfg[k] = v
    j = p.j
    v = p.crear_vehiculo("sedan", j.x, j.y, 0, None)
    p._subir(v, False, callar=True)
    p.fijar_gps(j.x + 400, j.y, "Un sitio lejos")
    p.mision = {"limite": 120, "def": {"pasos": []}, "paso": 0}
    n = len(robot.app.voz.registro)
    p._pilotar(v, 1 / 30, 20.0)
    p._pilotar(v, 1 / 30, 20.0)
    dicho = _dicho(robot, n)
    p.mision = None
    assert "Vas con prisa" not in dicho and "no espera en los semáforos" not in dicho
    assert dicho.count("contra el reloj") == 1 and "modo normal" in dicho


def test_la_opcion_de_las_carreras_esta_en_opciones_con_su_ayuda(robot):
    from juego import config
    assert config.POR_DEFECTO["piloto_carreras_sin_parar"] is True and config.POR_DEFECTO["paseo_esperar"] is True
    for r in cambiar_opciones(robot, ("piloto_carreras_sin_parar", "paseo_esperar"), con={"piloto_gps": True}).values():
        assert r.antes is True and r.despues is False and r.ayuda, r


# ============================================================================ 3. caminar solo y las vías del tren
def _con_tren(robot):
    p = _partida(robot)
    for ident, m in p.mapas.items():
        if getattr(m, "tren_eje", None) is not None and m.tipo != "mar":
            if p.mundo.id != ident:
                p.cambiar_mapa(ident, *m.punto_libre(m.ancho / 2, m.alto / 2))
                robot.frames(5)
            return p
    pytest.skip("ninguna localidad con tren")


def _coche_que_viene(p, x, y, eje):
    """Un coche que viene por la calzada hacia (x, y), a 15 metros."""
    v = p.crear_vehiculo("sedan", x - 15 if eje == "H" else x, y if eje == "H" else y - 15, 1 if eje == "H" else 0, None)
    v.vel = 10.0
    v.rumbo = 90.0 if eje == "H" else 0.0
    return v


def test_caminando_solo_nunca_espera_encima_de_la_via(robot):
    p = _con_tren(robot)
    m, j = p.mundo, p.j
    B = M.B
    eje = m.tren_eje
    # en la vía, a mitad de la calle
    if eje == "H":
        j.x, j.y = 1.5 * B, m.tren_n * B
        nx, ny = j.x, j.y + 0.5
    else:
        j.x, j.y = m.tren_n * B, 1.5 * B
        nx, ny = j.x + 0.5, j.y
    assert m.en_via_tren(j.x, j.y)
    _coche_que_viene(p, nx, ny, "V" if eje == "H" else "H")
    assert not p.paseo_puede_esperar()
    assert not p.paseo_espera_trafico(nx, ny)                        # antes: se paraba aquí a esperar al coche
    from juego import transporte
    transporte.lanzar_tren(p)
    assert not p.paseo_espera_tren(nx, ny)                           # y desde la vía se sigue hasta salir


def test_espera_al_tren_en_la_acera_y_no_con_estrellas_ni_con_la_opcion_quitada(robot):
    p = _con_tren(robot)
    m, j = p.mundo, p.j
    B = M.B
    from juego import transporte
    eje = m.tren_eje
    # en la acera de la calle de la vía, a punto de bajar a la calzada
    if eje == "H":
        j.x, j.y = 1.5 * B, m.tren_n * B + 7.5
        nx, ny = j.x, m.tren_n * B + 5.9
    else:
        j.x, j.y = m.tren_n * B + 7.5, 1.5 * B
        nx, ny = m.tren_n * B + 5.9, j.y
    assert m.superficie(j.x, j.y) == "acera" and p.paseo_puede_esperar()
    transporte.lanzar_tren(p)
    t = p.tren
    pos = nx if eje == "H" else ny
    t["s"], t["parado"] = pos - 100 * t["sentido"], False            # viene a cien metros
    assert p.paseo_espera_tren(nx, ny)
    j.estrellas = 2
    assert not p.paseo_espera_tren(nx, ny)                           # con la policía detrás no se para
    j.estrellas = 0
    p.cfg["paseo_esperar"] = False
    assert not p.paseo_espera_tren(nx, ny)
    p.cfg["paseo_esperar"] = True


def test_la_esquina_del_cruce_no_cambia_de_lado_en_el_eje_de_la_calle(robot):
    p = _partida(robot)
    j = p.j
    B = M.B
    j.x, j.y = 2 * B, 1.5 * B                                        # justo en el eje de una avenida
    p.fijar_gps(4 * B + 20, 3 * B + 20, "Un sitio")
    p.gps["ruta"] = [(2 * B, 3 * B), (4 * B, 3 * B)]
    p.paseo_auto = True
    lados = set()
    for _ in range(20):
        p.caminar(1 / 30)
        lados.add(p.paseo_esquina[1])
    p.paseo_auto = False
    assert len(lados) == 1                                           # antes temblaba de un lado a otro sin avanzar


# ============================================================================ 4. el seguro de tus vehículos
def _mi_coche(p, modelo="lujo", dentro=False):
    from juego import sistemas
    x, y = p.pos()
    v = p.crear_vehiculo(modelo, *p.mundo.punto_libre(x + 8, y), 0, "aparcado")
    p.hacer_mio(v, callar=True)
    sistemas.poner(v, {next(iter(sistemas.MEJORAS)): 2})
    if dentro:
        v.x, v.y = p.j.x, p.j.y
        p._subir(v, False, callar=True)
    return v


@pytest.fixture
def seguro_de_serie():
    from juego import misvehiculos as MV
    antes = dict(MV.AJUSTES)
    yield MV
    MV.AJUSTES.clear()
    MV.AJUSTES.update(antes)


def test_explotar_dentro_y_morir_repone_el_coche_una_sola_vez(robot, seguro_de_serie):
    p = _partida(robot, dinero=50000)
    j = p.j
    v = _mi_coche(p, dentro=True)
    mejoras = dict(v.mejoras)
    j.seguro_desde = p.dia
    j.salud = 10
    n = len(robot.app.voz.registro)
    p.danar_vehiculo(v, 99999)
    robot.frames(30 * 9)
    dicho = _dicho(robot, n)
    assert "Mensaje de tu aseguradora" in dicho and len(j.seguro_pend) == 1
    assert not [d for d in p.mis_lejos if d.get("modelo") == "lujo"] and v not in p.mis_vivos()
    assert j.seguro_pend[0]["ficha"]["mejoras"] == mejoras


def test_irte_con_tu_coche_ardiendo_lo_repone_el_seguro(robot, seguro_de_serie):
    p = _partida(robot, dinero=50000)
    j = p.j
    v = _mi_coche(p)
    j.seguro_desde = p.dia
    p.danar_vehiculo(v, 99999)
    assert v.ardiendo >= 0
    otro = next(i for i, m in p.mapas.items() if i != p.mundo.id and m.tipo != "mar" and p.mapa_jugable(i))
    p.cambiar_mapa(otro, *p.mapas[otro].punto_libre(p.mapas[otro].ancho / 2, p.mapas[otro].alto / 2))
    robot.frames(5)
    assert len(j.seguro_pend) == 1 and not [d for d in p.mis_lejos if d.get("modelo") == "lujo"]


def test_guardado_con_el_coche_ardiendo_vuelve_a_arder_al_cargar(robot, seguro_de_serie):
    p = _partida(robot)
    v = _mi_coche(p)
    p.danar_vehiculo(v, 99999)
    d = {}
    p.mis_a_dict(d)
    f = next(x for x in d["mis_vehiculos"] if x["modelo"] == "lujo")
    assert f.get("ardiendo")
    nuevo = p._veh_de_dict(f)
    assert nuevo.ardiendo > 0 and nuevo.salud == 0
    p.quitar_vehiculo(nuevo)


def test_los_dias_y_las_mejoras_los_dicen_los_datos(robot, seguro_de_serie):
    MV = seguro_de_serie
    p = _partida(robot, dinero=100000)
    j = p.j
    MV.configurar({"vehiculos_propios": [{"seguro_dias": 3, "seguro_mejoras": False}]})
    n = len(robot.app.voz.registro)
    p.seguro_contratar(True)
    assert "no cubre las mejoras" in _dicho(robot, n)
    p.dia += 1
    v = _mi_coche(p)
    n = len(robot.app.voz.registro)
    p.explotar(v)
    assert "Dentro de 3 días" in _dicho(robot, n) and "póliza no cubre" in _dicho(robot, n)
    for l in (p.lug(i) for i in j.propiedades):
        if l is not None:
            j.garajes[l.id] = []
    for _ in range(2):
        p.dia += 1
        p.dia_seguro()
        assert len(j.seguro_pend) == 1
    p.dia += 1
    n = len(robot.app.voz.registro)
    p.dia_seguro()
    assert not j.seguro_pend and "sin las mejoras del taller" in _dicho(robot, n)
    vuelto = [f for g in j.garajes.values() for f in g if f["modelo"] == "lujo"] + [x for x in p.mis_vivos() if x.modelo["id"] == "lujo"]
    assert vuelto
    mejoras = vuelto[0]["mejoras"] if isinstance(vuelto[0], dict) else vuelto[0].mejoras
    assert not any(mejoras.values())


def test_sin_seguro_se_dice_claro_y_sin_franquicia_se_recuerda_cada_dia(robot, seguro_de_serie):
    p = _partida(robot, dinero=0)
    j = p.j
    j.banco = 0
    v = _mi_coche(p)
    n = len(robot.app.voz.registro)
    p.explotar(v)
    assert "no tenía seguro" in _dicho(robot, n) and not j.seguro_pend
    j.seguro_desde = p.dia
    v = _mi_coche(p)
    p.explotar(v)
    p.seguro_siniestro(v)                                            # dos veces el mismo: cuenta una
    assert len(j.seguro_pend) == 1
    for _ in range(2):
        p.dia += 1
        n = len(robot.app.voz.registro)
        p.dia_seguro()
        assert "te faltan" in _dicho(robot, n)                       # cada día, por el móvil
    assert len(j.seguro_pend) == 1


def test_el_seguro_en_el_editor_y_en_los_datos():
    from editor import esquema
    d = M.cargar_datos(con_mods=False)["vehiculos_propios"][0]
    assert d["seguro_dias"] == 1 and d["seguro_mejoras"] is True
    campos = {c["k"] for e in esquema.ESQUEMAS.values() for c in e["campos"]}
    assert {"seguro_dias", "seguro_mejoras"} <= campos


# ============================================================================ 5. las manzanas de los mods
def test_normalizar_bloques_entiende_lo_que_se_escribe_a_mano():
    errores = []
    b = M.normalizar_bloques([{"i": 1, "j": 2, "tipo": "césped"}, [3, 1, "playa"], {"i": "x", "j": 1, "tipo": "plaza"}], errores, "prueba")
    assert b == {"1,2": "hierba", "3,1": "arena"} and len(errores) == 1
    assert M.normalizar_bloques({"2;3": "Parque", "4 0": "muelle", "1,1": "lava"}, errores, "prueba") == {"2,3": "hierba", "4,0": "muelle"}
    assert any("lava" in e for e in errores)


def _con_mod(nombre, contenido, ext=".json"):
    from juego import rutas
    ruta = os.path.join(rutas.MODS, nombre + ext)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(contenido, f, ensure_ascii=False)
    return ruta


def _mapa_mod(bloques):
    return {"id": "manzanas_prueba", "nombre": "Manzanas de prueba", "tipo": "pueblo", "avenidas": ["A0", "A1", "A2", "A3"], "calles": ["C0", "C1", "C2"],
            "barrios": [{"id": "mp_centro", "nombre": "Centro", "i": [0, 2], "j": [0, 1]}], "bloques": bloques, "lugares": []}


def test_un_mod_a_mano_con_cesped_cambia_el_suelo_y_avisa_de_lo_que_sobra():
    ruta = _con_mod("zz_prueba_183_manzanas", {"info": {"nombre": "Prueba"}, "mapas": [_mapa_mod([{"i": 1, "j": 0, "tipo": "césped"}, {"i": 5, "j": 5, "tipo": "plaza"}])]})
    try:
        d = M.cargar_datos(traducir=False)
    finally:
        os.remove(ruta)
    mm = M.crear_mapas(d)["manzanas_prueba"]
    assert mm.superficie(1.5 * M.B, 0.5 * M.B) == "hierba"
    assert mm.superficie(0.5 * M.B, 0.5 * M.B) == "pared"
    assert any("5,5" in e and "no existe" in e for e in d["errores_mods"])


def test_un_mod_puede_cambiar_solo_las_manzanas_de_una_localidad_que_ya_existe():
    base = M.cargar_datos(con_mods=False, traducir=False)
    pb = next(m for m in base["mapas"] if m["id"] == "puerto_bravo")
    libre = next(f"{i},{j}" for i in range(len(pb["avenidas"]) - 1) for j in range(len(pb["calles"]) - 1) if f"{i},{j}" not in pb["bloques"])
    ruta = _con_mod("zz_prueba_183_parche", {"info": {"nombre": "Parche"}, "mapas": [{"id": "puerto_bravo", "bloques": {libre: "hierba"}}],
                                             "lugares": [{"id": "zz_183_estatua", "nombre": "Estatua", "tipo": "monumento", "bloque": [int(x) for x in libre.split(",")], "xy": [40, 40]}]})
    try:
        d = M.cargar_datos(traducir=False)
    finally:
        os.remove(ruta)
    nuevo = next(m for m in d["mapas"] if m["id"] == "puerto_bravo")
    assert nuevo["bloques"][libre] == "hierba" and len(nuevo["bloques"]) == len(pb["bloques"]) + 1
    assert nuevo["avenidas"] == pb["avenidas"] and any(l["id"] == "zz_183_estatua" for l in nuevo["lugares"])
    mm = M.crear_mapas(d)["puerto_bravo"]
    i, j = (int(x) for x in libre.split(","))
    assert mm.superficie((i + 0.5) * M.B, (j + 0.5) * M.B) == "hierba" and "zz_183_estatua" in mm.lugares


def test_el_editor_abre_y_guarda_las_manzanas_y_avisa_de_las_que_sobran():
    from editor import modelo
    crudo = {"info": {"nombre": "Prueba"}, "mapas": [_mapa_mod([[1, 0, "parque"], {"i": 9, "j": 0, "tipo": "plaza"}, {"i": 2, "j": 1, "tipo": "arena"}])]}
    mod = modelo.Mod.desde_crudo(crudo)
    assert {(b["i"], b["j"], b["tipo"]) for b in mod.secciones["mapas"][0]["bloques"]} == {(1, 0, "hierba"), (9, 0, "plaza"), (2, 1, "arena")}
    assert mod.crudo()["mapas"][0]["bloques"] == {"1,0": "hierba", "9,0": "plaza", "2,1": "arena"}
    mod.secciones["mapas"][0]["barrios"][0]["j"] = [0, 0]           # la fila de arriba se queda sin barrio
    errores, avisos = modelo.comprobar(mod, modelo.Catalogo())
    assert any("9,0" in e or "9, 0" in e for e in errores)
    assert any("2, 1" in a and "ningún barrio" in a for a in avisos)


def test_un_lugar_sin_localidad_va_a_la_puerto_bravo_del_mod():
    base = M.cargar_datos(con_mods=False, traducir=False)
    pb = dict(next(m for m in base["mapas"] if m["id"] == "puerto_bravo"))
    ruta = _con_mod("zz_prueba_183_sin_mapa", {"info": {"nombre": "Sin mapa"}, "mapas": [pb],
                                               "lugares": [{"id": "zz_183_suelto", "nombre": "Suelto", "tipo": "monumento", "bloque": [3, 4], "lado": "N", "pos": 10}]})
    try:
        d = M.cargar_datos(traducir=False)
    finally:
        os.remove(ruta)
    assert "zz_183_suelto" in M.crear_mapas(d)["puerto_bravo"].lugares


def test_un_monumento_de_un_mod_puede_ser_biblioteca_sin_copiar_la_de_serie():
    from juego import biblioteca
    d = M.cargar_datos(con_mods=False, traducir=False)
    d["vida_biblioteca"].append({"id": "mi_mod", "lugares": ["mn_biblioteca"]})
    biblioteca.AJ.configurar(d)
    try:
        assert "mn_biblioteca" in biblioteca.AJ.lista("lugares") and "biblioteca" in biblioteca.AJ.lista("lugares")
    finally:
        biblioteca.AJ.configurar(M.cargar_datos(con_mods=False, traducir=False))


def test_el_mismo_mod_a_mano_y_con_el_editor_vale_el_mas_reciente():
    from juego import cifrado, rutas
    viejo = _con_mod("zz_prueba_183_gemelo", {"info": {"nombre": "Gemelo"}, "mapas": [_mapa_mod({"1,0": "plaza"})]})
    nuevo = os.path.join(rutas.MODS, "zz_prueba_183_gemelo" + rutas.EXT_MOD)
    cifrado.escribir_json(nuevo, {"info": {"nombre": "Gemelo"}, "mapas": [_mapa_mod({"1,0": "arena"})]}, cifrado=True)
    try:
        os.utime(nuevo, (os.path.getmtime(viejo) - 100,) * 2)       # el del editor es más antiguo: lo último lo tocaste a mano
        d = M.cargar_datos(traducir=False)
    finally:
        os.remove(viejo)
        os.remove(nuevo)
    mapa = next(m for m in d["mapas"] if m["id"] == "manzanas_prueba")
    assert mapa["bloques"] == {"1,0": "plaza"} and any("el mismo mod" in e for e in d["errores_mods"])


# ============================================================================ 6. los trucos en un servidor
def test_el_nivel_de_trucos_del_servidor(robot):
    from juego import trucos as T
    assert T.nivel_servidor({}) == "no" and T.nivel_servidor({"trucos": True}) == "si"      # un servidor de la 1.8.2
    assert T.nivel_servidor({"trucos": True, "trucos_nivel": "personaje"}) == "personaje"
    p = _partida(robot)
    p.cfg["permitir_trucos"] = True
    p.en_servidor = True
    p.sv = {"info": {"trucos": True, "trucos_nivel": "si"}}
    try:
        assert not p.trucos_motivo(T.POR_ID["curar"])
        assert "solo afecta a tu personaje" in p.trucos_motivo(T.POR_ID["invencible"])
        p.sv["info"]["trucos_nivel"] = "personaje"
        for ident in ("invencible", "municion_infinita", "llenar_municion", "mochila_ilimitada", "vehiculo_indestructible", "poner_hora", "curar"):
            assert not p.trucos_motivo(T.POR_ID[ident]), ident
        for ident in ("dar_dinero", "dar_banco", "soltar_maletin", "dar_objeto_valor", "municion_a_dinero", "explotar_fijado", "eliminar_al_contacto",
                      "conquistar_barrio", "pasar_horas", "cambiar_lluvia", "hacer_mio", "traer_vehiculo"):
            assert p.trucos_motivo(T.POR_ID[ident]), ident
        p.sv["info"] = {"trucos": False, "trucos_nivel": "no"}
        assert p.trucos_motivo(T.POR_ID["curar"])
    finally:
        p.en_servidor = False


def test_ningun_truco_de_dinero_ni_de_danar_llega_a_un_servidor():
    from juego import trucos as T
    for ident, (_, tope) in T.TIPOS.items():
        if tope in ("personaje", "servidor"):
            assert not any(x in ident for x in ("dinero", "banco", "maletin", "valor", "sustancias", "explotar", "eliminar", "conquistar", "minas")), ident
    datos = M.cargar_datos(con_mods=False, traducir=False)
    marcados = {t["id"] for t in datos["trucos"] if t.get("donde") == "personaje"}
    assert marcados == {i for i, (_, tope) in T.TIPOS.items() if tope == "personaje"}


def test_la_opcion_del_servidor_tiene_tres_niveles_y_acepta_la_antigua():
    from servidor import opciones
    o = next(o for o in opciones.OPCIONES if o.clave == "permitir_trucos")
    assert o.defecto == "no" and o.permitidos() == ["no", "si", "personaje"] if isinstance(o.permitidos(), list) else set(o.permitidos()) == {"no", "si", "personaje"}
    for valor, queda in (("si", "si"), ("sí", "si"), ("true", "si"), (True, "si"), ("no", "no"), ("false", "no"), ("personaje", "personaje")):
        assert opciones.validar_valor("permitir_trucos", valor) == (queda, None), valor
    assert "personaje" in opciones.html_opciones()
    texto = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "servidor", "nucleo.py"), encoding="utf-8").read()
    assert '"trucos_nivel"' in texto


def test_la_hora_para_ti_en_un_servidor(robot):
    from juego import trucos as T
    from juego import menus_trucos as MT
    p = _partida(robot)
    p.cfg["permitir_trucos"] = True
    p.en_servidor = True
    p.sv = {"info": {"trucos": True, "trucos_nivel": "personaje"}}
    try:
        p.reloj = 600.0
        MT.SUBMENUS["poner_hora"](p, T.POR_ID["poner_hora"])
        m = robot.app.pila[-1]
        m.opciones[0].ajuste(+5)                                     # las 15
        m.opciones[0].accion()
        assert int(p.reloj) == 900 and p.tr_hora_desfase == 300
        p._svm_hora({"h": {"reloj": 610.0, "dia": p.dia}})           # el servidor sigue con la suya
        assert int(p.reloj) == 910
        p.sv["info"]["trucos_nivel"] = "si"                          # ya no lo deja: vuelves a su hora
        p._svm_hora({"h": {"reloj": 620.0, "dia": p.dia}})
        assert int(p.reloj) == 620 and not p.tr_hora_desfase
    finally:
        p.en_servidor = False
