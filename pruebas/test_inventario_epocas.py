"""Cruces reales, conmutación, persistencia y propiedad única."""
import copy

import pytest

from pruebas.test_182_trucos import _poner
from pruebas.test_historica import partida, pasado, ir
from juego import vidas_epocas as V, carga_epocas as carga


@pytest.mark.parametrize("genero", ("h", "m"))
def test_dos_vidas_un_inventario_y_un_solo_consumo(robot, genero):
    p = partida(robot)
    p.j.genero = genero
    assert not p.truco("inventario_epocas")
    _poner(p, "inventario_epocas")
    p.j.objetos["linterna"] = 7
    p.j.mochila = [{"id": "reloj", "robado": True}]
    p.j.encima = [{"id": "pan", "n": 2, "cad": p.dia + 3}]
    p.j.armas["pistola"] = {"cargador": 3, "reserva": 10}
    p.j.arma = "pistola"
    p.j.equipo_buceo = True
    p.j.paracaidas = 2
    pasado(p)
    assert p.truco("inventario_epocas") and p.j.dinero != 50000
    assert p.j.objetos["linterna"] == 7 and p.j.arma == "pistola"
    assert p.j.encima[0]["cad"] == p.dia + 3 and p.j.equipo_buceo
    assert "linterna" not in V.actual(p)["perfiles"][V.PRESENTE]["objetos"]
    p.j.objetos["linterna"] -= 1
    p.j.mochila.clear()
    p.j.armas["pistola"]["reserva"] -= 2
    p.j.paracaidas -= 1
    p.j.dinero = 80
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    ir(p, "casa_abuela")
    assert p.j.dinero == 50000 and p.j.objetos["linterna"] == 6
    assert not p.j.mochila and p.j.paracaidas == 1
    assert p.j.armas["pistola"]["reserva"] == 8
    assert len(p.j.encima) == 1 and p.j.encima[0]["cad"] == p.dia + 3
    pasado(p)
    assert p.j.dinero == 80 and p.j.objetos["linterna"] == 6
    p.truco_alternar("inventario_epocas")
    ir(p, "casa_abuela")
    assert not p.j.objetos.get("linterna") and "pistola" not in p.j.armas
    assert not p.j.encima and not p.j.paracaidas and not p.j.equipo_buceo
    pasado(p)
    assert p.j.objetos["linterna"] == 6 and p.j.paracaidas == 1


def test_empezar_en_el_pasado_fusiona_sin_duplicar(robot):
    p = partida(robot)
    p.j.objetos["linterna"] = 2
    pasado(p)
    assert not p.j.objetos.get("linterna")
    p.j.objetos["linterna"] = 3
    _poner(p, "inventario_epocas")
    ir(p, "casa_abuela")
    assert p.j.objetos["linterna"] == 5
    p.cfg["permitir_trucos"] = False
    pasado(p)
    assert not p.j.objetos.get("linterna")
    ir(p, "casa_abuela")
    assert p.j.objetos["linterna"] == 5


def test_carga_manual_no_se_duplica_al_compartir(robot):
    p = partida(robot)
    p.j.objetos["botiquin"] = 4
    assert carga.guardar(p, "objeto", "botiquin")
    _poner(p, "inventario_epocas")
    pasado(p)
    assert p.j.objetos["botiquin"] == 5 and not carga.consultar(p)
    ir(p, "casa_abuela")
    assert p.j.objetos["botiquin"] == 5 and not carga.consultar(p)
