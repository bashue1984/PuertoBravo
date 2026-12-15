"""Real local player movement, equipment costs and personal-flight persistence."""
import copy
import json

import pygame
import pytest

from juego import movilidad_personal as MP, menus_lugares, movimiento_modos as MM
from pruebas.test_182_trucos import _partida, _poner


def _jetpack(robot, **cfg):
    p = _partida(robot, **cfg)
    p.j.dinero = MP.PRICE + MP.REFUEL_PRICE + 500
    assert MP.comprar(p)
    return p


def _elevar(robot, modo="jetpack"):
    p = robot.p
    assert MP.despegar(p, modo)
    robot.frames(70, dt=.05)
    assert MP.altura(p) == MP.CLEARANCE
    return p


def test_jetpack_normal_compra_real_sin_activar_trucos_y_vuela_fisicamente(robot):
    p = _jetpack(robot, trucos=False, vida_realista=True, movimiento="brujula")
    saldo = p.j.dinero
    assert p.j.objetos[MP.JETPACK] == 1 and not p.truco(MP.CHEAT)
    assert not MP.comprar(p) and p.j.dinero == saldo
    modelo = copy.deepcopy(p.modelos["sedan"])
    vehiculos = list(p.vehiculos)
    # Esta prueba aísla los manejadores de vuelo de los servicios/tráfico del mundo.
    assert MP.despegar(p, "jetpack")
    for _ in range(70):
        MP.paso(p, .05)
    assert MP.altura(p) == MP.CLEARANCE
    x, y = p.pos()
    combustible = MP.guardar(p)["combustible"]
    hambre, sed, sueno = p.j.hambre, p.j.sed, p.j.sueno
    p.app.inyectar(pygame.K_RIGHT, soltar=False)
    p.app.teclas.add(pygame.K_d)
    for _ in range(20):
        MP.paso(p, .05)
    p.app.teclas.clear()
    assert p.j.x > x and p.j.y == pytest.approx(y)
    assert MP.altura(p) > MP.CLEARANCE and p.vuelo_alt() == MP.altura(p)
    assert p.en_el_aire() and p.j.veh is None and p.vehiculos == vehiculos
    assert p.modelos["sedan"] == modelo
    assert MP.guardar(p)["combustible"] < combustible
    assert p.j.hambre > hambre and p.j.sed > sed and p.j.sueno > sueno
    assert not p.truco("vehiculo_indestructible") and not p.truco("invencible")


def test_vuelo_libre_apagado_de_serie_y_guardado_con_altura_real(robot):
    p = _partida(robot)
    assert not p.truco(MP.CHEAT) and not MP.despegar(p, "libre")
    _poner(p, MP.CHEAT)
    _elevar(robot, "libre")
    robot.frames(15, mantener=(pygame.K_d,), dt=.05)
    alt = MP.altura(p)
    guardado = json.loads(json.dumps(p.a_dict()))
    assert guardado["movilidad_personal"]["alt"] == alt
    p.cargar_dict(guardado)
    assert MP.activo(p) and MP.altura(p) == alt and p.j.veh is None
    assert MP.CHEAT in p.j.trucos["activos"]
    p.truco_alternar(MP.CHEAT)
    robot.frames(2, dt=.05)
    assert MP.altura(p) < alt
    assert MP.guardar(p)["fase"] == "aterrizando"


def test_reloj_del_jugador_mueve_y_gasta_combustible_con_mundo_parado(robot):
    p = _jetpack(robot, movimiento="brujula")
    _elevar(robot)
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = 0
    tiempo = p.t
    x, y = p.pos()
    fuel = MP.guardar(p)["combustible"]
    robot.frames(20, mantener=(pygame.K_RIGHT,), dt=.05)
    assert p.t == tiempo and p.j.x > x and p.j.y == pytest.approx(y)
    assert MP.guardar(p)["combustible"] < fuel


def test_pulsacion_manual_mueve_una_vez_y_mantenida_resta_credito(robot):
    p = _partida(robot, movimiento="brujula")
    _poner(p, MP.CHEAT, "pasos_manuales_libres")
    _elevar(robot, "libre")
    x, y = p.pos()
    ev = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT, mod=0,
                            repeat=False, nueva_pulsacion=True)
    p.app.teclas.add(pygame.K_RIGHT)
    assert MP.tecla(p, ev)
    avance = .5 * MM.AJ("vuelo_aceleracion") * MM.AJ("pulso_segundos") ** 2
    assert p.j.x == pytest.approx(x + avance) and p.j.y == y
    ev.repeat, ev.nueva_pulsacion = True, False
    assert MP.tecla(p, ev) and p.j.x == pytest.approx(x + avance)
    MP.paso(p, .05)
    assert p.j.x == pytest.approx(x + avance)
    MP.paso(p, .05)
    assert p.j.x > x + avance
    p.app.teclas.discard(pygame.K_RIGHT)


@pytest.mark.parametrize("efecto", ["aturdido", "dormido"])
@pytest.mark.parametrize("movimiento", ["brujula", "giro"])
def test_incapacitado_no_se_mueve_con_pulsaciones_manuales_ni_teclas_mantenidas(robot, efecto, movimiento):
    from juego import equipo_especial as E
    p = _jetpack(robot, movimiento=movimiento, movimiento_aire=movimiento)
    _poner(p, "pasos_manuales_libres")
    _elevar(robot)
    E.estado(p.j)[efecto] = 10.0
    assert E.incapacitado(p, p.j)
    punto, rumbo = p.pos(), p.j.rumbo
    fuel = MP.guardar(p)["combustible"]
    for k in (pygame.K_UP, pygame.K_RIGHT):
        p.tecla(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0,
                                  repeat=False, nueva_pulsacion=True))
    assert p.pos() == punto and p.j.rumbo == rumbo
    assert MP.guardar(p)["combustible"] == fuel
    robot.frames(2, mantener=(pygame.K_UP, pygame.K_RIGHT), dt=.05)
    assert p.pos() == punto and MP.guardar(p)["fase"] == "aterrizando"
    assert 0 < MP.altura(p) < MP.CLEARANCE


def test_falta_combustible_desciende_sin_teletransporte_y_repostar_cuesta(robot):
    p = _jetpack(robot, trucos=False)
    _elevar(robot)
    x, y = p.pos()
    p._movilidad_personal["combustible"] = .001
    robot.frames(2, dt=.05)
    assert MP.guardar(p)["fase"] == "aterrizando"
    assert 0 < MP.altura(p) < MP.CLEARANCE
    assert p.pos() == (x, y)
    robot.frames(80, dt=.05)
    assert not MP.activo(p) and p.pos() == (x, y) and p.j.veh is None
    saldo = p.j.dinero
    assert not MP.repostar(p) and p.j.dinero == saldo
    p.j.objetos["bidon"] = 1
    assert MP.repostar(p) and p.j.objetos["bidon"] == 0
    assert MP.guardar(p)["combustible"] == 100
    assert not MP.repostar(p) and p.j.objetos["bidon"] == 0
    p._movilidad_personal["combustible"] = 50
    assert MP.repostar(p, tienda=True)
    assert p.j.dinero == saldo - MP.REFUEL_PRICE // 2


def test_aterrizar_en_mar_conserva_lugar_y_empieza_nado_real(robot):
    p = _partida(robot)
    _poner(p, MP.CHEAT)
    l = next(l for l in p.lugares.values() if l.tipo in ("embarcadero", "muelle")
             and l.get("a_lugar") and p.lug(l.get("a_lugar")))
    menus_lugares._zarpar(p, l, "lancha")
    v = p.j.veh
    p.salir_vehiculo(forzado=True)
    p.j.x, p.j.y = p.mundo.punto_libre(p.j.x + 70, p.j.y + 70)
    x, y = p.pos()
    assert p.mundo.tipo == "mar"
    _elevar(robot, "libre")
    assert not p.nadando and not p.buceando
    assert MP.aterrizar(p)
    robot.frames(80, dt=.05)
    assert p.mundo.tipo == "mar" and p.j.veh is None and p.nadando
    assert p.pos() == (x, y) and v in p.vehiculos and not v.muerto


@pytest.mark.parametrize("cambio", ["vehiculo", "interior", "muerte", "mapa", "red"])
def test_contexto_perdido_no_reanuda_vuelo_viejo(robot, monkeypatch, cambio):
    p = _partida(robot)
    _poner(p, MP.CHEAT)
    _elevar(robot, "libre")
    if cambio == "vehiculo":
        v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
        p._subir(v, False, callar=True)
    elif cambio == "interior":
        monkeypatch.setattr(p, "interior", object())
    elif cambio == "muerte":
        p.j.salud = 0
    elif cambio == "mapa":
        p._movilidad_personal["mapa"] = "mapa_anterior"
    else:
        monkeypatch.setattr(p.app, "enlace", object())
    assert not MP.paso(p, .05)
    assert not MP.activo(p) and MP.altura(p) == 0
    assert not MP.guardar(p)["modo"]


def test_guardado_corrupto_no_produce_altura_nan_ni_reanuda_otro_mapa(robot):
    p = _jetpack(robot)
    data = dict(modo="jetpack", fase="vuelo", alt=float("inf"), combustible=float("nan"),
                mapa=p.mundo.id, x=p.j.x, y=p.j.y)
    MP.cargar(p, data)
    assert not MP.activo(p) and MP.guardar(p)["combustible"] == 0
    data.update(alt=100, combustible=100, mapa="otro")
    MP.cargar(p, data)
    assert not MP.activo(p) and MP.altura(p) == 0


def test_guardar_sobre_edificio_recupera_el_punto_real_ligado_al_jugador(robot):
    p = _partida(robot)
    _poner(p, MP.CHEAT)
    _elevar(robot, "libre")
    punto = next((l.x + dx, l.y + dy) for l in p.mundo.lugares.values()
                 for dx in (-10, -5, 5, 10) for dy in (-10, -5, 5, 10)
                 if 0 < l.x + dx < p.mundo.ancho and 0 < l.y + dy < p.mundo.alto
                 and p.mundo.superficie(l.x + dx, l.y + dy) == "pared")
    p.j.x, p.j.y = punto
    p._movilidad_personal["alt"] = 40.0
    guardado = json.loads(json.dumps(p.a_dict()))
    p.cargar_dict(guardado)
    assert p.pos() == punto and MP.altura(p) == 40 and MP.activo(p)
    # A conflicting personal-flight point cannot override the raw actor record.
    guardado["movilidad_personal"]["x"] += 20
    p.cargar_dict(guardado)
    assert not MP.activo(p)
    assert p.pos() != (guardado["movilidad_personal"]["x"], punto[1])


def test_viaje_regional_usa_destino_real_tiempo_y_equipo_sin_vehiculo(robot):
    p = _partida(robot)
    _poner(p, MP.CHEAT)
    destino = MP.destinos_vuelo(p)[0]
    mapa_antes = p.mundo.id
    calendario = (p.dia, p.reloj)
    assert MP.vuelo_regional(p, destino["mapa"])
    assert p.mundo.id == destino["mapa"] != mapa_antes and p.j.veh is None
    assert MP.altura(p) >= MP.CLEARANCE and MP.activo(p)
    assert (p.dia, p.reloj) != calendario
    campo = p.mundo.lugares[destino["campo"]]
    assert p.pos() == p.mundo.punto_libre(campo.x, campo.y)
    assert not MP.vuelo_regional(p, "mapa_inventado")


def test_viaje_jetpack_sin_alcance_no_cobra_tiempo_ni_cambia_mapa(robot):
    p = _jetpack(robot, trucos=False)
    destino = MP.destinos_vuelo(p)[0]
    p._movilidad_personal["combustible"] = 0
    antes = (p.mundo.id, p.dia, p.reloj, p.pos())
    assert not MP.vuelo_regional(p, destino["mapa"])
    assert (p.mundo.id, p.dia, p.reloj, p.pos()) == antes
