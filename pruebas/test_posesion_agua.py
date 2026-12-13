"""La navegación poseída conserva cuerpo, mundo, barco y perfil de origen."""
import copy
import threading

import pygame
import pytest

from juego import agua_actor as AA, vehiculo_actor as VA, vista_posesion as VP
from juego import control_actor as A, ciclo_vida as C, necesidades_npc as N, realismo_vehiculos as RV
from juego import menus_juego as MJ, espiritu_estado as E, inventario_npc as I
from juego.entidades import Objeto
from juego.partida import Partida
from pruebas.test_agua_libre import _puerto
from pruebas.test_posesion_controles import _preparar, _persona, _pulsar, _recursos
from pruebas.test_182_trucos import _poner


def _escena(robot, acompanante=False):
    p, q = _preparar(robot)
    p.cfg["mundo_se_abre"] = False
    p.cfg["mientras_no_estabas"] = False
    p.cfg["combustible"] = p.cfg["averias"] = True
    p.cfg["movimiento_agua"] = "brujula"
    _poner(p, "combustible_infinito", "aire_infinito", "reservas_fisicas", "invencible")
    l = _puerto(p)
    q.x, q.y = l.x, l.y
    v = p.crear_vehiculo("lancha", l.x, l.y, 0, "aparcado")
    v.cerrado, v.ocupado, v.en_marcha, v.motor_apagado = False, False, True, False
    v.litros = 7.25
    v.carga_prueba = {"caja": [1, {"serie": "la misma"}]}
    if acompanante:
        guarda = _persona(p, "aliado", p.j.x + 1, p.j.y, "Guarda que se queda")
        guarda.salud = 47.
        I.preparar(p, guarda)
        guarda.tr_bolsillo["dinero"] = guarda.dinero = 19
        guarda.tr_bolsillo["municion"] = 3
    else:
        guarda = None
    assert p.sis.posesion.entrar(q)
    robot.tecla(pygame.K_f)
    assert VA.vehiculo(p, q) is v
    return p, q, v, l, guarda


def _zarpar(robot, p, q, v):
    robot.tecla(pygame.K_RETURN)
    assert p.mundo.tipo == "mar", "ACTOR_NATIVE_DEPARTURE"
    assert p.sis.posesion.actor() is q and VA.vehiculo(p, q) is v
    assert p.j.veh is None


def _junto(p, q, v, l):
    q.x, q.y = l.x, l.y
    if v is not None:
        v.x, v.y, v.vel = l.x, l.y, 0.
    p.sis.posesion.antes_guardar()


def _fuente(p):
    return p.j.mapa, p.j.x, p.j.y, p.j.rumbo, C.cuerpo(p)["id"]


def _cargar_dict(robot, d):
    nuevo = Partida(robot.app, guardado=d)
    robot.app.partida = nuevo
    robot.app.pila[:] = [nuevo]
    nuevo.al_entrar()
    return nuevo


def _recursos_vista(p):
    foto = _recursos(p)
    # El guardado nativo del mapa materializa ambos libros mundiales vacíos.
    # Ausente y vacío son equivalentes; cualquier contenido distinto aún falla.
    for clave in ("minas_estado", "fuegos_estado"):
        foto[-1].setdefault(clave, {})
    return foto


def test_zarpar_y_atracar_con_enter_conserva_alma_barco_y_otro_coche(robot):
    p, q, v, l, _ = _escena(robot)
    otro = p.crear_vehiculo("sedan", l.x + 15, l.y, 0, "aparcado")
    otro.litros, otro.salud = 3.5, 41.
    fuente, recursos = _fuente(p), _recursos_vista(p)
    vida, bolsa = C.cuerpo(p, q), copy.deepcopy(q.tr_bolsillo)
    _zarpar(robot, p, q, v)
    assert _fuente(p) == fuente and _recursos_vista(p) == recursos
    assert not otro.muerto and otro not in p.vehiculos
    ident = otro._rv_id
    muelle = p.lug(l.get("a_lugar"))
    _junto(p, q, v, muelle)
    robot.tecla(pygame.K_RETURN)
    assert p.mundo.id == l.mapa and VA.vehiculo(p, q) is v
    assert C.cuerpo(p, q) is vida and q.tr_bolsillo == bolsa
    coches = [a for a in p.vehiculos if getattr(a, "_rv_id", None) == ident]
    assert len(coches) == 1 and coches[0].litros == 3.5 and coches[0].salud == 41., "ACTOR_OTHER_VEHICLE_PRESERVED"
    assert v.carga_prueba == {"caja": [1, {"serie": "la misma"}]}
    assert _fuente(p) == fuente and _recursos_vista(p) == recursos


def test_combustible_y_motor_del_barco_tienen_limites_nativos(robot, monkeypatch):
    p, q, v, _, _ = _escena(robot)
    _zarpar(robot, p, q, v)
    fuente, litros = _recursos(p), v.litros
    v.x, v.y = p.mundo.ancho / 2, p.mundo.alto / 2
    v.x, v.y = p.mundo.punto_libre(v.x, v.y)
    q.x, q.y = v.x, v.y
    _pulsar(p, pygame.K_UP)
    robot.frames(5, dt=.05)
    assert v.vel > 0 and v.litros < litros
    assert _recursos(p) == fuente
    v.vel, v.litros = 0., 0.
    xy = v.x, v.y
    robot.frames(3, dt=.05)
    assert (v.x, v.y) == xy and v.vel == 0.
    v.litros = 5.
    monkeypatch.setattr(p, "truco_tiempo", lambda dt: 0.)
    robot.frames(3, dt=.05)
    assert (v.x, v.y) == xy and v.vel == 0. and v.litros == 5.


def test_guardado_nativo_separa_vista_del_alma_y_conserva_companero(robot):
    p, q, v, l, guarda = _escena(robot, acompanante=True)
    fuente, guarda_id = _fuente(p), C.cuerpo(p, guarda)["id"]
    visitas = list(p.j.barrios_vistos), list(p.j.visitados)
    host_id, barco_id = C.cuerpo(p, q)["id"], v._rv_id
    _zarpar(robot, p, q, v)
    guardado = p.a_dict()
    assert guardado["jugador"]["mapa"] == fuente[0], "SOURCE_VIEW_ANCHOR"
    assert guardado["jugador"]["guardaespaldas"] == 1, "SOURCE_COMPANION_COUNT"
    assert MJ.escribir_ranura(p, "1") and MJ.cargar(robot.app, "1")
    robot.frames(1, dt=.01)
    nuevo = robot.app.partida
    host = nuevo.sis.posesion.actor()
    barco = VA.vehiculo(nuevo, host)
    assert nuevo.mundo.tipo == "mar" and _fuente(nuevo) == fuente, "SOURCE_VIEW_ANCHOR"
    assert (nuevo.j.barrios_vistos, nuevo.j.visitados) == visitas
    assert host is not None and C.cuerpo(nuevo, host)["id"] == host_id
    assert barco is not None and barco._rv_id == barco_id and barco.carga_prueba == v.carga_prueba
    assert not any(C.cuerpo(nuevo, a)["id"] == guarda_id for a in N.actores(nuevo))
    muelle = nuevo.lug(l.get("a_lugar"))
    _junto(nuevo, host, barco, muelle)
    robot.tecla(pygame.K_RETURN)
    assert nuevo.mundo.id == fuente[0]
    guardas = [a for a in N.actores(nuevo) if C.cuerpo(nuevo, a)["id"] == guarda_id]
    assert len(guardas) == 1 and guardas[0].salud == 47.
    assert guardas[0].tr_bolsillo["dinero"] == 19 and guardas[0].tr_bolsillo["municion"] == 3
    assert _fuente(nuevo) == fuente and nuevo.j.veh is None


@pytest.mark.parametrize("muerte", [False, True])
def test_liberar_o_morir_emerge_en_mapa_actual_sin_hospital_del_alma(robot, muerte, monkeypatch):
    p, q, v, _, _ = _escena(robot)
    ident, salud, dinero, bolsa = C.cuerpo(p)["id"], p.j.salud, p.j.dinero, q.dinero
    _zarpar(robot, p, q, v)
    mapa = p.mundo.id
    hospitales = []
    monkeypatch.setattr(p, "naufragar", lambda: hospitales.append(True))
    if muerte:
        p.danar_jugador(10000., None)
        p.sis.posesion.vigilar()
    else:
        assert p.sis.posesion.liberar()
    assert not p.sis.posesion.activa() and E.en_espiritu(p)
    assert p.j.mapa == mapa and p.pos() == (q.x, q.y)
    assert C.cuerpo(p)["id"] == ident and p.j.salud == salud and not hospitales
    assert p.j.dinero == dinero + bolsa and q.dinero == 0
    assert q.muerto is muerte and q not in v.pasajeros
    assert not p.sis.posesion.liberar() and p.j.dinero == dinero + bolsa


def test_salir_al_agua_y_bucear_no_usan_aire_infinito_del_alma(robot):
    p, q, v, _, _ = _escena(robot)
    _zarpar(robot, p, q, v)
    fuente, aire_fuente = _recursos(p), p.aire
    robot.tecla(pygame.K_f)
    assert q in p.personas and VA.vehiculo(p, q) is None and AA.en_agua(p, q)
    robot.tecla(pygame.K_x)
    e = AA.estado(q)
    assert e["buceando"]
    salud = q.salud
    e["aire"] = .01
    robot.frames(1, dt=.05)
    assert not e["buceando"] and q.salud == pytest.approx(salud - 15.)
    assert A.estado(q)["aliento"] < 100.
    assert p.aire == aire_fuente and _recursos(p) == fuente


def test_cuerpo_agotado_puede_ahogarse_aunque_alma_sea_invencible(robot):
    p, q, v, _, _ = _escena(robot)
    _zarpar(robot, p, q, v)
    robot.tecla(pygame.K_f)
    q.salud, A.estado(q)["aliento"] = 14., 0.
    AA.estado(q)["ahogo"] = .99
    fuente_salud = p.j.salud
    robot.frames(1, dt=.05)
    assert q.muerto and not p.sis.posesion.activa()
    assert p.j.salud == fuente_salud and E.en_espiritu(p) and p.j.mapa == p.mundo.id


def test_guardar_nadando_restaurar_y_salir_por_muelle(robot):
    p, q, v, l, _ = _escena(robot)
    fuente, host_id = _fuente(p), C.cuerpo(p, q)["id"]
    _zarpar(robot, p, q, v)
    robot.tecla(pygame.K_f)
    A.estado(q)["aliento"] = 31.
    AA.estado(q).update(aire=26., buceando=True)
    assert MJ.escribir_ranura(p, "1") and MJ.cargar(robot.app, "1")
    robot.frames(1, dt=.01)
    nuevo = robot.app.partida
    host = nuevo.sis.posesion.actor()
    assert host is not None and C.cuerpo(nuevo, host)["id"] == host_id
    assert _fuente(nuevo) == fuente and nuevo.mundo.tipo == "mar"
    assert AA.estado(host)["buceando"] and 25 < AA.estado(host)["aire"] <= 26.
    assert 30 < A.estado(host)["aliento"] <= 31.
    robot.tecla(pygame.K_x)
    muelle = nuevo.lug(l.get("a_lugar"))
    _junto(nuevo, host, None, muelle)
    robot.tecla(pygame.K_RETURN)
    assert nuevo.mundo.id == l.mapa and _fuente(nuevo) == fuente
    assert not getattr(host, "veh", None)


@pytest.mark.parametrize("fallo", ["recibo", "alma", "duplicado", "ausente"])
def test_vista_guardada_invalida_vuelve_a_fuente_sin_recrear_huesped(robot, fallo):
    p, q, v, _, _ = _escena(robot)
    fuente = _fuente(p)
    _zarpar(robot, p, q, v)
    d = p.a_dict()
    datos = d["jugador"]["posesion_datos"]
    filas = d["realismo_vehiculos"][p.mundo.id]["vehiculos"]
    fila = next(f for f in filas if f.get("conductor_npc"))
    if fallo == "recibo":
        datos["viaje"] = "0" * 32
    elif fallo == "alma":
        datos["vista"]["fuente"]["cuerpo"] = "otra_alma"
    elif fallo == "duplicado":
        filas.append(copy.deepcopy(fila))
    else:
        filas.remove(fila)
    nuevo = _cargar_dict(robot, d)
    assert nuevo.mundo.id == fuente[0] and _fuente(nuevo) == fuente
    assert not nuevo.sis.posesion.activa() and not nuevo.j.posesion.datos


def test_servicio_o_carga_desconocidos_no_sacrifican_otro_vehiculo(robot):
    p, q, v, l, _ = _escena(robot)
    otro = p.crear_vehiculo("sedan", l.x + 12, l.y, 0, "aparcado")
    otro.tag = "servicio_con_controlador"
    antes = _fuente(p), list(p.personas), list(p.vehiculos), copy.deepcopy(p.j.posesion.datos)
    assert not AA.viajar(p, q, v)
    assert (_fuente(p), p.personas, p.vehiculos, p.j.posesion.datos) == antes
    assert not otro.muerto and not v.muerto and VA.vehiculo(p, q) is v
    otro.tag = None
    otro.carga_ajena = object()
    assert not AA.viajar(p, q, v) and not otro.muerto and p.mundo.id == l.mapa


def test_botin_de_origen_persiste_sin_copias_al_volver(robot):
    p, q, v, l, _ = _escena(robot)
    o = Objeto("dinero", "Dinero que queda en tierra", l.x + 9, l.y)
    o.valor, o.tag = 37, "botin_del_suelo"
    p.objetos.append(o)
    _zarpar(robot, p, q, v)
    _junto(p, q, v, p.lug(l.get("a_lugar")))
    robot.tecla(pygame.K_RETURN)
    monedas = [a for a in p.objetos if a.tag == "botin_del_suelo"]
    assert len(monedas) == 1 and monedas[0].valor == 37
    p.objetos.remove(monedas[0])
    p.sis.posesion.vigilar()
    assert not any(a.tag == "botin_del_suelo" for a in p.objetos)
    assert MJ.escribir_ranura(p, "1") and MJ.cargar(robot.app, "1")
    robot.frames(1, dt=.01)
    assert not any(a.tag == "botin_del_suelo" for a in robot.app.partida.objetos)


def test_control_negativo_detecta_mapa_del_alma_sobrescrito(robot, monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(VP, "guardar", lambda p, j: False)
        with pytest.raises(AssertionError, match="SOURCE_VIEW_ANCHOR"):
            test_guardado_nativo_separa_vista_del_alma_y_conserva_companero(robot)


def test_marcas_de_custodia_no_cuentan_como_averias(robot):
    p, q, v, _, _ = _escena(robot)
    v.salud = v.salud_max
    v.vista_npc = True
    for k in RV.BOOLEANOS:
        if k not in ("viaje_npc", "vista_npc"):
            setattr(v, k, False)
    assert not RV.danado(p, v)
    v.motor_roto = True
    assert RV.danado(p, v)


def test_carga_terrestre_no_copiable_rechaza_viaje_sin_cambiar_vista(robot):
    p, q, v, l, _ = _escena(robot)
    o = Objeto("dinero", "Objeto de otro servicio", l.x + 9, l.y)
    o.control_servicio = threading.Lock()
    p.objetos.append(o)
    antes = _fuente(p), list(p.personas), list(p.vehiculos), list(p.objetos), copy.deepcopy(p.j.posesion.datos)
    assert not AA.viajar(p, q, v)
    assert (_fuente(p), p.personas, p.vehiculos, p.objetos, p.j.posesion.datos) == antes
    assert VA.vehiculo(p, q) is v and p.mundo.id == l.mapa and not q.muerto
