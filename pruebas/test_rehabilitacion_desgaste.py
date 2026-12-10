"""Los locales restaurados comparten averías, límites y reparaciones con los demás negocios."""
import copy

import pytest

from juego import desgaste, rehabilitacion as R
from pruebas.test_rehabilitacion import _fabrica


def _locales(robot, restaurada=True):
    p, fabrica = _fabrica(robot, restaurada)
    casa, negocio, monumento = [next(l for l in p.lugares.values() if l.tipo == tipo and R.ficha(l) is None)
                                for tipo in ("casa", "negocio", "monumento")]
    p.cfg["averias_locales"] = True
    p.j.desgaste.locales.clear()
    return p, fabrica, casa, negocio, monumento


@pytest.mark.parametrize("restaurada,propia,local,admitida", [
    (False, True, True, False),
    (True, False, True, False),
    (True, True, False, False),
    (True, True, True, True),
])
def test_averias_incluyen_restauracion_sin_excluir_casas_ni_negocios(
        robot, monkeypatch, restaurada, propia, local, admitida):
    p, fabrica, casa, negocio, monumento = _locales(robot, restaurada)
    p.j.propiedades = [casa.id, negocio.id, monumento.id] + ([fabrica.id] if propia else [])
    lugares = [fabrica, casa, negocio, monumento]
    datos = {l.id: copy.deepcopy(l.d) for l in lugares}
    if not local:
        monkeypatch.setattr(R, "local", lambda partida: False)
    p.j.desgaste.locales["local_ya_vendido"] = "avería anterior"
    monkeypatch.setattr(desgaste.random, "random", lambda: 0.0)
    monkeypatch.setattr(desgaste.random, "choice", lambda opciones: opciones[0])
    p.sis.desgaste._al_dia(p.dia + 1)
    esperados = {casa.id, negocio.id} | ({fabrica.id} if admitida else set())
    assert set(p.j.desgaste.locales) == esperados
    assert bool(p.sis.desgaste.opciones_lugar(fabrica)) is admitida
    assert p.sis.desgaste.factor_negocio(fabrica) == (
        desgaste.AJ("averia_local_ingreso") / 100.0 if admitida else 1.0)
    anteriores = dict(p.j.desgaste.locales)
    monkeypatch.setattr(desgaste.random, "random", lambda: pytest.fail("Un local ya averiado no recibe otra avería"))
    p.sis.desgaste._al_dia(p.dia + 2)
    assert p.j.desgaste.locales == anteriores
    assert {l.id: l.d for l in lugares} == datos


@pytest.mark.parametrize("bloqueo", ["opcion", "servidor"])
def test_averias_restauradas_respetan_opcion_y_servidor(robot, monkeypatch, bloqueo):
    p, fabrica, casa, negocio, monumento = _locales(robot)
    p.j.propiedades = [fabrica.id, casa.id, negocio.id, monumento.id]
    p.j.desgaste.locales[casa.id] = "una gotera anterior"
    if bloqueo == "opcion":
        p.cfg["averias_locales"] = False
    else:
        p.en_servidor = True
    monkeypatch.setattr(desgaste.random, "random", lambda: pytest.fail("Las averías están desactivadas"))
    p.sis.desgaste._al_dia(p.dia + 1)
    assert p.j.desgaste.locales == {casa.id: "una gotera anterior"}


@pytest.mark.parametrize("puede_pagar", [False, True])
def test_reparacion_restaurada_conserva_precio_y_cobra_solo_si_se_arregla(robot, monkeypatch, puede_pagar):
    p, fabrica, casa, negocio, monumento = _locales(robot)
    p.j.propiedades = [fabrica.id]
    p.j.desgaste.locales[fabrica.id] = "una gotera"
    precio = desgaste.AJ.entero("averia_local_precio")
    assert precio > 0
    p.j.dinero = precio + 17 if puede_pagar else 0
    dinero = p.j.dinero
    monkeypatch.setattr(p, "hon_fiar", lambda cantidad: False)
    opciones = p.sis.desgaste.opciones_lugar(fabrica)
    assert len(opciones) == 1 and str(precio) in opciones[0].texto
    opciones[0].accion()
    assert p.j.dinero == dinero - (precio if puede_pagar else 0)
    assert (fabrica.id not in p.j.desgaste.locales) is puede_pagar
    assert p.sis.desgaste.factor_negocio(fabrica) == (
        1.0 if puede_pagar else desgaste.AJ("averia_local_ingreso") / 100.0)
