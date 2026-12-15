"""Mismas puertas y servicios sin confundir la posición local con la del vehículo."""
import math

import pygame
import pytest

from juego import acceso_vehiculo as AV, combate_interiores as CI, compra, i18n, menus_lugar
from juego import navegacion_interiores as N, sistemas
from juego.menus import Menu
from pruebas.test_182_trucos import _partida, _poner
from pruebas import test_interiores_fisicos as tienda
from pruebas import test_navegacion_interiores as puertas
from pruebas import test_servicios_carretera as carretera


def conducir(p, l, modelo="utilitario"):
    p.cfg["permitir_trucos"] = True
    _poner(p, "edificios_desde_vehiculo")
    v = p.crear_vehiculo(modelo, l.x, l.y, 0, None)
    p._subir(v, False, callar=True)
    assert p.j.veh is v
    v.vel = v.vel_obj = 0.
    return v


def salir(robot, p, n):
    for _ in range(n):
        assert robot.app.pila[-1] is not p
        robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p and p.interior is None


@pytest.mark.parametrize("ident,hora,prefijo", [
    ("biblioteca", 11, "Sacar el carné"),
    ("sl_universidad", 10, "Grado en Enfermería"),
    ("estadio", 11, "La clasificación"),
    ("museo", 11, "Visitar con la audioguía"),
    ("iglesia", 11, "Confesarte"),
    ("desguace", 11, "Pedir un encargo de coche"),
])
def test_ofrece_servicios_de_a_pie_y_no_duplica_al_volver(robot, ident, hora, prefijo):
    p = _partida(robot, horarios="apagado")
    p.mision = p.trabajo = None
    p.j.ciudadania = 30
    if ident == "desguace":
        ident = next(q.id for q in p.mundo.lugares.values() if q.tipo == "desguace")
    l = puertas.colocar(p, ident)
    p.dia, p.reloj = 2, hora * 60
    v = conducir(p, l)
    menus_lugar.lugar(p, l)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and p.j.veh is v
    for _ in range(2):
        assert sum(o.texto.startswith(prefijo) for o in m.opciones) == 1
        m.refrescar(False)
    salir(robot, p, 1)
    assert p.j.veh is v and v in p.vehiculos


@pytest.mark.parametrize("modelo", ["utilitario", "helicoptero", "lancha"])
def test_pasillos_y_compra_fisica_conservan_conductor_vuelo_o_profundidad(robot, modelo):
    p, l = tienda.preparar(robot)
    p.cfg["movimiento_vehiculo"] = "brujula"
    v = conducir(p, l, modelo)
    if modelo == "helicoptero":
        v.fase, v.alt, v.vz, v.volando = "vuelo", 113., 2., True
    elif modelo == "lancha":
        v.alt, v.profundidad = -7., 7.
    v.motor_apagado = modelo == "utilitario"
    def pose():
        return p.pos(), p.j.x, p.j.y, v.motor_apagado, {k: getattr(v, k, None) for k in CI._POSE}
    fuera = pose()
    menus_lugar.lugar(p, l)
    m = robot.app.pila[-1]
    tienda.elegir(robot, "Recorrer el local por dentro: los pasillos")
    assert isinstance(robot.app.pila[-1], compra.Tienda) and p.j.veh is v
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is m and pose() == fuera
    tienda.elegir(robot, "Paseo libre dentro del edificio")
    s = robot.app.pila[-1]
    assert isinstance(s, CI.Escena) and s.plano is not None
    estante = next(o for o in s.plano.puntos if o["id"] == "alimentos")
    tienda.caminar(robot, s, (estante["x"], estante["y"]))
    assert p.j.veh is v and pose() == fuera
    robot.tecla(pygame.K_RETURN)
    prod = next(prod for _, genero in p.surtido(l) for prod in genero if prod["pasillo"] in estante["pasillos"])
    tienda.elegir(robot, prod["nombre"] + ":")
    robot.tecla(pygame.K_ESCAPE)
    assert not p.j.encima and p.j.dinero == 1000
    tienda.caminar(robot, s, (s.plano.mostrador["x"], s.plano.mostrador["y"]))
    precio = p.precio_producto(l, prod)
    robot.tecla(pygame.K_RETURN)
    repetir = tienda.elegir(robot, "Pagar el pedido")
    repetir()
    assert p.j.dinero == 1000 - precio and p.j.encima == [p._lote_de(prod)]
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is m and s.terminada and p.j.veh is v
    salir(robot, p, 1)
    assert p.j.veh is v and pose() == fuera and p.vehiculos.count(v) == 1


def test_una_puerta_marcada_no_amplia_el_radio_de_los_demas_lugares(robot):
    p, l = tienda.preparar(robot)
    v = conducir(p, l)
    v.x += 45
    p.gps_a_lugar(l, elegido=True)
    assert AV.puerta_gps(p) is l and p.lugar_al_alcance() is l
    assert p.sis.interiores_fisicos.permite_entrada(l)
    assert AV.radio(p, p.lugares["biblioteca"], 16) == 16
    assert CI.entrada_cercana(p)
    assert isinstance(p.app.pila[-1], Menu)
    salir(robot, p, 1)
    assert math.dist(p.pos(), (l.x, l.y)) == pytest.approx(45.)
    v.x += .1
    assert AV.puerta_gps(p) is None and not p.sis.interiores_fisicos.permite_entrada(l)
    v.x -= 6
    v.vel = 8.
    assert AV.puerta_gps(p) is None
    v.vel = 0.
    p.gps["cosa"] = v
    assert AV.puerta_gps(p) is None
    p.gps["cosa"] = None
    p.truco_alternar("edificios_desde_vehiculo")
    assert AV.puerta_gps(p) is None and p.lugar_al_alcance() is not l


def test_entrada_de_planta_con_gps_y_regreso_incluso_si_se_apaga_el_truco(robot):
    p = puertas.nueva(robot)
    l = puertas.colocar(p, "lyons_entrada")
    v = conducir(p, l)
    v.x += 39
    p.gps_a_lugar(l, elegido=True)
    assert p.lugar_al_alcance() is l
    robot.tecla(pygame.K_RETURN)
    assert isinstance(p.app.pila[-1], N.PasoInterior)
    robot.tecla(pygame.K_RETURN)
    assert p.mundo.id == "lyons_planta_baja" and p.j.veh is v
    p.truco_alternar("edificios_desde_vehiculo")
    puertas.abrir(p, "lyons_vestibulo")
    robot.tecla(pygame.K_RETURN)
    assert p.mundo.id == "puerto_bravo" and p.j.veh is v and not p.truco_en_vehiculo_al_sitio()
    assert N.menu(p, l) is None


def test_descanso_en_carretera_admite_recorrido_y_marcha_atras_sin_bajarse(robot):
    p, l = carretera.nueva(robot, carretera.DESCANSO)
    v = p.j.veh
    _poner(p, "edificios_desde_vehiculo")
    m = carretera.abrir(p, l)
    carretera.menu_sin_duplicados(m)
    tienda.elegir(robot, "Recorrer el local por dentro")
    assert isinstance(p.app.pila[-1], sistemas.Local)
    robot.tecla(pygame.K_RIGHT)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is m
    carretera.menu_sin_duplicados(m)
    salir(robot, p, 1)
    assert p.j.veh is v and v.motor_apagado


def test_casa_habitaciones_y_garaje_coexisten(robot):
    p = _partida(robot)
    l = puertas.colocar(p, "casa_abuela")
    v = conducir(p, l)
    menus_lugar.lugar(p, l)
    tienda.elegir(robot, "Recorrer la casa por dentro")
    interior = robot.app.pila[-1]
    assert isinstance(interior, sistemas.Interior) and p.j.veh is v
    robot.tecla(pygame.K_RIGHT)
    assert interior.i == 1
    salir(robot, p, 2)
    assert p.j.veh is v


def test_piloto_conserva_plan_y_mostrador_con_compra_y_precio_real(robot):
    p = _partida(robot)
    l = next(q for q in p.lugares.values() if q.tipo == "aeropuerto")
    puertas.colocar(p, l.id)
    p.j.estrellas, p.j.dinero = 0, 10000
    v = conducir(p, l, "helicoptero")
    menus_lugar.lugar(p, l)
    anterior = p.app.pila[-1]
    tienda.elegir(robot, "Mostrador de pasajeros")
    assert anterior not in p.app.pila and p.j.veh is v
    assert any(o.texto.startswith("Alquilar una avioneta") for o in p.app.pila[-1].opciones)
    antes, n = p.j.dinero, p.j.paracaidas
    tienda.elegir(robot, "Comprar un paracaídas")
    assert p.j.dinero < antes and p.j.paracaidas == n + 1 and p.j.veh is v
    salir(robot, p, 1)
    assert p.j.veh is v


def test_ingles_del_paseo_y_la_terminal(monkeypatch):
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
    try:
        i18n.cargar()
        assert i18n.tr("Mostrador de pasajeros") == "Passenger desk"
        assert i18n.tr("Paso bloqueado. Prueba otra dirección.") == "Blocked. Try another direction."
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "es")
        i18n.cargar()
