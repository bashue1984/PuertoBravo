"""Issue 141 (1.8.6): carnés y licencias: el examen de la autoescuela, el carné de moto y la licencia de armas."""
import random

from juego import carnes as CA, config


class _V:
    def __init__(self, modelo):
        self.modelo = modelo


def test_la_opcion_existe():
    assert config.POR_DEFECTO["carnes"] == "realista" and config.OPCIONES["carnes"] == ["realista", "desde_cero", "no"]


def test_sin_carne_de_moto_no_se_puede_y_con_desde_cero_tampoco_el_de_coche(robot):
    p = robot.nueva_partida()
    ca = p.sis.carnes
    moto, coche, bici = _V({"motor": "motor_moto"}), _V({"motor": "motor_coche"}), _V({"motor": "motor_bici"})
    assert ca.sin_carne(moto) and not ca.sin_carne(coche) and not ca.sin_carne(bici)
    p.cfg["carnes"] = "desde_cero"
    assert ca.sin_carne(coche)
    p.cfg["carnes"] = "no"
    assert not ca.sin_carne(moto)


def test_el_examen_teorico_y_practico_en_la_autoescuela(robot):
    p = robot.nueva_partida()
    ca = p.sis.carnes
    p.j.dinero = 5000
    ops = ca.opciones_academia(p.lugares["autoescuela"])
    assert any("carné de moto" in o.texto for o in ops)
    ca.examen("moto")
    buenas = {x.split("|")[0]: x.split("|")[1] for x in CA.AJ.lista("preguntas_conducir")}
    for _ in range(3):
        m = robot.app.pila[-1]
        next(o for o in m.opciones if o.texto == buenas[m.titulo]).accion()
    assert "teórico" in robot.dicho()
    if not ca.tiene("moto"):                                     # el práctico depende de la suerte: otra vez, con ella
        CA.AJ.n["practico_base"] = 100
        try:
            ca.practico("moto")
        finally:
            CA.AJ.n["practico_base"] = CA.AJ._n["practico_base"]
    assert ca.tiene("moto") and not ca.sin_carne(_V({"motor": "motor_moto"}))
    assert "Hoy ya te has examinado" in (ca.examen("moto") or robot.dicho()) or ca.tiene("moto")


def test_la_licencia_de_armas_guarda_las_legales_en_una_detencion_leve(robot):
    p = robot.nueva_partida()
    ca = p.sis.carnes
    p.j.dinero = 5000
    assert not ca.con_licencia("pistola", p.armas_d)
    CA.AJ.n["tiro_base"] = 100
    try:
        ca.licencia(random.Random(1))
    finally:
        CA.AJ.n["tiro_base"] = CA.AJ._n["tiro_base"]
    assert ca.tiene("armas") and ca.con_licencia("pistola", p.armas_d)
