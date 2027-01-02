"""La dirección se conserva al quedar libre, cambiar de manos o necesitar obras."""
import pygame
import pytest

from juego import bases_fijas as BF, conservacion_urbana as CU, sedes_banda as S, modo_banda
from pruebas.ayudas.menus import elegir
from pruebas.test_solares_nucleo import _desaparecer
from pruebas.test_185_sedes import _banda, _comprar
from pruebas.test_directorio_bandas import _inicio
from pruebas.test_sedes_recuperadas import _recargar, _visitar


def _averiada(robot):
    p, l = _desaparecer(robot)
    for k in ("servicios_urbanos", "conservacion_urbana", "danos_urbanos"):
        p.cfg[k] = True
    assert CU.desgaste(p, l.id, 100, "incendio") == 100
    assert not CU.abierto(p, l.id) and BF.precio(p, l) > 0
    return p, l


@pytest.mark.parametrize("nucleo", [True, False])
def test_obras_presupuesto_y_abandono(robot, nucleo):
    p, l = _averiada(robot)
    if not nucleo:
        modo_banda.elegir(p, "regular")
        assert not modo_banda.nucleo(p)
    p.j.dinero = p.j.banco = 0
    robot.tecla(pygame.K_RETURN)
    texto = "Construir una base militar" if nucleo else "Reclamar para tu banda"
    menu = p.app.pila[-1]
    assert "Reparar y reclamar" in menu.opciones[0].texto
    elegir(robot, texto)
    assert not p.sis.sedes.lista() and not CU.salud(p, l.id)
    p.j.dinero = 10000
    CU.datos(p)["estado"][l.id] = 40
    elegir(robot, texto)
    assert not p.sis.sedes.lista() and p.j.dinero == 10000
    robot.tecla(pygame.K_ESCAPE)
    coste = BF.precio(p, l)
    _visitar(p, l)
    elegir(robot, texto)
    x, = p.sis.sedes.lista()
    assert x["militar"] is nucleo and x["base_rival"] == l.id
    assert p.j.dinero == 10000 - coste and CU.salud(p, l.id) == 100
    sede = p.lugares[S.PREFIJO + str(x["uid"])]
    assert not p.sis.sedes.mover(x, p.mundo, p.mundo.barrios[-1])
    assert CU.desgaste(p, sede.id, 18, "incendio") == 18
    elegir(robot, "Dejar la base sin dueño")
    elegir(robot, "No")
    assert p.sis.sedes.lista()
    elegir(robot, "Dejar la base sin dueño")
    elegir(robot, "Sí")
    assert not p.sis.sedes.lista() and not p.bp()["sede"]
    p = _recargar(robot, p)
    sitio = p.lugares[l.id]
    assert sitio.d["solar_de"] == l.id and sitio.d["desc"] == l.d["desc"]
    assert CU.salud(p, l.id) == 82 and CU.salud(p, sede.id) == 100
    assert (sitio.x, sitio.y) == (l.x, l.y)


@pytest.mark.parametrize("militar", [True, False])
def test_obras_por_nuevo_ocupante(robot, militar):
    p, l = _averiada(robot)
    saldo = p.j.dinero
    if militar:
        _visitar(p, l)
        elegir(robot, "Ceder la base al ejército actual")
    else:
        p.j.territorios.clear()
        p.sis.sedes.colocar()
    assert CU.salud(p, l.id) == 0
    p.sis.sedes._al_dia(p.dia + 1)
    assert CU.salud(p, l.id) == 100 and p.j.dinero == saldo
    p = _recargar(robot, p)
    actual = p.lugares[l.id]
    r = p.j.sedes.parcelas[p.sis.sedes._clave(l.mapa, l.id)]
    assert r["obras"] > 0
    assert r["reparo"] == ("ejercito" if militar else actual.d["banda"])
    assert bool(actual.d.get("ejercito")) is militar
    assert (actual.x, actual.y) == (l.x, l.y)


def test_mudanza_sin_perder_solar_ni_llevarse_las_averias(robot):
    p = _banda(_inicio(robot))
    _comprar(p)
    s = p.sis.sedes
    x, = s.lista()
    ident = S.PREFIJO + str(x["uid"])
    l = p.lugares[ident]
    p.cfg["servicios_urbanos"] = p.cfg["conservacion_urbana"] = True
    CU.datos(p).setdefault("estado", {})[ident] = 55
    otro = next(b for b in p.mundo.barrios if b["id"] != x["barrio"])
    s.mover(x, p.mundo, otro)
    solar, = [a for a in s.directorio() if a.d.get("solar_de") and (a.x, a.y) == (l.x, l.y)]
    assert CU.salud(p, solar.id) == 55 and CU.salud(p, ident) == 100
    p.cambiar_mapa("monteferro", 100, 100)
    p = _recargar(robot, p)
    s = p.sis.sedes
    ficha, = [a for a in s.directorio() if a.id == solar.id and a.mapa == l.mapa]
    assert (ficha.x, ficha.y) == (l.x, l.y)
    p.cambiar_mapa(l.mapa, l.x, l.y)
    assert CU.salud(p, solar.id) == 55 and p.lugares[solar.id].d["solar_de"] == solar.id
