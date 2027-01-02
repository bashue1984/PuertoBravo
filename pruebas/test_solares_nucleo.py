"""La base deja una puerta recuperable cuando cambia el dominio camino del GPS."""
import pygame
import pytest

from juego import modo_banda, sedes_banda as S, banda_propia as BP
from pruebas.ayudas.menus import elegir
from pruebas.test_directorio_bandas import _inicio, _abrir, _filas
from pruebas.test_sedes_recuperadas import _recargar, _tiene, _visitar


def _desaparecer(robot, *, lejos=False, antes=True):
    p = _inicio(robot)
    assert modo_banda.elegir(p, "nucleo")
    if lejos:
        p.cambiar_mapa("monteferro", 100, 100)
    menu = _abrir(robot, True)
    fila = next(o for o in _filas(menu) if o.lugar.mapa == "puerto_bravo" and o.lugar.tipo == "base_rival")
    l = fila.lugar
    fila.accion()
    if not antes:
        robot.tecla(pygame.K_BACKQUOTE)
    p.j.territorios.extend(b["id"] for b in p.mapas["puerto_bravo"].barrios)
    if antes:
        robot.tecla(pygame.K_BACKQUOTE)
    else:
        p.sis.sedes.colocar()
    assert p.mundo.id == l.mapa and p.pos() == (l.x, l.y)
    sitio = p.lugar_al_alcance()
    assert sitio and sitio.d.get("solar_de") == l.id, (sitio, l.id)
    return p, sitio


@pytest.mark.parametrize("lejos,antes", [(False, True), (False, False), (True, True)])
def test_tomar_en_el_mismo_sitio_y_recargar(robot, lejos, antes):
    p, l = _desaparecer(robot, lejos=lejos, antes=antes)
    saldo = p.j.dinero
    robot.tecla(pygame.K_RETURN)
    assert _tiene(p.app.pila[-1], "Construir una base militar del núcleo al máximo")
    viejo = p.app.pila[-1].opciones[0].accion
    elegir(robot, "Construir una base militar del núcleo al máximo")
    viejo()
    assert _tiene(p.app.pila[-1], "Abrir Frente Sonoro")
    x, = p.sis.sedes.lista()
    assert x["nucleo_leal"] and x["militar"] and x["solar"] == l.id
    assert x["tipo"] == BP.SEDES[-1]["id"] and x["resistencia"] == S.AJ.entero("resistencia_max")
    assert p.j.dinero == saldo and l.id not in p.lugares
    robot.tecla(pygame.K_ESCAPE)
    p = _recargar(robot, p)
    assert p.sis.sedes.lista() == [x] and l.id not in p.lugares
    nueva = p.lugares[S.PREFIJO + str(x["uid"])]
    assert (nueva.x, nueva.y) == (l.x, l.y)
    assert _tiene(_visitar(p, nueva), "Abrir Frente Sonoro")
    robot.tecla(pygame.K_ESCAPE)
    p.j.territorios.clear()
    p.sis.sedes.colocar(forzar=True)
    assert [a.id for a in p.mundo.lugares.values()
            if a.tipo in ("sede_banda", "base_rival") and (a.x, a.y) == (l.x, l.y)] == [nueva.id]


def test_si_vuelve_la_banda_o_te_marchas_se_anula_la_oferta(robot):
    p, l = _desaparecer(robot)
    _visitar(p, l)
    p.j.x += 100
    elegir(robot, "Construir una base militar")
    assert not p.sis.sedes.lista()
    p.j.x = l.x
    p.j.territorios.clear()
    elegir(robot, "Construir una base militar")
    assert not p.sis.sedes.lista()
    robot.tecla(pygame.K_ESCAPE)
    p.sis.sedes.colocar()
    assert p.lugares[l.id].d.get('banda') and not p.lugares[l.id].d.get('solar_de')
    assert (p.lugares[l.id].x, p.lugares[l.id].y) == (l.x, l.y)
