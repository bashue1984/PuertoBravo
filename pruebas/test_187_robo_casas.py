"""Issue 143 (1.8.6): robar en casas con sigilo y de oído."""
import random

from juego import config, robo_casas as RC
from juego.menus import Menu


def test_la_opcion_y_los_perfiles():
    assert config.POR_DEFECTO["robo_casas"] is True and RC.perfiles()


def test_buscar_vigilar_entrar_y_salir_con_botin(robot):
    p = robot.nueva_partida()
    rc = p.sis.robo_casas
    assert "vive" in rc.buscar(random.Random(1))
    c = p.j.robo_casas.casa
    assert c and p.gps
    p.j.x, p.j.y = c["x"], c["y"]
    assert rc.cerca()
    for _ in range(4):
        rc.vigilar(random.Random(2))
    assert set(c["sabe"]) == {"horario", "perro", "alarma", "camara"} and "Vive" in rc.sabido_txt()
    c["perro"] = c["alarma"] = False
    RC.AJ.n["vuelven_pct"] = 0
    p.j.objetos["ganzua"] = 1
    dinero = p.j.dinero
    try:
        rc.entrar("puerta", random.Random(3))
        m = robot.app.pila[-1]
        assert isinstance(m, Menu) and "Dentro de la casa" in m.titulo
        next(o for o in m.opciones if "dormitorio con calma" in o.texto).accion()
        m = robot.app.pila[-1]
        next(o for o in m.opciones if "Salir" in o.texto).accion()
    finally:
        RC.AJ.n["vuelven_pct"] = RC.AJ._n["vuelven_pct"]
    assert p.j.dinero > dinero and p.j.stats.get("robos_casa") == 1 and not p.j.robo_casas.casa


def test_demasiado_ruido_trae_a_la_policia(robot):
    p = robot.nueva_partida()
    rc = p.sis.robo_casas
    rc.buscar(random.Random(5))
    c = p.j.robo_casas.casa
    p.j.x, p.j.y = c["x"], c["y"]
    c["perro"] = c["alarma"] = False
    RC.AJ.n["vuelven_pct"], RC.AJ.n["ruido_ventana"] = 0, 200
    try:
        rc.entrar("ventana", random.Random(6))
    finally:
        RC.AJ.n["vuelven_pct"], RC.AJ.n["ruido_ventana"] = RC.AJ._n["vuelven_pct"], RC.AJ._n["ruido_ventana"]
    assert p.j.estrellas >= RC.AJ.entero("vecinos_busqueda")
