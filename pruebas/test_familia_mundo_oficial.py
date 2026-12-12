"""Las viviendas familiares son locales; el mundo oficial conserva sus bytes lógicos."""
import json
from pathlib import Path

import pytest

from juego import enlinea, mundo, rutas
from pruebas.ayudas import partida

HOGARES = {"casa_padres", "casa_tutora_familia"}


def comprobar_oficial():
    oficial = json.loads((Path(rutas.base()) / "servidor/mundo.json").read_text(encoding="utf-8"))
    actual = enlinea.mundo_servidor()
    assert actual["huella"] == oficial["huella"] == "98110600d3f0d5b9"
    assert enlinea.mundo_canonico(actual) == enlinea.mundo_canonico(oficial)
    lugares = {l["id"] for l in actual["mapas"]["puerto_bravo"]["lugares"]}
    assert not HOGARES & lugares and "casa_abuela" in lugares


def test_proyeccion_familiar_conserva_el_catalogo_oficial(datos_de_serie):
    comprobar_oficial()


@pytest.mark.parametrize("ident", sorted(HOGARES))
def test_vivienda_familiar_permanece_en_el_mundo_local(robot, ident):
    p = partida(robot, vida_realista=False, permitir_trucos=False)
    lugar = p.lugares[ident]
    assert lugar is p.mundo.lugares[ident] and lugar.tipo == "casa"
    assert lugar.get("sin_conexion") is True and p.mundo.transitable(lugar.x, lugar.y)
    assert HOGARES <= mundo.solo_sin_conexion(p.datos, "lugares")
    abuela = p.lugares["casa_abuela"]
    assert lugar.y == abuela.y and abs(lugar.x - abuela.x) == 20
    assert "casa_abuela" not in mundo.solo_sin_conexion(p.datos, "lugares")


@pytest.mark.parametrize("ident", sorted(HOGARES))
def test_retirar_cada_exclusion_rompe_la_comparacion_nativa(datos_de_serie, monkeypatch, ident):
    original = mundo._leer_json
    def rota(archivo):
        datos = original(archivo)
        if Path(archivo).name == "ciudad.json":
            next(l for l in datos["lugares"] if l["id"] == ident).pop("sin_conexion")
        return datos
    monkeypatch.setattr(mundo, "_leer_json", rota)
    with pytest.raises(AssertionError):
        comprobar_oficial()
