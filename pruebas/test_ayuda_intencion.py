"""La decisión de dañar no se infiere de una crisis ni de un rechazo."""
import copy

import pytest

from juego import ayuda_bano as AB, ayuda_cotidiana as AC, ciclo_vida as C, crisis_cotidianas as CC, hechiceros_npc as H
from pruebas.test_hechiceros_npc import _base
from pruebas.test_ayuda_bano import _pedir


@pytest.mark.parametrize("mago", [True, False])
def test_quien_elige_el_dano_no_figura_en_las_peticiones(robot, mago):
    p, q, _ = _base(robot)
    assert H.elegir_maldad(p, q, hechicero=mago)
    q.hostil, q.estado, q.hambre = False, "quieto", 95
    c = C.cuerpo(p, q)
    c["hambre"] = 95.
    assert not AC.motivos(p, q, c, 50)
    assert not AC.motivos(p, None, copy.deepcopy(c), 50)
    assert not CC.iniciar(p, q, "grito")
    assert not any(f.persona is q for f in AB.peticiones(p))
    q2 = _pedir(p, q.nombre, 90)
    q2.crisis_cotidiana = dict(tipo="fragmentos", en_silencio=True, preferencia="espacio", minutos=0.)
    q2.hambre = 95.
    assert CC.ofrecer(p, q2)
    assert not H.maldad_voluntaria(p, q2)
    assert any(r.persona is q2 for r in AB.peticiones(p))
