"""Los lotes de traducción en texto (herramientas/i18n/lote_texto.py): lo que se escribe se vuelve a leer igual."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "herramientas", "i18n"))
import lote_texto  # noqa: E402

pytestmark = pytest.mark.unit


def _rellenar(texto, *traducciones):
    trozos = texto.split("TR: ")
    return "".join(a + "TR: " + b for a, b in zip(trozos, traducciones)) + trozos[-1]


def test_ida_y_vuelta_con_espacios_y_saltos():
    textos = [" y {n} más", "Uno.\nDos.", "Opciones"]
    escrito = lote_texto.a_texto(textos, "tr", {"Opciones": "Options"})
    assert "EN: Options\nES: Opciones\nTR: \n" in escrito
    hechos, vacios, malos = lote_texto.de_texto(_rellenar(escrito, "ve {n} tane daha", "Bir.\\nİki.", ""), "tr")
    assert hechos == {" y {n} más": " ve {n} tane daha", "Uno.\nDos.": "Bir.\nİki."} and vacios == ["3"] and not malos


def test_dice_el_numero_del_que_pierde_un_hueco():
    escrito = lote_texto.a_texto(["Opciones", "Hola, {nombre}"], "tr", {})
    hechos, _, malos = lote_texto.de_texto(_rellenar(escrito, "Seçenekler", "Merhaba"), "tr")
    assert list(hechos) == ["Opciones"] and [n for n, _ in malos] == ["2"]


def test_el_lote_turco_esta_entero():
    with open(lote_texto._carpeta("tr", "lote_001.txt"), encoding="utf-8") as f:
        hechos, vacios, malos = lote_texto.de_texto(f.read(), "tr")
    assert len(hechos) + len(vacios) == 220 and not malos
