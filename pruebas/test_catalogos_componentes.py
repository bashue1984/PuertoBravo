"""Un idioma oficial nuevo no retira frases que nuestra edicion sigue usando."""
import json

import pytest

from juego import componentes_comunidad as CC
from pruebas.test_cheats_componentes_origen import _base, _escribir, _instalar, _pack

REL = "data/idiomas/en/textos.json"


def _catalogo(textos):
    return json.dumps({"_idioma": {"codigo": "en"}, "textos": textos}, ensure_ascii=False)


def test_actualizaciones_de_idioma_conservan_ayudas_retiradas(monkeypatch, tmp_path):
    _base(monkeypatch, tmp_path)
    original = {"Ayuda del truco": "Cheat help", "Ayuda anterior": "Old option help",
                "Texto corregido": "Old wording", "Texto personal": "Original"}
    _instalar(*_pack([(REL, _catalogo(original))], tipo="idioma"))
    for version in (2, 3):
        nueva = {"Texto corregido": "New wording " + str(version), "Nuevo": "New"}
        _instalar(*_pack([(REL, _catalogo(nueva))], version=version, tipo="idioma"))
        textos = json.loads((tmp_path / REL).read_text(encoding="utf-8"))["textos"]
        assert textos["Ayuda del truco"] == "Cheat help"
        assert textos["Ayuda anterior"] == "Old option help"
        assert textos["Texto corregido"] == "New wording " + str(version)
        assert textos["Nuevo"] == "New"


def test_actualizacion_conserva_correccion_y_borrado_personales(monkeypatch, tmp_path):
    _base(monkeypatch, tmp_path)
    original = {"Personal": "Original", "Borrado": "Remove", "Antiguo": "Old"}
    _instalar(*_pack([(REL, _catalogo(original))], tipo="idioma"))
    _escribir(tmp_path, REL, _catalogo({"Personal": "My wording", "Antiguo": "Old"}))
    _instalar(*_pack([(REL, _catalogo({"Personal": "Author wording", "Borrado": "Remove"}))],
                    version=2, tipo="idioma"))
    textos = json.loads((tmp_path / REL).read_text(encoding="utf-8"))["textos"]
    assert textos == {"Personal": "My wording", "Antiguo": "Old"}


def test_retirar_componente_no_borra_catalogo_necesario(monkeypatch, tmp_path):
    _base(monkeypatch, tmp_path)
    _instalar(*_pack([(REL, _catalogo({"Ayuda": "Help"}))], tipo="idioma"))
    _instalar(*_pack([("data/idiomas/en/idioma.json", '{"nombre": "English"}')],
                    version=2, tipo="idioma", borra=[REL]))
    assert json.loads((tmp_path / REL).read_text(encoding="utf-8"))["textos"] == {"Ayuda": "Help"}


def test_otros_json_conservan_su_semantica_de_borrado():
    assert CC._mezclar({"clave": "valor"}, {"clave": "valor"}, {}) == ({}, False)


@pytest.mark.parametrize("antes_plano,despues_plano", [(True, True), (True, False), (False, True)])
def test_catalogos_planos_y_envueltos_se_conservan(monkeypatch, tmp_path, antes_plano, despues_plano):
    _base(monkeypatch, tmp_path)
    originales = {"Antiguo": "Old help", "Cambiar": "Old"}
    nuevos = {"Cambiar": "New", "Nuevo": "New help"}
    anterior = json.dumps(originales) if antes_plano else _catalogo(originales)
    nueva = json.dumps(nuevos) if despues_plano else _catalogo(nuevos)
    _instalar(*_pack([(REL, anterior)], tipo="idioma"))
    _instalar(*_pack([(REL, nueva)], version=2, tipo="idioma"))
    textos = json.loads((tmp_path / REL).read_text(encoding="utf-8"))["textos"]
    assert textos == {"Antiguo": "Old help", "Cambiar": "New", "Nuevo": "New help"}


def test_ruta_del_catalogo_reconoce_mayusculas():
    assert CC._es_catalogo("data/idiomas/en/Textos.JSON")
    assert not CC._es_catalogo("data/idiomas/en/prueba.json")


def test_actualizar_y_retirar_catalogo_con_mayusculas(monkeypatch, tmp_path):
    _base(monkeypatch, tmp_path)
    ruta = "data/idiomas/en/Textos.JSON"
    _instalar(*_pack([(REL, _catalogo({"Anterior": "Old help", "Comun": "Old"}))], tipo="idioma"))
    _instalar(*_pack([(ruta, _catalogo({"Comun": "New"}))], version=2, tipo="idioma"))
    textos = json.loads((tmp_path / REL).read_text(encoding="utf-8"))["textos"]
    assert textos["Anterior"] == "Old help"
    _instalar(*_pack([("data/idiomas/en/idioma.json", '{"nombre": "English"}')],
                    version=3, tipo="idioma", borra=[ruta]))
    assert (tmp_path / REL).exists()
    assert CC._limite_json(ruta) == CC.MAX_CATALOGO_JSON
