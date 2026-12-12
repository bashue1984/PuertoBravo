"""Issue 133 (1.8.6): en el taller, el juego dice qué herramienta pide cada reparación, según la opción
«En el taller, decir la herramienta de cada paso» (taller_pista: aprendiz, siempre o nunca) y la mano con la mecánica."""
import random

from juego import config, menus_taller as MT, mecanico_mas as MM, taller_pistas as TP, talleres as T
from pruebas.test_181_talleres import _ir, _partida


def _turno(robot, practica=0.0, **opciones):
    p = _partida(robot, **opciones)
    p.tal()["practica"] = practica
    l = _ir(robot, p, "taller_chispas")
    t = MT.Turno(p, l, rng=random.Random(4))
    t.coche = t._coche(T.averia("pastillas"), T.CLIENTES[0], "sedán", False)
    t.coche["fase"] = "desmontar"
    return p, t


def test_la_opcion_existe_con_sus_grados():
    assert config.POR_DEFECTO["taller_pista"] == "aprendiz"
    assert config.OPCIONES["taller_pista"] == ["aprendiz", "siempre", "nunca"]


def test_de_aprendiz_dice_la_herramienta_en_cada_paso_al_fallar_y_en_la_estanteria(robot):
    p, t = _turno(robot, practica=0)
    assert TP.nivel(t) == TP.ENTERA
    assert "la llave de impacto" in t._que_toca()                    # Tab: el paso de ahora con su herramienta
    assert "la llave de impacto" in t.hacer_paso("0")                 # sin nada en la mano: cuál es la buena
    t.coger_herramienta("carraca")
    malo = t.hacer_paso("0")
    assert "no sale" in malo and "pide la llave de impacto" in malo   # la equivocada dice cuál es la buena
    llave = T.herramienta("llave_impacto")
    assert "la que necesitas ahora" in MM.etiqueta_estante(t, llave)
    assert "la que necesitas ahora" not in MM.etiqueta_estante(t, T.herramienta("carraca"))
    t.coger_herramienta("llave_impacto")
    assert "Para este paso" not in t._que_toca()                     # ya la llevas: no se repite
    assert "Hecho" in t.hacer_paso("0")


def test_con_practica_solo_una_pista_y_de_oficial_nada(robot):
    p, t = _turno(robot, practica=T.AJ("pista_aprendiz") + 1)
    assert TP.nivel(t) == TP.CORTA
    texto = t.hacer_paso("0")
    assert "las tuercas de las ruedas" in texto and "llave de impacto" not in texto
    assert "la que necesitas ahora" not in MM.etiqueta_estante(t, T.herramienta("llave_impacto"))
    p.tal()["practica"] = T.AJ("pista_oficial") + 1
    assert TP.nivel(t) == TP.NADA and TP.al_fallar(t) == "" and TP.en_paso(t) == ""


def test_siempre_y_nunca(robot):
    p, t = _turno(robot, practica=100, taller_pista="siempre")
    assert TP.nivel(t) == TP.ENTERA and "la llave de impacto" in TP.al_empezar(t)
    p.cfg["taller_pista"] = "nunca"
    p.tal()["practica"] = 0
    assert TP.nivel(t) == TP.NADA
    assert "llave" not in t.hacer_paso("0")                           # como antes: lo averiguas tú


def test_al_aceptar_el_presupuesto_dice_con_que_se_hace(robot):
    p, t = _turno(robot, practica=0)
    t.coche["fase"] = "presupuesto"
    assert "Este trabajo se hace con la llave de impacto" in TP.al_empezar(t)
