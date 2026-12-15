"""Vehículo y conductor canónicos bajo los mandos nativos de la posesión."""
import copy

import pygame
import pytest

from juego import vehiculo_actor as VA, ciclo_vida as C, necesidades_npc as N
from juego import realismo_vehiculos as RV, menus_juego as MJ, control_actor as A
from juego import movimiento_modos as MM, inventario_npc as I, equipo_especial as EE, desgaste as D
from juego import posesion_estado as PE, vehiculos_delincuentes as VD
from pruebas.test_posesion_controles import _preparar, _recursos, _pulsar, _persona
from pruebas.test_182_trucos import _poner
from pruebas.test_cheats_vehiculos_delincuentes import test_aparcado_arranca_y_atropella_en_fotogramas_reales_sin_culpar_jugador as _comprobar_sin_conductor


def escenario(robot, en_marcha=True):
    p, q = _preparar(robot)
    _poner(p, "vehiculo_indestructible", "combustible_infinito", "municion_infinita")
    p.cfg["combustible"] = p.cfg["averias"] = True
    p.cfg["movimiento_vehiculo"] = "brujula"
    p.cfg["motor_al_subir"] = True
    p.cfg["atropellos_realistas"] = False
    v = p.crear_vehiculo("sedan", q.x, q.y, 0, "aparcado")
    v.cerrado, v.ocupado, v.motor_apagado = False, False, False
    v.litros, v.en_marcha = 5., en_marcha
    assert p.sis.posesion.entrar(q)
    robot.tecla(pygame.K_f)
    assert VA.vehiculo(p, q) is v and v.conductor is q
    assert v.pasajeros == [q] and q not in p.personas and p.j.veh is None
    return p, q, v


def test_mandos_conducen_coche_real_con_combustible_finito_y_sin_perfil_prestado(robot):
    p, q, v = escenario(robot)
    fuente, recursos, litros = (p.j.x, p.j.y, p.j.rumbo), _recursos(p), v.litros
    inicio = v.x, v.y
    assert p.gasta(v) and not p.truco_sin_gasto(v) and not p.truco_veh_intacto(v)
    _pulsar(p, pygame.K_UP)
    robot.frames(8, dt=.05)
    assert v.y > inicio[1] and v.vel > 0 and v.litros < litros
    assert (q.x, q.y) == (v.x, v.y) and p.pos() == (v.x, v.y)
    assert MM.dueno(p)[0] is q and MM.dueno(p)[1] is v
    assert (p.j.x, p.j.y, p.j.rumbo) == fuente and p.j.veh is None
    assert _recursos(p) == recursos
    salud = v.salud
    p.danar_vehiculo(v, 10., responsable=False)
    assert v.salud < salud and p.j.veh is None


def test_motor_combustible_cero_y_reloj_detenido_no_reciben_trucos_del_alma(robot, monkeypatch):
    p, q, v = escenario(robot)
    v.litros, v.vel = 0., 0.
    inicio = v.x, v.y
    _pulsar(p, pygame.K_UP)
    robot.frames(3, dt=.05)
    assert v.vel == 0. and (v.x, v.y) == inicio
    v.litros = 5.
    v.motor_apagado = True
    robot.frames(3, dt=.05)
    assert v.vel == 0. and (v.x, v.y) == inicio and v.litros == 5.
    v.motor_apagado = False
    monkeypatch.setattr(p, "truco_tiempo", lambda dt: 0.)
    robot.frames(3, dt=.05)
    assert v.vel == 0. and (v.x, v.y) == inicio and v.litros == 5.


def test_cardinal_usa_ultima_flecha_y_frena_para_invertir(robot):
    p, q, v = escenario(robot)
    v.vel = 8.
    _pulsar(p, pygame.K_UP)
    robot.frames(1, dt=.05)
    _pulsar(p, pygame.K_RIGHT)
    antes = v.vel
    robot.frames(1, dt=.05)
    assert v.rumbo == 90. and v.vel >= antes
    _pulsar(p, pygame.K_LEFT)
    antes = v.vel
    robot.frames(1, dt=.05)
    assert v.rumbo == 90. and 0 < v.vel < antes


def test_disparo_desde_coche_gasta_municion_del_conductor(robot, monkeypatch):
    p, q, v = escenario(robot)
    blanco = _persona(p, "civil", v.x + 5., v.y, "Blanco real")
    q.tr_bolsillo["municion"] = 1
    p.objetivo = blanco
    recursos = _recursos(p)
    monkeypatch.setattr(A.random, "random", lambda: 0.)
    _pulsar(p, pygame.K_LCTRL)
    robot.frames(2, dt=.05)
    assert q.tr_bolsillo["municion"] == 0 and blanco.salud < 1000.
    assert _recursos(p) == recursos


def test_choque_y_atropello_atribuyen_dano_al_npc_sin_credito_jugador(robot, monkeypatch):
    p, q, v = escenario(robot)
    victima = _persona(p, "civil", v.x, v.y + 2., "Peatón real")
    victima.activo = False
    fuente = _recursos(p)
    golpes = []
    original = p.herir_por_otro
    def registrar(persona, dano, autor):
        golpes.append((persona, autor))
        return original(persona, dano, autor)
    monkeypatch.setattr(p, "herir_por_otro", registrar)
    v.vel = 10.
    robot.frames(1, dt=.05)
    assert victima.salud < 1000. and (victima, q) in golpes
    assert _recursos(p) == fuente and not victima.muerto


def test_ia_no_mueve_dos_veces_el_vehiculo_del_conductor(robot, monkeypatch):
    p, q, v = escenario(robot)
    v.ia, v.vel = "trafico", 5.
    llamadas = []
    original = p._mover_via
    def mover(o, *args, **kwargs):
        llamadas.append(o)
        return original(o, *args, **kwargs)
    monkeypatch.setattr(p, "_mover_via", mover)
    p.actualizar_vehiculos(.05)
    assert v not in llamadas, "VEHICLE_ONE_CONTROLLER"


def test_guardado_nativo_un_driver_un_coche_y_persistencia_al_salir(robot):
    p, q, v = escenario(robot)
    vida, coche = C.cuerpo(p, q)["id"], v._rv_id
    fuente, bolsillo = (p.j.x, p.j.y, p.j.rumbo), copy.deepcopy(q.tr_bolsillo)
    v.litros, v.motor_apagado, v.en_marcha = 2.25, True, False
    v.motor_roto, v.pinchada = True, True
    assert MJ.escribir_ranura(p, "1")
    assert MJ.cargar(robot.app, "1")
    robot.frames(1, dt=.01)
    nuevo = robot.app.partida
    host = nuevo.sis.posesion.actor()
    assert host is not None, "VEHICLE_CANONICAL_DRIVER"
    actual = VA.vehiculo(nuevo, host)
    assert actual is not None and actual._rv_id == coche
    assert C.cuerpo(nuevo, host)["id"] == vida and actual.pasajeros == [host]
    assert sum(C.cuerpo(nuevo, a)["id"] == vida for a in N.actores(nuevo)) == 1
    assert host.tr_bolsillo == bolsillo and actual.litros == 2.25
    assert actual.motor_apagado and actual.motor_roto and actual.pinchada and nuevo.j.veh is None
    assert (nuevo.j.x, nuevo.j.y, nuevo.j.rumbo) == fuente
    robot.tecla(pygame.K_f)
    assert host in nuevo.personas and not getattr(host, "veh", None)
    assert actual.pasajeros == [] and not getattr(actual, "conductor_npc", None)
    assert MJ.escribir_ranura(nuevo, "1")
    assert MJ.cargar(robot.app, "1")
    robot.frames(1, dt=.01)
    ultimo = robot.app.partida
    restaurado = ultimo.sis.posesion.actor()
    assert restaurado is not None and not getattr(restaurado, "veh", None)
    assert sum(C.cuerpo(ultimo, a)["id"] == vida for a in N.actores(ultimo)) == 1
    coches = [o for o in ultimo.vehiculos if getattr(o, "_rv_id", None) == coche]
    assert len(coches) == 1 and coches[0].litros == 2.25


@pytest.mark.parametrize("muerte", [False, True])
def test_liberacion_o_muerte_devuelve_mismo_cuerpo_y_bienes_una_vez(robot, muerte):
    p, q, v = escenario(robot)
    efectivo, bolsa = p.j.dinero, q.dinero
    if muerte:
        p.danar_jugador(10000., None)
        p.sis.posesion.vigilar()
    else:
        assert p.sis.posesion.liberar()
    assert not p.sis.posesion.activa() and q in p.personas
    assert q not in v.pasajeros and getattr(q, "veh", None) is None
    assert v.conductor is None and p.j.veh is None
    assert p.j.dinero == efectivo + bolsa and q.dinero == 0
    assert q.muerto is muerte
    assert not p.sis.posesion.liberar() and p.j.dinero == efectivo + bolsa


def test_recibo_y_duplicados_no_reproducen_conductor_guardado(robot):
    p, q, v = escenario(robot)
    datos = VA.guardar(p, v)
    malo = copy.deepcopy(datos)
    malo["vinculo"]["cuerpo"] = "cuerpo_ajeno"
    assert not VA.cargar(p, v, malo) and v.conductor is q
    duplicado = _persona(p, "civil", v.x + 9., v.y, "No es el conductor")
    duplicado.ciclo_vida = copy.deepcopy(q.ciclo_vida)
    duplicado.necesidades_id = q.necesidades_id
    assert not VA.cargar(p, v, datos) and v.pasajeros == [q]


def test_controles_retenidos_y_callback_no_sobreviven_salir_y_reentrar(robot):
    p, q, v = escenario(robot)
    _pulsar(p, pygame.K_UP)
    p.sis.posesion.menu()
    menu = p.app.pila[-1]
    accion = next(o.accion for o in menu.opciones if o.texto == "Alternar motor del vehículo del cuerpo")
    assert VA.salir(p, q)
    q.x, q.y = v.x, v.y
    assert VA.entrar(p, q, v)
    motor = v.motor_apagado
    accion()
    assert v.motor_apagado is motor
    p.sis.posesion._cerrar_menus()
    _pulsar(p, pygame.K_UP, repeat=True)
    robot.frames(2, dt=.05)
    assert v.vel == 0.


def test_control_regresion_detecta_perdida_del_driver_en_guardado(robot, monkeypatch):
    monkeypatch.setattr(VA, "guardar", lambda p, v: None)
    with pytest.raises(AssertionError, match="VEHICLE_CANONICAL_DRIVER"):
        test_guardado_nativo_un_driver_un_coche_y_persistencia_al_salir(robot)


def test_control_regresion_detecta_segunda_ia_del_vehiculo(robot, monkeypatch):
    monkeypatch.setattr(VA, "controlado", lambda p, v: False)
    with pytest.raises(AssertionError, match="VEHICLE_ONE_CONTROLLER"):
        test_ia_no_mueve_dos_veces_el_vehiculo_del_conductor(robot, monkeypatch)


def test_coche_cerrado_y_otro_medio_no_heredan_acceso_del_alma(robot):
    p, q, v = escenario(robot)
    assert VA.salir(p, q)
    q.x, q.y = v.x, v.y
    p.j.trucos["activos"].append("entrar_en_cualquiera")
    v.cerrado = True
    assert not VA.entrar(p, q, v) and not v.pasajeros
    v.cerrado = False
    v._truco_modelo = v.modelo  # Conversión del alma; no es una aeronave nativa.
    v.modelo = dict(v.modelo, vuela=True)
    assert not VA.entrar(p, q, v) and p.j.veh is None


def test_recibo_cerrado_no_vuelve_a_tomar_el_cuerpo_ni_sus_bienes(robot):
    p, q, v = escenario(robot)
    viejo = VA.guardar(p, v)
    assert VA.salir(p, q)
    bolsillo = copy.deepcopy(q.tr_bolsillo)
    assert not VA.cargar(p, v, viejo)
    assert q in p.personas and not v.pasajeros and q.tr_bolsillo == bolsillo
    datos = RV._fila(p, v)
    assert viejo["vinculo"]["recibo"] in datos["viajes_npc_cerrados"]


def test_snapshot_vivo_no_revive_cadaver_del_conductor(robot):
    p, q, v = escenario(robot)
    viejo = VA.guardar(p, v)
    p.herir_por_otro(q, q.salud + 1., None)
    assert q.muerto and not VA.cargar(p, v, viejo)
    assert v.pasajeros == [q] and v.conductor is q


def test_explosion_nativa_resuelve_una_sola_muerte_y_sale_del_vehiculo(robot):
    p, q, v = escenario(robot)
    salud, dinero, bolsa = p.j.salud, p.j.dinero, q.dinero
    p.explotar(v)
    p.sis.posesion.vigilar()
    assert q.muerto and not p.sis.posesion.activa() and v.muerto
    assert p.j.salud == salud and p.j.dinero == dinero + bolsa
    assert q in p.personas and getattr(q, "veh", None) is None


def test_fila_rechazada_no_restaura_recursos_por_cargador_heredado(robot):
    p, q, v = escenario(robot)
    fila = RV._fila(p, v)
    viejo = fila["conductor_npc"]["vinculo"]["recibo"]
    fila["viajes_npc_cerrados"] = []
    assert VA.salir(p, q)
    v.litros = 1.25
    p._rv_mapas = {p.mundo.id: {"vehiculos": [fila], "rieles": {}}}
    p._rv_entrada_mapa = None
    RV.entrando_mapa(p)
    assert v.litros == 1.25 and viejo in v.viajes_npc_cerrados, "VEHICLE_REJECTED_ROW"
    assert q in p.personas and not v.pasajeros and not getattr(v, "conductor_npc", None)
    RV.antes(p, .05)
    assert v.litros == 1.25 and viejo in v.viajes_npc_cerrados


@pytest.mark.parametrize("ia", ["trafico", "barco"])
def test_viaje_no_puede_presentarse_como_trafico_anonimo(robot, ia):
    p, q, v = escenario(robot)
    fila = RV._fila(p, v)
    fila["ia"] = ia
    fila["destino"] = [v.x + 10., v.y]
    ambiente = p.crear_vehiculo("sedan", v.x + 20., v.y, 0, ia)
    p._rv_mapas = {p.mundo.id: {"vehiculos": [fila], "rieles": {}}}
    p._rv_entrada_mapa = None
    antes = list(p.vehiculos)
    RV.entrando_mapa(p)
    assert p.vehiculos == antes and ambiente in p.vehiculos
    assert v.conductor is q and v.pasajeros == [q]


@pytest.mark.parametrize("ocupacion", ["conductor", "pasajero", "desconocida"])
def test_snapshot_no_desplaza_ocupante_actual_ajeno(robot, ocupacion):
    p, q, v = escenario(robot)
    datos = VA.guardar(p, v)
    otro = _persona(p, "civil", v.x, v.y, "Ocupante actual")
    q.__dict__.pop("veh")
    p.personas.append(q)
    v.__dict__.pop("conductor_npc")
    v.conductor = otro if ocupacion == "conductor" else None
    v.pasajeros = [otro] if ocupacion != "desconocida" else []
    v.ocupado = True
    otro.veh = v
    bolsillo = copy.deepcopy(I.preparar(p, otro))
    assert not VA.cargar(p, v, datos), "VEHICLE_EXISTING_OWNER"
    assert q in p.personas and getattr(q, "veh", None) is None
    assert v.conductor is (otro if ocupacion == "conductor" else None)
    assert v.pasajeros == ([otro] if ocupacion != "desconocida" else [])
    assert otro.tr_bolsillo == bolsillo and otro.veh is v


def test_viaje_actual_no_retrocede_equipo_motor_ni_recibo(robot):
    p, q, v = escenario(robot)
    viejo = VA.guardar(p, v)
    q.dinero, q.tr_bolsillo["municion"], q.salud = 7., 0, 23.
    v.motor_apagado, v.en_marcha, v.litros = True, False, 1.
    assert VA.cargar(p, v, viejo)
    assert (q.dinero, q.tr_bolsillo["municion"], q.salud) == (7., 0, 23.)
    assert v.motor_apagado and not v.en_marcha and v.litros == 1.
    ajeno = copy.deepcopy(viejo)
    ajeno["vinculo"]["recibo"] = "f" * 32
    p.j.posesion.datos["viaje"] = ajeno["vinculo"]["recibo"]
    assert not VA.cargar(p, v, ajeno)
    assert v.conductor_npc == viejo["vinculo"] and v.pasajeros == [q]


@pytest.mark.parametrize("fallo", ["alma", "referencia", "cuerpo", "vida"])
def test_carga_rechaza_origen_ajeno_y_cuerpo_malformado(robot, fallo):
    p, q, v = escenario(robot)
    malo = VA.guardar(p, v)
    if fallo == "alma":
        malo["vinculo"]["alma"] = "otro_espiritu"
    elif fallo == "referencia":
        p.j.posesion.datos["vehiculo"] = "otro_coche"
    elif fallo == "cuerpo":
        malo["persona"]["cuerpo"] = []
    else:
        malo["persona"]["cuerpo"]["ciclo_vida"] = []
    assert not VA.cargar(p, v, malo)
    assert v.conductor is q and v.pasajeros == [q]


def test_control_regresion_detecta_cargador_heredado_sin_proteccion(robot, monkeypatch):
    monkeypatch.setattr(RV, "_viaje_guardado", lambda fila: False)
    with pytest.raises(AssertionError, match="VEHICLE_REJECTED_ROW"):
        test_fila_rechazada_no_restaura_recursos_por_cargador_heredado(robot)


def test_motor_roto_conserva_limite_nativo_y_averia_total_impide_acelerar(robot):
    p, q, v = escenario(robot)
    _pulsar(p, pygame.K_UP)
    v.rv_averiado, v.vel = True, 0.
    inicio, litros = (v.x, v.y), v.litros
    robot.frames(2, dt=.05)
    assert v.vel == 0 and (v.x, v.y) == inicio and v.litros == litros
    v.rv_averiado, v.motor_roto = False, True
    limite = v.modelo["vel_max"] * D.AJ("motor_vel")
    assert 0 < D.AJ("motor_vel") < 1.
    v.vel = v.modelo["vel_max"]
    VA.mover(p, q, .01)
    assert 0 < v.vel <= limite, "VEHICLE_NATIVE_ENGINE_WEAR"


def test_chaff_no_anula_conduccion_manual_nativa(robot):
    p, q, v = escenario(robot)
    EE.estado(v)["chaff"] = 10.
    assert EE.electronica(p, v)
    inicio = v.x, v.y
    _pulsar(p, pygame.K_UP)
    robot.frames(3, dt=.05)
    assert v.vel > 0 and (v.x, v.y) != inicio
    assert EE.electronica(p, v)


def test_encendido_respeta_parada_combustible_y_fallo_nativo(robot, monkeypatch):
    p, q, v = escenario(robot)
    v.vel = 5.
    assert not VA.motor(p, q) and not v.motor_apagado
    v.vel = 0.
    assert VA.motor(p, q) and v.motor_apagado
    v.litros = 0.
    assert not VA.motor(p, q) and v.motor_apagado
    v.litros, v.salud = 5., 1.
    monkeypatch.setattr(VA.random, "random", lambda: 0.)
    assert not VA.motor(p, q) and v.motor_apagado, "VEHICLE_NATIVE_IGNITION"
    monkeypatch.setattr(VA.random, "random", lambda: 1.)
    assert VA.motor(p, q) and not v.motor_apagado
    assert v.salud == 1. and p.j.veh is None


def test_puente_sin_llave_usa_tiempo_mundial_y_persiste_pendiente(robot, monkeypatch):
    p, q, v = escenario(robot, en_marcha=False)
    assert v.motor_apagado and v.arranque_npc > 0
    _pulsar(p, pygame.K_UP)
    robot.frames(2, dt=.05)
    assert v.vel == 0 and v.motor_apagado
    pendiente = v.arranque_npc
    monkeypatch.setattr(p, "truco_tiempo", lambda dt: 0.)
    robot.frames(2, dt=.05)
    assert v.arranque_npc == pendiente and v.vel == 0
    assert MJ.escribir_ranura(p, "1") and MJ.cargar(robot.app, "1")
    robot.frames(1, dt=.01)
    nuevo = robot.app.partida
    cuerpo = nuevo.sis.posesion.actor()
    coche = VA.vehiculo(nuevo, cuerpo)
    assert coche is not None and coche.motor_apagado
    assert 0 < coche.arranque_npc <= pendiente
    assert coche.arranque_npc >= pendiente - .02
    nuevo.app.evento_tecla(pygame.event.Event(pygame.KEYUP, key=pygame.K_UP, mod=0))
    _pulsar(nuevo, pygame.K_UP)
    robot.frames(80, dt=.05)
    assert coche.arranque_npc == 0 and not coche.motor_apagado and coche.vel > 0


def test_salir_cancela_puente_y_no_deja_arranque_diferido(robot):
    p, q, v = escenario(robot, en_marcha=False)
    assert v.arranque_npc > 0 and VA.salir(p, q)
    assert v.arranque_npc == 0 and v.motor_apagado
    robot.frames(80, dt=.05)
    assert v.motor_apagado and not v.en_marcha and v.vel == 0 and v.puente
    assert RV._fila(p, v)["puente"] is True
    q.x, q.y = v.x, v.y
    assert VA.entrar(p, q, v) and v.motor_apagado
    # Salir antes de completar el puente no proporciona una llave gratis.
    assert v.puente and VA.motor(p, q) and v.arranque_npc > 0


def test_control_regresion_detecta_averia_de_motor_ignorada(robot, monkeypatch):
    monkeypatch.setattr(D.Desgaste, "factor_vel", lambda self, coche: 1.)
    with pytest.raises(AssertionError, match="VEHICLE_NATIVE_ENGINE_WEAR"):
        test_motor_roto_conserva_limite_nativo_y_averia_total_impide_acelerar(robot)


def test_control_regresion_detecta_encendido_sin_limite_nativo(robot, monkeypatch):
    original = VA.F.ajustes_motor
    monkeypatch.setattr(VA.F, "ajustes_motor", lambda datos: dict(original(datos), danado=0.))
    with pytest.raises(AssertionError, match="VEHICLE_NATIVE_IGNITION"):
        test_encendido_respeta_parada_combustible_y_fallo_nativo(robot, monkeypatch)


def test_consultas_sin_cuerpo_no_reclaman_controladores_ajenos(robot):
    p, q = _preparar(robot)
    assert not PE.controlado(p, None) and not PE.dirigido(p, None), "POSSESSION_NO_NULL_OWNER"
    assert not PE.controlado(p, q) and not PE.dirigido(p, q)
    assert p.sis.posesion.entrar(q)
    assert PE.controlado(p, q) and PE.dirigido(p, q)
    assert not PE.controlado(p, None) and not PE.dirigido(p, None), "POSSESSION_NO_NULL_OWNER"
    assert p.sis.posesion.liberar()
    assert not PE.controlado(p, None) and not PE.dirigido(p, None), "POSSESSION_NO_NULL_OWNER"


def test_truco_vehiculos_sin_conductor_no_roba_el_mando_del_host(robot):
    p, q, v = escenario(robot)
    _poner(p, VD.OPCION)
    _persona(p, "enemigo", v.x, v.y + 8., "Objetivo del coche autónomo")
    assert PE.dirigido(p, q) and not VD.elegible(p, v)
    antes = v.x, v.y, v.vel, v.ia
    VD.preparar(p, .05)
    assert (v.x, v.y, v.vel, v.ia) == antes
    assert not (getattr(v, "delitos_vehiculo", {}) or {}).get("activo")


def test_control_regresion_detecta_none_como_conductor_poseido(robot, monkeypatch):
    original = PE.dirigido
    monkeypatch.setattr(PE, "dirigido", lambda p, q: q is None or original(p, q))
    with pytest.raises(AssertionError):
        _comprobar_sin_conductor(robot)


def test_control_regresion_detecta_none_como_cuerpo_controlado(robot, monkeypatch):
    original = PE.controlado
    monkeypatch.setattr(PE, "controlado", lambda p, q: q is None or original(p, q))
    with pytest.raises(AssertionError, match="POSSESSION_NO_NULL_OWNER"):
        test_consultas_sin_cuerpo_no_reclaman_controladores_ajenos(robot)
