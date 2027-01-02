"""Las localidades de los mods que están ocultas hasta acabar una misión, y con cuáles conecta cada una (localidades_mods.py,
conexiones_localidades.py y rutas_localidades.py): mientras está oculta no sale en ningún sitio, se descubre al acabar su
misión y se dice, las conexiones que el mod no deja no se ofrecen, y nadie se queda encerrado."""
import json
import os
import shutil

import pytest

import ayudas
from juego import ambito, conexiones_localidades as C, localidades_mods as LM, menus_juego, menus_lugares, mundo as M, rutas, vuelo
from juego.menus import Menu


def _pueblo(ident, nombre, lugares, **mas):
    return dict({"id": ident, "nombre": nombre, "tipo": "pueblo", "avenidas": ["A", "B", "C"], "calles": ["Uno", "Dos", "Tres"], "policia": False, "transporte": False,
                 "barrios": [{"id": ident + "_b", "nombre": nombre, "i": [0, 1], "j": [0, 1], "ambiente": "amb_campo", "vehiculos": ["utilitario"], "descripcion": "Casas blancas."}],
                 "lugares": [dict({"bloque": [0, 0], "lado": "N", "pos": 10 + 15 * k}, **l) for k, l in enumerate(lugares)]}, **mas)


def _mod():
    est = {"tipo": "estacion", "nombre": "Parada del pueblo"}
    return {
        "info": {"nombre": "Valle de prueba"},
        "mapas": [
            _pueblo("pz_aldea", "Aldea Escondida", [dict(est, id="pz_al_bus"), {"id": "pz_al_plaza", "nombre": "Plaza de la aldea", "tipo": "monumento"},
                                                   {"id": "pz_al_salida", "nombre": "Carretera", "tipo": "salida", "a_mapa": "puerto_bravo", "a_lugar": "pz_pb_salida"}],
                    oculta_hasta="pz1"),
            _pueblo("pz_isla", "Isla Apartada", [dict(est, id="pz_is_bus"), {"id": "pz_is_heli", "nombre": "Helipuerto del faro", "tipo": "helipuerto"},
                                                {"id": "pz_is_emb", "nombre": "Embarcadero del faro", "tipo": "embarcadero", "a_mapa": "mar", "a_lugar": "pz_mar_isla"}],
                    conexiones_modo="solo", conexiones=[{"mapa": "puerto_bravo", "medios": ["barco"]}, {"mapa": "pz_cala", "medios": ["autobus"]}]),
            _pueblo("pz_cala", "Cala Sola", [dict(est, id="pz_ca_bus"), {"id": "pz_ca_salida", "nombre": "Carretera", "tipo": "salida", "a_mapa": "puerto_bravo", "a_lugar": "pz_pb_cala"}],
                    conexiones_modo="mod")],
        "lugares": [
            {"id": "pz_pb_salida", "nombre": "Salida a la aldea", "tipo": "salida", "mapa": "puerto_bravo", "bloque": [3, 3], "lado": "N", "pos": 20, "a_mapa": "pz_aldea", "a_lugar": "pz_al_salida"},
            {"id": "pz_pb_cala", "nombre": "Salida a la cala", "tipo": "salida", "mapa": "puerto_bravo", "bloque": [3, 3], "lado": "N", "pos": 50, "a_mapa": "pz_cala", "a_lugar": "pz_ca_salida"},
            {"id": "pz_mar_isla", "nombre": "Muelle del faro", "tipo": "muelle", "mapa": "mar", "xy": [900, 900], "a_mapa": "pz_isla", "a_lugar": "pz_is_emb"}],
        "misiones": [
            {"id": "pz1", "titulo": "El mapa roto", "lugar": "pz_pb_salida", "resumen": "r", "pasos": [{"tipo": "ir", "lugar": "pz_pb_salida", "texto": "Ve."}]},
            {"id": "pz2", "titulo": "La plaza", "lugar": "pz_al_plaza", "requiere": ["pz1"], "resumen": "r", "pasos": [{"tipo": "ir", "lugar": "pz_al_plaza", "texto": "Ve."}]},
            {"id": "pz3", "titulo": "Un atajo", "lugar": "pz_pb_salida", "resumen": "r", "pasos": [{"tipo": "ir", "lugar": "pz_al_plaza", "texto": "Ve."}]}]}


@pytest.fixture
def con_mod(tmp_path, monkeypatch):
    for nombre in os.listdir(rutas.MODS):
        if os.path.isfile(os.path.join(rutas.MODS, nombre)):
            shutil.copy(os.path.join(rutas.MODS, nombre), tmp_path / nombre)
    (tmp_path / "pz_valle.json").write_text(json.dumps(_mod(), ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(rutas, "MODS", str(tmp_path))
    yield tmp_path
    monkeypatch.undo()
    ambito.reiniciar()
    M.cargar_datos()


@pytest.fixture
def p(con_mod, robot):
    p = ayudas.partida(robot, dinero=5000)
    ayudas.camino_corto(robot.app)
    return p


def _textos(app):
    m = app.pila[-1]
    assert isinstance(m, Menu)
    return " | ".join(ayudas.texto(o) for o in m.opciones)


def _menu_de(p, f, ident):
    l = p.lugares[ident] if isinstance(ident, str) else ident
    f(p, l)
    t = _textos(p.app)
    p.app.cerrar(p.app.pila[-1])
    return t


def _ir(p, mapa):
    m = p.mapas.get(mapa) or p.sis.localidades.todos[mapa]
    l = next(iter(m.lugares_todos.values()))
    p.cambiar_mapa(mapa, l.x, l.y)


def _tipo(p, tipo):
    return next(l for l in p.mundo.lugares.values() if l.tipo == tipo)


def test_la_localidad_oculta_no_sale_en_ningun_sitio(p, robot):
    assert "pz_aldea" not in p.mapas and not any(l.mapa == "pz_aldea" for l in p.lugares.values())
    assert "pz_pb_salida" not in p.mundo.lugares                                            # ni la carretera que va a ella
    assert "Aldea Escondida" not in _menu_de(p, menus_lugares.estacion, _tipo(p, "estacion"))
    assert p.conexion_hacia("pz_aldea") is None and "pz_aldea" not in p.km_por_tierra("puerto_bravo")
    assert "pz2" not in [m["id"] for m in p.misiones_disponibles()]
    menus_juego.lista_lugares(p)
    assert "Aldea Escondida" not in _textos(robot.app)


def test_se_descubre_al_acabar_su_mision_con_su_aviso_y_se_guarda(p, robot):
    p.sis.localidades.completar("pz1")
    assert "pz_aldea" in p.mapas and "pz_al_plaza" in p.lugares and "pz_pb_salida" in p.mundo.lugares
    assert "pz2" in [m["id"] for m in p.misiones_disponibles()]                              # a tiempo para «Nueva misión disponible»
    robot.frames(5)
    dicho = robot.dicho()
    assert "Has descubierto Aldea Escondida" in dicho and "por carretera desde Puerto Bravo" in dicho and "en autobús" in dicho
    assert "Aldea Escondida" in _menu_de(p, menus_lugares.estacion, _tipo(p, "estacion"))
    assert p.conexion_hacia("pz_aldea") is not None
    assert p.j.a_dict()["loc_descubiertas"] == ["pz_aldea"]


def test_una_partida_guardada_con_la_mision_hecha_la_tiene_y_sin_hacer_no(p, robot):
    d = p.a_dict()
    from juego.partida import Partida
    q = Partida(robot.app, d)
    assert "pz_aldea" not in q.mapas
    d["completadas"] = d["completadas"] + ["pz1"]
    q = Partida(robot.app, d)
    assert "pz_aldea" in q.mapas and "pz_pb_salida" in q.mundo.lugares                        # y lo que escondió la otra vuelve
    d["jugador"] = {k: v for k, v in d["jugador"].items() if not k.startswith("loc_")}      # guardada antes de que existiera
    d["completadas"] = []
    assert "pz_aldea" not in Partida(robot.app, d).mapas
    d["jugador"]["visitados"] = d["jugador"].get("visitados", []) + ["pz_al_plaza"]         # y quien ya había estado allí la conserva
    assert "pz_aldea" in Partida(robot.app, d).mapas


def test_la_opcion_y_el_servidor_la_dejan_a_la_vista(p, robot):
    p.cfg["localidades_ocultas"] = "vista"
    robot.frames(3)
    assert "pz_aldea" in p.mapas and "Has descubierto" not in robot.dicho()
    p.cfg["localidades_ocultas"] = "mod"
    robot.frames(3)
    assert "pz_aldea" not in p.mapas
    p.en_servidor = True
    p.sis.localidades.poner()
    assert "pz_aldea" in p.mapas and "pz_pb_cala" in p.lugares
    p.en_servidor = False


def test_una_mision_que_manda_alli_la_descubre(p, robot):
    p.iniciar_mision(next(m for m in p.datos["misiones"] if m["id"] == "pz3"))
    robot.saltar_dialogos()
    robot.frames(5)
    assert "pz_aldea" in p.mapas and p.gps is not None
    assert "Has descubierto Aldea Escondida" in robot.dicho()


def test_cada_medio_solo_lleva_adonde_el_mod_deja(p):
    loc = p.sis.localidades
    bus = _menu_de(p, menus_lugares.estacion, _tipo(p, "estacion"))
    assert "Isla Apartada" not in bus and "Cala Sola" not in bus and "Autobús a" in bus
    assert "Helipuerto del faro" not in _menu_de(p, menus_lugares.aeropuerto, _tipo(p, "aeropuerto"))
    assert "pz_pb_cala" not in p.mundo.lugares                                               # la carretera a la cala no la deja su mod
    assert loc.permite("puerto_bravo", "pz_isla", "barco") and not loc.permite("puerto_bravo", "pz_isla", "helicoptero")
    assert loc.permite("pz_isla", "pz_cala", "autobus") and not loc.permite("pz_isla", "pz_cala", "barco")
    heli = p.crear_vehiculo("helicoptero", 0, 0, 0, "aparcado")
    assert "pz_isla" not in [d["mapa"].id for d in p.vuelo_destinos(heli)]
    assert p.conexion_hacia("pz_isla").tipo == "embarcadero"                                 # el GPS te lleva al barco
    p.cfg["conexiones_mods"] = "todas"
    loc.poner()
    assert "pz_pb_cala" in p.mundo.lugares and "pz_isla" in [d["mapa"].id for d in p.vuelo_destinos(heli)]
    assert "Isla Apartada" in _menu_de(p, menus_lugares.estacion, _tipo(p, "estacion"))


def test_en_el_mar_solo_estan_los_muelles_a_los_que_se_puede_ir_desde_donde_zarpaste(p):
    emb = next(l for l in p.lugares.values() if l.tipo == "embarcadero" and l.get("a_mapa") == "mar" and l.mapa != "puerto_bravo" and l.mapa != "pz_isla")
    _ir(p, emb.mapa)
    p.cambiar_mapa("mar", 500, 500)
    assert p.j.localidades.puerto == emb.mapa and "pz_mar_isla" not in p.mundo.lugares        # desde otra costa, no
    assert any(l.get("a_mapa") == emb.mapa for l in p.mundo.lugares.values())
    _ir(p, "puerto_bravo")
    p.cambiar_mapa("mar", 500, 500)
    assert "pz_mar_isla" in p.mundo.lugares                                                   # desde Puerto Bravo, sí


def test_nadie_se_queda_encerrado(p, robot):
    _ir(p, "pz_isla")
    robot.frames(3)
    assert not p.sis.localidades.libre                                                       # de la isla se vuelve en barco
    bus = _menu_de(p, menus_lugares.estacion, "pz_is_bus")
    assert "Cala Sola" in bus and "Puerto Bravo" not in bus
    isla = p.sis.localidades.todos["pz_isla"]
    isla.reglas = C.Reglas({"conexiones_modo": "solo"})                                      # y si tampoco hubiera barco...
    p.sis.localidades._grafo = None
    p.sis.localidades.poner()
    robot.frames(3)
    assert p.sis.localidades.libre and "no hay otra forma de volver a Puerto Bravo" in robot.dicho()
    assert "Puerto Bravo" in _menu_de(p, menus_lugares.estacion, "pz_is_bus")
    _ir(p, "puerto_bravo")
    assert not p.sis.localidades.libre and "Isla Apartada" not in _menu_de(p, menus_lugares.estacion, _tipo(p, "estacion"))


def test_al_quitar_el_mod_la_partida_sigue_en_puerto_bravo(p, robot, con_mod):
    p.sis.localidades.completar("pz1")
    _ir(p, "pz_aldea")
    d = p.a_dict()
    os.remove(con_mod / "pz_valle.json")
    robot.app.datos = M.cargar_datos()
    robot.app.mapas = M.crear_mapas(robot.app.datos)
    robot.app.mundo = robot.app.mapas["puerto_bravo"]
    from juego.partida import Partida
    q = Partida(robot.app, d)
    assert q.mundo.id == "puerto_bravo" and not q.sis.localidades.reglas and q.mapas is robot.app.mapas


def test_sin_mods_con_reglas_todo_va_por_lo_de_siempre(robot):
    p = ayudas.partida(robot)
    assert p.mapas is robot.app.mapas and not p.sis.localidades.reglas and not p.sis.localidades.cambia_algo
    assert all(not m.ocultos for m in p.mapas.values())


def test_el_comprobador_sabe_a_donde_no_se_llega_nunca(con_mod):
    d = M.cargar_datos()
    mapas = M.crear_mapas(d)
    nunca = lambda: C.nunca(mapas, d["misiones"], ["puerto_bravo"], d["lineas_ferry"])      # noqa: E731
    assert not {"pz_aldea", "pz_isla", "pz_cala"} & set(nunca())
    mapas["pz_aldea"].reglas = C.Reglas({"oculta_hasta": "pz2"})                             # su misión empieza dentro de ella
    assert nunca()["pz_aldea"] == "mision"
    mapas["pz_isla"].reglas = C.Reglas({"conexiones_modo": "solo"})
    assert nunca()["pz_isla"] == "camino" and nunca()["pz_cala"] == "camino"                # y la cala solo conectaba con ella


def test_unas_reglas_mal_escritas_no_rompen_nada():
    for c in ({"conexiones": "x"}, {"conexiones": [1, {}, {"mapa": "a", "medios": ["nave"]}], "conexiones_modo": 7}, {"oculta_hasta": None}):
        r = C.Reglas(c)
        assert r.modo == "todas" and not r.lista and not r.oculta_hasta


def test_las_opciones_estan_con_su_ayuda(robot):
    ops = LM.opciones(None, lambda clave, nombre, valores, ayuda: (clave, set(valores), ayuda), None)
    from juego import config, opciones_dep
    assert [o[0] for o in ops] == ["localidades_ocultas", "conexiones_mods"]
    for clave, valores, ayuda in ops:
        assert set(config.OPCIONES[clave]) == valores and config.POR_DEFECTO[clave] == "mod" and len(ayuda) > 60 and clave in opciones_dep.FOTO
    assert vuelo.medio_aereo({"pista": True}) == "avion" and vuelo.medio_aereo({"pista": False}) == "helicoptero"
