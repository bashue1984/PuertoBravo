"""El alcance capturado elimina altura, no radio ni autoría, de áreas locales."""
import json

import pygame
import pytest

from juego import equipo_especial as E, trucos_armas as A, trucos as T
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner


def _preparar(robot, alcance):
    p = _partida(robot, vuelo_real=True, invulnerable=True, bomberos_acuden=False)
    p.app.vuelo_en_pruebas = True
    if alcance:
        _poner(p, "alcance_mapa")
    x, y = p.pos()
    p.j.x, p.j.y = x + 100, y + 100
    return p, x, y


def _actor(p, x, y, z=0):
    q = Persona("enemigo", x, y, "Objetivo de prueba")
    q.alt, q.salud = z, 1000.
    q.hostil, q.agresor = True, True
    p.personas.append(q)
    return q


@pytest.mark.parametrize("alcance", [False, True])
def test_proyectil_nativo_captura_opcion_y_estalla_una_vez_con_radio_horizontal(robot, alcance):
    p, x, y = _preparar(robot, alcance)
    q = _actor(p, x, y, 50)
    suelo, lejano = _actor(p, x, y), _actor(p, x + 30, y)
    p.j.x, p.j.y = x, y - 4
    p.dar_arma("granada", 3)
    p.j.arma, p.objetivo = "granada", q
    municion = sum(p.j.armas["granada"][k] for k in ("cargador", "reserva"))
    p.atacar()
    assert len(p.explosiones) == 1
    e = p.explosiones[0]
    assert e["tr_alcance"] is alcance and e["z"] == 50
    assert sum(p.j.armas["granada"][k] for k in ("cargador", "reserva")) == municion - 1
    p.truco_alternar("alcance_mapa")
    p.actualizar_combate(e["t"] + .01)
    assert not p.explosiones and q.salud < 1000
    assert (suelo.salud < 1000) is alcance
    assert lejano.salud == 1000
    despues = q.salud, suelo.salud, lejano.salud
    p.actualizar_combate(.1)
    assert (q.salud, suelo.salud, lejano.salud) == despues


@pytest.mark.parametrize("alcance", [False, True])
@pytest.mark.parametrize("tipo,campo", [("aturdidora", "aturdido"), ("somnifero", "dormido"), ("chaff", "chaff")])
def test_equipo_respeta_radio_capturado_y_nunca_lo_concede_al_autor_npc(robot, alcance, tipo, campo):
    p, x, y = _preparar(robot, alcance)
    q = _actor(p, x, y)
    lejano = _actor(p, x + 20, y)
    v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    lejos = p.crear_vehiculo("sedan", x + 20, y, 0, "aparcado")
    e = dict(arma="especial_" + tipo, x=x, y=y, z=50, radio=8, dano=0,
             jugador=True, tr_alcance=alcance)
    p.truco_alternar("alcance_mapa")
    p._estallar(e)
    objetivo = v if tipo == "chaff" else q
    distante = lejos if tipo == "chaff" else lejano
    assert bool(E.estado(objetivo).get(campo)) is alcance
    assert not E.estado(distante).get(campo)
    assert q.salud == lejano.salud == 1000
    E.estado(objetivo).pop(campo, None)
    p._estallar(dict(e, jugador=False, tr_alcance=True))
    assert not E.estado(objetivo).get(campo)


@pytest.mark.parametrize("alcance", [False, True])
def test_humo_y_gas_guardados_conservan_altura_y_dano_finito(robot, alcance):
    p, x, y = _preparar(robot, alcance)
    q = _actor(p, x, y)
    origen, destino = _actor(p, x - 10, y), _actor(p, x + 10, y)
    for tipo in ("humo", "gas_indoloro"):
        p._estallar(dict(arma="especial_" + tipo, x=x, y=y, z=50, radio=8, dano=0,
                        jugador=True, tr_alcance=alcance))
    assert E.vision(p, origen, destino) is not alcance
    assert q.salud == pytest.approx(1000 - (1.2 if alcance else 0))
    guardado = json.loads(json.dumps(E.guardar(p)))
    assert all(f["tr_alcance"] is alcance for filas in guardado.values() for f in filas)
    p.truco_alternar("alcance_mapa")
    E.cargar(p, guardado)
    assert E.vision(p, origen, destino) is not alcance
    E.paso(p, .5)
    assert q.salud == pytest.approx(1000 - (7.2 if alcance else 0))
    assert origen.salud == destino.salud == 1000
    E.cargar(p, {m: [dict(f, jugador=False, tr_alcance=True) for f in fs] for m, fs in guardado.items()})
    assert E.vision(p, origen, destino)
    antes = q.salud
    E.paso(p, .5)
    assert q.salud == antes


@pytest.mark.parametrize("alcance", [False, True])
def test_muerte_vehiculo_convencional_conserva_causa_hasta_explosion_real(robot, monkeypatch, alcance):
    p, x, y = _preparar(robot, alcance)
    v = p.crear_vehiculo("helicoptero", x, y, 0, "aparcado")
    v.alt, v.fase = 50., "vuelo"
    q, lejos = _actor(p, x, y), _actor(p, x + 20, y)
    sonidos = []
    sonar = p.son
    def sonido(nombre, *args, **kwargs):
        if nombre == "explosion":
            sonidos.append(nombre)
        return sonar(nombre, *args, **kwargs)
    monkeypatch.setattr(p, "son", sonido)
    p.danar_vehiculo(v, v.salud + 10, arma_jugador=True)
    assert v._tr_alcance_area is alcance and v.ardiendo > 0
    p.truco_alternar("alcance_mapa")
    for _ in range(100):
        p.actualizar_vehiculos(.05)
    assert v.muerto and sonidos == ["explosion"]
    assert q.salud == (700 if alcance else 1000)
    assert lejos.salud == 1000
    p.actualizar_vehiculos(.1)
    assert sonidos == ["explosion"] and q.salud == (700 if alcance else 1000)
    assert not hasattr(p, "_tr_area_contexto") and not hasattr(p, "_tr_area_vehiculo")


def test_reparar_y_golpe_npc_fatal_no_reutilizan_alcance_del_jugador(robot):
    p, x, y = _preparar(robot, True)
    v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    p.danar_vehiculo(v, v.salud + 1, arma_jugador=True)
    assert v._tr_alcance_area
    T.reparar(v)
    assert not hasattr(v, "_tr_alcance_area")
    p.danar_vehiculo(v, 1, arma_jugador=True)
    assert not hasattr(v, "_tr_alcance_area")
    p.danar_vehiculo(v, v.salud + 1, responsable=False)
    assert v._tr_alcance_area is False and v._rn_causa_jugador is False


def test_contexto_de_area_restaurado_y_red_nunca_ignora_altura(robot, monkeypatch):
    p, x, y = _preparar(robot, True)
    origen, destino = (x, y, 50), (x + 3, y + 4, 0)
    assert A.distancia_area(p, origen, destino, jugador=True) == 5
    assert A.distancia_area(p, origen, destino, jugador=False) > 50
    assert A.con_area(p, True, False, A.alcance_impacto, p, True) is False
    assert not hasattr(p, "_tr_area_contexto")
    monkeypatch.setattr(p.app, "enlace", object())
    assert not A.altura_libre(p, jugador=True, alcance=True)
    assert A.distancia_area(p, origen, destino, jugador=True, alcance=True) > 50


@pytest.mark.parametrize("alcance", [False, True])
def test_reflejar_equipo_roba_primero_y_captura_una_sola_area_del_jugador(robot, alcance):
    p, x, y = _preparar(robot, alcance)
    p.j.x, p.j.y = x - 3, y
    q = _actor(p, x, y)
    q.arma, q.activo, q.estado = "especial_aturdidora", True, "ataca"
    q.tr_bolsillo = {"dinero": 17, "objetos": [], "municion": 2}
    alto = _actor(p, x, y, 50)
    _poner(p, "devolver_disparos")
    assert E.turno_npc(p, q, .1)
    assert getattr(q, "tr_robo_tomado", False) and q.arma is None
    assert len(p.explosiones) == 1
    e = p.explosiones[0]
    assert e["jugador"] is True and e["tr_alcance"] is alcance
    p.truco_alternar("alcance_mapa")
    p.actualizar_combate(e["t"] + .01)
    assert not p.explosiones and E.incapacitado(p, q)
    assert E.incapacitado(p, alto) is alcance


@pytest.mark.parametrize("alcance", [False, True])
def test_caida_policial_real_propaga_modo_capturado_a_otra_aeronave(robot, alcance):
    p, x, y = _preparar(robot, alcance)
    p._heli_llega()
    v = p.heli["veh"]
    v.x, v.y = x, y
    segundo = p.crear_vehiculo("helicoptero", x, y, 0, "aparcado")
    segundo.alt, segundo.fase, segundo.salud = 80., "vuelo", 1.
    p.danar_vehiculo(v, v.salud + 100, arma_jugador=True)
    assert p.heli["estado"] == "cae" and v._tr_alcance_area is alcance
    p.truco_alternar("alcance_mapa")
    p._helicoptero(2.3)
    assert p.heli is None
    if alcance:
        assert segundo.ardiendo > 0 and segundo._tr_alcance_area is True
        assert segundo._rn_causa_jugador is True
        q = _actor(p, x, y)
        for _ in range(100):
            p.actualizar_vehiculos(.05)
        assert segundo.muerto and q.salud == 700
    else:
        assert segundo.salud == 1 and segundo.ardiendo < 0 and not segundo.muerto


@pytest.mark.parametrize("alcance", [False, True])
def test_contacto_sigue_siendo_fisico_y_area_respeta_tripulacion_exacta(robot, alcance):
    from juego import trucos_contacto as C
    p, x, y = _preparar(robot, alcance)
    p.j.x, p.j.y = x, y
    _poner(p, "detonar_vehiculo_al_tocar", "choque_explosivo")
    alto = p.crear_vehiculo("helicoptero", x, y, 0, "aparcado")
    alto.alt, alto.fase = 50., "vuelo"
    evento = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, repeat=False)
    assert not C.espacio(p, evento) and not alto.muerto
    propio = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    p._subir(propio, False)
    aliado = Persona("aliado", x, y, "Copiloto real")
    propio.pasajeros = [aliado]
    p.personas.append(aliado)
    victima = _actor(p, x, y, 50)
    ajeno = p.crear_vehiculo("sedan", x, y + 2, 0, "aparcado")
    propio.vel, propio.rumbo, propio.t_choque = 10., 0., p.t - 1
    antes = p.j.salud, propio.salud, aliado.salud
    assert C.choque(p, propio) and ajeno.muerto
    assert (p.j.salud, propio.salud, aliado.salud) == antes
    assert not propio.muerto and not aliado.muerto
    assert victima.salud == (700 if alcance else 1000)
    assert ajeno._tr_alcance_area is alcance


@pytest.mark.parametrize("alcance", [False, True])
def test_control_policial_area_alta_sin_inventar_contacto(robot, alcance):
    from juego import trucos_obstaculos as O
    from pruebas.test_cheats_obstaculos import _calle, _control
    p, _, _ = _preparar(robot, alcance)
    x, y = _calle(p)
    _poner(p, "detonar_vehiculo_al_tocar")
    c = _control(p, x, y)
    q = _actor(p, x, y, 50)
    lejos = _actor(p, x + 40, y, 50)
    salud = p.j.salud
    assert O.espacio(p)
    assert c["roto"] and p.j.salud == salud
    assert (q.salud < 1000) is alcance and lejos.salud == 1000
    antes = q.salud
    assert not O.espacio(p) and q.salud == antes
