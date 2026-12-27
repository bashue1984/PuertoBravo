"""Los receptores avanzan la recogida del mapa sin convertir al oyente en el autor."""
import pygame
import pytest

from juego import botin_caidos, emisiones_alienigenas, menus_vida_prot, sistemas
from juego import placas_recuperadas as placas, retransmisiones as R
from juego.entidades import Objeto
from pruebas.test_182_trucos import _poner, _enemigo
from pruebas.test_conducta_placas import agente
from pruebas.test_emisoras_locales import base, elegir, escuchar


def _interior(robot):
    p = base(robot)
    p.cfg["permitir_trucos"] = True
    p.cfg["sin_policia"] = False
    p.cfg["placa_policia"] = "normal"
    _poner(p, "recoger_todo", "directos_portatiles")
    p.objetos = []
    p.t_policia = 1e9
    casa = p.lugares["casa_abuela"]
    p.teletransportar(casa.x, casa.y)
    p.entrar_interior(casa)
    interior = sistemas.Interior(p, casa, {})
    p.app.abrir(interior)
    return p, interior


def _sintonizar(robot, p, interior, equipo, medio):
    if equipo == "salon":
        menus_vida_prot.salon(p, interior)
        elegir(robot, medio + " Aurora")
        assert isinstance(p.app.pila[-1], emisiones_alienigenas.Receptor)
    elif equipo == "movil":
        R.menu(p)
        elegir(robot, medio + " en directo en el móvil")
        assert isinstance(p.app.pila[-1], R.Directo)
    else:
        p.j.objetos["walkman"] = 1
        p.j.objetos[R.TELEVISOR] = 1
        escuchar(robot, p, equipo, medio)
    return p.app.pila[-1]


@pytest.mark.parametrize("equipo,medio", [
    ("movil", "Radio"), ("movil", "Televisión"),
    ("radio", "Radio"), ("televisor", "Televisión"),
    ("salon", "Radio"), ("salon", "Televisión")])
def test_recogida_de_baja_ajena_mientras_escuchas_en_casa(robot, monkeypatch, equipo, medio):
    p, interior = _interior(robot)
    pantalla = _sintonizar(robot, p, interior, equipo, medio)
    saldo, xy = p.j.dinero, p.pos()
    victima = _enemigo(p, 1500, 1200, salud=1, tipo="policia")
    autor = _enemigo(p, 1502, 1200)
    def sin_delito(*args, **kwargs):
        pytest.fail("La recogida o la escucha no son delitos del jugador")

    monkeypatch.setattr(p, "delito", sin_delito)
    with monkeypatch.context() as caida:
        caida.setattr(botin_caidos.random, "random", lambda: 0.)
        p.herir_por_otro(victima, 2, autor)
    assert victima.muerto and not victima._causa_baja_jugador
    p.personas.remove(autor)
    objetos = list(p.objetos)
    dinero = sum(o.valor for o in objetos if o.tipo == "dinero")
    assert dinero > 0 and any(o.tipo == "placa_policia" for o in objetos)
    p.tr_t_recoger = 0.
    robot.frames(2)
    assert p.app.pila[-1] is pantalla and p.pos() == xy
    assert p.j.dinero == saldo + dinero and not any(o in p.objetos for o in objetos)
    pl = p.sup()["placa"]
    assert placas.encontrada(pl) and pl["cantidad"] == 1
    pl["descubre"] = 0
    p._sup_placa(.1)
    assert not p.sup_caza_activa() and not p.j.stats.get("placas_robadas")
    assert not p.j.estrellas and p.j.puntos_busqueda <= 0
    robot.tecla(pygame.K_ESCAPE)
    while p.app.pila[-1] is not p:
        p.app.cerrar(p.app.pila[-1])
    p.salir_interior(silencio=True)
    q = agente(p)
    assert placas.entregar(p, q, pl) and not placas.entregar(p, q, pl)
    assert p.j.stats["placas_devueltas"] == 1 and p.j.stats["confianza_policia"] == 1


def test_excluir_placas_en_directo_sin_perdonar_delitos_previos(robot):
    p, interior = _interior(robot)
    _poner(p, "excluir_placas", "velocidad_mundo")
    p.tru()["velocidad"] = 0
    _sintonizar(robot, p, interior, "movil", "Radio")
    placa = Objeto("placa_policia", "Placa", 1500, 1200)
    placa.tag = {"agente": "Agente", "g": "h", "culpa": False}
    dinero = Objeto("dinero", "Billetes", 1500, 1200)
    dinero.valor = 42
    p.objetos.extend((dinero, placa))
    p.j.puntos_busqueda = 80
    previos = p.j.estrellas, p.j.puntos_busqueda
    saldo = p.j.dinero
    robot.frames(2)
    assert p.j.dinero == saldo + 42 and placa in p.objetos
    assert not p.sup_tiene_placa() and previos == (p.j.estrellas, p.j.puntos_busqueda)
