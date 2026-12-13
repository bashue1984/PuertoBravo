"""Conserva la guía de música personal al regenerar los documentos nativos."""
import html
import json
from pathlib import Path


def seccion(idioma):
    ruta = Path(__file__).with_name("documentacion_musica.json")
    textos = json.loads(ruta.read_text(encoding="utf-8"))
    titulo, *parrafos = textos.get(idioma, textos["en"])
    return ('<section id="community-personal-music">\n<h2>' + html.escape(titulo) + '</h2>\n'
            + '\n'.join('<p>' + html.escape(p) + '</p>' for p in parrafos) + '\n</section>\n')
