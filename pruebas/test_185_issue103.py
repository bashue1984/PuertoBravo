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


# ----------------------------------------------------------------- la segunda tanda (issue 103, 05-12-2026)
def test_las_frases_que_hablan_del_jugador_van_con_su_genero():
    texto = open(os.path.join("juego", "respuestas_datos2.py"), encoding="utf-8").read()
    for vieja in ("Tranquil{o}", "sol{o}, aunque", "Bienvenid{o}", "bienvenid{o}", "¿Nuev{o}?"):
        assert vieja not in texto, vieja
    f = "No estás sol[o|a], aunque lo parezca."
    assert f in texto and genero.resolver(f, "m") == "No estás sola, aunque lo parezca."


def test_las_claves_con_relleno_casan_y_pues_si_no_se_vuelve_si():
    from juego import respuestas as R
    assert R.tema_de("vas muy elegante hoy")["id"] == "compras_ropa"
    assert R.tema_de("vas elegante")["id"] == "compras_ropa"
    assert R.tema_de("eres muy amable")["id"] == "gracias"
    assert R.tema_de("pues sí, claro")["id"] == "si_no"
    assert R.tema_de("no me gusta") is None                  # «pues no» no se queda en un «no» que case con todo
    assert R._clave_sin_relleno("*pues si ") is None


def test_de_donde_eres_no_es_pedir_direcciones(robot):
    from juego import charla as CH, respuestas as R
    for f in ("¿De dónde eres?", "¿Dónde naciste?"):
        assert CH.interpretar(f) == ("sitio", None) and R.tema_de(f)["id"] == "de_donde", f
    from pruebas.test_171_tanda5 import _empezar, _vecino
    p = _empezar(robot)
    q, f_ = _vecino(p, "amable", confianza=50)
    resp = p.responder_libre(q, "¿De dónde eres?")
    assert resp and "Qué buscas exactamente" not in resp
    assert "Qué buscas exactamente" in p.responder_libre(q, "¿Dónde está eso?")      # sin tema ni sitio, se pregunta como antes
