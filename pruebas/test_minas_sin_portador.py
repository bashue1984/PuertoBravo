"""Ground mines remain available while optional vehicle attachment is enabled."""
import pytest

from juego import minas_persistentes as M
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_riesgos_persistentes import _mine


@pytest.mark.parametrize("seleccion", ["ninguna", "persona", "lejano", "retirado", "destruido"])
def test_minas_adherentes_sin_portador_se_colocan_a_pie(robot, seleccion):
    p = _partida(robot)
    _poner(p, "minas", "minas_vehiculos")
    x, y = p.pos()
    if seleccion == "persona":
        p.objetivo = Persona("civil", x + 20, y, "Testigo")
        p.personas.append(p.objetivo)
    elif seleccion != "ninguna":
        distancia = 100 if seleccion == "lejano" else 2
        p.objetivo = p.crear_vehiculo("sedan", x + distancia, y, 0, "aparcado")
        if seleccion == "retirado":
            p.vehiculos.remove(p.objetivo)
        elif seleccion == "destruido":
            p.objetivo.muerto = True
    state = _mine(p)
    assert state is not None, "Mine placement must create a persistent mine state"
    row = next(iter(state["mines"].values()))
    assert len(state["mines"]) == 1
    assert row["carrier"] is None and "fuse_at" not in row
    assert (row["x"], row["y"]) == (x, y)
    assert row["arm_at"] == row["land_at"] + M.ARM_SECONDS
    assert p.j.veh is None
    for _ in range(15):
        M.begin(p)
        M.step(p, .1)
    assert state["mines"] and not state["detonations"]
    p.j.x, p.j.y = x + 100, y + 100
    q = Persona("civil", x, y, "Contacto")
    p.personas.append(q)
    for _ in range(8):
        M.begin(p)
        M.step(p, .1)
    assert state["detonations"] == 1 and not state["mines"]


def test_minas_adherentes_a_pie_conservan_portador_q_cercano(robot):
    p = _partida(robot)
    _poner(p, "minas", "minas_vehiculos")
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x + 2, y, 0, "aparcado")
    p.objetivo = v
    state = _mine(p)
    assert state is not None, "Mine placement must create a persistent mine state"
    row = next(iter(state["mines"].values()))
    assert row["carrier"] == v._player_mine_carrier
    assert row["fuse_at"] == row["placed_at"] + M.ATTACHED_FUSE_SECONDS
    M.begin(p)
    M.step(p, 4.9)
    assert not v.muerto and state["mines"]
    M.begin(p)
    M.step(p, .2)
    assert v.muerto and state["detonations"] == 1
