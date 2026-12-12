"""Un solo controlador mueve al NPC; las consultas no interrumpen su cuidado."""
import copy

import pytest

from juego import necesidades_npc as N
from pruebas.test_bienestar_salud import preparar
from pruebas.test_necesidades_npc import _persona, _restaurante


@pytest.mark.parametrize("servicio", ["bienestar", "salud_social"])
@pytest.mark.parametrize("ocupacion", ["mision", "comida"])
def test_servicios_no_desvian_mision_ni_comida_pagada(robot, monkeypatch, servicio, ocupacion):
    p = preparar(robot)
    l = _restaurante(p)
    q = _persona(p, lugar=l, dinero=100)
    q.hostil, q.estado = False, "quieto"
    if ocupacion == "mision":
        q.tag = "encargo_en_curso"
    else:
        q.hambre = 90
        assert N.persona(p, q, .05)
        assert q.necesidades_npc["fase"] == "cuidado" and q.necesidades_npc["pagado"] > 0
    if servicio == "salud_social":
        assert p.sis.salud_social.enfermar("asma", q)
    movimientos = []
    andar = p._andar_hacia
    def registrar(*args, **kwargs):
        movimientos.append(args[0])
        return andar(*args, **kwargs)
    monkeypatch.setattr(p, "_andar_hacia", registrar)
    antes = copy.deepcopy((q.x, q.y, q.dinero, q.tr_bolsillo, q.necesidades_npc,
                           p.sis.bienestar.estado()))
    getattr(p.sis, servicio)._al_tiempo(1, dt=1)
    assert movimientos == []
    assert (q.x, q.y, q.dinero, q.tr_bolsillo, q.necesidades_npc, p.sis.bienestar.estado()) == antes
    if ocupacion == "mision":
        q.tag = None
    else:
        N.interrumpir(p, q)
    assert N.disponible_para_servicio(p, q)
    getattr(p.sis, servicio)._al_tiempo(1, dt=1)
    assert movimientos == [q]
