"""La comida a domicilio llega aunque el reloj se pare o vaya hacia atrás (1.8.7).

Antes el pedido solo miraba el reloj del juego: si la hora iba hacia atrás mientras venía (el truco de la hora, la hora
que corrige el servidor, una partida recuperada), el móvil se quedaba en «llega en unos 1 minutos» y no llegaba nunca.
Ahora cuenta también el tiempo que pasa jugando, y si el reloj retrocede, lo que faltaba se conserva.
"""
import pytest

from juego import domicilio as DO, mundo as M

from pruebas.test_171_tanda5 import _a, _empezar, _lugar


@pytest.fixture
def datos_de_serie():
    yield
    M.cargar_datos()


def _pedido(robot):
    p = _empezar(robot)
    casa = p.lugares["casa_abuela"]
    p.j.dinero = 100
    _a(p, casa, 3.0)
    assert p.pedir_domicilio([DO.carta(p)[0]])
    return p, casa


def test_si_el_reloj_va_hacia_atras_lo_que_faltaba_se_conserva(robot, datos_de_serie):
    p, _casa = _pedido(robot)
    d = p.j.pedido
    falta = d["llega"] - p._ahora()
    p.reloj = (p.reloj - 120.0) % 1440.0                     # dos horas atrás, como con el truco de la hora
    robot.frames(2)
    assert p.j.pedido is d
    assert d["llega"] - p._ahora() == pytest.approx(falta, abs=1.0)
    assert "minutos" in p.pedido_txt()


def test_si_el_reloj_se_para_llega_igual_con_el_tiempo_jugando(robot, datos_de_serie):
    p, _casa = _pedido(robot)
    d = p.j.pedido
    d["llega"] = p._ahora() + 10000.0                        # un reloj que no avanza: nunca alcanzaría la hora
    d["t_real"] = d["minutos"] * (1.0 + DO.AJ("margen_reloj") / 100.0) * p.segundos_por_minuto()
    robot.frames(3)
    assert p.j.pedido is None and "Llaman al timbre" in robot.dicho()


def test_el_repartidor_tampoco_espera_para_siempre_en_la_puerta(robot, datos_de_serie):
    p, casa = _pedido(robot)
    _a(p, _lugar(p, "banco"))
    d = p.j.pedido
    d["llega"] = p._ahora() - 0.1
    robot.frames(3)
    assert d["estado"] == "puerta"
    d["hasta"] = p._ahora() + 10000.0
    d["t_real"] += DO.AJ("espera_puerta") * (1.0 + DO.AJ("margen_reloj") / 100.0) * p.segundos_por_minuto()
    robot.frames(3)
    assert p.j.pedido is None


def test_al_final_dice_que_esta_a_punto_de_llegar_y_no_un_minuto_eterno(robot, datos_de_serie):
    p, _casa = _pedido(robot)
    d = p.j.pedido
    d["llega"] = p._ahora() + 0.5
    assert "a punto de llegar" in p.pedido_txt()
    d["llega"] = p._ahora() + 12
    assert "12 minutos" in p.pedido_txt()


def test_el_margen_sale_de_los_datos(datos_de_serie):
    d = M.cargar_datos(con_mods=False)
    assert d["domicilio"][0]["margen_reloj"] == DO.AJ._n["margen_reloj"] == 25
