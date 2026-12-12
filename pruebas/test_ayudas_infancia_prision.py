"""F1 lee las ayudas del teléfono y prisión sin activar sus acciones."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, i18n, prision_prologo as PP
from juego.menus import Menu
from pruebas.test_infancia_integracion import nueva
from pruebas.test_prision_prologo import preparar


def ayuda(robot, p, menu, indice, fragmento):
    assert isinstance(menu, Menu) and p.app.pila[-1] is menu
    antes = copy.deepcopy((p.dia, p.reloj, C.edad(p), PP.datos(p).get("prision_rapida"), p.jus_preso()))
    menu.i = indice
    robot.tecla(pygame.K_F1)
    assert fragmento in p.app.voz.registro[-1]
    assert p.app.pila[-1] is menu
    assert (p.dia, p.reloj, C.edad(p), PP.datos(p).get("prision_rapida"), p.jus_preso()) == antes


@pytest.mark.parametrize("idioma", ["es", "en"])
def test_f1_telefono_familia_y_resumen_no_cambia_el_reloj(robot, monkeypatch, idioma):
    p = nueva(robot)
    guardado = copy.deepcopy(p.a_dict())
    anterior = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar(idioma) == idioma
        p.app.empezar_partida(guardado)
        p = p.app.partida
        robot.tecla(pygame.K_m)
        telefono = p.app.pila[-1]
        nombres = [o.texto for o in telefono.opciones]
        familia = nombres.index(i18n.tr("Tu familia y sus edades"))
        opciones = nombres.index(i18n.tr("Opciones"))
        ayuda(robot, p, telefono, familia, "acciones de afecto" if idioma == "es" else "affection actions")
        ayuda(robot, p, telefono, opciones, "vuelves al teléfono" if idioma == "es" else "returns you to the phone")
        telefono.i = familia
        robot.tecla(pygame.K_RETURN)
        ayuda(robot, p, p.app.pila[-1], 0, "no adelanta el reloj" if idioma == "es" else "does not advance the clock")
    finally:
        i18n.cargar(anterior)


@pytest.mark.parametrize("idioma", ["es", "en"])
def test_f1_juicio_ingreso_y_opciones_de_prision_no_adelanta_la_condena(robot, monkeypatch, idioma):
    p = preparar(robot)
    anterior = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar(idioma) == idioma
        assert PP.juicio(p.sis.infancia)
        juicio = p.app.pila[-1]
        fragmentos = ("Alegas tu inocencia", "Das tu versión", "Eliges no declarar") if idioma == "es" else (
            "Plead innocent", "Give the court your account", "Choose not to make a statement")
        for indice, fragmento in enumerate(fragmentos):
            ayuda(robot, p, juicio, indice, fragmento)
        juicio.i = 0
        robot.tecla(pygame.K_RETURN)
        ayuda(robot, p, p.app.pila[-1], 0, "no se adelantan automáticamente" if idioma == "es" else "not skipped automatically")
        robot.tecla(pygame.K_RETURN)
        assert p.jus_preso()
        robot.tecla(pygame.K_ESCAPE)
        p.sis.infancia.bloquear()
        assert isinstance(p.app.pila[-1], PP.Escena)
        robot.tecla(pygame.K_ESCAPE)
        oficina = p.app.pila[-1]
        etiquetas = (
            "Consultar la condena y la conducta",
            "Cumplir la condena más deprisa",
            "Pausar el avance de la condena",
            "Expediente de tu infancia",
            "Guardar partida",
            "Opciones",
        )
        fragmentos = ("condena pendiente", "edad prevista", "Detiene el avance",
                      "registro personal de solo lectura", "menú de guardado", "opciones generales") if idioma == "es" else (
            "remaining sentence", "expected release age", "Stop automatic",
            "personal read-only record", "save menu", "general options")
        nombres = [o.texto for o in oficina.opciones]
        for etiqueta, fragmento in zip(etiquetas, fragmentos, strict=True):
            visible = i18n.tr(etiqueta)
            assert nombres.count(visible) == 1
            ayuda(robot, p, oficina, nombres.index(visible), fragmento)
        oficina.i = nombres.index(i18n.tr("Cumplir la condena más deprisa"))
        robot.tecla(pygame.K_RETURN)
        ayuda(robot, p, p.app.pila[-1], 1, "Confirma el avance automático" if idioma == "es" else "Confirm automatic")
        assert not PP.datos(p).get("prision_rapida")
    finally:
        i18n.cargar(anterior)
