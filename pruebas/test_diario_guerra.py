"""Las dos guerras se juegan dentro del diario sin sustituir los contratos ni la vida en 1929."""
import json

import pygame
import pytest

from juego import ciclo_vida as C, i18n, menus_historica, vidas_epocas as V
from pruebas.test_182_trucos import _poner
from pruebas.test_comunidades import elegir, fila
from pruebas.test_historica import partida
from pruebas.test_idiomas_familia_diario import _fragmento, _huecos
from pruebas.test_travesia_1912 import abrir
from pruebas.test_trayectoria import carrera, tarea


def diario(robot):
    p = partida(robot)
    abrir(robot, p)
    elegir(robot, "Continuar en 1929")
    robot.tecla(pygame.K_m)
    elegir(robot, "Vida y familia de 1929")
    elegir(robot, "Diario de guerra")
    return p


def destino(robot):
    robot.tecla(pygame.K_BACKQUOTE)
    robot.tecla(pygame.K_RETURN)


def test_servicio_en_el_anuario_respeta_el_contrato_y_no_se_cobra_dos_veces(robot):
    p = carrera(robot)
    assert not any("Diario de guerra" in o.texto for o in p.app.pila[-1].opciones)
    elegir(robot, "Trabajar en el vehículo")
    tarea(robot)
    tarea(robot)
    robot.tecla(pygame.K_f)
    elegir(robot, "Cobrar ")
    t = V.actual(p)["titanic"]["trayectoria"]
    assert t["anio"] == 1914
    p.cfg["permitir_trucos"] = True
    _poner(p, "teletransporte_u")
    viejo = fila(p, "Diario de guerra").accion
    elegir(robot, "Diario de guerra")
    elegir(robot, "Vida civil")
    elegir(robot, "Compartir")
    elegir(robot, "Ir al puesto")
    destino(robot)
    robot.tecla(pygame.K_f)
    elegir(robot, "Guardar partida")
    robot.tecla(pygame.K_ESCAPE)
    datos = json.loads(json.dumps(p.a_dict(), allow_nan=False))
    p.app.empezar_partida(datos)
    p = robot.p
    p.app.pila[:] = [p]
    robot.frames(3)
    viejo()
    assert "1914" in p.app.pila[-1].titulo
    inicial = p.j.dinero
    elegir(robot, "Diario de guerra")
    elegir(robot, "Ir al puesto")
    destino(robot)
    saldo = p.j.dinero
    assert saldo > inicial and "Servicio cumplido" in fila(p, "Servicio cumplido").texto
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Continuar en 1929")
    elegir(robot, "Ir a 1929")
    menus_historica.abrir(p.sis.historica)
    elegir(robot, "Diario de guerra")
    elegir(robot, "Primera Guerra Mundial")
    elegir(robot, "1914")
    assert fila(p, "Servicio cumplido") and p.j.dinero == saldo
    assert C.edad(p) == 35 and len(V.actual(p)["titanic"]["trayectoria"]["prensa"]) == 1


@pytest.mark.parametrize("militar", (False, True))
def test_doce_fechas_dos_oficios_y_cartillas_sin_saltar_a_1945(robot, militar):
    p = diario(robot)
    p.cfg["pacifismo"] = not militar
    assert not p.truco("teletransporte_u")
    antes = (p.dia, p.reloj, C.edad(p), p.mundo, p.j.x, p.j.y, list(p.completadas))
    ingresos = p.j.dinero
    for nombre, anios in (("Primera", range(1914, 1919)), ("Segunda", range(1939, 1946))):
        elegir(robot, nombre)
        for anio in anios:
            elegir(robot, str(anio))
            elegir(robot, "Servicio combatiente" if militar else "Vida civil")
            f = next(a for a in p.datos["historica"][0]["guerras"] if a["anio"] == anio)
            assert bool(f["cupos"]) == (anio == 1918 or anio >= 1940)
            assert not any(o.texto.startswith("Ir al puesto") for o in p.app.pila[-1].opciones)
            usar = fila(p, "Reservar").accion
            p.j.hambre = 90
            elegir(robot, "Reservar")
            assert p.j.hambre < 90
            r = V.actual(p)["guerras"][str(anio)]
            usar()
            assert r["casa"] == 1
            p.j.animo = 30
            for i in range((f["cupos"] or 2) - 1):
                elegir(robot, "Compartir")
            assert p.j.animo > 30
            assert not any(o.texto.startswith("Compartir") for o in p.app.pila[-1].opciones)
            abrir_plano = fila(p, "Ir al puesto").accion
            elegir(robot, "Ir al puesto")
            robot.tecla(pygame.K_u)
            robot.frames(30, dt=.1)
            robot.tecla(pygame.K_RETURN)
            robot.tecla(pygame.K_u)
            robot.frames(30, dt=.1)
            if militar:
                for k in (pygame.K_z, pygame.K_SPACE, pygame.K_z, pygame.K_SPACE):
                    robot.tecla(k)
            robot.tecla(pygame.K_RETURN)
            ingresos += f["paga"]
            abrir_plano()
            assert r["cumplido"] and p.j.dinero == ingresos and fila(p, "Servicio cumplido")
            robot.tecla(pygame.K_ESCAPE)
        robot.tecla(pygame.K_ESCAPE)
    assert len(V.actual(p)["guerras"]) == 12
    assert (p.dia, p.reloj, C.edad(p), p.mundo, p.j.x, p.j.y, p.completadas) == antes


def test_pacifismo_y_diario_opcional_sin_perder_el_reparto(robot):
    p = diario(robot)
    elegir(robot, "Segunda")
    elegir(robot, "1939")
    elegir(robot, "Servicio combatiente")
    elegir(robot, "Compartir")
    salir = fila(p, "Ir al puesto").accion
    p.cfg["pacifismo"] = True
    salir()
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "1939")
    assert not any(o.texto.startswith("Servicio combatiente") for o in p.app.pila[-1].opciones)
    elegir(robot, "Vida civil")
    assert V.actual(p)["guerras"]["1939"]["vecinos"] == 1
    elegir(robot, "Ir al puesto")
    robot.tecla(pygame.K_ESCAPE)
    for _ in range(5):
        robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p
    p.cfg["epoca_guerras"] = False
    menus_historica.abrir(p.sis.historica)
    assert not any(o.texto.startswith("Diario de guerra") for o in p.app.pila[-1].opciones)
    assert V.actual(p)["guerras"]["1939"]["rol"] == "civil"


def test_cambiar_antes_del_primer_objetivo_y_guardar_al_final(robot):
    p = diario(robot)
    elegir(robot, "Segunda")
    elegir(robot, "1940")
    elegir(robot, "Servicio combatiente")
    elegir(robot, "Reservar")
    anterior = fila(p, "Ir al puesto").accion
    elegir(robot, "Cambiar a")
    anterior()
    assert "Vida civil" in fila(p, "Ir al puesto").texto
    assert "Cupones disponibles: 1." in fila(p, "Cartilla de racionamiento").texto
    elegir(robot, "Ir al puesto")
    for _ in range(2):
        robot.tecla(pygame.K_u)
        robot.frames(30, dt=.1)
        robot.tecla(pygame.K_RETURN)
    assert "Vida civil" in fila(p, "Servicio cumplido").texto
    pagina = p.app.pila[-1]
    elegir(robot, "Guardar partida")
    assert p.app.pila[-2] is pagina
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is pagina


def test_ordenes_y_desenlace_en_ingles_por_el_movil(robot, monkeypatch):
    p = partida(robot)
    abrir(robot, p)
    elegir(robot, "Continuar en 1929")
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar("en") == "en"
        robot.tecla(pygame.K_m)
        for texto in ("Life and family in 1929", "War diary", "First World War", "1914", "Civilian life",
                      "Share one portion", "Head out on duty"):
            elegir(robot, texto)
        assert "passenger list" in robot.dicho()
        for _ in range(2):
            robot.tecla(pygame.K_u)
            robot.frames(30, dt=.1)
            robot.tecla(pygame.K_RETURN)
        assert "whistle" in fila(p, "Duty complete").texto
    finally:
        i18n.cargar(anterior)


@pytest.mark.parametrize("idioma", ("en", "de", "pl", "pt", "ru", "vi", "zh"))
def test_traduccion_de_las_dos_guerras(monkeypatch, idioma):
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar(idioma) == idioma
        for nombre in ("diario_guerra", "frentes_plano", "guerras_relato"):
            textos = _fragmento(idioma, nombre)
            assert set(textos) == set(_fragmento("en", nombre))
            for original, destino in textos.items():
                assert destino.strip() and i18n.tr(original) == destino
                assert _huecos(original) == _huecos(destino)
    finally:
        i18n.cargar(anterior)
