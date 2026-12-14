"""Vuelo local con un piloto canónico, sin prestar el perfil del espíritu."""
import copy
import math
import threading

import pygame
import pytest

from juego import vehiculo_actor as VA, vuelo_actor_estado as VE, vuelo_libre as VL
from juego import vuelo as V, equipo_aereo_actor as EA, hiperimpulso as H
from juego import inventario_npc as I, ciclo_vida as C, necesidades_npc as N
from juego import realismo_vehiculos as RV, movimiento_modos as MM, trucos_armas as TA
from juego import menus_juego as MJ, espiritu_estado as E
from juego.entidades import Objeto
from pruebas.test_posesion_controles import _preparar, _pulsar, _recursos, _persona
from pruebas.test_posesion_agua import _cargar_dict, _fuente, _escena, _zarpar, _junto
from pruebas.test_182_trucos import _poner


def preparar(robot, modelo="helicoptero", *, truco_alma=None):
    p, q = _preparar(robot)
    _poner(p, "vehiculo_indestructible", "combustible_infinito", "invencible", "inmortal", "pasos_manuales_libres")
    if truco_alma:
        _poner(p, truco_alma)
    p.cfg["vuelo_real"] = p.cfg["vuelo_combustible"] = True
    p.cfg["vuelo_descenso"] = "seguro"
    p.cfg["movimiento_vehiculo"] = "giro"
    p.cfg["movimiento_aire"] = "brujula"
    p.cfg["motor_al_subir"] = True
    p.cfg["mientras_no_estabas"] = False
    p.cfg["mundo_se_abre"] = False
    p.reloj = 12 * 60
    campo = next(l for l in p.mundo.lugares.values() if l.tipo == "aeropuerto")
    x, y, di = p.mundo.plaza_junto_a(campo)
    q.x, q.y = x, y
    v = p.crear_vehiculo(modelo, x, y, di, "aparcado")
    p.vehiculos[:] = [v]
    p.personas[:] = [q]
    v.cerrado, v.ocupado, v.motor_apagado, v.en_marcha = False, False, False, True
    v.queroseno = 20.
    assert p.sis.posesion.entrar(q)
    robot.tecla(pygame.K_f)
    assert VA.vehiculo(p, q) is v and v.pasajeros == [q], "AIRE_CUSTODIA_NATIVA"
    assert q not in p.personas and p.j.veh is None
    return p, q, v, campo


def despegar(robot, p, q, v):
    robot.tecla(pygame.K_d)
    assert v.fase == "despegue" and v.alt == 0
    for _ in range(200):
        robot.frames(1, dt=.05)
        if v.fase == "vuelo":
            break
    assert v.fase == "vuelo" and v.alt >= V.AJ("alt_despegue"), "AIRE_DESPEGUE_FISICO"
    assert (q.x, q.y) == (v.x, v.y) and VA.vehiculo(p, q) is v


def comprar(robot, p, q, v, campo):
    assert VA.salir(p, q)
    q.x, q.y = campo.x, campo.y
    b = I.preparar(p, q)
    q.dinero = b["dinero"] = H.PRICE + 31
    fuente = _recursos(p)
    p.sis.posesion.menu()
    opcion = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Comprar hiperimpulsor para este cuerpo:"))
    opcion.accion()
    assert EA.tiene(q) and q.dinero == b["dinero"] == 31, "AIRE_HIPER_PROPIO"
    assert _recursos(p) == fuente and not EA.comprar(p, q)
    p.sis.posesion._cerrar_menus()
    q.x, q.y = v.x, v.y
    assert VA.entrar(p, q, v)
    # Al salir para comprar, el piloto apagó el motor. Subir no anula esa decisión.
    assert v.motor_apagado and not v.en_marcha
    robot.tecla(pygame.K_e)
    assert not v.motor_apagado and v.en_marcha


@pytest.mark.parametrize("modelo", ["helicoptero", "avioneta"])
def test_d_despega_fisicamente_y_modos_de_tierra_aire_usados_por_el_cuerpo(robot, modelo):
    p, q, v, _ = preparar(robot, modelo)
    ancla, recursos = _fuente(p), _recursos(p)
    assert MM.modo(p) == "tierra"
    _pulsar(p, pygame.K_UP)
    robot.frames(2, dt=.05)
    assert v.alt == 0 and v.fase == "tierra" and v.vel > 0
    p.app.teclas.clear()
    v.vel = 0.
    despegar(robot, p, q, v)
    assert MM.modo(p) == "aire" and MM.dueno(p)[:2] == (q, v)
    queroseno = v.queroseno
    v.vel = 8.
    _pulsar(p, pygame.K_UP)
    robot.frames(1, dt=.05)
    _pulsar(p, pygame.K_RIGHT)
    anterior = v.vel
    robot.frames(1, dt=.05)
    assert v.rumbo == 90 and v.vel >= anterior
    _pulsar(p, pygame.K_LEFT)
    anterior = v.vel
    robot.frames(1, dt=.05)
    assert v.rumbo == 90 and 0 < v.vel < anterior
    assert v.queroseno < queroseno and not p.truco_sin_gasto(v)
    assert TA.posicion(p) == TA.posicion(p, q) == TA.posicion(p, v)
    assert _fuente(p) == ancla and _recursos(p) == recursos


@pytest.mark.parametrize("motivo", ["vacio", "apagado", "averiado", "reloj"])
def test_despegue_respeta_recursos_motor_y_reloj_del_mundo(robot, monkeypatch, motivo):
    p, q, v, _ = preparar(robot)
    if motivo == "vacio":
        v.queroseno = 0.
    elif motivo == "apagado":
        v.motor_apagado = True
    elif motivo == "averiado":
        p.cfg["averias"], v.rv_averiado = True, True
    else:
        monkeypatch.setattr(p, "truco_tiempo", lambda dt: 0.)
    fuente = _fuente(p), _recursos(p)
    robot.tecla(pygame.K_d)
    robot.frames(3, dt=.05)
    assert v.alt == 0 and v.fase == "tierra"
    assert (_fuente(p), _recursos(p)) == fuente


def test_fuel_vacio_desciende_con_fisica_real_sin_afectar_alma(robot):
    p, q, v, _ = preparar(robot)
    despegar(robot, p, q, v)
    v.queroseno, v.alt, v.vel = 0., .1, 0.
    fuente, salud = _recursos(p), q.salud
    robot.frames(1, dt=.05)
    assert v.alt == 0 and v.fase == "tierra" and v.salud < v.salud_max
    assert q.salud <= salud and _recursos(p) == fuente
    assert p.j.veh is None


@pytest.mark.parametrize("modo", ["seguro", "hiperimpulso", "caida"])
def test_aterrizar_no_liquida_contratos_radar_o_pagos_del_jugador(robot, modo):
    p, q, v, campo = preparar(robot, "avioneta")
    if modo == "hiperimpulso":
        comprar(robot, p, q, v, campo)
    despegar(robot, p, q, v)
    v.vel = 0.
    p.cfg["vuelo_descenso"] = modo
    encargo = p.vuelo_trabajo = {"veh": v, "destino_mapa": campo.mapa, "destino": campo.id,
        "paga": 9999, "confort": 0, "km": 1., "propio": False}
    secuestro = p.secuestro = {"veh": v, "radar": True, "bajo": 0., "encargo": None, "origen": campo.id}
    estrellas, dinero = p.j.estrellas, p.j.dinero
    bolsa = I.preparar(p, q)["dinero"]
    contratos = copy.deepcopy({k: x for k, x in encargo.items() if k != "veh"})
    assert p.vuelo_aterrizar(v, actor=q)
    for _ in range(300):
        if v.muerto or v.alt == 0:
            break
        VA.conducir(p, q, v, .05, teclas=())
    assert v.muerto or v.alt == 0
    assert p.vuelo_trabajo is encargo and p.secuestro is secuestro
    assert {k: x for k, x in encargo.items() if k != "veh"} == contratos
    assert p.j.estrellas == estrellas and not p.j.stats.get("vuelos_comerciales", 0)
    assert p.j.dinero == dinero + (bolsa if q.muerto else 0), "AIRE_NO_PAGO_PRESTADO"
    assert p.j.salud > 0


def test_hiperimpulsor_del_alma_no_sirve_y_el_comprado_respeta_pista_y_dano(robot):
    p, q, v, campo = preparar(robot, "avioneta")
    p.j.objetos[H.OBJETO] = 1
    despegar(robot, p, q, v)
    v.vel = 0.
    p.cfg["vuelo_descenso"] = "hiperimpulso"
    robot.tecla(pygame.K_f)
    assert v.alt > 0 and v.fase == "aterrizando" and not EA.tiene(q)
    for _ in range(100):
        robot.frames(1, dt=.05)
        if v.alt == 0:
            break
    assert v.alt == 0 and VA.vehiculo(p, q) is None
    q.x, q.y = v.x, v.y
    assert VA.entrar(p, q, v)
    comprar(robot, p, q, v, campo)
    despegar(robot, p, q, v)
    v.vel = 7.
    xy, salud = (v.x, v.y), v.salud
    robot.tecla(pygame.K_f)
    assert v.alt == 0 and v.fase == "tierra" and (v.x, v.y) == xy
    assert VA.vehiculo(p, q) is v and v.salud == salud
    p.danar_vehiculo(v, 10, responsable=False)
    assert v.salud < salud
    p.sis.posesion.liberar()
    assert p.j.objetos[H.OBJETO] == 2 and not EA.tiene(q)
    assert not I.transferir(p, q) and p.j.objetos[H.OBJETO] == 2


def test_repostaje_del_cuerpo_cobra_una_vez_y_no_funciona_lejos_o_volando(robot):
    p, q, v, campo = preparar(robot)
    v.x, v.y = q.x, q.y = campo.x, campo.y
    precio = p.vuelo_precio_repostar(v)
    q.dinero = I.preparar(p, q)["dinero"] = precio + 9
    fuente = _recursos(p)
    p.sis.posesion.menu()
    accion = next(o.accion for o in p.app.pila[-1].opciones if o.texto == "Repostar la aeronave del cuerpo")
    accion()
    assert v.queroseno == 100. and q.dinero == 9 and _recursos(p) == fuente
    accion()
    assert q.dinero == 9
    p.sis.posesion._cerrar_menus()
    v.queroseno = 20.
    q.x += 100
    assert not EA.repostar(p, q, v)
    q.x, q.y = v.x, v.y
    despegar(robot, p, q, v)
    assert not EA.repostar(p, q, v)


@pytest.mark.parametrize("modo", ["vuelo", "aterrizando", "caida_libre"])
@pytest.mark.parametrize("muere", [False, True])
def test_liberar_o_morir_conserva_aeronave_real_y_vuelve_al_ancla(robot, modo, muere):
    p, q, v, _ = preparar(robot)
    despegar(robot, p, q, v)
    v.fase, v.alt, v.vel, v._vl_vel_caida = modo, 10., 9., 3.
    q.dinero = I.preparar(p, q)["dinero"] = 17
    ancla, dinero, salud = _fuente(p), p.j.dinero, p.j.salud
    estado = v.x, v.y, v.alt, v.vel, v.fase, v.queroseno
    anterior = v.conductor_npc["recibo"]
    _pulsar(p, pygame.K_d)
    if muere:
        p.herir_por_otro(q, q.salud + 1, None)
        p.sis.posesion.vigilar()
    else:
        assert p.sis.posesion.liberar()
    assert not p.sis.posesion.activa() and E.en_espiritu(p)
    assert _fuente(p) == ancla and p.j.salud == salud and p.j.dinero == dinero + 17
    assert (v.x, v.y, v.alt, v.vel, v.fase, v.queroseno) == estado, "AIRE_SIN_PROYECCION_AL_SUELO"
    assert q not in p.personas and v.pasajeros == [q] and q.veh is v
    assert anterior in v.viajes_npc_cerrados and not getattr(v, "conductor_npc", None)
    assert p.sis.vuelos_npc.controlado(v, q) and not I.transferir(p, q)
    antes = v.alt, v.vel
    robot.frames(1, dt=.05)
    assert v.vel <= antes[1] and (v.alt == antes[0] if modo == "vuelo" else v.alt < antes[0])
    assert p.j.salud == salud
    if modo != "vuelo":
        for _ in range(150):
            if v.muerto or v.alt == 0:
                break
            robot.frames(1, dt=.05)
        assert v.muerto or v.alt == 0
        assert not p.sis.vuelos_npc.conserva(v)
        assert p.j.dinero == dinero + 17


@pytest.mark.parametrize("fase", ["despegue", "vuelo", "aterrizando", "sin_motor", "caida_libre"])
def test_carga_fresca_conserva_cuerpo_altitud_recurso_y_control_unicos(robot, fase):
    p, q, v, _ = preparar(robot)
    despegar(robot, p, q, v)
    v.alt, v.fase, v.vel, v._vl_vel_caida = 30., fase, 3., 4.
    p.sis.posesion.antes_guardar()
    fuente, ident, cuerpo, queroseno = _fuente(p), v._rv_id, C.cuerpo(p, q)["id"], v.queroseno
    d = p.a_dict()
    nuevo = _cargar_dict(robot, d)
    nq = nuevo.sis.posesion.actor()
    nv = VA.vehiculo(nuevo, nq)
    assert nq is not None and nv is not None
    assert C.cuerpo(nuevo, nq)["id"] == cuerpo and nv._rv_id == ident
    assert (nv.alt, nv.fase, nv.vel, nv._vl_vel_caida, nv.queroseno) == (30., fase, 3., 4., queroseno)
    assert sum(getattr(a, "_rv_id", None) == ident for a in nuevo.vehiculos) == 1
    assert sum(C.cuerpo(nuevo, a)["id"] == cuerpo for a in N.actores(nuevo)) == 1
    assert nq not in nuevo.personas and _fuente(nuevo) == fuente


@pytest.mark.parametrize("muere", [False, True])
def test_continuacion_liberada_se_guarda_sin_reponer_posesion_ni_bienes(robot, muere):
    p, q, v, _ = preparar(robot)
    despegar(robot, p, q, v)
    v.alt, v.vel = 30., 5.
    if muere:
        p.herir_por_otro(q, q.salud + 1, None)
        p.sis.posesion.vigilar()
    else:
        assert p.sis.posesion.liberar()
    token, ident, cuerpo = v.vuelo_npc, v._rv_id, C.cuerpo(p, q)["id"]
    fuente, dinero = _fuente(p), p.j.dinero
    nuevo = _cargar_dict(robot, p.a_dict())
    nv = next(a for a in nuevo.vehiculos if getattr(a, "_rv_id", None) == ident)
    nq = nv.conductor
    assert not nuevo.sis.posesion.activa() and nuevo.sis.vuelos_npc.controlado(nv, nq)
    assert C.cuerpo(nuevo, nq)["id"] == cuerpo and nq.muerto is muere
    assert nv.pasajeros == [nq] and nq not in nuevo.personas and nv.vuelo_npc == token
    assert nv.alt == 30. and nv.vel == 5. and _fuente(nuevo) == fuente
    assert nuevo.j.dinero == dinero and not I.transferir(nuevo, nq)
    queroseno = nv.queroseno
    robot.frames(1, dt=.05)
    assert nv.alt == 30 and nv.vel == pytest.approx(5. - 1.8 * .05), "AIRE_CONTINUA_UNA_VEZ"
    gasto = V.AJ("consumo_local") * .05 / 60. * (.4 + .6 * 5. / nv.modelo["vel_max"])
    assert nv.queroseno == pytest.approx(queroseno - gasto), "AIRE_COMBUSTIBLE_UN_PASO"


@pytest.mark.parametrize("fallo", ["recibo", "cerrado", "duplicado", "altura"])
def test_fila_aerea_falsa_no_materializa_otra_persona_ni_reabre_control(robot, fallo):
    p, q, v, _ = preparar(robot)
    despegar(robot, p, q, v)
    assert p.sis.posesion.liberar()
    ident = v._rv_id
    d = p.a_dict()
    filas = d["realismo_vehiculos"][p.mundo.id]["vehiculos"]
    fila = next(f for f in filas if f["realismo_vehiculo"]["_rv_id"] == ident)
    if fallo == "recibo":
        fila["vuelo_npc"]["vinculo"]["id"] = "f" * 32
    elif fallo == "cerrado":
        token = fila["vuelo_npc"]["vinculo"]["id"]
        d["jugador"]["vuelos_npc"]["recibos"][token]["estado"] = "cerrado"
    elif fallo == "duplicado":
        filas.append(copy.deepcopy(fila))
    else:
        fila["vuelo_fisico"]["alt"] = float("nan")
    nuevo = _cargar_dict(robot, d)
    assert not nuevo.sis.posesion.activa()
    assert not any(getattr(a, "_rv_id", None) == ident for a in nuevo.vehiculos), "AIRE_RECHAZA_CUSTODIA_FALSA"


@pytest.mark.parametrize("rumbo", [0., 90., 180., 270.])
def test_borde_enter_y_pulsacion_retenida_no_abren_crucero_ni_cambian_alma(robot, rumbo):
    p, q, v, _ = preparar(robot)
    despegar(robot, p, q, v)
    fuente = _fuente(p), _recursos(p)
    v.x, v.y = q.x, q.y = {
        0.: (400., p.mundo.alto - .01), 90.: (p.mundo.ancho - .01, 500.),
        180.: (400., .01), 270.: (.01, 500.),
    }[rumbo]
    v.rumbo, v.vel = rumbo, 20.
    robot.frames(1, dt=.05)
    assert 0 <= v.x <= p.mundo.ancho and 0 <= v.y <= p.mundo.alto
    assert (q.x, q.y) == (v.x, v.y) and p.app.pila[-1] is p and v.vel == 0.
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and (_fuente(p), _recursos(p)) == fuente


def remoto(robot):
    """Ruta nativa por mar a Cala Brava, seguida de vuelo local."""
    p, q, barco, _, _ = _escena(robot)
    fuente = _fuente(p)
    _zarpar(robot, p, q, barco)
    _junto(p, q, barco, p.lug("mar_cala"))
    robot.tecla(pygame.K_RETURN)
    assert p.mundo.id == "cala_brava" and _fuente(p) == fuente
    robot.tecla(pygame.K_f)
    assert VA.vehiculo(p, q) is None
    campo = p.lug("cala_brava_aerodromo")
    q.x, q.y = p.mundo.plaza_junto_a(campo)[:2]
    v = p.crear_vehiculo("helicoptero", q.x, q.y, 0, "aparcado")
    v.cerrado, v.ocupado, v.motor_apagado, v.en_marcha = False, False, False, True
    v.queroseno = 20.
    p.cfg["vuelo_real"] = p.cfg["vuelo_combustible"] = p.cfg["motor_al_subir"] = True
    p.cfg["vuelo_descenso"] = "seguro"
    assert VA.entrar(p, q, v)
    despegar(robot, p, q, v)
    return p, q, v, fuente


@pytest.mark.parametrize("cargar_antes", [False, True])
def test_barco_vuelo_local_liberacion_y_carga_conservan_vista_remota(robot, cargar_antes):
    p, q, v, fuente = remoto(robot)
    cuerpo, ident = C.cuerpo(p, q)["id"], v._rv_id
    altura = v.alt
    if cargar_antes:
        p = _cargar_dict(robot, p.a_dict())
        q = p.sis.posesion.actor()
        v = VA.vehiculo(p, q)
        assert p.mundo.id == "cala_brava" and v.alt == altura
    assert p.sis.posesion.liberar()
    assert p.mundo.id == fuente[0] and _fuente(p) == fuente, "AIRE_ANCLA_REMOTA"
    assert q not in list(N.actores(p)) and v not in p.vehiculos and not v.muerto
    guardado = p.a_dict()
    filas = guardado["realismo_vehiculos"]["cala_brava"]["vehiculos"]
    fila = next(f for f in filas if f["realismo_vehiculo"]["_rv_id"] == ident)
    assert fila["vuelo_fisico"]["alt"] == altura
    assert fila["vuelo_npc"]["persona"]["cuerpo"]["ciclo_vida"]["id"] == cuerpo
    nuevo = _cargar_dict(robot, guardado)
    assert nuevo.mundo.id == fuente[0] and _fuente(nuevo) == fuente
    assert not nuevo.sis.posesion.activa()
    # Volver por una ruta nativa con otro cuerpo carga la misma aeronave, no otra.
    muelle = nuevo.lug("emb_puerto")
    viajero = _persona(nuevo, "civil", muelle.x, muelle.y, "Viajero posterior")
    barca = nuevo.crear_vehiculo("lancha", muelle.x, muelle.y, 0, "aparcado")
    barca.cerrado, barca.ocupado = False, False
    assert nuevo.sis.posesion.entrar(viajero) and VA.entrar(nuevo, viajero, barca)
    _zarpar(robot, nuevo, viajero, barca)
    _junto(nuevo, viajero, barca, nuevo.lug("mar_cala"))
    robot.tecla(pygame.K_RETURN)
    aparatos = [a for a in nuevo.vehiculos if getattr(a, "_rv_id", None) == ident]
    assert len(aparatos) == 1
    nv = aparatos[0]
    assert C.cuerpo(nuevo, nv.conductor)["id"] == cuerpo and nv.alt == altura
    assert nuevo.sis.vuelos_npc.controlado(nv, nv.conductor)
    assert nv.conductor not in nuevo.personas and nv.pasajeros == [nv.conductor]


@pytest.mark.parametrize("muere", [False, True])
def test_regreso_con_carga_opaca_espera_sin_perder_nada_ni_aceptar_mandos_muerto(robot, muere):
    p, q, v, fuente = remoto(robot)
    o = Objeto("dinero", "Carga de otro servicio", v.x, v.y)
    o.control_servicio = threading.Lock()
    p.objetos.append(o)
    q.dinero = I.preparar(p, q)["dinero"] = 19
    dinero = p.j.dinero
    if muere:
        p.herir_por_otro(q, q.salud + 1, None)
        p.sis.posesion.vigilar()
    assert not p.sis.posesion.liberar()
    assert p.sis.posesion.activa() and p.mundo.id == "cala_brava" and _fuente(p) == fuente
    assert o in p.objetos and VA.vehiculo(p, q) is v, "AIRE_CUSTODIA_ANTES_DE_SALIR"
    if muere:
        salud, motor, fase, altura = p.j.salud, v.motor_apagado, v.fase, v.alt
        for tecla in (pygame.K_e, pygame.K_f, pygame.K_d, pygame.K_a, pygame.K_m,
                      pygame.K_SPACE, pygame.K_LCTRL, pygame.K_RETURN):
            robot.tecla(tecla)
        v.vel = 5.
        robot.frames(1, dt=.05)
        assert v.motor_apagado is motor and v.fase == fase and v.alt == altura
        assert v.vel == pytest.approx(5. - 1.8 * .05)
        assert p.j.salud == salud and p.app.pila[-1] is p
    del o.control_servicio
    assert p.sis.posesion.liberar()
    assert p.mundo.id == fuente[0] and _fuente(p) == fuente
    assert p.j.dinero == dinero + 19 and not I.transferir(p, q)
    remotos = p.j.posesion.mundos["cala_brava"]["objetos"]
    assert sum(f.get("nombre") == o.nombre for f in remotos) == 1


def test_sin_consumo_nativo_continua_en_altura_sin_inventar_perdida(robot):
    p, q, v, _ = preparar(robot)
    despegar(robot, p, q, v)
    p.cfg["vuelo_combustible"] = False
    v.queroseno, v.vel = 0., 0.
    altura = v.alt
    assert p.sis.posesion.liberar()
    robot.frames(10, dt=.05)
    assert v.alt == altura and v.fase == "vuelo" and v.queroseno == 0.


@pytest.mark.parametrize("modo", ["pista", "edificio"])
def test_hiper_del_cuerpo_no_presta_los_permisos_de_aterrizar_del_alma(robot, modo):
    p, q, v, campo = preparar(robot, "avioneta", truco_alma="aterrizar_donde_sea")
    comprar(robot, p, q, v, campo)
    despegar(robot, p, q, v)
    assert p.truco_fuente("aterrizar_donde_sea") and not p.truco("aterrizar_donde_sea")
    p.cfg["vuelo_descenso"] = "hiperimpulso"
    punto = next((x, y) for x in range(60, int(p.mundo.ancho), 30)
                 for y in range(60, int(p.mundo.alto), 30)
                 if (p.mundo.transitable(x, y) if modo == "pista" else not p.mundo.transitable(x, y))
                 and p.mundo.superficie(x, y) not in ("fuera", "agua")
                 and math.hypot(x - campo.x, y - campo.y) > 250)
    v.x, v.y = q.x, q.y = punto
    v.vel = 0.
    altura = v.alt
    robot.tecla(pygame.K_f)
    assert v.alt == altura and v.fase == "vuelo" and VA.vehiculo(p, q) is v


@pytest.mark.parametrize("cambio", ["salir_menu", "alejarse", "otro_cuerpo"])
def test_compra_guardada_no_cobra_desde_otro_contexto(robot, cambio):
    p, q, v, campo = preparar(robot)
    assert VA.salir(p, q)
    q.x, q.y = campo.x, campo.y
    q.dinero = I.preparar(p, q)["dinero"] = H.PRICE + 5
    p.sis.posesion.menu()
    accion = next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith("Comprar hiperimpulsor para este cuerpo:"))
    if cambio == "salir_menu":
        p.sis.posesion._cerrar_menus()
    elif cambio == "alejarse":
        q.x += 100
    else:
        p.sis.posesion.generacion = "otro_control"
    anterior = q.dinero, p.j.dinero
    accion()
    assert (q.dinero, p.j.dinero) == anterior and not EA.tiene(q)


def test_d_a_retenidas_no_se_heredan_al_cambiar_control(robot):
    p, q, v, _ = preparar(robot)
    despegar(robot, p, q, v)
    _pulsar(p, pygame.K_d)
    assert p.sis.posesion.liberar()
    p.app.teclas.add(pygame.K_d)
    repetida = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_d, mod=0, repeat=True, nueva_pulsacion=False)
    assert not MM.permitir_evento(p.app, repetida)
    altura = v.alt
    robot.frames(1, dt=.05)
    assert v.alt == altura
    for tecla in (pygame.K_a, pygame.K_d):
        p.app.teclas.add(tecla)
        MM.pulsar(p.app, tecla)
        MM.limpiar(p.app)
        p.app.teclas.add(tecla)
        assert tecla not in MM.entrada(p, p.app.teclas)
        MM.pulsar(p.app, tecla)
        assert tecla in MM.entrada(p, p.app.teclas)


def test_caida_colisiona_con_otro_cuerpo_y_no_atribuye_el_impacto_al_alma(robot):
    p, q, v, _ = preparar(robot)
    despegar(robot, p, q, v)
    x, y = p.mundo.punto_libre(400., 400.)
    v.x, v.y = q.x, q.y = x, y
    v.alt, v.vel = 2., 0.
    otro = _persona(p, "civil", x, y, "Persona bajo el aparato")
    otro.salud = 5.
    fuente, estrellas, salud = _fuente(p), p.j.estrellas, p.j.salud
    assert VL.soltar(p, v, actor=q)
    for _ in range(30):
        if v.muerto:
            break
        VL.paso(p, v, .05, actor=q)
    assert v.muerto and otro.muerto and q.muerto
    assert p.j.salud == salud and p.j.estrellas == estrellas and _fuente(p) == fuente


@pytest.mark.parametrize("bloqueo", ["cerrada", "ocupada", "servicio", "convertida", "tren"])
def test_entrada_aerea_no_hereda_llaves_controladores_ni_conversiones_del_alma(robot, bloqueo):
    p, q, v, _ = preparar(robot, truco_alma="entrar_en_cualquiera")
    assert VA.salir(p, q)
    q.x, q.y = v.x, v.y
    if bloqueo == "cerrada":
        v.cerrado = True
    elif bloqueo == "ocupada":
        v.ocupado = True
    elif bloqueo == "servicio":
        v.tag = "servicio_aereo_ajeno"
    elif bloqueo == "convertida":
        v._truco_modelo = dict(v.modelo)
    else:
        v.modelo = dict(v.modelo, ferroviario=True)
    assert p.truco_fuente("entrar_en_cualquiera") and not p.truco("entrar_en_cualquiera")
    assert not VA.entrar(p, q, v)
    assert q in p.personas and not v.pasajeros and p.j.veh is None


def test_continuacion_no_consume_la_ultima_direccion_del_espiritu(robot):
    p, q, v, _ = preparar(robot)
    despegar(robot, p, q, v)
    assert p.sis.posesion.liberar()
    _pulsar(p, pygame.K_LEFT)
    assert MM.direccion(p, p.app.teclas) == pygame.K_LEFT
    estado = p._direccion_marcha
    antes = dict(estado, mantenidas=set(estado["mantenidas"]))
    rumbo = v.rumbo
    assert p.sis.vuelos_npc.paso(v, .05)
    assert p._direccion_marcha is estado and estado == antes, "AIRE_NO_CONSUME_ENTRADA_DEL_ALMA"
    assert v.rumbo == rumbo


def test_desactivar_poderes_sin_perder_carga_pendiente_bloquea_el_mando(robot):
    from juego import posesion_estado as PE
    p, q, v, fuente = remoto(robot)
    o = Objeto("dinero", "Servicio local", v.x, v.y)
    o.control_servicio = threading.Lock()
    p.objetos.append(o)
    p.truco_alternar("espiritu_poderes")
    p.sis.posesion.vigilar()
    assert PE.actor(p) is q and not PE.dirigido(p, q)
    motor = v.motor_apagado
    for tecla in (pygame.K_e, pygame.K_f, pygame.K_m):
        robot.tecla(tecla)
    assert p.app.pila[-1] is p and o in p.objetos and VA.vehiculo(p, q) is v
    assert v.motor_apagado == motor
    del o.control_servicio
    p.sis.posesion.vigilar()
    assert not PE.activa(p) and p.mundo.id == fuente[0] and _fuente(p) == fuente
