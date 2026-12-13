"""Issue 141 (1.8.6): alquilar un coche, una bici, un scooter o una moto de agua."""
from juego import alquileres as AL, config


def test_la_opcion_existe():
    assert config.POR_DEFECTO["alquileres"] is True


def test_alquilar_un_coche_en_el_aeropuerto_y_lo_recogen_a_medianoche(robot):
    p = robot.nueva_partida()
    al = p.sis.alquileres
    l = p.lugares["puerto_bravo_aeropuerto"]
    assert any("coche de alquiler" in o.texto for o in al.opciones_lugar(l))
    p.j.dinero = 1000
    al.alquilar("coche")
    v = al._v
    assert v in p.vehiculos and p.j.alquiler.que == "coche" and p.j.dinero == 1000 - AL.AJ.entero("coche") - AL.AJ.entero("fianza")
    banco = p.j.banco
    al._al_dia(p.dia + 1)
    assert v not in p.vehiculos and not p.j.alquiler.que and p.j.banco == banco + AL.AJ.entero("fianza")


def test_bici_y_scooter_en_la_plaza(robot):
    p = robot.nueva_partida()
    textos = [o.texto for o in p.sis.alquileres.opciones_lugar(p.lugares["plaza_mayor"])]
    assert any("bici" in t for t in textos) and any("scooter" in t for t in textos)
    p.cfg["alquileres"] = False
    assert p.sis.alquileres.opciones_lugar(p.lugares["plaza_mayor"]) == []
