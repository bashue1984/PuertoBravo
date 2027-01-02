"""Encuentros que sobreviven al salir del radio de simulación de la calle."""
import json

import pytest

from juego import aprender_estrella as AE, ciclo_vida as C, necesidades_npc as N, nucleo_estado as NE
from juego.entidades import Persona
from pruebas.test_identidad_ensenanza import _calle


def _filas(p, ident):
    return [r for rs in N._estado(p)["mapas"].values() for r in rs
            if r.get("cuerpo", {}).get("ciclo_vida", {}).get("id") == ident]


@pytest.mark.parametrize("respuesta", ("aprendida", "practica", "ninguna"))
def test_al_regresar_se_reconoce_al_mismo_vecino(robot, monkeypatch, respuesta):
    p, q = _calle(robot)
    monkeypatch.setattr(AE.AZAR, "choice", lambda opciones: respuesta)
    assert AE.ensenar(p, q)
    ident, nombre = NE.identidad(p, q), q.nombre
    q.dinero = 1
    p.a_dict()
    q.dinero = 557
    p.j.x = 240.
    p._poblar()
    assert q not in p.personas
    fila, = _filas(p, ident)
    assert fila["cuerpo"]["dinero"] == 557
    assert sum(c["id"] == ident for _, c, _ in C._registros(p)) == 1
    for _ in range(2):
        p._poblar()
        assert len(_filas(p, ident)) == 1
        partida = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(partida)
    p = robot.app.partida
    p.app.pila[:] = [p]
    assert not any(NE.identidad(p, a) == ident for a in N.actores(p))
    p.cambiar_mapa("monteferro", 100, 90)
    p.cambiar_mapa("puerto_bravo", 240, 90)
    p.j.x = 201.
    p._poblar()
    assert not any(NE.identidad(p, a) == ident for a in N.actores(p))
    p.j.x = 100.
    for _ in range(3):
        p._poblar()
    vecino, = [a for a in N.actores(p) if NE.identidad(p, a) == ident]
    assert vecino.nombre == nombre and vecino.dinero == 557 and AE.decision(p, vecino) == respuesta
    assert not _filas(p, ident) and not NE.miembro(p, vecino)


def test_anonimos_no_ocupan_plazas_y_no_reaparece_un_difunto(robot):
    p, q = _calle(robot)
    anonimo = Persona("civil", 103., 90.)
    p.personas.append(anonimo)
    an = C.cuerpo(p, anonimo)["id"]
    assert AE.ensenar(p, q)
    ident = NE.identidad(p, q)
    p.j.x = 240.
    p._poblar()
    assert anonimo not in p.personas and not _filas(p, an)
    fila, = _filas(p, ident)
    fila["cuerpo"]["ciclo_vida"]["muerto"] = True
    p.j.x = 100.
    p._poblar()
    assert not any(NE.identidad(p, a) == ident for a in N.actores(p))
