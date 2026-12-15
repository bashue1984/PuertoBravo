"""Integration through the menu, language files and live cheat dispatcher."""
import json
from pathlib import Path
from string import Formatter

import pytest

from juego import i18n, menus_trucos, trucos
from pruebas.test_182_trucos import _partida


def _frases(codigo, nombre):
    root = Path(__file__).resolve().parents[1] / "data" / "idiomas"
    return json.loads((root / codigo / "mods" / (nombre + ".json")).read_text(encoding="utf-8"))["textos"]


def _huecos(texto):
    return sorted(k for _, k, _, _ in Formatter().parse(texto) if k is not None)


@pytest.mark.parametrize("codigo", ("en", "pt", "pl", "vi", "ru", "zh"))
def test_menus_y_avisos_de_equipo_en_el_idioma_elegido(robot, monkeypatch, codigo):
    p = _partida(robot)
    anterior = i18n.actual()
    try:
        with monkeypatch.context() as entorno:
            entorno.setenv("PUERTOBRAVO_IDIOMA", codigo)
            assert i18n.cargar(codigo) == codigo
            for nombre in ("mejoras_inventario", "fusion_armadura"):
                frases = _frases(codigo, nombre)
                assert frases and set(frases) == set(_frases("en", nombre))
                for original, traducida in frases.items():
                    assert traducida.strip() and traducida != original
                    assert _huecos(original) == _huecos(traducida)
                    assert i18n.tr(original) == traducida
                    assert original.startswith(" ") == traducida.startswith(" ")
            datos = json.loads((Path(__file__).resolve().parents[1] / "data" / "datos" / "trucos.json").read_text(encoding="utf-8"))
            for ident in ("fusion_armadura", "todas_las_armas"):
                ficha = next(t for t in datos["trucos"] if t["id"] == ident)
                ayuda = ficha["ayuda"]
                i18n.traducir_datos(ficha)
                opcion = menus_trucos.opcion_truco(p, ficha)
                assert opcion.texto.startswith(ficha["nombre"])
                assert opcion.ayuda == i18n.tr(ayuda) != ayuda
    finally:
        i18n.cargar(anterior)


def test_el_menu_de_equipo_no_activa_otros_trucos(robot):
    p = _partida(robot)
    p.j.blindaje = 0

    def elegir(ident):
        menus_trucos.opcion_truco(p, trucos.POR_ID[ident]).accion()

    activos = set(p.tru()["activos"])
    assert "fusion_armadura" not in activos
    elegir("todas_las_armas")
    assert p.j.blindaje == 0 and set(p.tru()["activos"]) == activos
    elegir("dar_chaleco")
    elegir("fusion_armadura")
    assert p.j.blindaje == 100 and p.truco("fusion_armadura")
    elegir("todas_las_armas")
    assert set(p.tru()["activos"]) == activos | {"fusion_armadura"}
    elegir("fusion_armadura")
    assert not p.truco("fusion_armadura")
    assert set(p.tru()["activos"]) == activos
