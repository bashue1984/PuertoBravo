"""Issue 103 (1.8.4): en las respuestas de la calle, «Si estás herid{o}... No te hagas el valiente» usaba el género de
quien habla para hablar del protagonista. Ahora lleva las marcas del protagonista. Y en inglés, dos respuestas secas
sobre el tiempo hablaban de una persona y de la hora."""
import json
import os

from juego import genero


def test_la_frase_del_herido_va_con_el_genero_del_protagonista():
    texto = open(os.path.join("juego", "respuestas_datos1.py"), encoding="utf-8").read()
    assert "Si estás herid{o}" not in texto
    f = "Si estás herid[o|a], ve al hospital. No te hagas [el valiente|la valiente]."
    assert f in texto
    assert genero.resolver(f, "m") == "Si estás herida, ve al hospital. No te hagas la valiente."
    assert genero.resolver(f, "h") == "Si estás herido, ve al hospital. No te hagas el valiente."


def test_en_ingles_las_respuestas_del_tiempo_hablan_del_tiempo():
    en = json.load(open(os.path.join("data", "idiomas", "en", "textos.json"), encoding="utf-8"))["textos"]
    assert en["Hace lo que hace."] == "It does what it does."
    assert en["Tiempo. Como siempre."] == "Weather. Same as always."
