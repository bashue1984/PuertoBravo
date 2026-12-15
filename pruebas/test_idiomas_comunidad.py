"""Los textos comunitarios pendientes se muestran sin fingir una traducción."""
import pytest
from juego import i18n
from pruebas.idiomas_comunidad import comunitaria, contrato, comprobar_valores

@pytest.mark.parametrize("cod", ("pt", "ru", "vi", "pl"))
def test_las_omisiones_de_la_comunidad_usan_el_texto_original(cod, monkeypatch):
    if not comunitaria():
        pytest.skip("Solo la edición comunitaria declara estas omisiones")
    detalle = contrato()["idiomas"][cod]
    anterior = i18n.actual()
    try:
        with monkeypatch.context() as entorno:
            entorno.setenv("PUERTOBRAVO_IDIOMA", cod)
            assert i18n.cargar(cod) == cod
            comprobar_valores(i18n.catalogo(cod), detalle)
            for texto, traducido in detalle["suplementos"].items():
                assert texto not in i18n.catalogo(cod)
                assert i18n.tr(texto) == traducido
            for texto in detalle["sin_traducir"]:
                assert texto not in i18n.catalogo(cod)
                assert i18n.tr(texto) == texto
                assert i18n.en_idioma(texto, cod) == texto
            comida = "Raciones de pienso para {perro}: {get}"
            assert i18n.tr(comida) == i18n.catalogo(cod)[comida] != comida
    finally:
        i18n.cargar(anterior)
