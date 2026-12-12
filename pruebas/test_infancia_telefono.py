"""El teléfono del prólogo usa sus menús sin abrir las aplicaciones adultas."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, i18n, menus_infancia as MI
from juego.menus import EntradaTexto
from test_infancia_integracion import elegir, nueva


@pytest.mark.parametrize("edad", [0, 10, 18])
def test_telefono_primero_m_y_escape_vuelven_al_mismo_prologo(robot, edad):
    p = nueva(robot)
    p.cfg["permitir_trucos"] = False
    C.cuerpo(p)["edad_dias"] = edad * C.ANIO
    if edad == 18:
        p.j.infancia.datos["fase"] = "transicion"
    menu = p.app.pila[-1]
    menu.refrescar(False)
    assert menu.opciones[0].texto == "Teléfono (M)"
    calendario = p.dia, p.reloj, p.j.x, p.j.y
    robot.tecla(pygame.K_m)
    telefono = p.app.pila[-1]
    assert telefono.titulo == "Teléfono durante la infancia"
    assert len(p.app.pila) == 3
    nombres = [o.texto for o in telefono.opciones]
    assert "Permitir trucos y sus preferencias" in nombres
    assert not any("Vida sentimental" in n or "Brava Cita" in n or "Misiones disponibles" in n for n in nombres)
    menu.movil()
    assert p.app.pila[-1] is telefono and len(p.app.pila) == 3
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is menu
    elegir(p.app, "Teléfono (M)")
    assert p.app.pila[-1].titulo == telefono.titulo
    assert (p.dia, p.reloj, p.j.x, p.j.y) == calendario
    assert not p.cfg["permitir_trucos"] and not p.tru()["marcada"]


def test_telefono_permite_habilitar_trucos_con_la_advertencia_nativa(robot):
    p = nueva(robot)
    p.cfg["permitir_trucos"] = False
    robot.tecla(pygame.K_m)
    telefono = p.app.pila[-1]
    elegir(p.app, "Permitir trucos y sus preferencias")
    ajustes = p.app.pila[-1]
    assert ajustes.titulo == "Trucos"
    ajustes.i = next(i for i, o in enumerate(ajustes.opciones)
                     if getattr(o, "clave", None) == "permitir_trucos")
    robot.tecla(pygame.K_RIGHT)
    assert p.cfg["permitir_trucos"] and not p.tru()["marcada"]
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is telefono
    elegir(p.app, "Trucos")
    assert p.app.pila[-1].titulo.startswith("Aviso: si usas un truco")
    elegir(p.app, "Sí, ver los trucos")
    assert p.app.pila[-1].titulo == "Trucos"
    assert not p.tru()["marcada"]


def test_m_no_interrumpe_una_entrada_de_texto(robot):
    p = nueva(robot)
    entrada = EntradaTexto(p.app, "Escribe una nota", lambda texto: None)
    p.app.abrir(entrada)
    entrada.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m, mod=0, unicode="m"))
    assert p.app.pila[-1] is entrada and entrada.texto == "m"
    assert not any(getattr(m, "titulo", "") == "Teléfono durante la infancia" for m in p.app.pila)


@pytest.mark.parametrize("mod", [pygame.KMOD_SHIFT, pygame.KMOD_CTRL, pygame.KMOD_ALT])
def test_solo_m_sin_modificadores_abre_el_telefono_infantil(robot, mod):
    p = nueva(robot)
    menu = p.app.pila[-1]
    menu.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_m, mod=mod, unicode="m"))
    assert p.app.pila[-1] is menu


def test_un_telefono_antiguo_no_cambia_al_sucesor(robot):
    p = nueva(robot)
    p.cfg["permitir_trucos"] = False
    robot.tecla(pygame.K_m)
    telefono = p.app.pila[-1]
    accion = next(o.accion for o in telefono.opciones if o.texto == "Permitir trucos y sus preferencias")
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    menu = p.app.pila[-1]
    accion()
    assert p.app.pila[-1] is menu
    assert not p.cfg["permitir_trucos"]


def test_telefono_y_ayuda_se_oyen_en_ingles(robot, monkeypatch):
    p = nueva(robot)
    datos = copy.deepcopy(p.a_dict())
    anterior = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        p.app.empezar_partida(datos)
        p = p.app.partida
        assert p.app.pila[-1].opciones[0].texto == "Phone (M)"
        robot.tecla(pygame.K_F1)
        assert "Open the phone during childhood" in robot.dicho()
        robot.tecla(pygame.K_m)
        assert p.app.pila[-1].titulo == "Phone during childhood"
        assert "Allow cheats and their preferences" in [o.texto for o in p.app.pila[-1].opciones]
    finally:
        i18n.cargar(anterior)
