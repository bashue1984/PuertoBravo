"""Mando corporal real: entradas, munición finita y exclusión de la IA anterior."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, control_actor as A, inventario_npc as I
from juego import posesion_estado as PE, espiritu_estado as E, movimiento_modos as MM
from juego import mochila, equipo_especial as EQ
from juego.entidades import Persona
from juego.menus import Menu
from pruebas.test_171_calle import _al_descubierto
from pruebas.test_182_trucos import _poner
from pruebas.test_espiritu_acciones import preparar


def _persona(p, tipo, x, y, nombre):
    q = Persona(tipo, x, y, nombre)
    q.estado, q.arma, q.salud = "quieto", "pistola", 1000.
    q.hostil = tipo == "enemigo"
    q.mapa = p.mundo.id
    p.personas.append(q)
    C.cuerpo(p, q)["edad_dias"] = 30 * C.ANIO
    return q


def _preparar(robot, tipo="civil"):
    p = preparar(robot, poderes=True)
    _al_descubierto(p)
    p.cfg["movimiento"] = "brujula"
    p.cfg["invulnerable"] = True
    q = _persona(p, tipo, p.j.x + 3., p.j.y, "Cuerpo canónico")
    assert not p.sis.posesion.motivo(q)
    return p, q


def _recursos(p):
    progreso = {k: v for k, v in p.j.stats.items() if k != "tiempo"}
    return copy.deepcopy((p.j.salud, p.j.armas, p.j.objetos, p.j.dinero, p.j.banco,
                          p.j.foco, progreso, p.j.trucos))


def _pulsar(p, k, repeat=False):
    p.app.evento_tecla(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="", repeat=repeat))


@pytest.mark.parametrize("tipo", ["civil", "policia", "enemigo"])
def test_entrada_nativa_mueve_solo_actor_canonico_y_corre_con_aliento_finito(robot, tipo):
    p, q = _preparar(robot, tipo)
    _poner(p, "pasos_manuales_libres")
    fuente, recursos = (p.j.x, p.j.y, p.j.rumbo), _recursos(p)
    assert p.sis.posesion.entrar(q)
    assert PE.actor(p) is q and q in p.personas and E.en_espiritu(p)
    assert MM.dueno(p)[0] is q and MM.dueno(p)[1] is None
    origen = q.x, q.y
    aliento, tiempo = A.estado(q)["aliento"], p.j.stats["tiempo"]
    _pulsar(p, pygame.K_LSHIFT)
    _pulsar(p, pygame.K_UP)
    robot.frames(5, dt=.05)
    assert q.y > origen[1] and q.x == pytest.approx(origen[0])
    assert (p.j.x, p.j.y, p.j.rumbo) == fuente
    assert p.pos() == (q.x, q.y) and p.sis.posesion.actor() is q
    assert 0 < A.estado(q)["aliento"] < aliento
    assert p.j.stats["tiempo"] == pytest.approx(tiempo + 5 * .05)
    assert _recursos(p) == recursos
    assert not p.truco("pasos_manuales_libres")
    assert "pasos_manuales_libres" in p.j.trucos["activos"]


def test_disparo_nativo_gasta_solo_municion_del_host_y_no_rellena_al_reentrar(robot, monkeypatch):
    p, q = _preparar(robot)
    _poner(p, "municion_infinita", "espiritu_letal")
    p.j.arma = "pistola"
    p.j.armas["pistola"] = {"cargador": 120, "reserva": 900}
    objetivo = _persona(p, "civil", q.x + 5., q.y, "Blanco separado")
    assert p._linea_libre(q.x, q.y, objetivo.x, objetivo.y)
    assert p.sis.posesion.entrar(q)
    bolsillo = I.preparar(p, q)
    bolsillo["municion"] = 1
    p.objetivo = objetivo
    recursos = _recursos(p)
    monkeypatch.setattr(A.random, "random", lambda: 0.)
    assert p.atacar()
    assert bolsillo["municion"] == 0
    assert 0 < objetivo.salud < 1000. and not objetivo.muerto
    assert _recursos(p) == recursos
    salud = objetivo.salud
    assert not p.atacar()  # La cadencia del cuerpo también es finita.
    for _ in range(100):
        p.sis.posesion.mover(.05)
    assert not p.atacar()  # El arma vacía no obtiene munición de los trucos del alma.
    assert I.arma(p, q)["id"] == "pistola"
    assert objetivo.salud == salud and bolsillo["municion"] == 0
    assert _recursos(p) == recursos
    assert p.sis.posesion.liberar()
    assert p.sis.posesion.entrar(q)
    assert I.preparar(p, q) is bolsillo and bolsillo["municion"] == 0
    assert I.arma(p, q)["id"] == "punos"


def test_ia_nativa_no_mueve_ni_dispara_el_actor_controlado(robot, monkeypatch):
    p, q = _preparar(robot, "enemigo")
    assert p.sis.posesion.entrar(q)
    objetivo = _persona(p, "civil", q.x + 2., q.y, "No es una orden de atacar")
    q.estado, q.hostil = "ataca", True
    p.objetivo = objetivo
    bolsillo = I.preparar(p, q)
    bolsillo["municion"] = 3
    fuente, punto, salud = _recursos(p), (q.x, q.y), objetivo.salud
    monkeypatch.setattr(A.random, "random", lambda: 0.)
    for _ in range(6):
        p.actualizar_personas(.05, entorno=False)
    assert (q.x, q.y) == punto and bolsillo["municion"] == 3
    assert objetivo.salud == salud and _recursos(p) == fuente


def test_otro_enemigo_nativo_ataca_al_host_y_no_a_la_fuente_espiritual(robot, monkeypatch):
    p, q = _preparar(robot)
    assert p.sis.posesion.entrar(q)
    otro = _persona(p, "enemigo", q.x + 1., q.y, "Agresor real")
    otro.arma, otro.estado = "punos", "ataca"
    fuente, salud = _recursos(p), q.salud
    monkeypatch.setattr(A.random, "random", lambda: 0.)
    for _ in range(6):
        p.actualizar_personas(.05, entorno=False)
    assert q.salud < salud and not q.muerto
    assert _recursos(p) == fuente
    assert p.sis.posesion.actor() is q


def test_flecha_mantenida_no_pasa_del_espiritu_al_host_ni_regresa_sola(robot):
    p, q = _preparar(robot)
    _pulsar(p, pygame.K_UP)
    assert p.sis.posesion.entrar(q)
    punto = q.x, q.y
    _pulsar(p, pygame.K_UP, repeat=True)
    robot.frames(3, dt=.05)
    assert (q.x, q.y) == punto
    p.app.teclas.discard(pygame.K_UP)
    _pulsar(p, pygame.K_UP)
    robot.frames(3, dt=.05)
    assert q.y > punto[1]
    assert p.sis.posesion.liberar()
    fuente = p.pos()
    _pulsar(p, pygame.K_UP, repeat=True)
    robot.frames(3, dt=.05)
    assert p.pos() == fuente
    p.app.teclas.discard(pygame.K_UP)
    _pulsar(p, pygame.K_UP)
    robot.frames(3, dt=.05)
    assert p.pos()[1] > fuente[1]


def test_mando_mantenido_en_cambio_de_cuerpo_exige_borde_nuevo(robot):
    p, q = _preparar(robot)
    md = p.app.mando
    md.simulado = True
    md.eje("ly", -.7)
    md.actualizar(.05)
    assert p.sis.posesion.entrar(q)
    punto = q.x, q.y
    md.actualizar(.05)
    robot.frames(3, dt=.05)
    assert (q.x, q.y) == punto
    md.eje("ly", 0.)
    md.eje("ly", -.7)
    md.actualizar(.05)
    robot.frames(3, dt=.05)
    assert q.y > punto[1]
    assert p.sis.posesion.liberar()
    fuente = p.pos()
    md.actualizar(.05)
    robot.frames(3, dt=.05)
    assert p.pos() == fuente


def test_giro_y_menu_del_host_no_modifican_el_rumbo_de_la_fuente(robot):
    p, q = _preparar(robot)
    p.cfg["movimiento"] = "giro"
    fuente = p.j.rumbo
    assert p.sis.posesion.entrar(q)
    antes = A.estado(q)["rumbo"]
    _pulsar(p, pygame.K_RIGHT)
    assert A.estado(q)["rumbo"] == pytest.approx((antes + A.AJ("giro")) % 360)
    assert p.j.rumbo == fuente
    p.app.teclas.discard(pygame.K_RIGHT)
    robot.tecla(pygame.K_m)
    assert isinstance(p.app.pila[-1], Menu)
    assert p.sis.posesion.actor() is q



def test_host_cardinal_usa_el_ultimo_borde_sin_diagonal_ni_recuperar_flecha_vieja(robot):
    p, q = _preparar(robot)
    assert p.sis.posesion.entrar(q)
    _pulsar(p, pygame.K_UP)
    robot.frames(2, dt=.05)
    norte = q.x, q.y
    _pulsar(p, pygame.K_RIGHT)
    robot.frames(2, dt=.05)
    este = q.x, q.y
    assert este[0] > norte[0] and este[1] == pytest.approx(norte[1])
    _pulsar(p, pygame.K_UP, repeat=True)
    robot.frames(2, dt=.05)
    assert q.x > este[0] and q.y == pytest.approx(este[1])
    p.app.teclas.discard(pygame.K_RIGHT)
    parado = q.x, q.y
    robot.frames(2, dt=.05)
    assert (q.x, q.y) == parado
    p.app.teclas.discard(pygame.K_UP)
    _pulsar(p, pygame.K_UP)
    robot.frames(2, dt=.05)
    assert q.y > parado[1] and q.x == pytest.approx(parado[0])


@pytest.mark.parametrize("muerte", [False, True])
@pytest.mark.parametrize("arma_previa", [False, True])
def test_pertenencias_reales_se_transfieren_una_vez_sin_robo_ni_botin_duplicado(robot, monkeypatch, muerte, arma_previa):
    p, q = _preparar(robot)
    assert p.sis.posesion.entrar(q)
    bolsillo = I.preparar(p, q)
    ident = next(iter(mochila.CATALOGO))
    objetos = [{"id": ident, "robado": False}, {"id": ident, "robado": True}]
    bolsillo.update(dinero=137, objetos=copy.deepcopy(objetos), municion=7)
    q.dinero, q.arma = 137, "pistola"
    proteccion = EQ.estado(q)
    proteccion.update(mascara_gas=True, tapones_oidos=True)
    if arma_previa:
        p.j.armas["pistola"] = {"cargador": 2, "reserva": 9}
    else:
        p.j.armas.pop("pistola", None)
    dinero, mochila_previa = p.j.dinero, copy.deepcopy(p.j.mochila)
    equipo_previo = {k: p.j.objetos.get(k, 0) for k in EQ.EQUIPO}
    suelo, fuente = list(p.objetos), (p.j, C.cuerpo(p)["id"], p.j.salud)
    delitos, moral = [], []
    monkeypatch.setattr(p, "delito", lambda *a, **k: delitos.append((a, k)))
    monkeypatch.setattr(p, "hon_negro", lambda *a, **k: moral.append((a, k)))
    if muerte:
        p.danar_jugador(q.salud + 100., "impacto fatal de prueba")
        p.sis.posesion.vigilar()
        assert q.muerto
    else:
        assert p.sis.posesion.liberar()
        assert not q.muerto and not getattr(q, "tr_robo_tomado", False)
    assert not PE.activa(p) and E.en_espiritu(p)
    assert MM.dueno(p)[0] is p.j
    assert (p.j, C.cuerpo(p)["id"], p.j.salud) == fuente
    assert p.j.dinero == dinero + 137
    assert p.j.mochila == mochila_previa + objetos
    assert {k: p.j.objetos[k] for k in EQ.EQUIPO} == {k: n + 1 for k, n in equipo_previo.items()}
    assert sum(p.j.armas["pistola"].values()) == (18 if arma_previa else 7)
    if arma_previa:
        assert p.j.armas["pistola"] == {"cargador": 2, "reserva": 16}
    assert q.dinero == bolsillo["dinero"] == bolsillo["municion"] == 0
    assert bolsillo["objetos"] == [] and q.arma is None
    assert all(proteccion[k] is False for k in EQ.EQUIPO)
    assert bolsillo["transferencias_espiritu"] == 1
    assert p.objetos == suelo and delitos == moral == []
    saldo = copy.deepcopy((p.j.dinero, p.j.armas, p.j.mochila, p.j.objetos))
    p.sis.posesion.vigilar()
    assert not p.sis.posesion.liberar() and not I.transferir(p, q)
    if muerte:
        I.soltar(p, q)
        I.soltar(p, q)
    else:
        assert p.sis.posesion.entrar(q)
        assert I.preparar(p, q) is bolsillo
        assert p.sis.posesion.liberar()
    assert (p.j.dinero, p.j.armas, p.j.mochila, p.j.objetos) == saldo
    assert bolsillo["transferencias_espiritu"] == 1
    assert p.objetos == suelo and delitos == moral == []



def test_espacio_mantenido_no_dispara_al_cambiar_de_cuerpo(robot, monkeypatch):
    p, q = _preparar(robot)
    objetivo = _persona(p, "civil", q.x + 5., q.y, "Objetivo del cuerpo")
    _pulsar(p, pygame.K_SPACE)
    assert p.sis.posesion.entrar(q)
    b = I.preparar(p, q)
    b["municion"] = 3
    p.objetivo = objetivo
    monkeypatch.setattr(A.random, "random", lambda: 0.)
    _pulsar(p, pygame.K_SPACE, repeat=True)
    robot.frames(3, dt=.05)
    assert b["municion"] == 3 and objetivo.salud == 1000.
    assert pygame.K_SPACE not in p.app.teclas
    p.app.teclas.discard(pygame.K_SPACE)
    _pulsar(p, pygame.K_SPACE)
    assert b["municion"] == 2 and objetivo.salud < 1000.
    assert p.sis.posesion.liberar()
    salud = objetivo.salud
    p.objetivo = objetivo
    llamadas = []
    monkeypatch.setattr(p, "atacar", lambda *a, **k: llamadas.append((a, k)))
    _pulsar(p, pygame.K_SPACE, repeat=True)
    robot.frames(3, dt=.05)
    assert pygame.K_SPACE not in p.app.teclas
    assert llamadas == [] and objetivo.salud == salud
    _pulsar(p, pygame.K_SPACE)
    assert llamadas  # Una pulsación nueva sí llega al motor normal.
