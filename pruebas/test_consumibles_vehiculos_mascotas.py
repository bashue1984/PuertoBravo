"""El truco conserva lo que se usa, pero hace falta disponer de una unidad real."""
import pytest

from juego import combustible, gato_casa, movilidad_personal, perros_guardia, persecucion
from pruebas.test_170 import _coche
from pruebas.test_180_policia import _buscado, _empezar
from pruebas.test_1810_gato import _gato
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_movilidad_personal import _jetpack


def _ajustar(p, infinito):
    if infinito:
        _poner(p, "consumibles_infinitos")
    assert p.truco("consumibles_infinitos") is infinito


@pytest.mark.parametrize("infinito", [False, True])
def test_bidon_y_rueda_en_el_coche(robot, infinito):
    p = _partida(robot, combustible=True)
    _ajustar(p, infinito)
    v = _coche(p)
    v.litros, v.seco, v.pinchada = 0, True, True
    p.j.objetos.update(bidon=0, rueda=0)
    p.usar_bidon()
    assert v.litros == 0 and not p.cambiar_rueda(v) and v.pinchada
    p.j.objetos.update(bidon=1, rueda=1)
    p.usar_bidon()
    assert v.litros == combustible.LITROS_BIDON and not v.seco
    assert p.cambiar_rueda(v) and not v.pinchada
    assert p.j.objetos["bidon"] == p.j.objetos["rueda"] == int(infinito)


@pytest.mark.parametrize("infinito", [False, True])
def test_bidon_del_jetpack_y_repostaje_de_pago(robot, infinito):
    p = _jetpack(robot)
    _ajustar(p, infinito)
    saldo = p.j.dinero
    p._movilidad_personal["combustible"] = 0
    p.j.objetos["bidon"] = 0
    assert not movilidad_personal.repostar(p)
    p.j.objetos["bidon"] = 1
    assert movilidad_personal.repostar(p) and movilidad_personal.guardar(p)["combustible"] == 100
    assert p.j.dinero == saldo and p.j.objetos["bidon"] == int(infinito)
    p._movilidad_personal["combustible"] = 50
    assert movilidad_personal.repostar(p, tienda=True)
    assert p.j.dinero == saldo - movilidad_personal.REFUEL_PRICE // 2
    assert p.j.objetos["bidon"] == int(infinito)


@pytest.mark.parametrize("infinito", [False, True])
def test_raciones_del_gato_y_de_los_dos_perros(robot, infinito):
    p, gato = _gato(robot, permitir_trucos=True, gato_comida="racion")
    _ajustar(p, infinito)
    p.j.objetos[gato_casa.COMIDA] = 0
    assert not gato_casa.comer(p, gato) and gato["hambre"] == 40
    p.j.objetos[gato_casa.COMIDA] = 1
    assert gato_casa.comer(p, gato) and gato["hambre"] == 0
    assert p.j.objetos[gato_casa.COMIDA] == int(infinito)
    p.j.perro, p.j.perro_hambre = "Lobo", 80
    p.crear_perro()
    p.j.objetos["pienso"] = 1
    p.alimentar_perro()
    assert p.j.perro_hambre == 20 and p.j.objetos["pienso"] == int(infinito)
    guardian = {"nombre": "Sol", "hambre": 60, "confianza": 50}
    p.j.objetos["pienso"] = 0
    perros_guardia.dar_de_comer(p, guardian)
    assert guardian["hambre"] == 60
    p.j.objetos["pienso"] = 1
    perros_guardia.dar_de_comer(p, guardian)
    assert guardian["hambre"] == 0 and guardian["confianza"] == 60
    assert p.j.objetos["pienso"] == int(infinito)


@pytest.mark.parametrize("infinito", [False, True])
def test_distraccion_del_perro_policia(robot, monkeypatch, infinito):
    p = _empezar(robot, permitir_trucos=True)
    _ajustar(p, infinito)
    _buscado(p, 3)
    d = p.pol_soltar_perro()
    d.x, d.y, d.t_muerde = p.j.x + 0.5, p.j.y, 0
    p.j.objetos["pienso"] = 1
    monkeypatch.setattr(persecucion.random, "random", lambda: 0.0)
    p._pol_perro_paso(d, 1 / 30)
    assert d.probo_pienso and d.t_come > 0 and p.pol_factor_pie() == 1.0
    assert p.j.objetos["pienso"] == int(infinito)
