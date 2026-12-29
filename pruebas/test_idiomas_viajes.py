"""Los capítulos nuevos, la corte y sus atajos se leen en los siete catálogos instalados."""
import pytest

from juego import i18n
from pruebas.test_idiomas_familia_diario import _fragmento, _huecos

FRAGMENTOS = ("anillo_tiempo", "archivo_epocas", "armas_epocas", "corona_vidas", "corte_real",
              "cronicas_mundo", "equitacion", "fondo_corona", "moda_historica", "senderos", "viajes_epoca",
              "alimentos_infinitos", "cesta_familiar", "magia", "mesa_y_magia", "maestra",
              "amistad_maestra", "infancia_compartida", "orbita", "asedio", "poderes_orbita",
              "recursos_infinitos", "arsenal_epocas", "magia_mayor", "viajeros_epocas",
              "laboratorio_orbital", "cerraduras_codigo", "prisiones_epocas", "tribunal_penal")


@pytest.mark.parametrize("idioma", ("en", "de", "pl", "pt", "ru", "vi", "zh"))
def test_viajes_y_memorias_coinciden_con_las_opciones_reales(monkeypatch, idioma):
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar(idioma) == idioma
        for nombre in FRAGMENTOS:
            textos = _fragmento(idioma, nombre)
            assert textos.keys() == _fragmento("en", nombre).keys()
            for clave, traduccion in textos.items():
                assert traduccion.strip() and _huecos(clave) == _huecos(traduccion)
                assert i18n.tr(clave) == traduccion, (nombre, clave)
    finally:
        i18n.cargar(anterior)
