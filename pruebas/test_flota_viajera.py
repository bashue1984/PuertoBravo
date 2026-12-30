"""Las compras, carreras de despegue, monturas y cabinas comparten los vehículos del juego."""
import json

import pygame
import pytest

from juego import equitacion, flota_viajera as FV, modelos_viajeros, nave_alienigena
from juego import pasaje, sanitarios_vehiculos, vehicle_conversion, vuelo
from pruebas.test_comunidades import elegir, fila
from pruebas.test_equitacion import cuadra, llamar
from pruebas.test_nave_alienigena import _campo


def _abrir(p):
    entrada, = FV.opcion(p)
    entrada.accion()
    return p.app.pila[-1]


@pytest.mark.parametrize("ident", modelos_viajeros.AERONAVES)
def test_compra_despegue_vuelo_y_guardado(robot, ident):
    p = _campo(robot)
    p.cfg["interiores_transporte"] = True
    p.j.dinero = 3000000
    modelo = p.modelos[ident]
    assert ident not in set(p.modelos) and ident not in nave_alienigena.FLOTA
    _abrir(p)
    comprar = "Comprar " + modelo["nombre"]
    o = fila(p, comprar)
    assert "Crucero" in o.ayuda and "Autonomía" in o.ayuda
    elegir(robot, comprar)
    assert p.app.pila[-1] is p and p.j.dinero == 3000000 - modelo["precio"]
    v, = p.mis_vivos()
    assert v.modelo is modelo and FV.adquirida(p, ident)
    assert vehicle_conversion.quote(p, v) == modelo["valor_real_euros"]
    o.accion()
    assert p.mis_vivos() == [v] and p.j.dinero == 3000000 - modelo["precio"]
    perfil = vuelo.aeronave(v.modelo)
    assert perfil["pista"] == (ident == "aerobus") and perfil["crucero"] > 0
    robot.tecla(pygame.K_f)
    if ident != "pod_carrera":
        elegir(robot, "Conducir")
    assert p.j.veh is v
    robot.tecla(pygame.K_d)
    robot.frames(2)
    assert v.alt > 0 and v.fase == "despegue"
    p.cfg["flota_viajera"] = False
    assert not FV.opcion(p)
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    q = robot.p
    assert q.j.veh.modelo["id"] == ident and q.es_mio(q.j.veh)
    assert vuelo.aeronave(q.j.veh.modelo) == perfil and q.j.veh.alt > 0


@pytest.mark.parametrize("tipo,nombre", [("vaca", "Vaca"), ("buey", "Buey"), ("cuadriga", "Cuádriga")])
def test_cuadra_paso_y_reservas(robot, tipo, nombre):
    p, _ = cuadra(robot)
    llamar(robot, p, nombre)
    if tipo == "cuadriga":
        elegir(robot, "Conducir")
    v = p.j.veh
    assert equitacion.tipo(v) == tipo and not p.gasta(v)
    xy = p.pos()
    robot.frames(12, mantener=[pygame.K_UP])
    assert p.pos() != xy and v.vel > 0
    d = p.j.deportes.cuadra["eq_" + tipo]
    assert 0 < d["agua"] < 100 and 0 < d["pienso"] < 100
    equitacion.recorrer(p, v, 8000)
    assert equitacion.limite(p, v) == 2.5
    equitacion.cuidar(p, v, "pienso")
    equitacion.cuidar(p, v, "agua")
    assert equitacion.limite(p, v) == v.modelo["vel_max"]


def test_cabinas_y_ventas_seguras(robot, monkeypatch):
    p = _campo(robot)
    p.cfg["interiores_transporte"] = True
    p.j.dinero = 0
    _abrir(p)
    elegir(robot, "Comprar Aerobús")
    assert not p.mis_vivos() and not p.j.dinero
    p.j.dinero = 4000000
    with monkeypatch.context() as m:
        m.setattr(p.mundo, "transitable", lambda x, y: False)
        elegir(robot, "Comprar Aerobús")
        assert not p.mis_vivos() and p.j.dinero == 4000000
    elegir(robot, "Comprar Aerobús")
    v, = p.mis_vivos()
    assert pasaje.perfil(p, v) == "avion" and sanitarios_vehiculos.fijo(v.modelo)
    robot.tecla(pygame.K_f)
    elegir(robot, "Subir como pasajero")
    assert p.j.veh is None and p.app.pila[-1] is not p


def test_descarta_fichas_rotas_y_no_pisa_modelo():
    assert not modelos_viajeros.modelos([1, None, {}, {"id": "zepelin"}, {"id": "pod_carrera", "plazas": False}])


def test_el_inventario_no_duplica_la_compra(robot):
    from pruebas.test_vehiculos_inventario import _guardar, _montar
    p = _campo(robot)
    p.cfg["menu_bajar_vehiculo"] = True
    p.j.dinero = 1000000
    _abrir(p)
    elegir(robot, "Comprar Cápsula")
    robot.tecla(pygame.K_f)
    assert p.j.veh.modelo["id"] == "pod_carrera"
    _guardar(robot)
    assert FV.adquirida(p, "pod_carrera") and not p.mis_vivos()
    _abrir(p)
    assert fila(p, "Cápsula de carreras Centauro. En tu flota.")
    robot.tecla(pygame.K_ESCAPE)
    v = _montar(robot, "Cápsula de carreras Centauro")
    assert v and v.modelo is p.modelos["pod_carrera"] and FV.adquirida(p, "pod_carrera")


def test_etiquetas_y_ayuda_inglesa(robot, monkeypatch):
    from juego import i18n
    p = _campo(robot)
    idioma = i18n.actual()
    try:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
        assert i18n.cargar() == "en"
        flota = modelos_viajeros.modelos(p.datos["flota_viajera"])
        assert len(flota) == 7 and flota["pod_carrera"]["nombre"] == "Centaur racing pod"
        for m in flota.values():
            assert "Press Enter to buy" in FV._ayuda(m)
        assert equitacion.modelo("eq_cuadriga")["nombre"] == "Racing chariot"
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", idioma)
        i18n.cargar()


def test_menu_del_inventario_y_pedido_en_el_pasado(robot):
    from pruebas.test_historica import partida, pasado
    p = partida(robot, vuelo_real=True, motor_al_subir=True)
    inicio = p.mundo
    for mapa in p.mapas.values():
        if mapa.tipo in ("mar", "recinto", "interior"):
            continue
        p.mundo = mapa
        robot.tecla(pygame.K_i)
        elegir(robot, "Flota de viaje entre épocas")
        assert fila(p, "Comprar Zepelín")
        assert fila(p, "Caballos, camellos y carruajes")
        robot.tecla(pygame.K_ESCAPE)
        robot.tecla(pygame.K_ESCAPE)
    p.mundo = inicio
    pasado(p)
    assert p.mundo.epoca == 1929
    p.j.dinero = 4000000
    p.j.x, p.j.y = 40, .5
    p.vehiculos.clear()
    p.personas.clear()
    p.t_poblar = 1e9
    robot.tecla(pygame.K_i)
    elegir(robot, "Flota de viaje entre épocas")
    elegir(robot, "Comprar Lanzadera personal")
    assert p.app.pila[-1] is p and FV.adquirida(p, "lanzadera_personal")
    robot.tecla(pygame.K_f)
    if p.cfg["interiores_transporte"]:
        elegir(robot, "Conducir")
    assert p.j.veh.modelo["id"] == "lanzadera_personal"


def test_no_se_duplica_una_montura_guardada(robot):
    from pruebas.test_vehiculos_inventario import _guardar
    p, _ = cuadra(robot)
    p.cfg["menu_bajar_vehiculo"] = True
    llamar(robot, p, "Buey")
    assert vehicle_conversion.quote(p, p.j.veh) == 2400
    _guardar(robot)
    saldo = p.j.dinero
    assert "ya está guardada" in equitacion._llamar(p, "eq_buey")
    assert not any(equitacion.tipo(v) == "buey" for v in p.vehiculos)
    assert saldo == p.j.dinero
