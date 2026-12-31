"""Contratos explícitos de cobertura parcial de los idiomas comunitarios."""
from pathlib import Path
import hashlib
import json

RAIZ = Path(__file__).resolve().parents[1]

def firma(valor):
    return hashlib.sha256(json.dumps(valor, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def comunitaria():
    import juego
    return getattr(juego, "VERSION_BASE", juego.VERSION) != juego.VERSION

def contrato():
    import juego
    datos = json.loads((RAIZ / "pruebas/datos/idiomas_comunidad_181013.json").read_text(encoding="utf-8"))
    assert datos["version"] == juego.VERSION and datos["version_base"] == juego.VERSION_BASE
    publicados = json.loads((RAIZ / "herramientas/componentes_incluidos_comunidad.json").read_bytes())
    assert datos["manifiesto_sha256"] == publicados["manifiesto_sha256"]
    return datos

def comprobar_valores(cat, detalle):
    claves = detalle["claves_comunidad_conservadas"]
    assert set(claves) <= set(cat)
    conservadas = {k: cat[k] for k in claves}
    oficial = {k: v for k, v in cat.items() if k not in conservadas}
    assert len(oficial) == detalle["cantidad_oficial"]
    assert firma(oficial) == detalle["firma_oficial"]
    assert firma(conservadas) == detalle["firma_comunidad_conservada"]

def comprobar_catalogo(cat, origen, cod):
    detalle = contrato()["idiomas"][cod]
    comprobar_valores(cat, detalle)
    assert not set(detalle["suplementos"]).intersection(detalle["sin_traducir"])
    assert sorted(k for k in origen if not cat.get(k)) == sorted(detalle["sin_traducir"] + list(detalle["suplementos"]))
    assert sorted(set(cat) - set(origen)) == detalle["claves_antiguas_conservadas"]
    trabajo = json.loads((RAIZ / f"traduccion/{cod}/{cod}.json").read_text(encoding="utf-8"))["textos"]
    assert trabajo == cat
