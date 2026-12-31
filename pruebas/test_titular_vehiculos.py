"""La búsqueda no impide usar la empresa de grúas ni trabajar en el concesionario propio."""
import pytest

from juego import combustible, menus_extra, menus_lugares
from pruebas.ayudas import elegir
from pruebas.test_170 import _coche
from pruebas.test_transportes_propietarios import _buscado


@pytest.mark.parametrize("modelo", ["sedan", "coche_electrico"])
def test_asistencia_solo_con_grua_local_propia(robot, modelo):
    p, otro = _buscado(robot, "concesionario")
    p.cfg["combustible"] = True
    v = _coche(p, modelo)
    v.litros, v.seco = 0., True
    p.j.propiedades.append(otro.id)
    dinero, reloj = p.j.dinero, p.reloj
    menus_extra.servicios(p)
    menu = elegir(robot, "Asistencia en carretera")
    assert p.app.pila[-1] is menu and v.seco and v.litros == 0
    assert (p.j.dinero, p.reloj) == (dinero, reloj)
    p.j.propiedades.append("pb_gruas")
    elegir(robot, "Asistencia en carretera")
    assert p.app.pila[-1] is p and not v.seco and v.litros == combustible.LITROS_ASISTENCIA
    assert (p.j.dinero, p.reloj, p.j.estrellas) == (dinero - combustible.PRECIO_ASISTENCIA, reloj + 30, 5)


def test_turno_de_venta_conserva_la_sede_al_cerrar_el_menu(robot):
    p, l = _buscado(robot, "concesionario")
    p.j.propiedades.append("pb_gruas")
    p.reloj = 600
    dinero, reloj = p.j.dinero, p.reloj

    def vender():
        p.entrar_interior(l)
        menus_lugares.concesionario(p, l)
        elegir(robot, "Trabajar aquí de vendedor")
        assert p.app.pila[-1] is p and p._local is None

    vender()
    assert (p.j.dinero, p.reloj) == (dinero, reloj) and p.j.jornada_dia != p.dia
    p.j.propiedades.append(l.id)
    p.jornada("mecanico", "Ayudante", 105, 0)
    assert (p.j.dinero, p.reloj) == (dinero, reloj) and p.j.jornada_dia != p.dia
    vender()
    assert p.j.dinero > dinero and p.reloj == reloj + 480
    assert p.j.jornada_dia == p.dia and p.j.estrellas == 5
    cobrado = p.j.dinero
    vender()
    assert (p.j.dinero, p.reloj) == (cobrado, reloj + 480)
