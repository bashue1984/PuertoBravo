"""Issue 144 (1.8.6): la pesca de verdad: mareas, vedas, subasta, vivero y turistas."""
import random

from juego import config, pesca_mas as PM


def test_la_opcion_y_las_vedas():
    assert config.POR_DEFECTO["pesca_real"] is True and PM.vedas()


def test_la_marea_cambia_lo_que_pica(robot):
    p = robot.nueva_partida()
    pm = p.sis.pesca_mas
    peces = [{"valor": 5}, {"valor": 100}]
    p.reloj = 60
    alta = pm.pesos(peces, [1.0, 1.0])
    p.reloj = 8 * 60
    baja = pm.pesos(peces, [1.0, 1.0])
    assert alta[1] > baja[1] and alta[0] == baja[0]


def test_la_veda_y_el_inspector(robot):
    p = robot.nueva_partida()
    pm = p.sis.pesca_mas
    pez = next(iter(PM.vedas()))
    pm.en_veda = lambda n: True
    c = {"nombre": pez, "valor": 100}
    p.j.pescado = [c]
    pm.al_pescar(c)
    assert c["veda"]
    PM.AJ.n["inspector_pct"] = 100
    try:
        assert pm.revisar_veda(random.Random(1)) and not p.j.pescado
    finally:
        PM.AJ.n["inspector_pct"] = PM.AJ._n["inspector_pct"]


def test_la_subasta_y_el_vivero(robot):
    p = robot.nueva_partida()
    pm = p.sis.pesca_mas
    p.j.pescado = [{"nombre": "una dorada", "valor": 100}]
    dinero = p.j.dinero
    pm.subastar(random.Random(2))
    m = robot.app.pila[-1]
    next(o for o in m.opciones if "Aceptar" in o.texto).accion()
    assert p.j.dinero > dinero and not p.j.pescado
    p.j.dinero = 100000
    pm.comprar_vivero()
    banco = p.j.banco
    pm._al_dia(azar=random.Random(3))
    assert p.j.banco > banco
