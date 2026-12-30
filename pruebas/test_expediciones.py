"""Mapas del Jurásico y del glaciar. Los turnos solo pasan en la expedición elegida."""
import json

import pygame
import pytest

from juego import ecologia_local as EL, i18n
from pruebas.test_182_trucos import _poner
from pruebas.test_comunidades import elegir, fila
from pruebas.test_cronicas_mundo import tomo
from pruebas.test_idiomas_familia_diario import _fragmento, _huecos
from pruebas.test_refugios_epocas import andar


@pytest.mark.parametrize("titulo,anio,amenaza,habitat", [
    ("Jurásico temprano", -183000000, "supererupcion", "selva"),
    ("Jurásico tardío", -150000000, "", "lago"),
    ("Edad de Hielo", -21000, "glaciacion", "polar")])
def test_rescate_turnos_y_reanudacion(robot, titulo, anio, amenaza, habitat):
    p = tomo(robot)
    p.cfg["viajeros_epocas"] = True
    p.cfg["fenomenos_locales"] = True
    p.cfg["servicios_urbanos"] = True
    fecha = p.dia, p.reloj, p.mundo, p.pos(), p.j.dinero
    elegir(robot, titulo)
    cap = p.app.pila[-1]
    if anio == -21000:
        elegir(robot, "Recoger equipo")
        assert "hist_venablo" in p.j.armas
    elegir(robot, "Explorar el mapa")
    mapa = p.app.pila[-1]
    assert mapa.viajeros.activa()
    robot.app.voz.registro.clear()
    robot.tecla(pygame.K_j)
    assert mapa.viajeros.salidas[str(anio)][0] in robot.dicho()
    robot.tecla(pygame.K_F1)
    assert "I lee el cuaderno" in robot.dicho()
    d = cap.d
    e = EL.Paraje(p, anio)
    if amenaza:
        assert e.d["riesgos"]["global"] == amenaza
    andar(robot)
    robot.tecla(pygame.K_RETURN)
    assert d["hallazgo"] and d["raciones"] == 2 and d["jornadas"] == 1
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Explorar el mapa")
    s = p.app.pila[-1]
    assert s.pos == mapa.puntos[1] and s.destino == 2
    andar(robot)
    repetir = fila(p, cap.f["rescate"]).accion
    elegir(robot, cap.f["rescate"])
    repetir()
    assert d["rescate"] and d["raciones"] == 0 and d["jornadas"] == 2
    assert e.d["reservas"][habitat]
    andar(robot)
    robot.tecla(pygame.K_RETURN)
    assert d["paso"] == 2 and d["jornadas"] == 2
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_r)
    assert d["raciones"] == 1 and d["jornadas"] == 3
    robot.tecla(pygame.K_RETURN)
    robot.tecla(pygame.K_RETURN)
    robot.tecla(pygame.K_i)
    assert d["paso"] == 3 and d["avistados"] == cap.f["especies"]
    assert d["jornadas"] == 4 and e.d["riesgos"]["ultimo"] == 4
    if amenaza:
        assert e.d["riesgos"]["evacuado"]
    robot.tecla(pygame.K_ESCAPE)
    assert "Expedición terminada." in fila(p, "Jornadas locales").texto
    elegir(robot, "Naturaleza y poblados")
    elegir(robot, EL.SITIOS[habitat])
    assert p.app.pila[-1].titulo == EL.SITIOS[habitat]
    if habitat in ("lago", "polar"):
        elegir(robot, "Recorrer la senda")
        for _ in range(3):
            andar(robot)
        assert p.app.pila[-1].completo
    assert fecha == (p.dia, p.reloj, p.mundo, p.pos(), p.j.dinero)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    assert robot.p.j.comunidad.bienestar["viajes"][str(anio)] == d
    assert EL.Paraje(robot.p, anio).d["reservas"][habitat]


def test_provisiones_infinitas_y_alertas_desactivadas(robot):
    p = tomo(robot)
    p.cfg["fenomenos_locales"] = False
    _poner(p, "alimentos_infinitos", "teletransporte_u")
    elegir(robot, "Jurásico temprano")
    cap = p.app.pila[-1]
    elegir(robot, "Explorar el mapa")
    for n in (1, 2, 3):
        robot.tecla(pygame.K_BACKQUOTE)
        assert cap.d["posicion"] == list(p.app.pila[-1].puntos[n])
        robot.tecla(pygame.K_RETURN)
        if n == 2:
            elegir(robot, cap.f["rescate"])
        else:
            robot.tecla(pygame.K_RETURN)
    assert cap.d["jornadas"] == 3 and cap.d["raciones"] == 3 and cap.d["rescate"]
    assert "riesgos" not in EL.Paraje(p, cap.f["anio"]).d


def test_sin_servicios_ni_trucos_no_se_bloquea_el_relato(robot):
    p = tomo(robot)
    p.cfg["servicios_urbanos"] = p.cfg["permitir_trucos"] = False
    elegir(robot, "Edad de Hielo")
    cap = p.app.pila[-1]
    elegir(robot, "Explorar el mapa")
    for _ in range(3):
        andar(robot)
        robot.tecla(pygame.K_RETURN)
    assert cap.d["paso"] == 3 and cap.d["raciones"] == 0 and not cap.d.get("rescate")


def test_lote_glacial_compartido_con_la_edad_de_piedra(robot):
    p = tomo(robot)
    for capitulo in ("Edad de Hielo", "Edad de Piedra"):
        elegir(robot, capitulo)
        elegir(robot, "Recoger equipo")
        assert p.j.comunidad.nucleo["lotes_historicos"] == [-300000]
        robot.tecla(pygame.K_ESCAPE)


def test_cuaderno_en_ingles(robot, monkeypatch):
    p = tomo(robot)
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar("en") == "en"
        for origen, destino in _fragmento("en", "expediciones").items():
            assert _huecos(origen) == _huecos(destino) and i18n.tr(origen) == destino
        elegir(robot, "Jurásico tardío")
        elegir(robot, "Explore the map")
        robot.tecla(pygame.K_F1)
        assert "Press I to read" in robot.dicho()
        andar(robot)
        elegir(robot, "Trace the fossil footprint")
        robot.tecla(pygame.K_i)
        assert "Tracing of a fossil footprint" in robot.dicho() and "Diplodocus" in robot.dicho()
        assert p.app.pila[-1].pagina.d["paso"] == 1
    finally:
        i18n.cargar(anterior)
