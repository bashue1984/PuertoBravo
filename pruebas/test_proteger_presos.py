"""La ayuda a una fuga no hace invulnerable a la prisión entera."""
import copy

import pygame
import pytest

from juego import incendios_persistentes as incendios, justicia, menus_trucos, nucleo_estado as NE
from juego import trucos, trucos_conflictos
from juego.entidades import Persona
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_poblacion_prision import entrar_modulo, guardias


def _recinto(robot):
    p, s = entrar_modulo(robot)
    p.cfg["permitir_trucos"] = True
    p.cfg["pacifismo"] = False
    p.truco_alternar("proteger_presos")
    assert p.truco("proteger_presos")
    return p, s, next(q for q in s.gente if not q.prision_guardia)


def test_interruptor_real_y_dano_de_ambos_bandos(robot):
    p, s = entrar_modulo(robot)
    p.cfg["permitir_trucos"] = True
    assert not p.truco("proteger_presos")
    categoria = next(c for c in trucos.CATEGORIAS if c["id"] == "policia")
    menus_trucos.menu_categoria(p, categoria)
    ops = [o for o in p.app.pila[-1].opciones if o.texto.startswith("Proteger a los presos no hostiles")]
    assert len(ops) == 1 and "incendios" in ops[0].ayuda
    _elegir(robot, "Proteger a los presos no hostiles")
    robot.tecla(pygame.K_ESCAPE)
    assert p.truco("proteger_presos")
    q, g = s.gente[0], guardias(s)[0]
    assert not NE.protegido_en_prision(p, q)
    with s.contexto():
        salud = q.salud
        p.danar_persona(q, 10000)
        p.herir_por_otro(q, 10000, g)
        assert q.salud == salud and not q.muerto and not s.parte
        assert not NE.protegido_en_prision(p, g)
        assert not NE.protegido_en_prision(p, Persona("civil", q.x, q.y))
        q.hostil = True
        p.herir_por_otro(q, 1., g)
        assert q.salud < salud
        q.hostil = False
        p.app.enlace = object()
        try:
            assert not NE.protegido_en_prision(p, q)
        finally:
            p.app.enlace = None
        p.truco_alternar("proteger_presos")
        antes = q.salud
        p.herir_por_otro(q, 1., g)
        assert q.salud < antes


def test_incendio_real_en_el_modulo_no_quema_a_los_internos_neutrales(robot):
    p, s, q = _recinto(robot)
    p.truco_alternar(incendios.OPTION)
    g = guardias(s)[0]
    s.posiciones[q] = s.posiciones[g] = (50., 55.)
    with s.contexto():
        antes, guardia = q.salud, g.salud
        assert incendios.ignite(p, q.x, q.y, 5, 40, owner="player")
        for _ in range(4):
            incendios.step(p, .5)
        assert q.salud == antes and not q.muerto
        assert g.salud < guardia


@pytest.mark.parametrize("descubierto", (True, False))
def test_fuga_por_conversacion_con_y_sin_testigo(robot, descubierto):
    p, s, q = _recinto(robot)
    ident, g = q.prision_id, guardias(s)[0]
    for otro in guardias(s):
        otro.dormido = not descubierto or otro is not g
    s.posiciones[g] = (s.xy[0]+3, s.xy[1])
    s.posiciones[q] = (s.xy[0]+1, s.xy[1])
    s.conversar(q)
    m = p.app.pila[-1]
    opcion = next(o for o in m.opciones if o.texto.startswith("Ayudar a este preso"))
    opcion.accion()
    assert q in s.gente and p.app.pila[-1] is m and not g.hostil
    s.ingreso["puerta_forzada"] = True
    _elegir(robot, "Ayudar a este preso")
    assert q not in s.gente and not q.muerto and p.app.pila[-1] is s
    assert p.jus_preso() is s.ingreso and justicia.preso_actual(p, ident)
    assert ident not in {x["id"] for x in p.jus_presos_modulo()}
    assert g.hostil is descubierto
    if descubierto:
        assert s.objetivo is g
        p.truco_alternar("enemigos_priorizan_policia")
        with s.contexto():
            p.personas.append(Persona("policia", g.x, g.y))
            assert trucos_conflictos.objetivo(p, g) is None
        antes = s.posiciones[g]
        robot.frames(3)
        assert s.posiciones[g] != antes
    opcion.accion()
    assert q not in s.gente
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    nuevo = p.app.partida
    assert nuevo.truco("proteger_presos")
    assert ident not in {q.prision_id for q in nuevo.app.pila[-1].gente}
