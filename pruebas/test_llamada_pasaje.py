"""Las llamadas conservan la identidad del pasaje después del viaje."""
import copy

import pygame
import pytest

from juego import bodas_nucleo as B, charla, cita_nucleo, ciclo_vida as C, menus_charla, nucleo_estado as NE, pantallas, pasaje
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_bodas_nucleo import _alta
from pruebas.test_nucleo_leal import partida, persona


def _autobus(robot):
    p = partida(robot)
    p.cfg["pareja_familiar"], p.cfg["adultos"] = True, False
    p.cfg["mi_genero"], p.cfg["atraccion"] = "h", "mujeres"
    p.cfg["interiores_transporte"] = True
    anterior = _alta(p, "Aina", "m", "h")
    p.j.pareja = "Aina"
    anterior.update(estado="pareja", compromiso="casados", boda_dia=1)
    viaje = pantallas.Viaje(p.app, 50, lambda: None, destino="Barrio Viejo", autobus=True)
    p.app.abrir(viaje)
    s = pasaje.abrir(p, "autobus", "Autobús", viaje=viaje)
    q = s.estado["equipo"]["pasaje"]
    q.nombre = "Olga"
    charla.ficha(q).update(nombre="Olga", apellido="Ramos", genero="m", edad=31, le_atraen="h",
                           confianza=100, disponible=True, interes=True, caracter="amable")
    s.posiciones[q] = s.xy
    with s.contexto():
        assert p.sis.nucleo.agregar(q)
    return p, s, q


def _llegar(robot, p, s, *, sin_actor=False):
    p.app.cerrar(s)
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p
    q = s.estado["equipo"]["pasaje"]
    assert q in p.personas
    if sin_actor:
        # En una partida anterior o al no conservarse el peatón solo queda la ficha del viaje.
        p.personas.remove(q)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    return robot.p


def _llamar(robot, p):
    p.sis.nucleo.menu()
    _elegir(robot, "Olga")
    assert "Llamada del núcleo leal" in p.app.pila[-1].titulo


def _boda(robot, p, m):
    _elegir(robot, "Proponer matrimonio a Olga")
    aceptar = next(o.accion for o in p.app.pila[-1].opciones if o.texto == "Sí, acepto")
    _elegir(robot, "Sí, acepto")
    aceptar()
    assert p.j.pareja == "Aina" and B.conyuge(p, m["social"]) and B.conyuge(p, "Aina")
    assert p.j.stats["bodas"] == 1
    assert C.social(p, m["social"])["cuerpo"] is m["vida"]
    assert not any(t.startswith("Proponer matrimonio a Olga") for t in _textos(robot))


def test_votos_en_la_charla_del_autobus(robot):
    p, s, q = _autobus(robot)
    robot.tecla(pygame.K_j)
    _boda(robot, p, NE.ficha(p, q))
    assert s in p.app.pila and not s.viaje.hecho


def test_votos_en_el_registro_a_bordo(robot):
    p, s, q = _autobus(robot)
    B.menu(p)
    _boda(robot, p, NE.ficha(p, q))
    assert s in p.app.pila and not s.viaje.hecho


@pytest.mark.parametrize("sin_actor", (False, True))
def test_llamar_y_casarse_despues_del_autobus_sin_crear_otra_persona(robot, sin_actor):
    p, s, q = _autobus(robot)
    ident = NE.ficha(p, q)["id"]
    p = _llegar(robot, p, s, sin_actor=sin_actor)
    m = NE.miembros(p)[ident]
    actores = list(p.personas)
    _llamar(robot, p)
    _elegir(robot, "Saludar")
    assert m["perfil_llamada"]["frases"] == 1
    _boda(robot, p, m)
    assert p.personas == actores and NE.contacto(p, m["social"]) is m
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    assert B.conyuge(p, m["social"]) and NE.contacto(p, m["social"])["id"] == ident
    assert len([r for r in p.j.relaciones.values() if r.get("compromiso") == "casados"]) == 2


def test_tras_el_viaje_no_se_deduce_el_consentimiento_de_la_lealtad(robot, monkeypatch):
    p, s, q = _autobus(robot)
    ident = NE.ficha(p, q)["id"]
    p = _llegar(robot, p, s, sin_actor=True)
    m = NE.miembros(p)[ident]
    _llamar(robot, p)
    llamada = p.app.pila[-1]
    perfil = m["perfil_llamada"]
    antes = copy.deepcopy(p.j.relaciones)
    boton = "Proponer matrimonio a Olga"
    for d, campo, nuevo in ((perfil, "interes", False), (perfil, "edad", 17), (perfil, "le_atraen", "m"),
                            (perfil, "confianza", 84), (perfil, "quiere_casarse", False), (perfil, "solo_amigos", True),
                            (perfil, "acepta_otras_bodas", False), (m["vida"], "edad_dias", 17 * C.ANIO),
                            (p.j.relaciones["Aina"]["contacto"], "acepta_otras_bodas", False)):
        _elegir(robot, boton)
        anterior = d.get(campo)
        d[campo] = nuevo
        _elegir(robot, "Sí, acepto")
        llamada.refrescar(False)
        assert boton not in _textos(robot)
        assert not m.get("social") and not p.j.stats.get("bodas")
        if anterior is None:
            d.pop(campo)
        else:
            d[campo] = anterior
        llamada.refrescar(False)
    _elegir(robot, boton)
    monkeypatch.setattr(p.sis.movil, "cobertura", lambda: False)
    _elegir(robot, "Sí, acepto")
    assert p.j.relaciones == antes and not m.get("social")


@pytest.mark.parametrize("desde_agenda", (False, True))
def test_cita_presencial_desde_las_dos_llamadas_sin_aceptar_un_menu_cerrado(robot, monkeypatch, desde_agenda):
    p = partida(robot)
    q = persona(p, nombre="Olga")
    assert p.sis.nucleo.agregar(q)
    m = NE.ficha(p, q)
    if desde_agenda:
        menus_charla.conocidos(p)
        _elegir(robot, "Llamar a Olga")
    else:
        _llamar(robot, p)
    menu = p.app.pila[-1]
    recibidas = []
    monkeypatch.setattr(cita_nucleo, "solicitar", lambda *args: recibidas.append(args))
    opcion, = [o for o in menu.opciones if o.texto == "Pedir una cita en persona"]
    opcion.accion()
    _elegir(robot, "Colgar")
    opcion.accion()
    assert recibidas == [(p, m, menu)]


def test_no_hay_boda_por_telefono_sin_ficha_verificable_o_con_otro_contacto_del_mismo_cuerpo(robot):
    p, s, q = _autobus(robot)
    ident = NE.ficha(p, q)["id"]
    p = _llegar(robot, p, s, sin_actor=True)
    m = NE.miembros(p)[ident]
    guardada = m.pop("perfil_llamada")
    assert not B._pretendiente(p, m)
    m["perfil_llamada"] = guardada
    assert B._pretendiente(p, m)
    p.j.ciclo_vida["sociales"]["social:previa"] = {"cuerpo": m["vida"]}
    assert not B._pretendiente(p, m)
