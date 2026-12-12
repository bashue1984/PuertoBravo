"""Cuerpos nuevos, calendario e inmunidad por las rutas nativas del juego."""
import copy

import pytest

from juego import ciclo_vida as C, espiritu as E, herencia_personaje as H
from juego import proteccion_jugador as PJ
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner, _enemigo
from pruebas.test_herencia_personaje import hijo, elegir


def preparar(robot, **opciones):
    p = _partida(robot, **dict(dict(vida_realista=True, velocidad_edad=365, invulnerable=False,
                 muerte_permanente=False, brotes_ficticios=False, brotes_delictivos=False,
                 impuestos_facturas=False, atropellos_realistas=False), **opciones))
    p.app.pila[:] = [p]
    p.mision = p.trabajo = None
    p.j.puntos_busqueda = p.j.estrellas = 0
    p.personas = []
    p.t_poblar = p.t_evento = 1e9
    p.reloj = 0
    C.estado(p)
    return p


@pytest.mark.parametrize("natural", [False, True])
def test_espiritual_muere_antes_de_cien_sin_cobro_hospitalario_ni_heredero(robot, natural):
    p = preparar(robot)
    _poner(p, "envejecimiento_espiritual")
    hijo(p)
    ident = C.cuerpo(p)["id"]
    p.j.dinero, p.j.banco = 12345, 67890
    minutos = p.dia * 1440 + p.reloj
    p.j.salud = 0
    if natural:
        C.cuerpo(p).update(muerto=True, causa_muerte="enfermedad")
        C.estado(p)["muerte_pendiente"] = True
        assert H.muerte_natural(p)
    else:
        p.morir()
    assert robot.p is p and E.en_espiritu(p) and E.observador(p)
    assert C.cuerpo(p)["id"] == ident and not C.cuerpo(p)["muerto"]
    assert not C.estado(p).get("muerte_pendiente")
    assert (p.j.dinero, p.j.banco) == (12345, 67890)
    assert p.dia * 1440 + p.reloj == minutos and p.j.stats["muertes"] == 1
    assert p.app.pila[-1] is p and not p.transicion
    robot.frames(3)
    assert p.j.stats["muertes"] == 1 and E.en_espiritu(p)


@pytest.mark.parametrize("espiritual", [False, True])
def test_inmortal_adulto_congela_ambos_relojes_y_vence_al_espiritual(robot, espiritual):
    p = preparar(robot)
    _poner(p, "inmortal")
    if espiritual:
        _poner(p, "envejecimiento_espiritual")
    C.cuerpo(p)["edad_dias"] = 99 * C.ANIO
    p.mv().update(edad=99, edad_dia=p.dia)
    ident = C.cuerpo(p)["id"]
    p.pasar_horas(48)
    p.dia_vida_sigue()
    assert C.edad(p) == 99 and p.vs_edad() == 99 and not E.en_espiritu(p)
    p.j.salud = 0
    p.morir()
    assert C.cuerpo(p)["id"] == ident and p.j.salud >= 1 and p.j.stats["muertes"] == 0


def test_inmortal_menor_crece_hasta_dieciocho_sin_saltar_mas(robot):
    p = preparar(robot)
    _poner(p, "inmortal", "envejecimiento_espiritual")
    C.cuerpo(p)["edad_dias"] = 17 * C.ANIO
    p.mv().update(edad=17, edad_dia=p.dia)
    p.pasar_horas(72)
    assert C.edad(p) == p.vs_edad() == 18 and not E.en_espiritu(p)


@pytest.mark.parametrize("avance", [1, 10])
def test_calendario_espiritual_no_dana_ni_frena_y_ciudad_sigue_envejeciendo(robot, avance):
    p = preparar(robot, vida_realista=False, velocidad_edad=365 * avance)
    _poner(p, "envejecimiento_espiritual")
    C.cuerpo(p)["edad_dias"] = 99 * C.ANIO
    C.cuerpo(p)["limite_dias"] = 80 * C.ANIO
    q = Persona("civil", *p.pos(), "Vecino")
    p.personas.append(q)
    C.cuerpo(p, q)["edad_dias"] = 40 * C.ANIO
    salud = p.j.salud
    assert p.vs_factor_velocidad() == 1
    p.pasar_horas(24)
    assert C.edad(p) == 100 and E.en_espiritu(p)
    assert p.j.salud == salud and not C.cuerpo(p).get("agonia")
    assert C.edad(p, q) == 40 + avance
    p.pasar_horas(24)
    assert C.edad(p) == 100 and C.edad(p, q) == 40 + 2 * avance


def test_apagar_espiritual_reanuda_vejez_nativa(robot):
    p = preparar(robot)
    _poner(p, "envejecimiento_espiritual")
    c = C.cuerpo(p)
    c["edad_dias"], c["limite_dias"] = 90 * C.ANIO, 85 * C.ANIO
    p.pasar_horas(24)
    assert not c.get("agonia") and not E.en_espiritu(p)
    p.truco_alternar("envejecimiento_espiritual")
    p.dia += 1
    C.dia(p)
    assert c["agonia"]["causa"] == "vejez"


def test_envejecimiento_instantaneo_asciende_jugador_y_no_salva_npc(robot):
    p = preparar(robot)
    _poner(p, "envejecimiento_espiritual", "envejecimiento_instantaneo")
    q = Persona("civil", *p.pos(), "Mortal")
    p.personas.append(q)
    C.cuerpo(p, q)
    p.pasar_horas(1)
    assert E.en_espiritu(p) and C.edad(p) == 100
    assert q.muerto and C.cuerpo(p, q)["muerto"]
    assert not C.estado(p).get("muerte_pendiente")


def test_hospital_con_edad_instantanea_despierta_dieciocho_sin_cadena_de_muertes(robot):
    p = preparar(robot)
    _poner(p, "envejecimiento_instantaneo")
    C.cuerpo(p)["edad_dias"] = 80 * C.ANIO
    p.j.salud = 0
    p.morir()
    robot.saltar_dialogos()
    assert robot.p is p and C.edad(p) == 18 and p.vs_edad() == 18
    assert p.j.stats["muertes"] == 1 and not C.estado(p).get("muerte_pendiente")
    assert not C.cuerpo(p).get("agonia") and not p.transicion


@pytest.mark.parametrize("poderes", [False, True])
def test_espiritu_es_intangible_y_no_toma_dano_ni_arresto(robot, poderes):
    p = preparar(robot)
    p.sis.espiritu.desbloquear_1929()
    assert p.sis.espiritu.entrar()
    if poderes:
        _poner(p, "espiritu_poderes")
    ident, salud = C.cuerpo(p)["id"], p.j.salud
    assert PJ.sin_dano(p)
    p.danar_jugador(1e8, p.pos())
    assert p.j.salud == salud
    p.j.salud = 0
    p.morir()
    assert p.j.salud >= 1 and C.cuerpo(p)["id"] == ident and E.en_espiritu(p)
    assert p.j.stats["muertes"] == 0
    q = _enemigo(p, p.j.x + .1, p.j.y, 80)
    q.arma, q.t_disparo = "punos", 0
    anterior = q.x, q.y, q.salud, q.t_disparo
    p.actualizar_personas(.1, entorno=False)
    assert (q.x, q.y, q.salud, q.t_disparo) == anterior
    p.j.puntos_busqueda = 20
    p.actualizar_policia(20)
    assert p.j.estrellas == 0 and not p.transicion


def test_heredero_no_recibe_cuerpo_espiritual_de_otro_y_conserva_conocimiento(robot):
    p = preparar(robot)
    p.sis.espiritu.desbloquear_1929()
    assert p.sis.espiritu.entrar()
    assert p.sis.espiritu.reencarnar()
    _poner(p, "envejecimiento_espiritual")
    p.truco_alternar("envejecimiento_espiritual")
    hijo(p)
    alma = copy.deepcopy(p.j.comunidad.alma)
    p.j.salud = 0
    p.morir()
    elegir(robot, "Continuar como Elena")
    robot.saltar_dialogos()
    assert not E.en_espiritu(p) and p.j.comunidad.alma["revelada"]
    assert p.j.comunidad.alma["id"] == alma["id"]
    assert p.j.comunidad.alma["reencarnaciones"] == alma["reencarnaciones"]
