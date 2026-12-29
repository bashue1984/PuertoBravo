"""Invitaciones desde el inventario. Ninguna interacción sale del recinto actual."""
import pygame
import pytest

from juego import identidad_prision as IP, inventario, nucleo_estado as NE, romance_penal as RP
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_espera_prision import activar
from pruebas.test_poblacion_prision import guardias
from pruebas.test_romance_penal import _inicio
from pruebas.test_servicios_calle import _interes


def _abrir(robot):
    robot.tecla(pygame.K_i)
    _elegir(robot, "Baños")
    _elegir(robot, "Proponer un encuentro privado")


@pytest.mark.parametrize("guardia", [True, False])
def test_bano_penal_con_miembro_del_nucleo(robot, guardia):
    p, s, interno = _inicio(robot)
    activar(p, 0)
    q = guardias(s)[1] if guardia else interno
    s.objetivo = q
    s.posiciones[q] = s.xy
    if RP._descansa(p, q):
        p.dia += 1
    p.jus_sumar_confianza(q.prision_id, 100)
    with s.contexto():
        assert p.sis.nucleo.agregar(q)
    assert NE.miembro(p, q)
    r = p.relacion(IP.clave(q.prision_id))
    r["afinidad"] = 100
    antes = p.jus_preso()
    _abrir(robot)
    assert q.nombre in _textos(robot)[0]
    assert sum(q.nombre in t for t in _textos(robot)) == 1
    _elegir(robot, q.nombre)
    assert r["hoy"]["penal_privado"] == p.dia and p.jus_preso() is antes
    assert p.j.bano.ganas == 0
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1].titulo == "Baños"


def test_bano_penal_revalida_turno_y_presencia(robot):
    p, s, _ = _inicio(robot)
    activar(p)
    q = guardias(s)[0]
    s.posiciones[q] = s.xy
    r = p.relacion(IP.clave(q.prision_id))
    r["afinidad"] = 100
    _abrir(robot)
    _elegir(robot, q.nombre)
    assert "penal_privado" not in r["hoy"]
    p.reloj = 20 * 60
    q.muerto = True
    _elegir(robot, q.nombre)
    assert "penal_privado" not in r["hoy"]


def test_conocido_del_nucleo_en_calle_sin_objetivo_ni_apuro(robot):
    p, q = _interes(robot, False)
    q.ficha["confianza"] = 100
    assert p.sis.nucleo.agregar(q)
    inventario.abrir(p)
    _elegir(robot, "Baños")
    assert not any("acoso" in t for t in _textos(robot))
    _elegir(robot, "Proponer un encuentro privado")
    assert any(q.ficha["nombre"] in t for t in _textos(robot))


@pytest.mark.parametrize("modo", ["sin_bano", "ir_al_bano", "vida_realista"])
def test_menu_de_banos_siempre_con_contactos_y_encuentros(robot, modo):
    from pruebas.test_182_trucos import _poner
    p, s, _ = _inicio(robot)
    activar(p, 0)
    if modo == "sin_bano":
        p.cfg["permitir_trucos"] = True
        _poner(p, "sin_bano")
    else:
        p.cfg[modo] = False if modo == "vida_realista" else "no"
    ahora = p.dia, p.reloj, p.j.dinero
    robot.tecla(pygame.K_i)
    _elegir(robot, "Baños")
    _elegir(robot, "Usar el baño de la prisión")
    assert (p.dia, p.reloj, p.j.dinero) == ahora and not p.j.stats.get("banos")
    _elegir(robot, "Contactos telefónicos")
    assert p.app.pila[-1].titulo == "Contactos telefónicos"
    robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Proponer un encuentro privado")
    assert any(q.nombre in t for q in guardias(s) for t in _textos(robot))


def test_menu_de_banos_disponible_en_el_local_y_el_bano_de_casa_sin_necesidad(robot):
    from juego import menus_vida_prot, sistemas
    from juego.menus import Menu
    p, _ = _interes(robot, False)
    p.cfg["ir_al_bano"] = "no"
    bar = next(l for l in p.mundo.lugares.values() if l.tipo == "bar")
    p._local = bar
    p.app.abrir(Menu(p.app, bar.nombre, lambda: p.sis.bano.opciones_lugar(bar)))
    _elegir(robot, "Baños")
    assert "Contactos telefónicos" in _textos(robot)
    _elegir(robot, "Proponer un encuentro privado")
    assert "No hay nadie disponible para un encuentro aquí." in _textos(robot)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    p._local = None
    casa = sistemas.Interior(p, p.lugares["casa_abuela"], {})
    p.app.abrir(casa)
    menus_vida_prot.bano(p, casa)
    _elegir(robot, "Baños")
    assert "Ir al baño" in _textos(robot) and "Contactos telefónicos" in _textos(robot)
