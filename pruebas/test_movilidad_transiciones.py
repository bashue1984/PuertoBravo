"""Native route/entry menus preserve the real actor, clock and flight costs."""
import copy
import json

import pygame
import pytest

from juego import combate_interiores as CI, movilidad_personal as MP
from juego.menus import Menu
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_cheats import _calle_despejada
from pruebas.test_cheats_inventario import _elegir


def _volar(robot, modo="jetpack"):
    p = _partida(robot, trucos=modo != "jetpack", vida_realista=False, sin_policia=True)
    _calle_despejada(p)
    p.reloj = 12 * 60
    p.objetos = []
    p.mision = p.trabajo = None
    p.j.dinero = MP.PRICE + 1000
    assert MP.comprar(p)
    if modo == "libre":
        _poner(p, MP.CHEAT)
    elif modo == "infinito":
        _poner(p, "combustible_infinito")
    assert MP.despegar(p, "libre" if modo == "libre" else "jetpack")
    robot.frames(60, dt=.05)
    robot.frames(60, mantener=(pygame.K_d,), dt=.05)
    assert MP.activo(p) and MP.altura(p) >= 29 and p.j.veh is None
    return p


def _cerrar(robot):
    for _ in range(12):
        if robot.app.pila[-1] is robot.p:
            return
        robot.tecla(pygame.K_ESCAPE)
    raise AssertionError("Menus did not return to the running game")


def _salida(robot, p):
    # This is the actual 12 km / 0.3 h coastal route, with no edited metadata.
    salida = p.mundo.lugares["salida_este"]
    assert salida.get("horas") == .3 and not salida.get("a_pie")
    destino = p.lug(salida.get("a_lugar"))
    p.j.x, p.j.y = salida.x, salida.y
    robot.tecla(pygame.K_RETURN)
    menu = p.app.pila[-1]
    assert isinstance(menu, Menu)
    texto = "Ir a " + p.mapas[destino.mapa].nombre
    opcion = next(o for o in menu.opciones if o.texto == texto)
    return salida, destino, menu, opcion


def _estado(p):
    # Do not call guardar here: invalidating a stale actor is itself a mutation.
    return (p.j, p.mundo, p.pos(), p.dia, p.reloj, p.j.dinero,
            copy.deepcopy(p._movilidad_personal))


@pytest.mark.parametrize("modo", ["jetpack", "libre", "infinito"])
def test_carretera_real_por_menu_cobra_tiempo_y_solo_el_combustible_debido(robot, modo):
    p = _volar(robot, modo)
    salida, destino, _, opcion = _salida(robot, p)
    assert "Jetpack fuel required: 54.0 percent" in opcion.ayuda
    jugador, altura = p.j, MP.altura(p)
    fuel = p._movilidad_personal["combustible"]
    minutos = p.dia * 1440 + p.reloj
    dinero = p.j.dinero
    _elegir(robot, opcion.texto)
    assert p.app.pila[-1] is p and p.j is jugador and p.j.veh is None
    assert p.mundo.id == destino.mapa and MP.activo(p) and MP.altura(p) == altura
    assert p.dia * 1440 + p.reloj == pytest.approx(minutos + salida.get("horas") * 60)
    coste = salida.get("horas") * 3600 * MP.FUEL_RATE
    esperado = fuel - coste if modo == "jetpack" else 100 if modo == "infinito" else fuel
    assert p._movilidad_personal["combustible"] == pytest.approx(esperado)
    assert p.j.dinero == dinero
    assert p.pos() == p.mundo.punto_libre(destino.x, destino.y)


def test_carretera_sin_combustible_conserva_menu_reloj_altura_y_jugador(robot):
    p = _volar(robot)
    p._movilidad_personal["combustible"] = 1
    _, _, menu, opcion = _salida(robot, p)
    antes = _estado(p)
    _elegir(robot, opcion.texto)
    assert _estado(p) == antes and p.app.pila[-1] is menu
    assert "enough jetpack fuel" in robot.dicho()


@pytest.mark.parametrize("cambio", ["muerto", "actor", "mapa", "partida"])
def test_callback_viejo_de_carretera_no_mueve_ni_cobra_al_contexto_nuevo(robot, cambio):
    p = _volar(robot)
    _, destino, _, opcion = _salida(robot, p)
    if cambio == "muerto":
        p.j.salud = 0
    elif cambio == "actor":
        p.j = copy.copy(p.j)  # Replacement actor, as in succession; same values are not ownership.
    elif cambio == "mapa":
        p.cambiar_mapa(destino.mapa, destino.x, destino.y)
    else:
        robot.app.volver_al_menu()
        robot.nueva_partida()
    antes = _estado(p)
    actual = robot.p
    nuevo = (actual.j, actual.mundo, actual.pos(), actual.dia, actual.reloj)
    opcion.accion()  # Retained native callback after its menu has become stale.
    assert _estado(p) == antes
    assert (actual.j, actual.mundo, actual.pos(), actual.dia, actual.reloj) == nuevo


@pytest.mark.parametrize("cambio", ["muerto", "actor", "mapa"])
def test_cambio_durante_horas_de_viaje_no_cobra_combustible_ni_reubica(robot, monkeypatch, cambio):
    p = _volar(robot)
    _, destino, _, opcion = _salida(robot, p)
    fuel = p._movilidad_personal["combustible"]
    pasar_horas = p.pasar_horas
    despues = []

    def avanzar(horas):
        pasar_horas(horas)  # Real native calendar and needs, then inject a lifecycle boundary.
        if cambio == "muerto":
            p.j.salud = 0
        elif cambio == "actor":
            p.j = copy.copy(p.j)
        else:
            p.cambiar_mapa(destino.mapa, destino.x, destino.y)
        despues.append(_estado(p))

    monkeypatch.setattr(p, "pasar_horas", avanzar)
    _elegir(robot, opcion.texto)
    assert len(despues) == 1 and _estado(p) == despues[0]
    assert p._movilidad_personal["combustible"] == fuel


def test_edificio_desde_intro_movil_y_entrada_directa_exige_aterrizar(robot):
    p = _volar(robot)
    tienda = p.mundo.lugares["tienda_centro"]
    p.j.x, p.j.y = tienda.x, tienda.y
    antes = _estado(p)
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and not p.interior and _estado(p) == antes
    assert "Land first with F" in robot.dicho()
    robot.tecla(pygame.K_m)
    movil = p.app.pila[-1]
    assert isinstance(movil, Menu)
    _elegir(robot, "Entrar en un edificio cercano")
    assert p.app.pila[-1] is movil and not p.interior and _estado(p) == antes
    assert not CI.abrir(p, tienda) and not CI.permitido(p, tienda)
    assert getattr(p, "_combate_interior", None) is None and _estado(p) == antes
    _cerrar(robot)

    # Land through the actual key/frame path, then use the same building.
    p.j.x, p.j.y = p.mundo.punto_libre(tienda.x, tienda.y)
    robot.tecla(pygame.K_f)
    robot.frames(180, dt=.05)
    assert not MP.activo(p) and MP.altura(p) == 0
    p.j.x, p.j.y = tienda.x, tienda.y
    robot.tecla(pygame.K_RETURN)
    assert isinstance(p.app.pila[-1], Menu) and p.interior
    _elegir(robot, "Paseo libre dentro del edificio")
    assert isinstance(p.app.pila[-1], CI.Escena)
    robot.frames(2, dt=.05)
    # En un local con plano, Intro en la puerta sale y Escape abre la lista de puntos.
    sala = p.app.pila[-1]
    assert sala.xy == sala.plano.entrada
    robot.tecla(pygame.K_RETURN)
    _cerrar(robot)
    assert not p.interior and not MP.activo(p)
    guardado = json.loads(json.dumps(p.a_dict()))
    assert not guardado["movilidad_personal"]["modo"] and guardado["movilidad_personal"]["alt"] == 0
    robot.app.empezar_partida(guardado)
    assert not MP.activo(robot.p) and MP.altura(robot.p) == 0


def test_aterrizaje_desde_inventario_viejo_no_cierra_menus_de_otra_partida(robot):
    p = _volar(robot)
    robot.tecla(pygame.K_i)
    _elegir(robot, "Herramientas y equipo")
    opcion = next(o for o in p.app.pila[-1].opciones if o.texto == "Land safely")
    p.app.volver_al_menu()
    nuevo = robot.nueva_partida()
    robot.tecla(pygame.K_i)
    pila = list(robot.app.pila)
    antes = _estado(nuevo)
    assert opcion.accion() is False
    assert robot.app.pila == pila and _estado(nuevo) == antes


def test_inventario_y_ruta_aerea_nativa_siguen_disponibles_al_volar(robot):
    p = _volar(robot)
    antes = _estado(p)
    robot.tecla(pygame.K_i)
    _elegir(robot, "Herramientas y equipo")
    assert isinstance(p.app.pila[-1], Menu) and _estado(p) == antes
    _cerrar(robot)
    campo = next(l for l in p.mundo.lugares.values() if l.tipo in ("helipuerto", "aeropuerto"))
    p.j.x, p.j.y = campo.x, campo.y
    robot.tecla(pygame.K_RETURN)
    menu = p.app.pila[-1]
    assert isinstance(menu, Menu) and not p.interior
    assert menu.opciones and all(o.texto.startswith("Personal flight to ") or o.texto == "Volver"
                                for o in menu.opciones)
    ruta = next(d for d in MP.destinos_vuelo(p)
                if d["horas"] * 3600 * MP.FUEL_RATE < p._movilidad_personal["combustible"])
    opcion = next(o for o in menu.opciones if ("Personal flight to " + ruta["nombre"] + ":") in o.texto)
    assert "Jetpack fuel required" in opcion.ayuda
    fuel, altura = p._movilidad_personal["combustible"], MP.altura(p)
    minutos = p.dia * 1440 + p.reloj
    _elegir(robot, opcion.texto)
    assert p.app.pila[-1] is p and p.mundo.id == ruta["mapa"]
    assert MP.activo(p) and MP.altura(p) == altura and p.j.veh is None
    assert p._movilidad_personal["combustible"] == pytest.approx(fuel - ruta["horas"] * 3600 * MP.FUEL_RATE)
    assert p.dia * 1440 + p.reloj == pytest.approx(minutos + ruta["horas"] * 60)
