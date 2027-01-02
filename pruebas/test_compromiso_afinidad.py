"""La pareja habitual del núcleo conserva sus límites en las rutas civil y religiosa."""
import pytest

from juego import menus_iglesia as MI
from pruebas.test_181_iglesias import _a_la_iglesia
from pruebas.test_bodas_nucleo import _alta
from pruebas.test_nucleo_leal import partida
from pruebas.test_pareja_viva import _ficha, _pareja, _textos


def _inicio(robot):
    p = partida(robot, pareja_familiar=True, mi_genero="h", atraccion="mujeres", boda_iglesia_casados=True)
    r = _alta(p, "Pilar", "m", "h")
    _pareja(p, "Pilar", 100)
    p.j.dinero = 5000
    return p, r, p.persona_social("Pilar")


def test_la_ficha_y_la_pedida_respetan_la_atraccion_actual(robot):
    p, r, pers = _inicio(robot)
    m = _ficha(robot, p, "Pilar")
    assert "Pedirle que os prometáis" in _textos(robot)
    p.cfg["atraccion"] = "hombres"
    m.refrescar(False)
    assert "Pedirle que os prometáis" not in _textos(robot)
    p.hon_comprometerse(pers)
    assert not r.get("compromiso") and not p.j.stats.get("compromisos")
    p.cfg["atraccion"] = "mujeres"
    p.hon_comprometerse(pers)
    assert r["compromiso"] == "prometidos"


def test_si_cambia_la_afinidad_no_se_cobra_ni_se_celebra_la_boda_civil(robot):
    p, r, pers = _inicio(robot)
    r.update(compromiso="prometidos", compromiso_dia=p.dia - 20)
    assert not p.hon_boda_motivo(pers)
    m = _ficha(robot, p, "Pilar")
    assert any(t.startswith("Casaros: una boda sencilla") for t in _textos(robot))
    r["contacto"]["le_atraen"] = "m"
    m.refrescar(False)
    assert not any(t.startswith("Casaros") for t in _textos(robot))
    p.hon_casarse(pers)
    assert p.j.dinero == 5000 and r["compromiso"] == "prometidos" and not p.j.stats.get("bodas")


def test_rechazar_la_boda_no_borra_el_matrimonio_civil_anterior(robot):
    p, r, pers = _inicio(robot)
    r["contacto"]["quiere_casarse"] = False
    p.hon_comprometerse(pers)
    assert not r.get("compromiso")
    r.update(compromiso="casados", boda_dia=p.dia - 5)
    _ficha(robot, p, "Pilar")
    assert any(t.startswith("Estáis casados desde") for t in _textos(robot))
    assert not MI.opcion_boda_pareja(p, pers) and MI._motivo(p, pers)
    assert p.j.pareja == "Pilar" and r["boda_dia"] == p.dia - 5


@pytest.mark.parametrize("estado", ["prometidos", "casados"])
def test_la_iglesia_revalida_fecha_y_votos_sin_borrar_la_historia(robot, estado):
    p, r, pers = _inicio(robot)
    r.update(compromiso=estado, compromiso_dia=p.dia - 20)
    ig, l = _a_la_iglesia(robot, p)
    assert MI._ops_boda(p, ig, l, lambda: None)
    MI.fijar_boda(p, ig, l, pers, lambda: None)
    fecha = p.app.pila[-1]
    p.cfg["atraccion"] = "hombres"
    fecha.opciones[0].accion()
    assert not p.igl_boda() and not MI._ops_boda(p, ig, l, lambda: None)
    if p.app.pila[-1] is fecha:
        p.app.cerrar(fecha)
    p.cfg["atraccion"] = "mujeres"
    MI.boda(p, ig, l, pers)
    escena = p.app.pila[-1]
    assert isinstance(escena, MI.Ceremonia) and p.j.dinero == 5000 - ig["boda_precio"]
    r["contacto"]["le_atraen"] = "m"
    escena.acabar()
    assert p.j.dinero == 5000 and not r.get("boda_iglesia")
    assert p.j.pareja == "Pilar" and r["compromiso"] == estado and not p.j.stats.get("bodas_iglesia")
