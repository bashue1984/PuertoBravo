"""Unknown and NPC fires must not manufacture player guilt when spread is enabled."""
import json

import pytest

from juego import incendios_persistentes as F, riesgos_persistentes as R
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner


@pytest.mark.parametrize("origen", ["desconocido", "npc", "jugador"])
def test_explosion_y_fuego_conservan_autoria_real(robot, origen):
    p = _partida(robot, invulnerable=True, bomberos_acuden=False)
    _poner(p, "fuego_propagable")
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x + 100, y, 0, "aparcado")
    q = Persona("policia", v.x + 1, v.y, "Policía cerca del fuego")
    q.salud = 10000.
    p.personas.append(q)
    autor = Persona("enemigo", v.x + 100, v.y, "Autor ajeno")
    p.personas.append(autor)
    if origen != "desconocido":
        v._rn_causa_jugador = origen == "jugador"
        v._rn_autor = autor if origen == "npc" else None
    antes = p.j.puntos_busqueda
    p.explotar(v)
    assert v.muerto
    state = F._state(p)
    assert state["cells"]
    assert all(R.jugador(r[3]) is (origen == "jugador") for r in state["cells"].values())
    assert getattr(q, "_causa_baja_jugador", False) is False
    if origen != "jugador":
        assert p.j.puntos_busqueda == antes
    guardado = json.loads(json.dumps(F.dump(p)))
    F.load(p, guardado)
    n = len(F._state(p)["cells"])
    for _ in range(16):
        F.step(p, .25)
    assert len(F._state(p)["cells"]) > n
    assert all(R.jugador(r[3]) is (origen == "jugador") for r in F._state(p)["cells"].values())
    if origen != "jugador":
        assert p.j.puntos_busqueda == antes


def test_guardar_vehiculo_ardiendo_sin_autor_no_inventa_jugador(robot):
    p = _partida(robot)
    _poner(p, "fuego_propagable")
    v = p.crear_vehiculo("sedan", *p.pos(), 0, "aparcado")
    v.salud, v.ardiendo = 0., 3.
    ficha = p._ficha_garaje(v)
    assert not R.jugador(ficha["world_burn"]["owner"])
    assert ficha["world_burn"]["owner"]["autor"] is None


def test_activar_propagacion_sin_causar_fuego_no_crea_busqueda(robot):
    p = _partida(robot, invulnerable=True)
    antes = p.j.puntos_busqueda
    _poner(p, "fuego_propagable")
    for _ in range(20):
        F.step(p, .25)
    assert p.j.puntos_busqueda == antes and not F._state(p)["cells"]
