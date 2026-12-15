"""Bicicleta nativa del cuerpo: pedales, casco, caída y un único ocupante guardado."""
import copy

import pygame
import pytest

from juego import vehiculo_actor as VA, ciclo_vida as C, necesidades_npc as N
from juego import control_actor as A, menus_juego as MJ, inventario_npc as I
from juego import moto_actor as MA, motos as MT, movimiento_modos as MM
from pruebas.test_posesion_motos import preparar, comprar, chocar
from pruebas.test_posesion_controles import _recursos, _pulsar, _persona
from pruebas.test_171_calle import _oir


def montar(robot, *, motor_automatico=True, marcha_previa=False):
    p, q = preparar(robot)
    p.cfg["motor_al_subir"] = motor_automatico
    p.lluvia = False
    p.cfg["caidas_moto"] = "realista"  # Umbral nativo 7,2: alcanzable sin modificar la bici.
    v = p.crear_vehiculo("bici", q.x, q.y, 0, "aparcado")
    p.vehiculos[:] = [v]
    v.cerrado, v.ocupado, v.litros = False, False, 0.
    v.motor_apagado, v.en_marcha = not marcha_previa, marcha_previa
    v.puente, v.arranque_npc, v.arranque_hasta = True, 3., 99.
    sonidos = _oir(p)
    robot.tecla(pygame.K_f)
    assert VA.vehiculo(p, q) is v and v.conductor is q, "BICI_OCUPANTE_CANONICO"
    assert v.pasajeros == [q] and q not in p.personas and p.j.veh is None
    assert len([a for a in N.actores(p) if a is q]) == 1
    return p, q, v, sonidos


@pytest.mark.parametrize("automatico", [False, True])
@pytest.mark.parametrize("marcha", [False, True])
def test_pedalea_con_deposito_vacio_sin_arranque_ni_aliento_prestado(robot, automatico, marcha):
    p, q, v, sonidos = montar(robot, motor_automatico=automatico, marcha_previa=marcha)
    assert v.modelo["id"] == "bici" and not p.gasta(v)
    assert v.motor_apagado and not v.en_marcha and not v.puente
    assert v.arranque_npc == 0 and v.arranque_hasta is None
    recursos, pose, inicio = _recursos(p), (p.j.x, p.j.y, p.j.rumbo), (v.x, v.y)
    A.estado(q)["aliento"] = 37.
    aliento_alma = p.al_valor()
    _pulsar(p, pygame.K_UP)
    robot.frames(5, dt=.05)
    assert v.y > inicio[1] and 0 < v.vel <= v.modelo["vel_max"], "BICI_PEDALES_SIN_GASOLINA"
    assert (q.x, q.y) == (v.x, v.y) and MM.dueno(p)[:2] == (q, v)
    assert v.litros == 0. and A.estado(q)["aliento"] == 37. and p.al_valor() == aliento_alma
    assert not set(sonidos) & {"arranque", "ganzua", "motor_apagar", "motor_seco"}, "BICI_SIN_ARRANQUE"
    assert "motor_bici" in sonidos  # Sonido nativo de rodar, no un encendido.
    assert _recursos(p) == recursos and (p.j.x, p.j.y, p.j.rumbo) == pose


def test_e_y_menu_no_inventan_un_motor_ni_trabajo_de_paqueteria(robot):
    p, q, v, sonidos = montar(robot)
    antes = copy.deepcopy((p.trabajo, p.j.stats, q.tr_bolsillo, v.conductor_npc))
    motor = v.motor_apagado, v.en_marcha, v.puente, v.arranque_npc, v.litros
    robot.tecla(pygame.K_e)
    assert "No tiene motor." in robot.dicho()
    assert (v.motor_apagado, v.en_marcha, v.puente, v.arranque_npc, v.litros) == motor
    robot.tecla(pygame.K_j)
    assert (p.trabajo, p.j.stats, q.tr_bolsillo, v.conductor_npc) == antes
    robot.tecla(pygame.K_m)
    assert not any(o.texto == "Alternar motor del vehículo del cuerpo" for o in p.app.pila[-1].opciones)
    assert not set(sonidos) & {"arranque", "ganzua", "motor_apagar"}
    p.sis.posesion._cerrar_menus()
    robot.tecla(pygame.K_F1)
    assert "Las bicicletas usan pedales" in robot.dicho()


def test_cardinal_perpendicular_conserva_velocidad_y_opuesta_frena(robot):
    p, q, v, _ = montar(robot)
    v.vel = 4.
    _pulsar(p, pygame.K_UP)
    robot.frames(1, dt=.05)
    norte = v.x, v.y
    antes = v.vel
    _pulsar(p, pygame.K_RIGHT)
    robot.frames(1, dt=.05)
    assert v.rumbo == 90. and v.vel >= antes
    assert v.x > norte[0] and v.y == pytest.approx(norte[1])
    _pulsar(p, pygame.K_UP, repeat=True)
    robot.frames(1, dt=.05)
    assert v.rumbo == 90.
    _pulsar(p, pygame.K_LEFT)
    antes = v.vel
    robot.frames(1, dt=.05)
    assert v.rumbo == 90. and 0 < v.vel < antes
    robot.frames(12, dt=.05)
    assert v.rumbo == 270. and v.vel > 0.


def test_giro_usa_fisica_nativa_y_espacio_frena_sin_girar_el_alma(robot):
    p, q, v, _ = montar(robot)
    p.cfg["movimiento_vehiculo"] = "giro"
    v.vel = 5.
    rumbo = p.j.rumbo
    _pulsar(p, pygame.K_UP)
    _pulsar(p, pygame.K_RIGHT)
    robot.frames(1, dt=.05)
    assert 0 < v.rumbo < 90. and v.vel > 5.
    assert p.j.rumbo == rumbo
    p.app.teclas.discard(pygame.K_UP)
    p.app.teclas.discard(pygame.K_RIGHT)
    antes = v.vel
    _pulsar(p, pygame.K_SPACE)
    robot.frames(1, dt=.05)
    assert 0 < v.vel < antes and p.j.rumbo == rumbo


def test_reloj_parado_no_pedalea_y_cuarto_de_tiempo_usa_dt_mundial(robot, monkeypatch):
    p, q, v, _ = montar(robot)
    inicio = v.x, v.y
    _pulsar(p, pygame.K_UP)
    monkeypatch.setattr(p, "truco_tiempo", lambda dt: 0.)
    robot.frames(4, dt=.05)
    assert (v.x, v.y) == inicio and v.vel == 0.
    monkeypatch.setattr(p, "truco_tiempo", lambda dt: dt * .25)
    robot.frames(1, dt=.05)
    lenta = v.vel
    assert lenta > 0.
    v.vel, v.x, v.y = 0., *inicio
    q.x, q.y = inicio
    monkeypatch.setattr(p, "truco_tiempo", lambda dt: dt)
    robot.frames(1, dt=.05)
    assert v.vel == pytest.approx(lenta * 4.)


def test_flecha_retenida_no_cruza_montaje_ni_caida(robot):
    p, q, v, _ = montar(robot)
    assert VA.salir(p, q)
    q.x, q.y = v.x, v.y
    _pulsar(p, pygame.K_UP)
    assert VA.entrar(p, q, v)
    inicio = v.x, v.y
    _pulsar(p, pygame.K_UP, repeat=True)
    robot.frames(2, dt=.05)
    assert v.vel == 0. and (v.x, v.y) == inicio
    p.app.teclas.discard(pygame.K_UP)
    _pulsar(p, pygame.K_UP)
    robot.frames(2, dt=.05)
    assert v.vel > 0.
    chocar(robot, p, q, v, 8.)
    assert VA.vehiculo(p, q) is None and v.tumbada
    punto = q.x, q.y
    _pulsar(p, pygame.K_UP, repeat=True)
    robot.frames(2, dt=.05)
    assert (q.x, q.y) == punto


def test_vehiculo_no_recibe_segundo_paso_de_ia(robot, monkeypatch):
    p, q, v, _ = montar(robot)
    v.ia, v.vel = "trafico", 5.
    llamadas = []
    original = p._mover_via
    def mover(o, *a, **kw):
        llamadas.append(o)
        return original(o, *a, **kw)
    monkeypatch.setattr(p, "_mover_via", mover)
    p.actualizar_vehiculos(.05)
    assert v not in llamadas, "BICI_UN_SOLO_CONTROLADOR"
    assert VA.vehiculo(p, q) is v


@pytest.mark.parametrize("casco", [False, True])
@pytest.mark.parametrize("pared", [False, True])
def test_choques_reales_usan_casco_del_host_y_nunca_el_del_alma(robot, casco, pared):
    p, q, v, _ = montar(robot)
    if casco:
        assert VA.salir(p, q)
        comprar(p, q)
        q.x, q.y = v.x, v.y
        assert VA.entrar(p, q, v)
    assert MA.tiene_casco(q) is casco and p.j.objetos[MT.id_casco()] > 0
    fuente, pose, salud = _recursos(p), (p.j.x, p.j.y, p.j.rumbo), q.salud
    viejo = VA.guardar(p, v)
    if pared:
        posiciones = [(v.x, v.y + k / 10.) for k in range(1, 200)]
        x, y = next((x, y) for x, y in posiciones
                    if p.mundo.transitable(x, y) and p.mundo.superficie(x, y + .3) == "pared")
        v.x, v.y, v.rumbo, v.vel = x, y, 0., 8.
        q.x, q.y = x, y
        robot.frames(1, dt=.05)
    else:
        chocar(robot, p, q, v, 8.)
    assert v.tumbada and VA.vehiculo(p, q) is None, "BICI_CAIDA_NATIVA"
    assert q in p.personas and not v.pasajeros and v.conductor is None
    assert 0 < q.salud < salud and p.mundo.transitable(q.x, q.y)
    if not pared:
        assert q.dist(v.x, v.y) > 1.
    assert _recursos(p) == fuente and (p.j.x, p.j.y, p.j.rumbo) == pose
    assert not VA.cargar(p, v, viejo), "BICI_RECIBO_CERRADO"
    # Impacto real: se soltó una tecla, por lo que el rozamiento deja 7,91 m/s.
    impacto = 8. - 1.8 * .05
    caida = {"f_dano": MT.AJ("realista_dano"), "minima": MT.AJ("vel_minima") * MT.AJ("realista_vel")}
    assert salud - q.salud == pytest.approx(MT.dano_caida(impacto, caida, casco)), "BICI_CASCO_REAL"


@pytest.mark.parametrize("estado", ["montado", "desmontado", "caido"])
def test_guardado_fresco_conserva_bici_cuerpo_equipo_cartera_y_recibo(robot, estado):
    p, q, v, _ = montar(robot)
    assert VA.salir(p, q)
    comprar(p, q)
    q.x, q.y = v.x, v.y
    assert VA.entrar(p, q, v)
    viejo = VA.guardar(p, v)
    ident, cuerpo = v._rv_id, C.cuerpo(p, q)["id"]
    if estado == "desmontado":
        assert VA.salir(p, q)
    elif estado == "caido":
        chocar(robot, p, q, v, 8.)
        assert v.tumbada
    bolsa, equipo = copy.deepcopy(q.tr_bolsillo), copy.deepcopy(q.equipo_especial)
    salud, lugar = q.salud, (q.x, q.y)
    if estado == "montado":
        # Una fila antigua con encendido pendiente no convierte los pedales en motor.
        v.motor_apagado, v.en_marcha, v.puente, v.arranque_npc = False, True, True, 3.
    assert MJ.escribir_ranura(p, "1") and MJ.cargar(robot.app, "1")
    robot.frames(1, dt=.01)
    p = robot.app.partida
    q = p.sis.posesion.actor()
    assert q is not None and C.cuerpo(p, q)["id"] == cuerpo, "BICI_CARGA_CUERPO"
    bicis = [o for o in p.vehiculos if getattr(o, "_rv_id", None) == ident]
    assert len(bicis) == 1
    v = bicis[0]
    assert len([a for a in N.actores(p) if C.cuerpo(p, a)["id"] == cuerpo]) == 1
    # Al volver a pie corre el reloj de reflexión judicial durante el fotograma de carga.
    if estado != "montado":
        justicia = equipo["justicia_npc"]
        justicia["reflexion"] = pytest.approx(justicia.get("reflexion", 30.) - .01 * p.ritmo_reloj())
    assert q.tr_bolsillo == bolsa and q.equipo_especial == equipo and MA.tiene_casco(q)
    assert q.salud == salud and (q.x, q.y) == lugar and p.j.veh is None
    assert v.motor_apagado and not v.en_marcha and not v.puente and getattr(v, "arranque_npc", 0.) == 0
    if estado == "montado":
        assert VA.vehiculo(p, q) is v and v.conductor_npc == viejo["vinculo"]
        _pulsar(p, pygame.K_UP)
        robot.frames(2, dt=.05)
        assert v.vel > 0. and v.litros == 0.
    else:
        assert VA.vehiculo(p, q) is None and not v.pasajeros
        assert not VA.cargar(p, v, viejo), "BICI_RECIBO_CERRADO"
        assert bool(getattr(v, "tumbada", False)) is (estado == "caido")
        q.x, q.y = v.x, v.y
        robot.tecla(pygame.K_f)
        assert VA.vehiculo(p, q) is v and not getattr(v, "tumbada", False)


@pytest.mark.parametrize("muerte", [False, True])
def test_liberacion_y_muerte_conservan_bienes_reales_sin_segundo_pago(robot, muerte):
    p, q, v, _ = montar(robot)
    dinero, bolsa, salud = p.j.dinero, q.dinero, p.j.salud
    if muerte:
        p.danar_jugador(q.salud + 1., None)
        p.sis.posesion.vigilar()
    else:
        assert p.sis.posesion.liberar()
    assert not p.sis.posesion.activa() and q.muerto is muerte
    assert q in p.personas and not v.pasajeros and not getattr(q, "veh", None)
    assert p.j.salud == salud and p.j.dinero == dinero + bolsa
    assert not I.transferir(p, q) and not p.sis.posesion.liberar()
    assert p.j.dinero == dinero + bolsa


@pytest.mark.parametrize("fallo", ["cerrada", "lejana", "ocupada", "propia", "red", "mision", "otro_control", "sin_motor"])
def test_rechazos_no_tocan_cuerpo_bici_recibos_ni_bienes(robot, fallo):
    p, q, v, _ = montar(robot)
    assert VA.salir(p, q)
    q.x, q.y = v.x, v.y
    if fallo == "cerrada":
        v.cerrado = True
    elif fallo == "lejana":
        q.x += 8.
    elif fallo == "ocupada":
        v.pasajeros = [_persona(p, "civil", v.x, v.y, "Ciclista previo")]
        v.ocupado = True
    elif fallo == "propia":
        v.propio = True
    elif fallo == "red":
        v.sv_id = "vehiculo_de_red"
    elif fallo == "mision":
        v.tag = "mis_prueba"
    elif fallo == "otro_control":
        v.ia = "trafico"
    else:
        v.modelo = dict(v.modelo, id="sin_pedales", motor="otro", sin_motor=True)
    antes = copy.deepcopy((q.tr_bolsillo, q.ciclo_vida, v.viajes_npc_cerrados, p.j.posesion.datos))
    presentes = list(p.personas), list(v.pasajeros)
    punto = q.x, q.y, v.x, v.y
    assert not VA.entrar(p, q, v)
    assert (q.tr_bolsillo, q.ciclo_vida, v.viajes_npc_cerrados, p.j.posesion.datos) == antes
    assert (p.personas, v.pasajeros) == presentes and (q.x, q.y, v.x, v.y) == punto
    assert not getattr(q, "veh", None) and not getattr(v, "conductor_npc", None)


def test_velocidad_aceleracion_y_freno_salen_del_modelo_nativo(robot):
    p, q, v, _ = montar(robot)
    _pulsar(p, pygame.K_RIGHT)
    robot.frames(1, dt=.05)
    assert v.vel == pytest.approx(v.modelo["acel"] * .05)
    v.vel = v.modelo["vel_max"]
    robot.frames(1, dt=.05)
    assert v.vel == pytest.approx(v.modelo["vel_max"])
    _pulsar(p, pygame.K_LEFT)
    robot.frames(1, dt=.05)
    assert v.rumbo == 90.
    assert v.vel == pytest.approx(v.modelo["vel_max"] - v.modelo["freno"] * .05)


def test_cuerpo_nuevo_y_recibo_ajeno_no_recuperan_bici_guardada(robot):
    p, q, v, _ = montar(robot)
    viejo = VA.guardar(p, v)
    antes = copy.deepcopy((q.tr_bolsillo, v.conductor_npc))
    falso = copy.deepcopy(viejo)
    falso["vinculo"]["cuerpo"] = "otro_cuerpo"
    assert not VA.cargar(p, v, falso)
    assert (q.tr_bolsillo, v.conductor_npc) == antes and v.pasajeros == [q]
    assert VA.salir(p, q)
    q.x, q.y = v.x, v.y
    assert VA.entrar(p, q, v)
    actual = copy.deepcopy(v.conductor_npc)
    assert actual["recibo"] != viejo["vinculo"]["recibo"]
    assert not VA.cargar(p, v, viejo)
    assert v.conductor_npc == actual and v.pasajeros == [q]
