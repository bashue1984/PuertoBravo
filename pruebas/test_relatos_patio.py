"""Recorridos y persistencia de ambos finales de cada relato."""
import json
from pathlib import Path

import pytest

from herramientas.i18n.fusionar import problema
from juego import relatos_patio as R


class Escena:
    def __init__(self):
        self.sonidos = []

    def son(self, nombre, *, cat, vol):
        assert cat == "interfaz" and 0 < vol <= 1
        self.sonidos.append(nombre)


@pytest.mark.parametrize("reino,zona,guia", [
    ("cielo", "cristiana", "Inés"),
    ("infierno", "cristiana", "Tomás"),
    ("cielo", "judia", "Yael"),
    ("infierno", "judia", "Noa"),
])
def test_relato(reino, zona, guia):
    p, finales = Escena(), []
    for camino in (0, 1):
        e = {}
        p.sonidos.clear()
        def opciones():
            return R.opciones(p, reino, zona, e, lambda f: f)

        inicio, = opciones()
        assert not e and not p.sonidos and guia in inicio.texto and inicio.ayuda
        assert inicio.accion()
        opciones_de_dialogo = opciones()
        assert len(opciones_de_dialogo) == 2 and opciones_de_dialogo[camino].accion()
        copia = json.dumps(e)
        opciones_de_dialogo[1 - camino].accion()
        assert json.dumps(e) == copia and len(p.sonidos) == 2
        e = json.loads(copia)
        final, = opciones()
        finales.append(final.accion())
        assert len(p.sonidos) == 3
        assert e == {"patio": {reino + ":" + zona: 4 + camino}}
        repetir, reiniciar = opciones()
        assert repetir.accion() == finales[-1]
        assert reiniciar.accion() and len(opciones()) == 2
    assert finales[0] != finales[1]


def test_no_toca_otras_escenas():
    e = {}
    assert not R.opciones(Escena(), "cielo", "otra", e, lambda f: f)
    assert not e


def test_traduccion(monkeypatch):
    cat = json.loads((Path(__file__).resolve().parents[1] / "data/idiomas/en/mods/relatos_patio.json").read_bytes())["textos"]
    for es, en in cat.items():
        assert not problema(es, en), (es, en)
    monkeypatch.setattr(R, "tr", cat.__getitem__)
    for reino in ("cielo", "infierno"):
        for zona in ("judia", "cristiana"):
            assert len(R._historia(reino, zona)) == 5
