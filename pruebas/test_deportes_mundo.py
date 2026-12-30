"""Partidas sin pantalla. Los marcadores y los límites también se aplican al mando."""
import copy
import json
from pathlib import Path
import random

import pytest

from juego import deportes_mundo as D


def _catalogo():
    filas = json.loads(Path("data/datos/encuentros_mundo.json").read_text("utf8"))["encuentros_mundo"]
    return [f for f in filas if f["motor"] == "deporte"]


def test_catalogo_y_traduccion():
    fichas = _catalogo()
    assert {f["modalidad"] for f in fichas} == set(D.MODALIDADES)
    textos = json.loads(Path("data/idiomas/en/mods/deportes_mundo.json").read_text("utf8"))["textos"]
    for f in fichas:
        for k in ("nombre", "reglas", "origen"):
            assert textos[f[k]]


@pytest.mark.parametrize("m", D.MODALIDADES)
def test_partida_acotada_con_repeticiones_y_rechazo_de_teclas_ajenas(m):
    f = next(x for x in _catalogo() if x["modalidad"] == m)
    for semilla in range(24):
        azar = random.Random(semilla)
        e = D.iniciar(f, azar)
        inicio = copy.deepcopy(e)
        assert D.jugar(f, e, "invalida", azar) == ("", None) and e == inicio
        for _ in range(12):
            opciones = D.acciones(f, e)
            assert opciones and len(dict(opciones)) == len(opciones)
            assert len(set(v for k, v in opciones)) == len(opciones)
            assert D.situacion(f, e)
            mensaje, final = D.jugar(f, e, azar.choice(opciones)[0], azar)
            assert mensaje
            if final:
                break
        assert final in ("victoria", "derrota", "empate")
        assert not D.acciones(f, e) and D.situacion(f, e)
        copia = copy.deepcopy(e)
        assert D.jugar(f, e, "0", azar) == ("", None) and e == copia


def test_kabaddi_hay_que_volver_con_los_toques():
    f, r = {"modalidad": "kabaddi"}, random.Random(1)
    e = D.iniciar(f, r)
    e["senal"] = 0
    D.jugar(f, e, "0", r)
    assert e["toques"] == 1 and e["puntos"] == 0 and e["aire"] == 3
    D.jugar(f, e, "1", r)
    assert e["puntos"] == 1 and e["toques"] == 0 and e["aire"] == 4


def test_goalball_alterna_ataque_y_defensa():
    f, r = {"modalidad": "goalball"}, random.Random(22)
    e = D.iniciar(f, r)
    for _ in range(3):
        D.jugar(f, e, str(e["senal"]), r)
        assert "Cascabeles" in D.situacion(f, e)
        D.jugar(f, e, str(e["senal"] + e["desvio"]), r)
    assert e["fin"] == "victoria" and e["puntos"] == 3 and e["rival"] == 0


@pytest.mark.parametrize("m", ["kayak", "esqui"])
def test_las_puertas_siempre_son_alcanzables(m):
    f = {"modalidad": m}
    for seed in range(70):
        r = random.Random(seed)
        e = D.iniciar(f, r)
        for _ in range(6):
            objetivo = e["senal"]
            k = objetivo - e["calle"] - e["desvio"] + 2
            assert str(k) in dict(D.acciones(f, e))
            D.jugar(f, e, str(k), r)
            assert e["calle"] == objetivo
        assert e["puntos"] >= 24


def test_kemari_racha_y_chinlone_acumulado():
    for m, resultado in [("kemari", "derrota"), ("chinlone", "victoria")]:
        f, r = {"modalidad": m}, random.Random(1)
        e = D.iniciar(f, r)
        for turno in range(6):
            D.jugar(f, e, str((e["senal"] + int(turno == 2)) % 3), r)
        assert e["fin"] == resultado
