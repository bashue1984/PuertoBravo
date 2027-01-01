"""Retos amistosos, invitaciones y cambios de objetivo sin acoso."""
import pytest

from ayudas import elegir
from juego import bano, estres_personas as EP, inventario, juego_bano, seleccion_robo, servicios_calle as SC
from pruebas.test_servicios_calle import _interes


def preparar(robot, privado=False):
    p, q = _interes(robot)
    q.ficha.update(confianza=100, encanta=["juegos_agua"] if privado else [],
                   no_quiere=[] if privado else ["juegos_agua"])
    assert p.sis.nucleo.agregar(q)
    q.ganas_bano = 60
    return p, q


def abrir(robot, p):
    inventario.abrir(p)
    elegir(robot, "Baños")
    return [o.texto for o in p.app.pila[-1].opciones]


@pytest.mark.parametrize("origen", ["q", "tab", "b"])
def test_broma_amistosa_y_sin_delito(robot, monkeypatch, origen):
    p, q = preparar(robot)
    seleccion_robo.anotar(p, q, origen)
    monkeypatch.setattr(juego_bano.random, "random", lambda: .8)
    estado = EP.estado(p, q)
    estado["animo"] = 30
    assert not any("acoso" in t for t in abrir(robot, p))
    elegir(robot, "Reto de distancia")
    assert not p.j.bano.ganas and not q.ganas_bano and estado["animo"] > 30
    assert not p.j.puntos_busqueda and not q.hostil


@pytest.mark.parametrize("aceptar", [True, False])
def test_iniciativa_del_nucleo_sin_aceptacion_automatica(robot, aceptar):
    p, q = preparar(robot)
    q.ganas_bano = bano.AJ("aviso") - 1
    SC._sumar(p, q, 2, decide=True)
    assert juego_bano._pendiente(p, q)
    abrir(robot, p)
    elegir(robot, "Aceptar el reto" if aceptar else "Rechazar la invitación")
    assert bool(q.ganas_bano) is not aceptar and bool(p.j.bano.ganas) is not aceptar
    assert not p.j.puntos_busqueda


def test_interes_mutuo_pide_acuerdo_y_se_revalida(robot, monkeypatch):
    p, q = preparar(robot, True)
    seleccion_robo.anotar(p, q, "q")
    visitas = []
    monkeypatch.setattr(p, "proponer_aventura", lambda q, aqui, cita_bano: visitas.append((q, aqui, cita_bano.agua)))
    abrir(robot, p)
    propuesta = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Proponer juegos de agua en privado"))
    q.ficha["no_quiere"] = ["juegos_agua"]
    propuesta.accion()
    assert not visitas and p.j.bano.ganas and q.ganas_bano
    q.ficha["no_quiere"] = []
    propuesta.accion()
    assert visitas == [(q, True, True)] and q.ganas_bano


def test_sin_reto_con_menores_o_seleccion_caducada(robot):
    p, q = preparar(robot)
    seleccion_robo.anotar(p, q, "q")
    abrir(robot, p)
    propuesta = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Reto de distancia"))
    q.ficha["edad"] = 17
    propuesta.accion()
    assert p.j.bano.ganas and q.ganas_bano and not juego_bano.invitar(p, q)
