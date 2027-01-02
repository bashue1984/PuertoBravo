"""Controles reales y liquidación única de la taquilla del circuito."""
import json

import pygame
import pytest

from juego import gradas_carreras as GC, menus_lugar, nucleo_estado as NE, vehiculos_inventario as VI
from pruebas.ayudas import elegir
from pruebas.test_agua_libre import _barco, _junto
from pruebas.test_nucleo_leal import miembro, partida
from pruebas.test_vehiculos_inventario import _coche, _guardar


def _pista(robot):
    p = partida(robot, piloto_gps=False)
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "carrera")
    _junto(p, l)
    p.j.dinero = 1000
    c = next(c for c in p.datos["carreras"] if c.get("mapa", "puerto_bravo") == p.mundo.id and c.get("tipo") != "aire")
    return p, l, c


def _flota(p):
    q = miembro(p)
    v = p.crear_vehiculo("deportivo", *p.pos(), 1, None, "Bólido")
    v.salud = 40
    ficha = VI.ficha(p, v)
    p.quitar_vehiculo(v)
    q.ciclo_vida["vehiculos_inventario"] = {"deportivo": ficha}
    return q, ficha


def test_a_pie_sin_vehiculo_ayuda_y_vuelta(robot):
    p, l, c = _pista(robot)
    menus_lugar.lugar(p, l)
    m = p.app.pila[-1]
    assert all(o.ayuda for o in m.opciones[:4])
    elegir(robot, c["nombre"])
    assert p.app.pila[-1] is m and not p.trabajo and "Necesitas un vehículo" in robot.dicho()
    elegir(robot, "Preparar un vehículo")
    assert "No hay vehículos disponibles" in p.app.pila[-1].opciones[0].texto
    robot.tecla(pygame.K_F1)
    assert "núcleo" in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is m and p.j.dinero == 1000


def test_preparar_inventario_y_elegir_la_carrera(robot):
    p, l, c = _pista(robot)
    v = _coche(p, "deportivo")
    v.salud = 55
    _guardar(robot)
    _junto(p, l)
    menus_lugar.lugar(p, l)
    origen = elegir(robot, "Preparar un vehículo")
    assert p.app.pila[-1].opciones[0].texto == "Lucero"
    elegir(robot, "Lucero")
    assert p.app.pila[-1] is origen and not p.trabajo
    assert p.j.veh.vehiculo_inventario == "deportivo" and p.j.veh.salud == 55
    elegir(robot, c["nombre"])
    assert p.trabajo["def"] is c and p.app.pila[-1] is p
    for punto in p.trabajo["puntos"][1:]:
        p.j.veh.x, p.j.veh.y = punto
        p.actualizar_trabajo(.1)
    assert not p.trabajo and p.j.dinero == 1000 + c["premio"]
    robot.tecla(pygame.K_f)
    assert not p.j.veh and list(VI.registros(p)) == ["deportivo"]
    assert VI.registros(p)["deportivo"]["datos"]["palmares"]["legales"] == {c["id"]: 1}


def test_prestamo_del_nucleo_al_cargar_no_cambia_de_dueno(robot):
    p, l, c = _pista(robot)
    q, ficha = _flota(p)
    m = NE.ficha(p, q)
    menus_lugar.lugar(p, l)
    elegir(robot, "Preparar un vehículo")
    elegir(robot, "Pedir prestado Bólido")
    v = p.j.veh
    assert v.nombre == "Bólido" and v.salud == 40 and v._prestamo_nucleo == m["id"]
    assert not p.es_mio(v) and not VI._puede(p, v) and not VI.registros(p)
    elegir(robot, c["nombre"])
    assert p.trabajo["def"] is c and p.j.veh is v
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    v = p.j.veh
    assert v._prestamo_nucleo == m["id"] and not p.es_mio(v)
    robot.tecla(pygame.K_f)
    assert not p.j.veh and v not in p.vehiculos and not VI.registros(p)
    assert NE.miembros(p)[m["id"]]["vida"]["vehiculos_inventario"] == {"deportivo": ficha}


def test_no_presta_una_ficha_retirada_ni_una_ya_prestada(robot):
    p, l, _ = _pista(robot)
    q, ficha = _flota(p)
    menus_lugar.lugar(p, l)
    elegir(robot, "Preparar un vehículo")
    f = p.app.pila[-1]
    opcion = next(o for o in f.opciones if o.texto.startswith("Pedir prestado"))
    ficha["prestamo"] = {"nombre": "Otro piloto"}
    opcion.accion()
    assert p.app.pila[-1] is f and p.j.veh is None
    f.refrescar(False)
    assert not any(o.texto.startswith("Pedir prestado") for o in f.opciones)
    del ficha["prestamo"]
    q.ciclo_vida["vehiculos_inventario"].clear()
    opcion.accion()
    assert p.j.veh is None and not VI.registros(p)


def test_ver_sin_apostar_cambiar_circuito_y_oir_los_controles(robot):
    p, l, c = _pista(robot)
    menus_lugar.lugar(p, l)
    origen = elegir(robot, "Ver carreras y apostar")
    t = p.app.pila[-1]
    assert c["nombre"] in t.titulo
    robot.tecla(pygame.K_DOWN)
    robot.tecla(pygame.K_RIGHT)
    assert c["nombre"] not in t.titulo
    elegir(robot, "Ver sin apostar")
    s = p.app.pila[-1]
    assert isinstance(s, GC.Retransmision) and s.indice == 0 and s.apuesta == 0
    s.actualizar(s.intervalo)
    assert s.indice == 1 and s.nombres[s.ordenes[1][0]] in s.anuncio()
    elegir(robot, "Repetir la clasificación")
    assert s.indice == 1
    for _ in range(s.indice, len(s.ordenes) - 1):
        elegir(robot, "Siguiente control")
    assert s.nombres[s.meta[0]] in s.resultado
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is origen and p.j.dinero == 1000 and not p.trabajo


@pytest.mark.parametrize("ganar", [True, False])
@pytest.mark.parametrize("saltar", [True, False])
def test_apuesta_liquidada_una_sola_vez(robot, monkeypatch, ganar, saltar):
    p, l, _ = _pista(robot)
    menus_lugar.lugar(p, l)
    origen = elegir(robot, "Ver carreras y apostar")

    def correr(campo, rng, pasos):
        ids = [c["id"] for c in campo]
        if not ganar:
            ids.reverse()
        return [ids] * pasos, ids

    monkeypatch.setattr(GC.azar_comun, "caballos_correr", correr)
    t = p.app.pila[-1]
    t.i = next(i for i, o in enumerate(t.opciones) if o.texto.startswith("Cantidad"))
    robot.tecla(pygame.K_RIGHT)
    p.j.dinero = 0
    elegir(robot, "Apostar 20 euros")
    assert p.app.pila[-1] is t and p.j.dinero == 0
    p.j.dinero = 1000
    elegir(robot, "Apostar 20 euros")
    s = p.app.pila[-1]
    assert p.j.dinero == 980 and s.apuesta == 20
    if not saltar:
        for _ in s.ordenes:
            s.actualizar(s.intervalo)
        assert s.resultado
        elegir(robot, "Resultados de la carrera")
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is origen and s.resultado
    assert p.j.dinero == 980 + (round(20 * s.campo[0]["cuota"]) if ganar else 0)
    saldo = p.j.dinero
    s.terminar()
    s.cerrado()
    s.avanzar()
    assert p.j.dinero == saldo and not p.trabajo


def test_regata_con_embarcacion_y_gradas_sin_coches(robot):
    p, _, _ = _pista(robot)
    _, v = _barco(p)
    l = p.lugares["mar_boya"]
    _junto(p, l)
    menus_lugar.lugar(p, l)
    elegir(robot, "Ver carreras y apostar")
    elegir(robot, "Ver sin apostar")
    assert p.app.pila[-1].motor == "motor_lancha"
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Regata de las boyas")
    assert p.j.veh is v and p.trabajo["def"]["mapa"] == "mar"
    for punto in p.trabajo["puntos"][1:]:
        v.x, v.y = punto
        p.actualizar_trabajo(.1)
    assert not p.trabajo and "c5" in p.j.stats["carreras"]


def test_inscripcion_revalida_mision_y_prueba_vigente(robot):
    p, l, c = _pista(robot)
    v = _coche(p)
    _junto(p, l)
    menus_lugar.lugar(p, l)
    menu = p.app.pila[-1]
    o = next(o for o in menu.opciones if o.texto.startswith(c["nombre"]))
    p.mision = {"tipo": "encargo"}
    o.accion()
    assert not p.trabajo and p.app.pila[-1] is menu and p.j.veh is v
    p.mision = None
    anteriores = p.datos["carreras"]
    try:
        p.datos["carreras"] = [otra for otra in anteriores if otra is not c]
        o.accion()
        assert not p.trabajo and p.app.pila[-1] is menu
    finally:
        p.datos["carreras"] = anteriores


def test_el_menu_en_red_conserva_solo_las_pruebas_nativas(robot):
    p, l, c = _pista(robot)
    p.en_servidor = True
    try:
        menus_lugar._carrera(p, l)
        filas = [o.texto for o in p.app.pila[-1].opciones]
        assert any(t.startswith(c["nombre"]) for t in filas)
        assert not {"Preparar un vehículo", "Ver carreras y apostar", "Pista de prácticas"}.intersection(filas)
    finally:
        p.en_servidor = False


def test_abrir_la_pista_no_inscribe_ni_cobra(robot):
    p, l, _ = _pista(robot)
    menus_lugar.lugar(p, l)
    menu = elegir(robot, "Pista de prácticas")
    assert p._combate_interior.l is l and p.app.pila[-2] is menu
    assert not p.trabajo and p.j.dinero == 1000
