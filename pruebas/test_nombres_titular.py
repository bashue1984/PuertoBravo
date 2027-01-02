"""Cada titular tiene una identidad estable aunque no esté en el mostrador."""
import copy
import random

from juego import locales as LO, nombres_titular as NT


def test_titulares_de_la_historia_y_el_casino_guardado(robot):
    robot.app.cfg["adultos"] = True
    robot.app.aplicar_adultos()
    p = robot.nueva_partida()
    for lid, nombre in (("casino", "Octavio Belmonte"), ("bar_gaviota", "Encarna"),
                        ("taller_chispas", "Kevin Ruiz (El Chispas)"), ("tienda_paco", "Paco"),
                        ("almacen_rusa", "Irina (La Rusa)"), ("trastienda", "El Gordo"),
                        ("cb_taberna", "Capitán Mendoza"), ("sl_bingo", "El Caimán"),
                        ("boutique", "Valeria Duarte"), ("pb_recambios_lozano", "Iván Lozano")):
        assert lid in p.lugares
        assert LO.dueno_de(p, p.lug(lid)) == nombre
    assert NT.genero(p, p.lug("pb_recambios_lozano")) == "h"
    p.j.tratos_hampa.casino = {"lugar": "casino", "n": "Carolina Valle", "g": "m"}
    assert LO.dueno_de(p, p.lug("casino")) == "Carolina Valle"
    assert NT.genero(p, p.lug("casino")) == "m"
    assert LO.dueno_de(p, p.lug("sl_bingo")) == "El Caimán"
    p.j.locales["casino"] = {"dueno": "Luis Parra"}
    assert LO.dueno_de(p, p.lug("casino")) == "Luis Parra"
    assert NT.genero(p, p.lug("casino")) is None


def test_la_consulta_no_crea_personas_y_el_nombre_sobrevive_al_guardado(robot):
    p = robot.nueva_partida()
    lugares = ["farmacia", "armeria_centro", "heladeria", "farmacia_playa", "cb_tienda"]
    estado = copy.deepcopy((p.j.locales, p.j.comunidad.negocios_operacion, p.j.comunidad.nucleo, p.j.ciclo_vida))
    azar = random.getstate()
    nombres = {k: LO.dueno_de(p, p.lug(k)) for k in lugares}
    generos = {k: NT.genero(p, p.lug(k)) for k in lugares}
    assert set(generos.values()) <= {"h", "m"}
    assert random.getstate() == azar
    assert estado == (p.j.locales, p.j.comunidad.negocios_operacion, p.j.comunidad.nucleo, p.j.ciclo_vida)
    assert all(len(n.split()) >= 2 and n not in LO.AJ.lista("duenos") for n in nombres.values())
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    assert {k: LO.dueno_de(p, p.lug(k)) for k in reversed(lugares)} == nombres
    assert {k: NT.genero(p, p.lug(k)) for k in reversed(lugares)} == generos


def test_el_nombre_del_nucleo_prevalece_por_titulo_no_por_nombre(robot):
    p = robot.nueva_partida()
    clave = "titular:farmacia"
    p.sis.nucleo.estado()["miembros"][clave] = {"id": clave, "nombre": "Sara Robles", "genero": "m"}
    assert LO.dueno_de(p, p.lug("farmacia")) == "Sara Robles"
    assert NT.genero(p, p.lug("farmacia")) == "m"
    assert LO.dueno_de(p, p.lug("farmacia_playa")) != "Sara Robles"
