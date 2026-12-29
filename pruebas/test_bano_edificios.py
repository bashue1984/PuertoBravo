"""Un servicio por local, incluso cuando abre un menú propio en lugar del menú común."""
import pytest

from ayudas import elegir
from juego import menus_lugar
from juego.aspersores import ABONO, HIERBA
from juego.menus import Menu
from pruebas.test_181_iglesias import _a_la_iglesia, _partida
from pruebas.test_menus_comercio_local import _base
from pruebas.test_servicios_carretera import nueva, DESCANSO


def _visita(robot, destino):
    if destino == "comercio":
        return _base(robot)
    if destino == "descanso":
        return nueva(robot, DESCANSO, vehiculo=False)
    p = _partida(robot, vida_realista=True, horarios="apagado")
    if destino == "iglesia":
        _, l = _a_la_iglesia(robot, p, hora=11 * 60)
    else:
        l = p.lug(destino) if destino != "banco" else next(l for l in p.mundo.lugares.values() if l.tipo == "banco")
        p.j.x, p.j.y = l.x, l.y
    return p, l


def _filas(m):
    return [o.texto for o in m.opciones if o.texto.startswith(("Ir al baño", "Recargar Esparcidor", "Recargar Pulverizador"))]


@pytest.mark.parametrize("destino", ["iglesia", "comercio", "descanso", "casa_abuela", "banco", "bolera_pb"])
def test_cada_menu_ofrece_una_visita_y_una_recarga_por_herramienta(robot, destino):
    p, l = _visita(robot, destino)
    for ident in (ABONO, HIERBA):
        p.dar_arma(ident)
        p.j.armas[ident]["cargador"] = 0
    p.j.bano.ganas = 80 if destino == "bolera_pb" else 0
    p.j.dinero = 200
    menus_lugar.lugar(p, l)
    m = p.app.pila[-1]
    assert isinstance(m, Menu)
    assert len(_filas(m)) == (3 if p.j.bano.ganas else 0)
    p.j.bano.ganas = 80
    for _ in range(2):
        m.refrescar(False)
        filas = _filas(m)
        assert len(filas) == len(set(filas)) == 3, filas
    coste = p.sis.bano.precio(l)
    elegir(robot, "Recargar Pulverizador")
    assert p.j.bano.ganas == 0 and p.j.dinero == 200 - coste and not _filas(m)
    assert p.j.armas[ABONO]["cargador"] == 0 and p.j.armas[HIERBA]["cargador"] == 1


def test_una_iglesia_cerrada_no_da_acceso_al_bano(robot):
    p = _partida(robot, vida_realista=True)
    _, l = _a_la_iglesia(robot, p, hora=23 * 60)
    p.j.bano.ganas = 80
    menus_lugar.lugar(p, l)
    assert p.app.pila[-1] is p and p.j.bano.ganas == 80
