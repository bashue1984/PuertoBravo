"""Reparar sin duplicar crédito, adelantar un encuentro o castigar a quien no creyó."""
import json

import pytest

from juego import ciclo_vida as C, discernimiento as D, karma_vidas as K, ultratumba as U
from pruebas.test_nucleo_leal import partida, persona


def _preparar(robot):
    p = partida(robot)
    p.personas.clear()
    e = U.inicializar(p)
    guia, primero, segundo = [persona(p, nombre=n) for n in ("Luz", "Julián", "Nora")]
    assert D.transmitir(p, guia, "humanista", "pacifista")
    assert D.transmitir(p, primero, "humanista", "extrema", guia=guia)
    assert D.transmitir(p, segundo, "humanista", "extrema", guia=primero)
    for _ in range(10):
        for q in (primero, segundo):
            assert K.registrar(p, q, "muerte")
        K.avanzar(p, C.ANIO)
    return p, e, [C.cuerpo(p, q) for q in (guia, primero, segundo)]


@pytest.mark.parametrize("orden", [(0, 1, 2), (2, 1, 0)])
def test_prioridad_identidad_cadena_y_memoria(robot, orden):
    p, e, vidas = _preparar(robot)
    for i in orden:
        assert C.cerrar_cuerpo(p, vidas[i])
    a, b, c = ["vida:" + vida["id"] for vida in vidas]
    almas = e["almas"]
    assert almas[a]["reino"] == "infierno" and almas[a]["repara_ensenanza"]
    assert a not in U._activos(p)
    assert U.siguiente_rescate(p, a) == b
    assert not U.rescatar_en_cadena(p, a, c)
    assert not e.get("noticias_rescate")
    assert not K.balance(p)
    U.dia(p, 1)
    assert almas[a]["reino"] == almas[b]["reino"] == "cielo"
    assert K.balance(p, vidas[0]) == almas[a]["karma_rescates"] == 2
    assert U.siguiente_rescate(p, b) == c
    assert not U.rescatar_en_cadena(p, a, b)
    U.dia(p, 0)
    assert len(e["noticias_rescate"]) == 1 and e["auxilios"] == 1
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.app.partida
    e = U.consultar(p)
    p.dia += 1
    U.dia(p, 1)
    assert e["almas"][c]["reino"] == "cielo"
    assert e["almas"][b]["karma_rescates"] == 2
    assert e["auxilios"] == len(e["noticias_rescate"]) == 2
    assert K.balance(p) == 0 and not e.get("reparacion")


def test_rechazo_una_sola_vez_no_toca_otra_ayuda(robot):
    p, e, vidas = _preparar(robot)
    for vida in reversed(vidas):
        C.cerrar_cuerpo(p, vida)
    a, b, c = ["vida:" + vida["id"] for vida in vidas]
    almas = e["almas"]
    almas[b]["rebelde"] = True
    almas[c]["paso"] = 1
    assert not U.rescatar_en_cadena(p, a, c)
    assert "Soberano Oscuro" in U.rescatar_en_cadena(p, a, b)
    assert almas[a]["karma_rescates"] == 2 and almas[a]["reino"] == "cielo"
    assert almas[b]["entregada"] and almas[b]["reino"] == "custodia"
    assert not U.rescatar_en_cadena(p, a, b)
    assert not U.siguiente_rescate(p, b)
    assert K.balance(p) == 0 and almas[c]["paso"] == 1


def test_no_hay_privilegio_si_tambien_causo_dano(robot):
    p, e, vidas = _preparar(robot)
    for _ in range(10):
        assert K.registrar(p, vidas[0], "muerte")
        K.avanzar(p, 365)
    for vida in reversed(vidas):
        C.cerrar_cuerpo(p, vida)
    a = "vida:" + vidas[0]["id"]
    assert e["almas"][a]["reino"] == "infierno"
    assert not U.siguiente_rescate(p, a)
