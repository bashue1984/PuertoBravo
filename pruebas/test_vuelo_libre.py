"""Native input/frame regressions for immediate takeoff and physical free drops."""
import json
import math

import pygame
import pytest

from juego import vuelo_libre as VL, misiones_captura
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_171_calle import _al_descubierto, _oir


def _preparar(robot, modelo="helicoptero", real=True, **opciones):
    ajustes = dict(vuelo_real=real, vuelo_combustible=True, sin_policia=True, piloto_gps=False)
    ajustes.update(opciones)
    p = _partida(robot, **ajustes)
    robot.app.vuelo_en_pruebas = True
    _al_descubierto(p)
    v = p.crear_vehiculo(modelo, p.j.x, p.j.y, 0, None)
    p._subir(v, False, callar=True)
    if not v.modelo.get("vuela"):
        _poner(p, "volar_con_cualquiera")
        robot.frames(1)
    v.motor_apagado, v.arranque_hasta = False, None
    return p, v


def _hasta(robot, condicion, segundos=12):
    for _ in range(round(segundos * 30)):
        if condicion():
            return
        robot.frames(1)
    assert condicion(), robot.dicho()


@pytest.mark.parametrize("modelo", ["helicoptero", "avioneta", "sedan", "lancha"])
def test_d_inicia_ascenso_real_sin_carrera_ni_arriba_y_sin_mutar_modelos(robot, modelo):
    p, v = _preparar(robot, modelo)
    original = dict(p.modelos[modelo])
    assert p.vuelo_alt() == 0 and not p.en_el_aire()
    robot.tecla(pygame.K_d)
    assert v.fase == "despegue" and v.alt == 0  # an input event does not invent a completed takeoff
    robot.frames(1)
    assert v.alt > 0 and v.vel == 0
    _hasta(robot, lambda: v.fase == "vuelo")
    assert p.en_el_aire() and p.vuelo_alt() == v.alt
    assert p.modelos[modelo] == original


@pytest.mark.parametrize("real", [False, True])
@pytest.mark.parametrize("causa", ["apagado", "arrancando", "seco", "averiado", "destruido"])
def test_d_no_inventa_despegue_con_motor_no_disponible(robot, real, causa):
    p, v = _preparar(robot, real=real, averias=True)
    if causa == "apagado":
        v.motor_apagado = True
    elif causa == "arrancando":
        v.motor_apagado, v.arranque_hasta = True, p.t + 30
    elif causa == "seco":
        v.queroseno = 0
    elif causa == "averiado":
        v.rv_averiado = True
    else:
        v.salud = 0
    robot.tecla(pygame.K_d)
    robot.frames(2)
    assert v.alt == 0 and v.fase == "tierra" and not p.en_el_aire()


def test_tanque_real_vacio_de_convertido_impide_despegar(robot):
    p, v = _preparar(robot, "sedan", combustible=True)
    v.litros = 0
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert v.alt == 0 and v.fase == "tierra"
    _poner(p, "combustible_infinito")
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert v.alt > 0


def test_vuelo_sencillo_empieza_en_tierra_y_se_posa_de_verdad(robot):
    p, v = _preparar(robot, real=False)
    assert v.fase == "tierra" and p.vuelo_alt() == 0 and not p.en_el_aire()
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert p.vuelo_alt() == 35 and p.en_el_aire()
    p.cfg["vuelo_descenso"] = "seguro"
    salud = v.salud
    robot.p.cfg["menu_bajar_vehiculo"] = False  # salida directa, sin la pregunta del inventario
    robot.tecla(pygame.K_f)
    assert v.fase == "aterrizando" and p.j.veh is v
    _hasta(robot, lambda: p.j.veh is None)
    assert v.alt == 0 and v.fase == "tierra" and not v.muerto and v.salud == salud


@pytest.mark.parametrize("modelo", ["helicoptero", "sedan"])
def test_caida_sin_proteccion_explota_y_deja_fuego_nativo_aunque_no_acudan_bomberos(robot, modelo):
    p, v = _preparar(robot, modelo, bomberos_acuden=False)
    p.cfg["vuelo_descenso"] = "caida"
    v.fase, v.alt, v.vel = "vuelo", 60.0, 0.0
    assert not p.truco_veh_intacto(v)
    son = _oir(p)
    xy = v.x, v.y
    robot.tecla(pygame.K_f)
    assert v.fase == VL.FASE and not v.muerto
    robot.frames(1)
    assert 0 < v.alt < 60 and not v.muerto
    _hasta(robot, lambda: v.muerto)
    assert v not in p.vehiculos and p.j.veh is None and "explosion" in son
    assert any(math.hypot(f["x"] - xy[0], f["y"] - xy[1]) < 1 for f in p.vc_fuegos)


def test_caida_protegida_solo_afecta_contactos_reales_incluso_con_alcance_mapa(robot):
    p, v = _preparar(robot)
    _poner(p, "vehiculo_indestructible", "alcance_mapa")
    p.cfg["vuelo_descenso"] = "caida"
    v.fase, v.alt, v.vel = "vuelo", 80.0, 0.0
    golpeado = p.crear_vehiculo("sedan", v.x, v.y, 0, None)
    golpeado.salud = 10
    lejano = p.crear_vehiculo("sedan", v.x + 60, v.y, 0, None)
    alto = p.crear_vehiculo("helicoptero", v.x, v.y, 0, None)
    alto.alt, alto.fase = 200.0, "vuelo"
    salud = v.salud
    robot.p.cfg["menu_bajar_vehiculo"] = False  # salida directa, sin la pregunta del inventario
    robot.tecla(pygame.K_f)
    _hasta(robot, lambda: v.fase == "tierra")
    assert p.j.veh is v and not v.muerto and v.salud == salud and v.alt == 0
    assert golpeado.muerto and golpeado not in p.vehiculos
    assert lejano.salud == lejano.salud_max and alto.salud == alto.salud_max
    # Protection follows occupancy, including after a surviving drop.
    robot.tecla(pygame.K_f)
    assert p.j.veh is None and not p.truco_veh_intacto(v)
    p.danar_vehiculo(v, 20, responsable=False)
    assert v.salud < salud


def test_caida_barrida_golpea_persona_y_conserva_autoria_nativa(robot):
    p, v = _preparar(robot, sin_policia=False)
    _poner(p, "vehiculo_indestructible")
    p.cfg["vuelo_descenso"] = "caida"
    v.fase, v.alt, v.vel = "vuelo", 30.0, 0.0
    q = Persona("civil", v.x, v.y, "Testigo del impacto")
    q.salud = 30
    p.personas.append(q)
    robot.tecla(pygame.K_f)
    # One long simulation step still crosses the real person, rather than tunnelling.
    p.conducir(3.0)
    assert q.muerto and q._causa_baja_jugador and not v.muerto
    assert "Has atropellado a un peatón." in robot.dicho()


def test_caida_respeta_destruccion_y_tripulante_de_mision_sin_pagar_antes_de_tiempo(robot):
    from pruebas.test_cheats_misiones_captura import _inicio
    p, ms, objetivo, pasajero = _inicio(robot)
    robot.app.vuelo_en_pruebas = True
    p.cfg["vuelo_real"], p.cfg["vuelo_descenso"] = True, "caida"
    v = p.crear_vehiculo("helicoptero", objetivo.x, objetivo.y, 0, None)
    p._subir(v, False, callar=True)
    _poner(p, "vehiculo_indestructible")
    v.fase, v.alt, v.vel = "vuelo", 80.0, 0.0
    objetivo.vel, objetivo.ia, objetivo.salud = 0.0, None, 10
    pasajero.dinero = 47  # native contact robbery is separate from mission settlement
    dinero = p.j.dinero
    robot.tecla(pygame.K_f)
    p.conducir(5.0)
    assert objetivo.muerto and pasajero.muerto and misiones_captura.estado(p)["explotado"]
    from juego import trucos_robo
    assert p.j.veh is v and p.j.dinero == dinero + 47 and trucos_robo.tomado(pasajero)
    p.actualizar_mision(.01)
    assert ms["def"]["pasos"][ms["paso"]]["tipo"] == "recoger"


def test_caida_y_despegue_convertidos_en_mar_respetan_altura_y_modo_agua(robot):
    from juego import agua_libre
    p, v = _preparar(robot, "lancha")
    _poner(p, "vehiculo_indestructible")
    p.cambiar_mapa("mar", 900, 900)
    assert p.mundo.superficie(*p.pos()) == "agua"
    p.cfg["vuelo_descenso"] = "caida"
    v.fase, v.alt, v.vel = "vuelo", 30.0, 0.0
    robot.tecla(pygame.K_f)
    p.conducir(3)
    assert v.alt == 0 and agua_libre.en_agua(p, v) and p.j.veh is v
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert v.alt > 0 and not agua_libre.en_agua(p, v)


def test_piloto_no_anula_caida_ni_despega_solo_en_vuelo_sencillo(robot):
    p, v = _preparar(robot, "sedan", real=False)
    p.cfg["piloto_gps"] = True
    p.fijar_gps(v.x + 90, v.y, "Destino", callar=True)
    robot.frames(2)
    assert v.alt == 0 and not p.en_el_aire()
    _poner(p, "vehiculo_indestructible")
    robot.tecla(pygame.K_d)
    robot.frames(1)
    p.cfg["vuelo_descenso"] = "caida"
    robot.tecla(pygame.K_f)
    antes = v.alt
    robot.frames(1)
    assert v.fase == VL.FASE and v.alt < antes


def _guardar_caida(robot, modelo="helicoptero", real=True):
    p, v = _preparar(robot, modelo, real=real)
    p.cfg["vuelo_descenso"] = "caida"
    v.fase, v.alt, v.vel, v.rumbo = "vuelo", 180., 9., 27.
    robot.tecla(pygame.K_f)
    robot.frames(2)
    assert v.fase == VL.FASE and v._vl_vel_caida > 0
    return p, v, json.loads(json.dumps(p.a_dict()))


@pytest.mark.parametrize("modelo", ["helicoptero", "sedan"])
@pytest.mark.parametrize("real", [False, True])
def test_recargar_caida_conserva_identidad_altura_e_impulso_y_sigue_bajando(robot, modelo, real):
    p, v, d = _guardar_caida(robot, modelo, real)
    e = d["vuelo_ocupado"]
    assert e["id"] == v._rv_id == d["veh"]["realismo_vehiculo"]["_rv_id"]
    assert (e["mapa"], e["x"], e["y"]) == (d["jugador"]["mapa"], d["jugador"]["x"], d["jugador"]["y"])
    original = dict(p.modelos[modelo])
    robot.app.empezar_partida(d)
    p, nuevo = robot.p, robot.p.j.veh
    assert nuevo is not None and nuevo is not v and nuevo._rv_id == e["id"]
    assert (nuevo.alt, nuevo.fase, nuevo.vel, nuevo.rumbo) == (e["alt"], VL.FASE, e["vel"], e["rumbo"])
    assert p.pos() == (e["x"], e["y"]) and nuevo._vl_vel_caida == e["caida"]
    assert nuevo._vl_tocados == set() and p.modelos[modelo] == original
    if modelo == "sedan":
        assert p.tr_volador is nuevo and nuevo._truco_modelo is p.modelos[modelo]
        assert nuevo.modelo is not p.modelos[modelo] and not p.modelos[modelo].get("vuela")
    robot.frames(1)
    assert 0 < nuevo.alt < e["alt"] and nuevo._vl_vel_caida > e["caida"]
    assert p.pos() != (e["x"], e["y"]) and nuevo.fase == VL.FASE


@pytest.mark.parametrize("modelo", ["avioneta", "sedan"])
@pytest.mark.parametrize("fotogramas", [0, 1])
def test_recargar_despegue_d_conserva_ascenso_directo_sin_inventar_carrera(robot, modelo, fotogramas):
    p, v = _preparar(robot, modelo)
    robot.tecla(pygame.K_d)
    if fotogramas:
        robot.frames(fotogramas)
    d = json.loads(json.dumps(p.a_dict()))
    altura = v.alt
    assert d["vuelo_ocupado"]["directo"] is True and v.fase == "despegue"
    robot.app.empezar_partida(d)
    p, nuevo = robot.p, robot.p.j.veh
    assert nuevo.fase == "despegue" and nuevo.alt == altura and nuevo._vl_despegue_directo
    assert nuevo.vel == 0
    robot.frames(1)
    assert nuevo.alt > altura and nuevo.vel == 0


def test_recargar_vuelo_sobre_edificio_conserva_coordenadas_antes_del_ajuste_peatonal(robot):
    p, v, _ = _guardar_caida(robot)
    punto = next((l.x + dx, l.y + dy) for l in p.mundo.lugares.values()
                 for dx in (-10, -5, 5, 10) for dy in (-10, -5, 5, 10)
                 if 0 < l.x + dx < p.mundo.ancho and 0 < l.y + dy < p.mundo.alto
                 and p.mundo.superficie(l.x + dx, l.y + dy) == "pared")
    v.x, v.y = punto
    d = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(d)
    assert robot.p.pos() == punto
    assert robot.p.j.veh.fase == VL.FASE and robot.p.j.veh.alt == d["vuelo_ocupado"]["alt"]


@pytest.mark.parametrize("campo,valor", [
    ("v", 2), ("v", True), ("id", "otro-vehiculo"), ("modelo", "sedan"),
    ("mapa", "otro-mapa"), ("momento", -1), ("x", -1), ("y", float("inf")),
    ("alt", float("nan")), ("alt", float("inf")), ("alt", 10 ** 1000),
    ("alt", -1), ("alt", True), ("vel", "9"), ("caida", -1),
    ("rumbo", 360), ("fase", "tierra"), ("directo", "si"), ("convertido", True),
])
def test_estado_vuelo_corrupto_o_ajeno_no_restaura_altura_ni_impulso(robot, campo, valor):
    _, _, d = _guardar_caida(robot)
    d["vuelo_ocupado"][campo] = valor
    robot.app.empezar_partida(d)
    p, v = robot.p, robot.p.j.veh
    assert v is not None and v.alt == 0 and v.fase == "tierra" and v.vel == 0
    assert not p.en_el_aire() and not hasattr(v, "_vl_tocados")


def test_registro_vuelo_de_otro_guardado_o_punto_no_se_aplica(robot):
    p, v, d = _guardar_caida(robot)
    antes = (v.x, v.y, v.alt, v.fase, v.vel)
    d["jugador"]["x"] += 1
    assert not VL.cargar(p, d)
    assert (v.x, v.y, v.alt, v.fase, v.vel) == antes
    d["jugador"]["x"] -= 1
    d["veh"]["realismo_vehiculo"]["_rv_id"] = "otra-identidad"
    assert not VL.cargar(p, d)
    assert (v.x, v.y, v.alt, v.fase, v.vel) == antes


def test_conversion_desactivada_en_caida_recarga_sin_reactivar_opciones(robot, monkeypatch):
    p, v, _ = _guardar_caida(robot, "sedan")
    p.truco_alternar("volar_con_cualquiera")
    assert not p.truco("volar_con_cualquiera") and v.fase == VL.FASE
    d = json.loads(json.dumps(p.a_dict()))
    preparar = type(p).preparar_conduccion
    permitido = p.cfg["permitir_trucos"]
    observadas = []
    def comprobar_opciones(actual):
        assert actual.cfg["permitir_trucos"] == permitido
        assert not actual.truco("volar_con_cualquiera")
        observadas.append(actual)
        return preparar(actual)
    monkeypatch.setattr(type(p), "preparar_conduccion", comprobar_opciones)
    robot.app.empezar_partida(d)
    p, nuevo = robot.p, robot.p.j.veh
    assert observadas and all(actual is p for actual in observadas)
    assert not p.truco("volar_con_cualquiera") and p.tr_volador is nuevo
    assert nuevo.fase == VL.FASE and nuevo.alt == d["vuelo_ocupado"]["alt"]
    robot.frames(1)
    assert 0 < nuevo.alt < d["vuelo_ocupado"]["alt"] and nuevo.fase == VL.FASE
    assert not p.modelos["sedan"].get("vuela")


def test_guardado_vuelo_es_local_y_no_guarda_aparatos_posados(robot, monkeypatch):
    p, v, d = _guardar_caida(robot)
    with monkeypatch.context() as m:
        m.setattr(p, "en_servidor", True)
        assert not VL.cargar(p, d)
        nuevo = dict(d)
        nuevo.pop("vuelo_ocupado")
        VL.guardar(p, nuevo)
        assert "vuelo_ocupado" not in nuevo
    v.alt, v.fase, v.vel = 0., "tierra", 0.
    assert "vuelo_ocupado" not in p.a_dict()
