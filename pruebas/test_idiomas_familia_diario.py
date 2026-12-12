"""Los contactos, el expediente y las protecciones conservan sus etiquetas en seis idiomas."""
from collections import Counter
import json
from pathlib import Path
from string import Formatter

import pytest

from juego import i18n

RAIZ = Path(__file__).resolve().parents[1]
IDIOMAS = ("en", "pl", "pt", "ru", "vi", "zh")
FRAGMENTOS = ("familia_origen", "infancia_diario", "inmortalidad_jugador", "progreso_protegido", "doble_jugador")
# Esta etiqueta se escribe igual en español y portugués; es traducción revisada.
IGUALES_REVISADOS = {("pt", "progreso_protegido", "Forma física")}


def _fragmento(idioma, nombre):
    documento = json.loads((RAIZ / "data" / "idiomas" / idioma / "mods" / (nombre + ".json")).read_text(encoding="utf-8"))
    assert set(documento) == {"textos"} and documento["textos"]
    return documento["textos"]


def _huecos(texto):
    return Counter((campo, formato, conversion) for _, campo, formato, conversion in Formatter().parse(texto)
                   if campo is not None)


@pytest.mark.parametrize("idioma", IDIOMAS)
@pytest.mark.parametrize("nombre", FRAGMENTOS)
def test_los_fragmentos_conservan_todos_los_textos_y_huecos(idioma, nombre):
    referencia = _fragmento("en", nombre)
    traducido = _fragmento(idioma, nombre)
    assert set(traducido) == set(referencia)
    for origen, destino in traducido.items():
        assert isinstance(destino, str) and destino.strip()
        assert destino != origen or (idioma, nombre, origen) in IGUALES_REVISADOS
        assert _huecos(origen) == _huecos(destino), (idioma, origen)


@pytest.mark.parametrize("idioma", IDIOMAS)
def test_el_idioma_cargado_utiliza_las_traducciones_familiares(monkeypatch, idioma):
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar(idioma) == idioma
        for nombre in FRAGMENTOS:
            for origen, destino in _fragmento(idioma, nombre).items():
                assert i18n.tr(origen) == destino, (idioma, origen)
    finally:
        i18n.cargar(anterior)


@pytest.mark.parametrize("idioma", ("en", "pl", "pt", "vi", "zh"))
def test_las_etiquetas_del_expediente_coinciden_con_el_manual(idioma):
    catalogo = _fragmento(idioma, "infancia_diario")
    manual = (RAIZ / "data" / "docs" / f"manual_{idioma}.html").read_text(encoding="utf-8")
    for origen in ("Expediente de tu infancia", "Escolaridad y resultados", "Cuenta de tu infancia"):
        assert "<strong>" + catalogo[origen] + "</strong>" in manual, (idioma, origen)


@pytest.mark.parametrize("idioma", ("en", "pl", "pt", "vi", "zh"))
def test_las_protecciones_nuevas_tienen_etiquetas_reales_en_la_guia(idioma):
    manual = (RAIZ / "data" / "docs" / f"manual_{idioma}.html").read_text(encoding="utf-8")
    for nombre, clave in (("inmortalidad_jugador", "Inmortalidad del jugador"),
                          ("progreso_protegido", "Proteger estadísticas y habilidades completadas")):
        etiqueta = _fragmento(idioma, nombre)[clave]
        assert "<strong>" + etiqueta + "</strong>" in manual, (idioma, clave)


def test_la_referencia_actual_no_limita_inmortalidad_a_causas_naturales():
    antiguos = {
        "en": "Natural immortality:",
        "es": "Inmortalidad natural:",
        "pt": "Imortalidade natural:",
        "pl": "Nieśmiertelność wobec przyczyn naturalnych:",
        "vi": "Bất tử trước nguyên nhân tự nhiên:",
    }
    for idioma, etiqueta in antiguos.items():
        manual = (RAIZ / "data" / "docs" / f"manual_{idioma}.html").read_text(encoding="utf-8")
        assert "<strong>" + etiqueta + "</strong>" not in manual, idioma


@pytest.mark.parametrize("idioma", ("en", "pl", "pt", "vi", "zh"))
def test_la_etiqueta_del_doble_coincide_con_la_guia(idioma):
    catalogo = _fragmento(idioma, "doble_jugador")
    manual = (RAIZ / "data" / "docs" / f"manual_{idioma}.html").read_text(encoding="utf-8")
    assert "<strong>" + catalogo["Doble mortal al cambiar de personaje"] + "</strong>" in manual
