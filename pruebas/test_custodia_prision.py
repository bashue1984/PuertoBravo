"""Tras la fuga se recuperan también las armas incautadas, sin duplicar el equipo ni devolver el botín."""
from copy import deepcopy

import pytest

from juego import combate_interiores as CI, custodia_prision as CP, prision_prologo as PP
from juego.estado_proteccion import nueva
from pruebas.test_181_justicia_carcel import _partida, _hasta_elegir
from pruebas.test_prision_prologo import preparar


def _equipo(p):
    j = p.j
    j.carnes.tiene.append("armas")
    j.armas["pistola"] = {"cargador": 3, "reserva": 11}
    j.armas["granada"] = {"cargador": 1, "reserva": 2}
    j.proteccion.puesta["cuerpo"] = dict(nueva("chaleco", 90, 47), rep=4)
    j.proteccion.encima = [nueva("casco", 40, 21)]
    j.objetos["botiquin"] = 3


def _arresto(robot, golpe=False):
    p = _partida(robot, carnes="realista")
    _equipo(p)
    p.j.estrellas = 5
    if golpe:
        p.pd_detener_golpe("rendicion")
    else:
        p.detener(sin_trato=True, rendicion=True)
    _hasta_elegir(robot)
    assert "pistola" not in p.j.armas and "granada" not in p.j.armas
    assert not p.j.proteccion.puesta and not p.j.proteccion.encima
    cargos = [c["t"] for c in p.jus_causa()["cargos"] if c["id"] == "armas"]
    assert len(cargos) == 1 and p.armas_d["granada"]["nombre"] in cargos[0]
    assert p.armas_d["pistola"]["nombre"] not in cargos[0]
    return p


def _comprobar(p, *, fuga=False):
    assert p.j.armas["pistola"] == {"cargador": 3, "reserva": 11}
    if fuga:
        assert p.j.armas["granada"] == {"cargador": 1, "reserva": 2}
    else:
        assert "granada" not in p.j.armas
    assert p.j.proteccion.puesta == {"cuerpo": dict(nueva("chaleco", 90, 47), rep=4)}
    assert p.j.proteccion.encima == [nueva("casco", 40, 21)]


@pytest.mark.parametrize("golpe", [False, True])
def test_sentencia_devuelve_solo_el_deposito_una_vez(robot, golpe):
    p = _arresto(robot, golpe)
    p.jus_fallo(p.jus_causa(), "carcel", 7, False)
    p.jus_ingresar(7)
    p.jus_preso()["peculio"] = 31
    p.j.objetos["botiquin"] -= 1
    p.j.de_dict(deepcopy(p.j.a_dict()))
    dinero = p.j.dinero
    p.jus_liberar()
    p.jus_liberar()
    _comprobar(p)
    assert p.j.objetos["botiquin"] == 2 and p.j.dinero == dinero + 31


def test_fuga_devuelve_el_deposito_al_volver_sin_reingresar(robot):
    p = _arresto(robot)
    p.jus_fallo(p.jus_causa(), "carcel", 8, False)
    p.jus_ingresar(8)
    _hasta_elegir(robot)
    p.jus_preso()["peculio"] = 22
    dinero = p.j.dinero
    p.jus_fuga_hecha()
    assert p.j.dinero == dinero + 22 and "pistola" not in p.j.armas
    fuga = deepcopy(p.jus()["fugado"])
    l = p.lugares["mf_prision"]
    p.teletransportar(l.x, l.y)
    assert CI.abrir(p, l)
    _comprobar(p, fuga=True)
    p.app.cerrar(p.app.pila[-1])
    p.j.armas["granada"]["reserva"] -= 1
    p.j.armas["pistola"]["reserva"] -= 1
    p.j.proteccion.encima.clear()
    assert CI.abrir(p, l)
    assert not p.jus_preso() and p.jus()["fugado"] == fuga
    assert p.j.dinero == dinero + 22 and p.j.armas["pistola"]["reserva"] == 10
    assert not p.j.proteccion.encima
    assert p.j.armas["granada"] == {"cargador": 1, "reserva": 1}


@pytest.mark.parametrize("fallo", ["absuelto", "multa"])
def test_sin_ingreso_devuelve_lo_depositado_sin_pisar_el_equipo_nuevo(robot, fallo):
    p = _arresto(robot)
    assert not CP.devolver(p) and "pistola" not in p.j.armas
    p.j.armas["pistola"] = {"cargador": 5, "reserva": 7}
    p.j.proteccion.puesta["cuerpo"] = nueva("pechera", 150, 123)
    p.jus_fallo(p.jus_causa(), fallo, 10, False)
    assert p.j.armas["pistola"] == {"cargador": 5, "reserva": 21}
    assert p.j.proteccion.puesta["cuerpo"] == nueva("pechera", 150, 123)
    assert dict(nueva("chaleco", 90, 47), rep=4) in p.j.proteccion.encima
    assert len(p.j.proteccion.encima) == 2
    assert "granada" not in p.j.armas


def test_el_prologo_no_duplica_efectos_que_nadie_retiro(robot):
    p = preparar(robot)
    _equipo(p)
    assert PP.ingresar(p.sis.infancia)
    p.j.armas["pistola"]["reserva"] -= 2
    p.j.objetos["botiquin"] -= 1
    p.jus_fuga_hecha()
    assert PP.finalizar(p.sis.infancia)
    assert p.j.armas["pistola"]["reserva"] == 9
    assert p.j.objetos["botiquin"] == 2
    assert len(p.j.proteccion.encima) == 1
    assert "granada" in p.j.armas


def test_conservar_inventario_no_crea_un_segundo_juego_de_equipo(robot):
    p = _partida(robot, permitir_trucos=True)
    _equipo(p)
    p.truco_alternar("conservar_inventario")
    assert p.truco_conserva()
    p.j.estrellas = 5
    p.detener(sin_trato=True, rendicion=True)
    _hasta_elegir(robot)
    assert p.j.armas["pistola"]["reserva"] == 11 and "granada" in p.j.armas
    p.j.armas["pistola"]["reserva"] -= 1
    p.jus_fallo(p.jus_causa(), "absuelto", 0, False)
    assert p.j.armas["pistola"]["reserva"] == 10
    assert len(p.j.proteccion.encima) == 1


def test_reintentar_mision_no_cobra_dos_veces_el_equipo_del_control(robot):
    p = _partida(robot)
    _equipo(p)
    copia = deepcopy(p.j.a_dict())
    CP.retirar(p, ["pistola"], juicio=True, proteccion=True)
    p._rebobinar_jugador(copia)
    assert not CP.devolver(p, salida=True)
    assert p.j.armas["pistola"]["reserva"] == 11
    assert len(p.j.proteccion.encima) == 1


def test_arma_sin_licencia_y_articulos_robados_no_vuelven(robot):
    p = _partida(robot)
    _equipo(p)
    p.j.carnes.tiene.clear()
    p.j.mochila = [{"id": "reloj", "robado": True}]
    p.j.estrellas = 5
    p.detener(sin_trato=True)
    _hasta_elegir(robot)
    p.jus_fallo(p.jus_causa(), "absuelto", 0, False)
    assert "pistola" not in p.j.armas and "granada" not in p.j.armas
    assert not p.j.mochila


def test_regreso_tras_fuga_devuelve_armas_sin_licencia_con_su_municion(robot):
    p = _partida(robot)
    _equipo(p)
    p.j.carnes.tiene.clear()
    p.j.estrellas = 5
    p.detener(sin_trato=True)
    _hasta_elegir(robot)
    assert "pistola" not in p.j.armas and "granada" not in p.j.armas
    assert any("Pistola" in c["t"] for c in p.jus_causa()["cargos"] if c["id"] == "armas")
    p.jus_fallo(p.jus_causa(), "carcel", 8, False)
    p.jus_ingresar(8)
    _hasta_elegir(robot)
    p.jus_fuga_hecha()
    p.j.de_dict(deepcopy(p.j.a_dict()))
    l = p.lugares["mf_prision"]
    p.teletransportar(l.x, l.y)
    assert CI.abrir(p, l)
    _comprobar(p, fuga=True)
    assert not p.jus_preso() and p.jus()["fugado"] and not CP.devolver(p)
