"""Native shop, inventory, pier and attack flows for the mobility update."""
import copy
import json

import pygame
import pytest

from juego import agua_libre as A, movilidad_personal as MP, sistemas
from juego import menus_juego, minas_persistentes as MINAS, riesgos_persistentes as R
from juego.menus import Menu
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_cheats import _calle_despejada
from pruebas.test_cheats_inventario import _elegir


def _cerrar(robot):
    for _ in range(12):
        if robot.app.pila[-1] is robot.p:
            return
        robot.tecla(pygame.K_ESCAPE)
    raise AssertionError("Native menus did not return to the running game")


def _junto(p, lugar):
    if p.mundo.id != lugar.mapa:
        p.cambiar_mapa(lugar.mapa, lugar.x, lugar.y)
    p.j.x, p.j.y = lugar.x, lugar.y
    if p.j.veh:
        p.j.veh.x, p.j.veh.y, p.j.veh.vel = lugar.x, lugar.y, 0.0


def _puerto(p):
    return next(l for l in p.mundo.lugares.values()
                if l.tipo == "embarcadero" and p.lug(l.get("a_lugar")) is not None
                and p.mapas[p.lug(l.get("a_lugar")).mapa].tipo == "mar")


def _zarpar_por_menu(robot, modelo="sedan"):
    p = robot.p
    puerto = _puerto(p)
    _junto(p, puerto)
    vehiculo = p.crear_vehiculo(modelo, puerto.x, puerto.y, 0, None)
    p._subir(vehiculo, False, callar=True)
    vehiculo.vel = 0
    vehiculo._rv_id = "vehiculo-integracion-puerto"
    vehiculo.salud = 37.0
    sistemas.poner(vehiculo, dict(getattr(vehiculo, "mejoras", {}), motor=1))
    menus_juego.lugar(p, puerto)
    assert isinstance(p.app.pila[-1], Menu)
    _elegir(robot, "Zarpar con " + vehiculo.nombre)
    assert p.app.pila[-1] is p and p.j.veh is vehiculo and p.mundo.tipo == "mar"
    return puerto, vehiculo


def test_tienda_nautica_compra_equipo_y_el_inventario_despega_sin_trucos(robot):
    p = _partida(robot, trucos=False, vida_realista=True, movimiento="brujula")
    p.reloj = 12 * 60
    tienda = next(l for l in p.lugares.values() if l.tipo == "nautica" and not l.get("requiere"))
    _junto(p, tienda)
    p.j.dinero = MP.PRICE + 500
    dinero, objetos = p.j.dinero, copy.deepcopy(p.j.objetos)
    menus_juego.lugar(p, tienda)
    assert isinstance(p.app.pila[-1], Menu)
    _elegir(robot, "Buy jetpack")
    assert p.j.dinero == dinero - MP.PRICE
    assert p.j.objetos == dict(objetos, **{MP.JETPACK: 1})
    assert not p.cfg["permitir_trucos"] and not p.truco(MP.CHEAT)
    assert p.j.veh is None and not MP.activo(p)
    _cerrar(robot)
    _calle_despejada(p)
    robot.tecla(pygame.K_i)
    _elegir(robot, "Herramientas y equipo")
    menu = p.app.pila[-1]
    assert sum("Take off with jetpack" in o.texto for o in menu.opciones) == 1
    assert sum(o.texto == "jetpack" for o in menu.opciones) == 0
    _elegir(robot, "Take off with jetpack")
    assert p.app.pila[-1] is p and MP.activo(p) and p.j.veh is None
    robot.frames(75, dt=.05)
    assert MP.altura(p) >= MP.CLEARANCE and p.en_el_aire()
    x, y = p.pos()
    fuel = MP.guardar(p)["combustible"]
    robot.frames(20, mantener=(pygame.K_RIGHT,), dt=.05)
    assert p.j.x > x and p.j.y == pytest.approx(y)
    assert MP.guardar(p)["combustible"] < fuel
    assert p.j.dinero == dinero - MP.PRICE and p.j.veh is None
    robot.tecla(pygame.K_i)
    _elegir(robot, "Herramientas y equipo")
    _elegir(robot, "Land safely")
    assert p.app.pila[-1] is p
    assert MP.guardar(p)["fase"] == "aterrizando"
    # Above a roof, landing first steers physically to open ground.
    robot.frames(160, dt=.05)
    assert not MP.activo(p) and MP.altura(p) == 0 and p.app.pila[-1] is p


@pytest.mark.parametrize("modelo", ["sedan", "autobus", "lancha"])
def test_menus_de_puerto_conservan_el_vehiculo_ocupado_al_zarpar_y_atracar(robot, modelo):
    p = _partida(robot, vuelo_real=True)
    p.reloj = 12 * 60
    _poner(p, "navegar_con_cualquiera")
    base = copy.deepcopy(p.modelos[modelo])
    puerto, v = _zarpar_por_menu(robot, modelo)
    assert v._rv_id == "vehiculo-integracion-puerto" and v.salud == 37
    assert v.mejoras["motor"] == 1 and p.modelos[modelo] == base
    dinero = p.j.dinero
    barcos = copy.deepcopy(p.j.barcos)
    muelle = p.lug(puerto.get("a_lugar"))
    _junto(p, muelle)
    menus_juego.lugar(p, muelle)
    _elegir(robot, "Salir del agua con el vehículo")
    assert p.app.pila[-1] is p and p.mundo.id == puerto.mapa
    assert p.j.veh is v and v in p.vehiculos and not v.muerto
    assert v._rv_id == "vehiculo-integracion-puerto" and v.salud == 37
    assert v.mejoras["motor"] == 1 and v.modelo["id"] == modelo and p.modelos[modelo] == base
    assert not A.en_agua(p, v) and A.profundidad(v) == 0
    assert p.j.dinero == dinero and p.j.barcos == barcos


def test_menu_de_salida_antes_exclusiva_de_vehiculos_ahora_viaja_a_pie(robot):
    p = _partida(robot, trucos=False)
    p.reloj = 12 * 60
    salida = next(l for l in p.mundo.lugares.values()
                  if l.tipo == "salida" and not l.get("a_pie") and not l.get("requiere")
                  and p.lug(l.get("a_lugar")) is not None
                  and p.lug(l.get("a_lugar")).mapa != p.mundo.id
                  and p.mapa_jugable(p.lug(l.get("a_lugar")).mapa))
    destino = p.lug(salida.get("a_lugar"))
    _junto(p, salida)
    reloj = (p.dia, p.reloj)
    dinero = p.j.dinero
    menus_juego.lugar(p, salida)
    assert isinstance(p.app.pila[-1], Menu)
    _elegir(robot, salida.get("opcion") or "Ir a " + p.mapas[destino.mapa].nombre)
    assert p.app.pila[-1] is p and p.mundo.id == destino.mapa
    assert p.j.veh is None and not p.cfg["permitir_trucos"]
    assert (p.dia, p.reloj) != reloj and p.j.dinero == dinero
    assert p.pos() == p.mundo.punto_libre(destino.x, destino.y)


@pytest.mark.parametrize("adherida", [False, True])
def test_mina_desde_vehiculo_sumergido_gasta_municion_y_guarda_altura_negativa(robot, adherida):
    p = _partida(robot)
    p.reloj = 12 * 60
    _poner(p, "navegar_con_cualquiera", "sumergir_vehiculos", "minas", "armas_desde_vehiculo")
    if adherida:
        _poner(p, "minas_vehiculos")
    _, v = _zarpar_por_menu(robot)
    robot.tecla(pygame.K_x)
    assert A.profundidad(v) == 5 and v.alt == -5 and R.altitude(p, v) == -5
    p.dar_arma(MINAS.IDENT, 3)
    p.j.arma = "punos"
    robot.tecla(pygame.K_i)
    _elegir(robot, "Armas")
    _elegir(robot, "Fuego y explosivos")
    _elegir(robot, p.armas_d[MINAS.IDENT]["nombre"])
    assert p.app.pila[-1] is p and p.j.arma == MINAS.IDENT and p.j.veh is v
    municion = p.j.armas[MINAS.IDENT]
    antes = municion["cargador"] + municion["reserva"]
    p.objetivo, p.j.t_ataque = None, 0
    robot.tecla(pygame.K_LCTRL)
    assert municion["cargador"] + municion["reserva"] == antes - 1
    estado = MINAS._state(p)
    assert estado and len(estado["mines"]) == 1
    fila = next(iter(estado["mines"].values()))
    assert fila["z"] == -5 and fila["land_at"] == fila["placed_at"]
    token = fila["carrier"]
    assert bool(token) is adherida
    if adherida:
        assert token == v._player_mine_carrier and fila["fuse_at"] - estado["clock"] == 5
    guardado = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(guardado)
    nuevo = robot.p
    assert nuevo.mundo.tipo == "mar" and nuevo.j.veh is not None
    assert A.profundidad(nuevo.j.veh) == 5 and nuevo.j.veh.alt == -5
    recargada = next(iter(MINAS._state(nuevo)["mines"].values()))
    assert recargada["id"] == fila["id"] and recargada["z"] == -5 and recargada["carrier"] == token
    if adherida:
        assert nuevo.j.veh._player_mine_carrier == token and recargada["fuse_at"] == fila["fuse_at"]
    cartuchos = nuevo.j.armas[MINAS.IDENT]
    assert cartuchos["cargador"] + cartuchos["reserva"] == antes - 1
