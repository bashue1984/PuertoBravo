"""Las catorce mesas se juegan solo con las opciones anunciadas, incluso tras releer la posición."""
from copy import deepcopy
import json
from pathlib import Path
import random

import pytest

from juego import tableros_mundo as T


def test_catalogo_y_etiquetas():
    datos = Path(__file__).resolve().parents[1] / "data"
    catalogo = json.loads((datos / "datos/encuentros_mundo.json").read_text(encoding="utf8"))
    ingles = json.loads((datos / "idiomas/en/mods/tableros_mundo.json").read_text(encoding="utf8"))["textos"]
    mesas = [f for f in catalogo["encuentros_mundo"] if f.get("motor") == "tablero"]
    assert {f["modalidad"] for f in mesas} == set(T.MODALIDADES)
    for f in mesas:
        for k in ("nombre", "origen", "reglas"):
            assert ingles[f[k]].strip()


@pytest.mark.parametrize("modalidad", T.MODALIDADES)
def test_no_se_bloquea_ni_repite_el_resultado(modalidad):
    f = dict(modalidad=modalidad)
    for semilla in range(15):
        azar = random.Random(semilla)
        e = T.iniciar(f, azar)
        for _ in range(40):
            anterior = deepcopy(e)
            assert T.situacion(f, e)
            opciones = T.acciones(f, e)
            assert opciones and len(dict(opciones)) == len(opciones)
            assert len({s for _, s in opciones}) == len(opciones)
            assert T.jugar(f, e, "invalida", azar) == ("", None)
            assert e == anterior
            clave, etiqueta = azar.choice(opciones)
            assert etiqueta.strip()
            mensaje, resultado = T.jugar(f, e, clave, azar)
            assert mensaje.strip()
            if modalidad in ("mancala", "mangala"):
                assert sum(e["puntos"]) + sum(e["hoyos"]) == 24
            if resultado:
                break
        assert resultado in ("victoria", "derrota", "empate")
        assert T.situacion(f, e) and not T.acciones(f, e)
        final = deepcopy(e)
        assert T.jugar(f, e, clave, azar) == ("", None)
        assert e == final


def test_go_grupo_con_una_libertad_y_suicidio():
    f = dict(modalidad="go")
    azar = random.Random(8)
    e = T.iniciar(f, azar)
    e["piezas"] = [[2, 4], [0, 1]]
    assert T.jugar(f, e, "-1/5", azar)[1] == "victoria"
    e = T.iniciar(f, azar)
    e["piezas"] = [[12, 13], [1, 4]]
    assert "-1/0" not in dict(T.acciones(f, e))


def test_coronar_y_saltar_en_damas():
    azar = random.Random(2)
    f = dict(modalidad="damas")
    e = T.iniciar(f, azar)
    e["piezas"] = [[12, 20], [6, 4]]
    assert list(dict(T.acciones(f, e))) == ["12/0"]
    assert T.jugar(f, e, "12/0", azar)[1] == "victoria"
    assert e["piezas"][1] == [4]


def test_saltos_de_tigre_y_captura_doble():
    azar = random.Random(10)
    f = dict(modalidad="bagh")
    e = T.iniciar(f, azar)
    e.update(piezas=[[0, 4, 20, 24], [6]], tomadas=4)
    assert T.jugar(f, e, "0/12", azar)[1] == "victoria" and e["tomadas"] == 5
    f = dict(modalidad="yote")
    e = T.iniciar(f, azar)
    e.update(piezas=[[0], [4, 15]], reserva=[0, 0])
    assert T.jugar(f, e, "0/8", azar)[1] == "victoria" and not e["piezas"][1]


def test_ur_roseta_segura_y_yut_otra_tirada():
    azar = random.Random(7)
    for juego, destino, rival in (("ur", 8, 8), ("yut", 10, 0)):
        f = dict(modalidad=juego)
        e = T.iniciar(f, azar)
        e.update(fichas=[[destino - 1, 0], [destino, 0]], tirada=1)
        if juego == "yut":
            e["fichas"][0][0] = 4
        mensaje, resultado = T.jugar(f, e, "0", azar)
        assert "Tiras otra vez" in mensaje and resultado is None
        assert e["fichas"] == [[destino, 0], [rival, 0]]


def test_karuta_sin_reloj():
    azar = random.Random(9)
    f = dict(modalidad="karuta")
    e = T.iniciar(f, azar)
    parejas = T.situacion(f, e)
    T.jugar(f, e, "barajar", azar)
    for i in range(2):
        clave = str(e["orden"][i])
        assert dict(T.acciones(f, e))[clave] in parejas
        mensaje, resultado = T.jugar(f, e, clave, azar)
        assert "Pareja correcta" in mensaje
    assert resultado == "victoria" and e["puntos"] == [2, 0]
