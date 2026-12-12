"""Los alias de migración familiar no son traducciones ni ocultan textos visibles."""
import json
import pytest

from herramientas.i18n import extraer

pytestmark = pytest.mark.unit


def _datos(tmp_path, nombre, documento):
    carpeta = tmp_path / "data" / "datos"
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / nombre).write_text(json.dumps(documento, ensure_ascii=False), encoding="utf-8")


def test_los_alias_familiares_no_se_extraen_pero_si_los_textos_visibles(monkeypatch, tmp_path):
    _datos(tmp_path, "infancia_familia.json", {"infancia_familia": [{
        "nombre": "Madre",
        "afecto_texto": "Tus padres se abrazan mientras preparan la cena.",
        "etiquetas_anteriores": ["Mother", "Father", "Family guardian", "Nombre antiguo reservado"],
    }]})
    monkeypatch.setattr(extraer, "RAIZ", str(tmp_path))
    origen = extraer.de_los_datos()
    assert set(origen) == {"Madre", "Tus padres se abrazan mientras preparan la cena."}
    assert all(lugares == ["data/datos/infancia_familia.json"] for lugares in origen.values())


def test_el_filtro_no_se_extiende_a_otros_archivos(monkeypatch, tmp_path):
    _datos(tmp_path, "otra_interfaz.json", {"etiquetas_anteriores": ["Un texto visible en otra interfaz"]})
    monkeypatch.setattr(extraer, "RAIZ", str(tmp_path))
    assert set(extraer.de_los_datos()) == {"Un texto visible en otra interfaz"}


def test_un_alias_usado_como_nombre_visible_sigue_traduciendose(monkeypatch, tmp_path):
    _datos(tmp_path, "infancia_familia.json", {"infancia_familia": [{
        "nombre": "Father", "etiquetas_anteriores": ["Father", "Family guardian"],
    }]})
    monkeypatch.setattr(extraer, "RAIZ", str(tmp_path))
    assert extraer.de_los_datos() == {"Father": ["data/datos/infancia_familia.json"]}
