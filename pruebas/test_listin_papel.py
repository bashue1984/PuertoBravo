"""Directorio físico, comunicación por época y adopción personal de equipos."""
import pygame
import pytest

from juego import bromas_contactos, contactos_vivos as CV, gente_conocida, menus_partidas, seleccion_robo
from juego import empresa_temporal as ET, inventario, listin_papel as guia, menus_charla
from juego.entidades import Persona
from pruebas.ayudas import elegir
from pruebas.test_181_justicia_carcel import _textos
from pruebas.test_184_epocas import _a_new_calder
from pruebas.test_bromas_contactos import escena


def amistad(robot, anio=1929):
    p, q = escena(robot)
    p.mundo.epoca = anio
    robot.tecla(pygame.K_j)
    elegir(robot, "Apuntar sus datos y ser amigos")
    k = p.j.conocidos[-1]
    assert guia.nivel(k) == 0 and guia.R.cuenta(p)["guia_papel"]
    assert "Llamar a Eva" not in _textos(robot)
    return p, q, k


def test_aprender_por_persona_y_mantener_la_guia(robot):
    p, q, k = amistad(robot)
    elegir(robot, "Enseñar a usar tecnología moderna, 0 de 3")
    assert guia.nivel(k) == 0
    guia.R.red(p).setdefault("equipo", []).append("isla")
    menu = p.app.pila[-1]
    primera = next(o for o in menu.opciones if o.texto.startswith("Enseñar"))
    for n in range(3):
        elegir(robot, f"Enseñar a usar tecnología moderna, {n} de 3")
        primera.accion()
        assert guia.nivel(k) == n + 1
        assert "Llamar a Eva" in _textos(robot)
    assert not any(t.startswith("Enseñar a usar") for t in _textos(robot))
    robot.tecla(pygame.K_ESCAPE)
    menus_charla.conocidos(p)
    assert any(t.startswith("Quedar con Eva") for t in _textos(robot))
    robot.tecla(pygame.K_ESCAPE)
    p.mundo.epoca = 2026
    assert "otra época" in p.llamar_conocido(k)


@pytest.mark.parametrize("anio", [1200, 1929])
def test_cabina_y_posta_no_exigen_movil(robot, anio):
    p, q, k = amistad(robot, anio)
    robot.tecla(pygame.K_ESCAPE)
    assert guia.impedimento(p, k, "movil")
    assert bool(guia.impedimento(p, k, "cabina")) == (anio < 1890)
    menus_charla.conocidos(p, via="correo")
    elegir(robot, "Enviar un recado a Eva")
    assert k["ultimo"] == p.dia


def test_guia_gratuita_sin_bateria(robot, monkeypatch):
    p, q = escena(robot)
    monkeypatch.setattr(p.sis.movil, "sin_bateria", lambda: True)
    inventario.herramientas(p)
    elegir(robot, "Guía telefónica en papel")
    elegir(robot, "Conseguir una guía telefónica en papel gratis")
    assert guia.R.cuenta(p)["guia_papel"]
    assert "Conseguir una guía telefónica en papel gratis" not in _textos(robot)


def test_produccion_de_telefono_en_el_pasado(robot):
    p, q, k = amistad(robot)
    planos = ET.estado(p)["planos"]
    planos["objeto"] = {"movil": {"origen": "presente", "epocas": ["1929", "presente"]}}
    assert not guia.tecnologia(p)
    planos["objeto"]["movil"]["origen"] = "1929"
    assert guia.tecnologia(p)
    q.muerto = True
    elegir(robot, "Enseñar a usar tecnología moderna, 0 de 3")
    assert guia.nivel(k) == 0


def test_new_calder_guarda_el_contacto_y_reanuda_las_clases_con_j(robot, monkeypatch):
    p = robot.nueva_partida()
    _a_new_calder(p)
    p.cfg["conocidos_calle"] = "normal"
    p.j.dinero = 25000
    guia.R.instalar(p, "isla")  # Investigar el diseño antes de construir la red.
    guia.R.instalar(p, "isla")
    assert guia.tecnologia(p)
    q = Persona("civil", *p.pos(), "Eva")
    q.ficha = dict(confianza=75, edad=28, nombre="Eva", genero="m", oficio="panadera")
    p.personas = [q]
    seleccion_robo.anotar(p, q, "q")
    robot.tecla(pygame.K_j)
    elegir(robot, "Apuntar sus datos y ser amigos")
    elegir(robot, "Enseñar a usar tecnología moderna, 0 de 3")
    robot.tecla(pygame.K_ESCAPE)
    k = CV.de_persona(p, q)
    vida = k["vida_id"]
    p.responder(q, "amistad")
    assert [c for c in p.j.conocidos if c.get("vida_id") == vida] == [k]
    assert menus_partidas.escribir_ranura(p, "1")
    assert menus_partidas.cargar(p.app, "1")
    robot.saltar_dialogos()
    assert robot.p is not p
    p = robot.p
    k, = [c for c in CV.conocidos(p) if c.get("vida_id") == vida]
    assert k["mapa"] == p.mundo.id == "new_calder" and k["epoca_listin"] == 1929
    assert guia.nivel(k) == 1 and guia.tecnologia(p) and guia.R.cuenta(p)["guia_papel"]
    guia.entrada(p).accion()
    assert sum("Eva" in t and p.mundo.nombre in t for t in _textos(robot)) == 1
    robot.tecla(pygame.K_ESCAPE)
    # Solo se fuerza el azar del cruce. El contacto debe salir por su localidad y su época.
    p.reloj = 12 * 60
    s = p.sis.gente_conocida
    s.t = 0.
    monkeypatch.setattr(gente_conocida._AZAR, "random", lambda: 0.)
    q = Persona("civil", *p.pos())
    p.personas = [q]
    assert s.al_salir(q) and CV.de_persona(p, q) is k
    seleccion_robo.anotar(p, q, "q")
    robot.tecla(pygame.K_j)
    for n in (1, 2):
        assert "Llamar a Eva" in _textos(robot) and "Quedar para tomar algo" not in _textos(robot)
        elegir(robot, f"Enseñar a usar tecnología moderna, {n} de 3")
        assert guia.nivel(k) == n + 1
    assert not any(t.startswith("Enseñar a usar") for t in _textos(robot))
    assert [c for c in p.j.conocidos if c.get("vida_id") == vida] == [k]
    elegir(robot, "Llamar a Eva")
    llamada = p.app.pila[-1]
    assert isinstance(llamada, bromas_contactos.Broma) and llamada.contacto is k
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Quedar para tomar algo")
    assert p.app.pila[-1].titulo.startswith("Quedar con Eva para tomar algo")
