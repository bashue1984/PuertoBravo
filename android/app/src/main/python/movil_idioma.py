"""Catálogo de las acciones exclusivas del teléfono, compartido con la actividad."""
import json
from pathlib import Path

IDIOMAS = ("en", "es", "pt", "de", "pl", "ru", "vi", "zh")
_codigo = "en"
_textos = {}


def actual():
    return _codigo


def seleccionar(codigo):
    global _codigo, _textos
    if codigo not in IDIOMAS:
        raise ValueError("Idioma no disponible")
    if codigo == _codigo:
        return
    if codigo == "en":
        _textos = {}
    else:
        # Chaquopy extrae data junto a los datos de historia. En las pruebas
        # de fuentes el catálogo también está en el árbol de recursos nativos.
        import data
        ruta = Path(next(iter(data.__path__))) / "idiomas_movil.json"
        if not ruta.is_file():
            ruta = Path(__file__).resolve().parents[1] / "res/raw/idiomas.json"
        _textos = json.loads(ruta.read_text(encoding="utf-8"))[codigo]
    _codigo = codigo


def t(clave, **valores):
    texto = _textos.get(clave, clave)
    return texto.format(**valores) if valores else texto
