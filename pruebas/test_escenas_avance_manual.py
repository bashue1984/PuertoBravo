"""Avance manual de escenas nativas, sin cambiar sus elecciones, premios ni sonidos."""
import pygame
import pytest

from ayudas import partida, elegir
from ayudas.menus import cambiar_opcion
from juego import biblioteca as B, ciudad_viva as CV, menus_justicia as MJ, universidad as U
from juego.menus import Menu
from juego.menus_iglesia import Ceremonia


@pytest.mark.parametrize("clase", [Ceremonia, CV.Escena, MJ.Escena])
def test_manual_no_avanza_por_tiempo_y_cada_intro_hace_una_parte(robot, clase):
    p = partida(robot, voces_seguidas=False)
    hechos, finales = [], []
    e = clase(p, "Escena de prueba", al_acabar=lambda: finales.append("fin"))
    for n in range(3):
        e.paso(0.01, str(n), lambda n=n: (hechos.append(n), e.decir(f"Parte {n}.")))
    robot.app.abrir(e)
    for dt in (0, 0.1, 10000):
        e.actualizar(dt)
    assert hechos == [] and finales == [] and e.hechos == 0
    for n in range(3):
        robot.tecla(pygame.K_RETURN)
        assert hechos == list(range(n + 1)) and e.hechos == n + 1
        for k in (pygame.K_n, pygame.K_TAB, pygame.K_F1):
            robot.tecla(k)
        e.actualizar(10000)
        robot.frames(3)
        assert hechos == list(range(n + 1)) and finales == []
    assert not e.pasos and not e.acabado
    robot.tecla(pygame.K_RETURN)
    assert e.acabado and e not in robot.app.pila and finales == ["fin"]
    e.actualizar(10000)
    e.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    e.acabar()
    assert hechos == [0, 1, 2] and finales == ["fin"]


@pytest.mark.parametrize("clase", [Ceremonia, CV.Escena, MJ.Escena])
def test_automatico_conserva_el_avance_y_el_final_nativos(robot, clase):
    p = partida(robot)
    assert p.cfg["voces_seguidas"] is True
    hechos, finales = [], []
    e = clase(p, "Escena automática", al_acabar=lambda: finales.append("fin"))
    e.paso(0.1, "uno", lambda: hechos.append(1))
    e.paso(0.1, "dos", lambda: hechos.append(2))
    robot.app.abrir(e)
    e.actualizar(0.2)
    assert hechos == [1]
    e.actualizar(0.2)
    assert hechos == [1, 2] and not finales
    e.actualizar(2)
    assert finales == ["fin"] and e.acabado


def test_eleccion_anidada_no_consume_el_intro_de_la_parte_siguiente(robot):
    p = partida(robot, voces_seguidas=False)
    elecciones, hechos = [], []
    e = Ceremonia(p, "Con elección")
    e.paso(0.1, "elegir", lambda: e.elegir("Elige", [
        ("Aceptar", "Acepta una vez.", lambda: elecciones.append("sí")),
        ("No hacer nada", "Sigue sin aceptar.", lambda: elecciones.append("no"))]))
    e.paso(0.1, "después", lambda: hechos.append("después"))
    robot.app.abrir(e)
    robot.tecla(pygame.K_RETURN)
    assert isinstance(robot.app.pila[-1], Menu) and e.hechos == 1 and e.esperando
    e.actualizar(10000)
    assert not elecciones and not hechos
    robot.tecla(pygame.K_RETURN)
    assert elecciones == ["sí"] and robot.app.pila[-1] is e and not e.esperando
    e.actualizar(10000)
    assert e.hechos == 1 and not hechos
    robot.tecla(pygame.K_RETURN)
    assert hechos == ["después"] and elecciones == ["sí"]


def test_escape_sale_sin_premio_y_cierra_sus_bucles(robot):
    p = partida(robot, voces_seguidas=False)
    eventos = []
    e = Ceremonia(p, "Salida", al_acabar=lambda: eventos.append("premio"),
                  al_salir=lambda: eventos.append("salida"))
    e.paso(0.1, "parte", lambda: e.decir("Una parte."))
    canal = e.bucle("publico_sala", 0.1)
    assert canal is not None
    robot.app.abrir(e)
    robot.tecla(pygame.K_RETURN)
    robot.tecla(pygame.K_ESCAPE)
    e.actualizar(10000)
    assert eventos == ["salida"] and e.acabado and e.bucles == [] and not canal.activo


def test_cambiar_la_opcion_durante_una_escena_se_aplica_sin_repetir(robot):
    p = partida(robot, voces_seguidas=False)
    hechos = []
    e = Ceremonia(p, "Cambio")
    for n in range(3):
        e.paso(0.1, str(n), lambda n=n: hechos.append(n))
    robot.app.abrir(e)
    e.actualizar(1000)
    assert hechos == []
    p.cfg["voces_seguidas"] = True
    e.actualizar(1)
    assert hechos == [0]
    p.cfg["voces_seguidas"] = False
    e.actualizar(1000)
    assert hechos == [0]
    robot.tecla(pygame.K_KP_ENTER)
    assert hechos == [0, 1]


def test_opcion_se_ve_y_se_cambia_sin_voces_grabadas(robot):
    robot.app.cfg["voces_grabadas"] = False
    cambio = cambiar_opcion(robot, "voces_seguidas", deshacer=False)
    assert cambio.antes is True and cambio.despues is False and cambio.seccion == "Voz"
    assert "ceremonias" in cambio.ayuda and "audiolibros" in cambio.ayuda
    assert "minijuegos" in cambio.ayuda


def test_audiolibro_real_espera_y_solo_premia_al_confirmar_el_final(robot):
    p = partida(robot, voces_seguidas=False)
    p.j.animo = 50
    b = B.libro("farera")
    e = B.leer(p, b)
    assert isinstance(e, CV.Escena)
    antes = p.j.stats.get("capitulos_escuchados", 0)
    for n in range(e.total):
        e.actualizar(10000)
        assert e.hechos == n and p.j.stats.get("capitulos_escuchados", 0) == antes
        robot.tecla(pygame.K_RETURN)
        assert e.hechos == n + 1
    e.actualizar(10000)
    assert not e.acabado and p.j.stats.get("capitulos_escuchados", 0) == antes
    robot.tecla(pygame.K_RETURN)
    assert e.acabado and p.bib()["progreso"]["farera"] == 1
    assert p.j.stats["capitulos_escuchados"] == antes + 1
    animo = p.j.animo
    e.acabar()
    e.actualizar(10000)
    assert p.j.stats["capitulos_escuchados"] == antes + 1 and p.j.animo == animo


def test_clase_real_espera_conserva_eleccion_y_no_duplica_credito(robot):
    p = partida(robot, dinero=10000, voces_seguidas=False)
    p.j.ciudadania = 100
    carrera = U.carrera("grado_enfermeria")
    assert p.uni_matricular(carrera) and p.uni_pagar(carrera)
    e = U.clase(p, p.lugares["sl_universidad"], carrera)
    assert isinstance(e, CV.Escena)
    pr = p.uni_prog(carrera["id"])
    while e.pasos:
        antes = e.hechos
        e.actualizar(10000)
        assert e.hechos == antes and pr["clases"] == 0
        robot.tecla(pygame.K_RETURN)
        assert e.hechos == antes + 1
        if isinstance(robot.app.pila[-1], Menu):
            elegir(robot, "Tomar apuntes")
            assert e.hechos == antes + 1
    assert pr["clases"] == 0 and not e.acabado
    robot.tecla(pygame.K_RETURN)
    assert e.acabado and pr["clases"] == 1 and pr["prep"] == U.AJ("prep_apuntes")
    e.acabar()
    assert pr["clases"] == 1 and p.j.stats["clases_universidad"] == 1


def test_juez_real_no_adelanta_cargos_ni_abogado_sin_intro(robot):
    p = partida(robot, voces_seguidas=False, justicia_carcel=True)
    comisaria = next(l for l in p.lugares.values() if l.tipo == "comisaria")
    p.jus_tras_detencion(comisaria, 3, (), 0, 0, 0, lambda: None)
    robot.tecla(pygame.K_RETURN)
    e = robot.app.pila[-1]
    assert isinstance(e, MJ.Escena) and e.titulo == "Juzgado de guardia"
    causa = p.jus_causa()
    for n in range(4):
        e.actualizar(10000)
        assert e.hechos == n and causa["abogado"] == ""
        robot.tecla(pygame.K_RETURN)
        assert e.hechos == n + 1
    assert isinstance(robot.app.pila[-1], Menu) and e.esperando
    robot.tecla(pygame.K_ESCAPE)
    assert causa["abogado"] == "oficio" and robot.app.pila[-1] is e
    e.actualizar(10000)
    assert not e.acabado
    robot.tecla(pygame.K_RETURN)
    assert e.acabado and isinstance(robot.app.pila[-1], Menu)
    assert robot.app.pila[-1].titulo.startswith("Fianza:")
