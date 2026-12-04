"""Arma arrojada única, recuperación real y alcance de Q con altura física."""
import copy

import pygame
import pytest

from juego import trucos_armas as A, trucos_mundo as TM
from juego.entidades import Vehiculo
from pruebas.test_182_trucos import _partida, _poner, _enemigo


def _arma(p, ident):
    p.dar_arma(ident, 100)
    p.j.arma = ident
    p.j.t_ataque = 0
    return p.armas_d[ident]


def _terminar(p, limite=1000):
    for _ in range(limite):
        p.actualizar_combate(.05)
        if not p.explosiones and not any(f["estado"] == "vuelo" for f in p.tru().get("arrojadas", [])):
            return
    pytest.fail("El proyectil no llegó dentro de su tiempo físico calculado")


@pytest.mark.parametrize("vehiculo", [False, True])
def test_arrojada_sale_una_vez_dana_al_llegar_y_recupera_ficha_exacta(robot, monkeypatch, vehiculo):
    p = _partida(robot)
    _poner(p, "armas_arrojadizas")
    x, y = p.pos()
    if vehiculo:
        v = Vehiculo(p.modelos["utilitario"], x, y, 0, "aparcado")
        p.vehiculos.append(v)
        p._subir(v, False)
    _arma(p, "navaja")
    p.j.armas["navaja"]["marca_prueba"] = {"nombre": "conservada", "estado": 7}
    antes = copy.deepcopy(p.j.armas["navaja"])
    q = _enemigo(p, x + 6, y, 1000)
    p.objetivo = q
    dinero = p.j.dinero
    monkeypatch.setattr(A.random, "random", lambda: 0.0)
    p.atacar()
    assert "navaja" not in p.j.armas and p.j.arma == "navaja" and q.salud == 1000
    assert len(p.tru()["arrojadas"]) == 1 and A.pendiente(p)
    p.j.t_ataque = 0
    p.atacar()
    assert len(p.tru()["arrojadas"]) == 1 and q.salud == 1000
    _terminar(p)
    assert q.salud < 1000
    objetos = [o for o in p.objetos if getattr(o, "_tr_arrojada", None)]
    assert len(objetos) == 1
    o = objetos[0]
    p.recoger(o)
    assert p.j.armas["navaja"] == antes and not p.tru()["arrojadas"] and p.j.dinero == dinero
    p.recoger(o)
    assert p.j.armas["navaja"] == antes and p.j.dinero == dinero


def test_arrojada_fallo_y_blanco_que_se_mueve_dejan_arma_recuperable(robot, monkeypatch):
    p = _partida(robot)
    _poner(p, "armas_arrojadizas")
    _arma(p, "bate")
    x, y = p.pos()
    q = _enemigo(p, x + 10, y, 1000)
    p.objetivo = q
    monkeypatch.setattr(A.random, "random", lambda: 0.0)
    p.atacar()
    q.x += 20
    _terminar(p)
    assert q.salud == 1000
    o = next(o for o in p.objetos if getattr(o, "_tr_arrojada", None))
    assert abs(o.x - (x + 10)) < .01
    p.recoger(o)
    assert "bate" in p.j.armas


def test_arrojada_apagada_punos_y_red_no_crean_objetos(robot):
    p = _partida(robot)
    _arma(p, "navaja")
    p.atacar()
    assert "navaja" in p.j.armas and not p.tru().get("arrojadas")
    _poner(p, "armas_arrojadizas")
    _arma(p, "punos")
    p.atacar()
    assert "punos" in p.j.armas and not p.tru().get("arrojadas")
    _arma(p, "navaja")
    p.app.enlace = object()
    assert not A.lanzar(p, p.arma()) and "navaja" in p.j.armas
    p.app.enlace = None


def test_arrojada_recoger_todo_desde_aire_lejos_y_mundo_parado(robot, monkeypatch):
    p = _partida(robot)
    _poner(p, "armas_arrojadizas", "alcance_mapa", "velocidad_mundo", "recoger_todo")
    p.tru()["velocidad"] = 0
    x, y = p.pos()
    v = Vehiculo(p.modelos["helicoptero"], x, y, 0, "aparcado")
    p.vehiculos.append(v)
    p._subir(v, False)
    v.fase, v.alt = "vuelo", 80
    _arma(p, "navaja")
    q = _enemigo(p, x + 350, y, 1000)
    p.objetivo = q
    monkeypatch.setattr(A.random, "random", lambda: 0.0)
    p.atacar()
    _terminar(p)
    assert q.salud < 1000 and "navaja" not in p.j.armas
    assert p.objetivo is q and p.j.veh is v
    TM._recoger(p)
    assert "navaja" in p.j.armas and not p.tru()["arrojadas"] and p.j.veh is v


def test_arrojada_guardar_en_vuelo_cargar_y_cambiar_mapa_no_duplica(robot):
    p = _partida(robot)
    _poner(p, "armas_arrojadizas")
    _arma(p, "navaja")
    antes = copy.deepcopy(p.j.armas["navaja"])
    p.atacar()
    p.actualizar_combate(.05)
    guardado = copy.deepcopy(p.a_dict())
    assert guardado["jugador"]["trucos"]["arrojadas"][0]["estado"] == "vuelo"
    robot.app.empezar_partida(guardado)
    p = robot.p
    assert "navaja" not in p.j.armas and A.pendiente(p, "navaja")
    mid = p.mundo.id
    otro = next(m for m in p.mapas.values() if m.id != mid and m.tipo == "ciudad")
    vuelo = copy.deepcopy(p.tru()["arrojadas"])
    p.cambiar_mapa(otro.id, *otro.punto_libre(7, 7))
    p.actualizar_combate(5)
    assert p.tru()["arrojadas"] == vuelo
    p.cambiar_mapa(mid, *p.mapas[mid].punto_libre(7, 7))
    _terminar(p)
    obj = [o for o in p.objetos if getattr(o, "_tr_arrojada", None)]
    assert len(obj) == 1
    p.recoger(obj[0])
    assert p.j.armas["navaja"] == antes and not p.tru()["arrojadas"]


def test_arrojada_apagar_no_regala_otro_arma_y_compra_posterior_no_pisa_ficha(robot):
    p = _partida(robot)
    _poner(p, "armas_arrojadizas")
    _arma(p, "navaja")
    p.j.armas["navaja"]["marca_prueba"] = "original"
    p.atacar()
    p.truco_alternar("armas_arrojadizas")
    p.j.t_ataque = 0
    p.atacar()
    assert len(p.tru()["arrojadas"]) == 1 and "navaja" not in p.j.armas
    _terminar(p)
    p.dar_arma("navaja")
    comprado = copy.deepcopy(p.j.armas["navaja"])
    o = next(o for o in p.objetos if getattr(o, "_tr_arrojada", None))
    p.recoger(o)
    assert o in p.objetos and p.j.armas["navaja"] == comprado
    del p.j.armas["navaja"]
    p.recoger(o)
    assert p.j.armas["navaja"]["marca_prueba"] == "original"


@pytest.mark.parametrize("arma", ["pistola", "navaja"])
def test_alcance_q_lejano_conservado_dano_y_precision_normal(robot, monkeypatch, arma):
    p = _partida(robot, dificultad="normal", punteria="completa")
    _poner(p, "alcance_mapa")
    _arma(p, arma)
    x, y = p.pos()
    q = _enemigo(p, x + 400, y, 1000)
    assert q in p._objetivos()
    assert p.fijar() is q
    p.actualizar_combate(.05)
    assert p.objetivo is q
    monkeypatch.setattr(A.random, "random", lambda: 1.0)
    p.atacar()
    # Una tirada fallida sigue fallando: el alcance no es puntería perfecta.
    assert q.salud == 1000
    monkeypatch.setattr(A.random, "random", lambda: 0.0)
    p.j.t_ataque = 0
    p.atacar()
    assert q.salud < 1000


def test_alcance_no_cambia_objetivo_ausente_ni_al_morir_y_apagado_es_normal(robot, monkeypatch):
    p = _partida(robot, punteria="completa")
    _poner(p, "alcance_mapa")
    _arma(p, "pistola")
    x, y = p.pos()
    q = _enemigo(p, x + 400, y, 1)
    cerca = _enemigo(p, x + 2, y, 1000)
    p.objetivo = q
    monkeypatch.setattr(A.random, "random", lambda: 0.0)
    p.atacar()
    assert q.muerto and p.objetivo is None and cerca.salud == 1000
    p.j.t_ataque = 0
    p.atacar()
    assert cerca.salud == 1000
    q = _enemigo(p, x + 400, y, 1000)
    p.objetivo = q
    p.truco_alternar("alcance_mapa")
    p.actualizar_combate(.05)
    assert p.objetivo is None


@pytest.mark.parametrize("arma", ["granada", "molotov"])
def test_alcance_explosivo_llega_a_altura_real_y_dana_solo_radio_horizontal(robot, monkeypatch, arma):
    p = _partida(robot)
    _poner(p, "alcance_mapa")
    _arma(p, arma)
    x, y = p.pos()
    v = Vehiculo(p.modelos["helicoptero"], x + 330, y, 0, "enemigos")
    v.hostil, v.fase, v.alt, v.salud = True, "vuelo", 90, 1000
    p.vehiculos.append(v)
    suelo = _enemigo(p, v.x, v.y, 1000)
    lejos = _enemigo(p, v.x + 30, v.y, 1000)
    p.objetivo = v
    monkeypatch.setattr(A.random, "random", lambda: 0.0)
    p.atacar()
    assert v.salud == 1000 and len(p.explosiones) == 1
    _terminar(p)
    assert v.salud < 1000 and suelo.salud < 1000 and lejos.salud == 1000
    despues = v.salud, suelo.salud, lejos.salud
    assert not p.explosiones
    p.actualizar_combate(.1)
    assert (v.salud, suelo.salud, lejos.salud) == despues


def test_alcance_llama_aeronave_y_extintor_sin_dano(robot, monkeypatch):
    p = _partida(robot)
    _poner(p, "alcance_mapa", "armas_incendio")
    x, y = p.pos()
    v = Vehiculo(p.modelos["helicoptero"], x + 350, y, 0, "enemigos")
    v.hostil, v.fase, v.alt, v.salud = True, "vuelo", 70, 1000
    p.vehiculos.append(v)
    suelo = _enemigo(p, v.x, v.y, 1000)
    lejos = _enemigo(p, v.x + 30, v.y, 1000)
    p.objetivo = v
    _arma(p, "lanzallamas")
    monkeypatch.setattr(A.random, "random", lambda: 1.0)
    p.atacar()
    assert v.salud < 1000 and suelo.salud < 1000 and lejos.salud == 1000
    antes = v.salud, suelo.salud, lejos.salud
    _arma(p, "extintor")
    p.atacar()
    assert (v.salud, suelo.salud, lejos.salud) == antes


def test_alcance_diferencia_de_altura_misma_altura_y_red(robot):
    p = _partida(robot, vuelo_real=True)
    p.app.vuelo_en_pruebas = True
    _poner(p, "alcance_mapa")
    x, y = p.pos()
    propio = Vehiculo(p.modelos["helicoptero"], x, y, 0, "aparcado")
    otro = Vehiculo(p.modelos["helicoptero"], x + 3, y, 0, "enemigos")
    p.vehiculos.extend([propio, otro])
    p._subir(propio, False)
    propio.fase, propio.alt, otro.fase, otro.alt = "vuelo", 90, "vuelo", 90
    assert p.dist_tiro(otro, x, y) == pytest.approx(3)
    assert A.distancia(p, otro) == pytest.approx(3)
    otro.alt = 0
    assert p.dist_tiro(otro, x, y) > 90
    p.objetivo = otro
    assert A.fijado(p)
    p.app.enlace = object()
    assert not A.fijado(p)
    p.app.enlace = None
    p.cfg["vuelo_real"] = False
    # Cambiar los mandos no teletransporta el aparato de 90 a 35 metros.
    assert A.posicion(p)[2] == p.vuelo_alt() == propio.alt == 90.0
    distancia_suelo = (3 ** 2 + 90 ** 2) ** .5
    assert A.distancia(p, otro) == pytest.approx(distancia_suelo)
    assert p.dist_tiro(otro, *p.pos()) == pytest.approx(distancia_suelo)
    otro.alt = 90.0
    assert A.distancia(p, otro) == pytest.approx(3)
    assert p.dist_tiro(otro, *p.pos()) == pytest.approx(3)
    # Un nuevo despegue sencillo sí establece su altura normal de 35 metros.
    propio.fase, propio.alt, propio.vel = "tierra", 0.0, 0.0
    propio.motor_apagado, propio.arranque_hasta = False, None
    otro.ia = None  # el blanco geométrico no se desplaza durante este fotograma
    assert A.posicion(p)[2] == p.vuelo_alt() == 0.0
    robot.tecla(pygame.K_d)
    assert propio.fase == "despegue" and A.posicion(p)[2] == 0.0
    robot.frames(1)
    assert propio.fase == "vuelo" and A.posicion(p)[2] == p.vuelo_alt() == propio.alt == 35.0
    otro.alt = 35.0
    assert A.distancia(p, otro) == pytest.approx(3)
    assert p.dist_tiro(otro, *p.pos()) == pytest.approx(3)
    otro.alt = 0.0
    distancia_suelo = (3 ** 2 + 35 ** 2) ** .5
    assert A.distancia(p, otro) == pytest.approx(distancia_suelo)
    assert p.dist_tiro(otro, *p.pos()) == pytest.approx(distancia_suelo)
