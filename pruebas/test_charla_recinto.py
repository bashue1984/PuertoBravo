"""El penal y los demás interiores comparten la conversación sin mezclar identidades."""
import pygame

from juego import charla, nucleo_estado as NE
from juego.entidades import Persona
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_poblacion_prision import entrar_modulo
from pruebas.test_tiempo_juntos import detener


def test_j_desde_la_celda_a_cuatro_metros_usa_el_menu_penal(robot):
    p, s = entrar_modulo(robot)
    interno = next(q for q in s.gente if not q.prision_guardia)
    for q in s.gente:
        s.posiciones[q] = (56., 55.)
    s.xy = (50., 46.)
    s.posiciones[interno] = (50., 50.1)
    robot.tecla(pygame.K_j)
    assert interno.nombre in p.app.pila[-1].titulo
    assert any(t.startswith("Charlar un rato") for t in _textos(robot))
    assert "ofendido" not in interno.ficha


def test_empleado_con_ficha_parcial_conserva_identidad_y_confianza(robot):
    p, s = entrar_modulo(robot)
    q = Persona("civil", 0, 0, "Ramiro")
    f = q.ficha = {"empleo": "tienda", "confianza": 90}
    q.ciclo_vida = {"edad_dias": 37 * 365, "id": "visita_local"}
    assert charla.ficha(q) is f
    assert f["nombre"] == "Ramiro" and f["confianza"] == 90 and f["edad"] == 37
    assert f["empleo"] == "tienda" and not f["ofendido"] and not f["disponible"]
    assert p.presentacion(q) and p.responder(q, "saludar") and f["frases"] == 1


def test_j_visita_civil_menciona_prision_y_permite_ingreso_en_nucleo(robot):
    p, s = entrar_modulo(robot)
    detener(p)
    q = Persona("civil", s.l.x, s.l.y, "Teresa")
    q.ficha = {"nombre": q.nombre, "confianza": 90, "edad": 32, "genero": "m"}
    q.mapa = s.l.mapa
    p.personas.append(q)
    s.visitantes.append(q)
    s.posiciones[q] = s.xy
    preso = p.jus_preso()
    robot.tecla(pygame.K_j)
    m = p.app.pila[-1]
    assert "Teresa" in m.titulo and "prisión" in m.titulo
    _elegir(robot, "Invitar al núcleo")
    assert not NE.miembro(p, q)
    _elegir(robot, "Comer con Teresa")
    assert q.ficha["confianza"] == 100
    assert sum(t.startswith("Invitar al núcleo") for t in _textos(robot)) == 1
    _elegir(robot, "Invitar al núcleo")
    assert NE.miembro(p, q) and p.jus_preso() is preso
    assert not any(t.startswith("Invitar al núcleo") for t in _textos(robot))
    assert q in p.personas and s._contexto is None

    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s
    robot.tecla(pygame.K_j)
    assert "Teresa" in p.app.pila[-1].titulo and "prisión" in p.app.pila[-1].titulo
    assert any(t.startswith("Pasar tiempo con Teresa") for t in _textos(robot))
