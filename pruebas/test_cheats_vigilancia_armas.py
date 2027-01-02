"""Herramienta normal comprada, inventario real y gasto solo por dispositivo nuevo."""
import copy
import math

import pygame
import pytest

from juego import cifrado, menus_juego as MJ, vigilancia_armas as A, vigilancia_bugs as V
from juego.entidades import Persona
from juego.menus import Menu
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_cheats_inventario import _elegir


def _unidades(p):
    m = p.j.armas[A.ID]
    return m["cargador"] + m["reserva"]


def test_compra_normal_repuesto_inventario_y_guardado_sin_activar_trucos(robot, tmp_path):
    p = _partida(robot, trucos=False)
    assert A.ID in p.armas_d and p.orden_armas.count(A.ID) == 1
    assert A.ID not in p.j.armas and not p.truco_guardado("bugs_protegidos")
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "armeria")
    p.j.dinero = 5000
    factor = float(l.get("descuento", 1.)) * p.mercado("armas", l.id)
    antes = p.j.dinero
    MJ._armeria(p, l)
    _elegir(robot, p.armas_d[A.ID]["nombre"])
    assert p.j.dinero == antes - int(A.ARMA["precio"] * factor) and _unidades(p) == 3
    antes = p.j.dinero
    _elegir(robot, p.armas_d[A.ID]["nombre"])
    assert p.j.dinero == antes - int(A.ARMA["precio_balas"] * factor) and _unidades(p) == 5
    robot.tecla(pygame.K_ESCAPE)
    p.j.arma = "punos"
    robot.tecla(pygame.K_i)
    _elegir(robot, "Armas")
    _elegir(robot, "Vigilancia")
    m = robot.app.pila[-1]
    fila = next(o for o in m.opciones if o.texto.startswith(A.ARMA["nombre"]))
    assert "dispositivo" in fila.texto and "disparos" not in fila.texto
    assert "No dispara ni explota" in fila.ayuda and "alcance 0" not in fila.texto
    _elegir(robot, A.ARMA["nombre"])
    assert A.equipado(p) and robot.app.pila[-1] is p and not p.cfg["permitir_trucos"]
    path = tmp_path / "dispositivos.pbs"
    cifrado.escribir_json(str(path), p.a_dict(), cifrado=True)
    robot.app.empezar_partida(cifrado.leer_json(str(path)))
    p = robot.p
    assert A.equipado(p) and _unidades(p) == 5 and not p.truco_guardado("bugs_protegidos")


def test_todas_las_armas_entrega_dispositivos_sin_encender_su_proteccion(robot):
    p = _partida(robot)
    p.truco_hacer("todas_las_armas")
    assert A.ID in p.j.armas and _unidades(p) > 0
    assert not p.truco_guardado("bugs_protegidos") and not p.truco("explosivos_infinitos")
    antes = copy.deepcopy(p.j.armas[A.ID])
    p.truco_hacer("todas_las_armas")
    assert p.j.armas[A.ID] == antes


@pytest.mark.parametrize("montado", [False, True])
@pytest.mark.parametrize("tipo", ["persona", "vehiculo", "lugar"])
def test_colocacion_real_remota_una_carga_sin_dano_y_duplicado_gratis(robot, tipo, montado):
    p = _partida(robot, trucos=False, vida_realista=False)
    x, y = p.pos()
    if tipo == "persona":
        o = Persona("civil", x + 600, y, "Persona observada")
        p.personas.append(o)
    elif tipo == "vehiculo":
        o = p.crear_vehiculo("sedan", x + 600, y, 0, "aparcado")
    else:
        from juego.combate_interiores import es_edificio
        o = max((l for l in p.mundo.lugares.values() if es_edificio(l)),
                key=lambda l: math.hypot(l.x - x, l.y - y))
    v = None
    if montado:
        v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
        p._subir(v, False, callar=True)
    p.dar_arma(A.ID, 1)
    p.j.arma = A.ID
    antes = _unidades(p)
    salud = getattr(o, "salud", None)
    if tipo == "lugar":
        p.objetivo = None
        robot.tecla(pygame.K_LCTRL if montado else pygame.K_SPACE)
        assert isinstance(robot.app.pila[-1], Menu)
        _elegir(robot, o.nombre)
    else:
        p.objetivo = o
        robot.tecla(pygame.K_LCTRL if montado else pygame.K_SPACE)
    r = V.existente(p, o)
    assert r and _unidades(p) == antes - 1 and getattr(o, "salud", None) == salud
    assert not p.explosiones and p.j.veh is v
    p.j.t_ataque = 0
    assert A._plantar(p, o)
    assert V.existente(p, o) is r and _unidades(p) == antes - 1
    assert not p.cfg["permitir_trucos"] and not p.j.trucos.get("usos")


def test_cancelar_y_objetivo_retirado_mientras_menu_abierto_no_gastan(robot):
    p = _partida(robot, trucos=False)
    q = Persona("civil", p.j.x + 400, p.j.y, "Blanco temporal único")
    p.personas.append(q)
    p.dar_arma(A.ID, 1)
    antes = copy.deepcopy(p.j.armas[A.ID])
    robot.tecla(pygame.K_SPACE)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu)
    robot.tecla(pygame.K_ESCAPE)
    assert p.j.armas[A.ID] == antes and not V.existente(p, q)
    p.j.t_ataque = 0
    robot.tecla(pygame.K_SPACE)
    m = robot.app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto == q.nombre)
    p.personas.remove(q)
    robot.tecla(pygame.K_RETURN)
    assert p.j.armas[A.ID] == antes and not V.existente(p, q) and not p.explosiones


def test_sin_cargas_no_crea_y_explosivos_infinitos_usa_contrato_nativo(robot):
    p = _partida(robot)
    q = Persona("civil", p.j.x + 500, p.j.y, "Blanco con comprobación de cargas")
    p.personas.append(q)
    p.dar_arma(A.ID)
    p.j.armas[A.ID].update(cargador=0, reserva=0)
    p.objetivo = q
    robot.tecla(pygame.K_SPACE)
    assert not V.existente(p, q) and _unidades(p) == 0
    _poner(p, "explosivos_infinitos")
    p.j.t_ataque = 0
    robot.tecla(pygame.K_SPACE)
    assert V.existente(p, q) and _unidades(p) == 1 and not q.muerto


@pytest.mark.parametrize("conexion", ["pendiente", "servidor", "anfitrion"])
def test_herramienta_local_no_hace_dano_ni_gasta_al_cambiar_a_red(robot, monkeypatch, conexion):
    p = _partida(robot, trucos=False)
    q = Persona("civil", p.j.x + 1, p.j.y, "Vecina")
    p.personas.append(q)
    p.dar_arma(A.ID, 2)
    p.objetivo = q
    antes = copy.deepcopy(p.j.armas[A.ID])
    salud = q.salud
    if conexion == "pendiente":
        p.app.enlace = object()
    elif conexion == "servidor":
        p.en_servidor = True
    else:
        monkeypatch.setattr(p, "es_anfitrion", lambda: True)
    try:
        assert A.atacar(p) and not A.equipado(p) and not A.opciones_armas(p, None, 1)
        assert p.j.armas[A.ID] == antes and q.salud == salud and not p.explosiones
    finally:
        p.app.enlace = None
        p.en_servidor = False


def test_proteccion_es_opcion_guardada_independiente_y_apagada_de_serie(robot, tmp_path):
    p = _partida(robot)
    assert not p.truco_guardado("bugs_protegidos") and not p.truco("bugs_protegidos")
    _poner(p, "bugs_protegidos")
    assert A.ID not in p.j.armas  # la protección no fabrica aparatos
    path = tmp_path / "proteccion_bugs.pbs"
    cifrado.escribir_json(str(path), p.a_dict(), cifrado=True)
    robot.app.empezar_partida(cifrado.leer_json(str(path)))
    p = robot.p
    assert p.truco("bugs_protegidos") and A.ID not in p.j.armas
    p.cfg["permitir_trucos"] = False
    assert p.truco_guardado("bugs_protegidos") and not p.truco("bugs_protegidos")


@pytest.mark.parametrize("caducado", [False, True])
def test_menu_de_dispositivo_conserva_escena_interior_y_rechaza_callback_cerrado(robot, caducado):
    from juego import combate_interiores as CI
    p = _partida(robot, trucos=False, vida_realista=False)
    l = p.lugares["bar_puerto"]
    p.teletransportar(l.x, l.y)
    q = Persona("civil", l.x, l.y, "Cliente interior del dispositivo")
    q.necesidades_mapa, q.necesidades_lugar = l.mapa, l.id
    p.personas.append(q)
    p.dar_arma(A.ID, 1)
    antes, salud = _unidades(p), q.salud
    assert CI.abrir(p, l)
    escena = p._combate_interior
    robot.tecla(pygame.K_SPACE)
    menu = robot.app.pila[-1]
    assert isinstance(menu, Menu) and escena._contexto is None
    opcion = next(o for o in menu.opciones if o.texto == q.nombre)
    if caducado:
        robot.tecla(pygame.K_ESCAPE)
        assert p.app.pila[-1] is escena
        robot.tecla(pygame.K_ESCAPE, pygame.KMOD_SHIFT)  # Escape solo abre la pausa del recorrido.
        assert escena.terminada and getattr(p, "_combate_interior", None) is None
        opcion.accion()
        assert _unidades(p) == antes and not V.existente(p, q)
    else:
        _elegir(robot, q.nombre)
        assert robot.app.pila[-1] is escena and escena._contexto is None
        with escena.contexto():
            assert V.existente(p, q) and q in p.personas
        assert _unidades(p) == antes - 1 and q.salud == salud


def test_callback_de_otro_guardado_no_modifica_la_partida_nueva(robot):
    p = _partida(robot, trucos=False)
    q = Persona("civil", p.j.x + 300, p.j.y, "Destino del guardado anterior")
    p.personas.append(q)
    p.dar_arma(A.ID, 1)
    antes = copy.deepcopy(p.j.armas[A.ID])
    robot.tecla(pygame.K_SPACE)
    menu = robot.app.pila[-1]
    opcion = next(o for o in menu.opciones if o.texto == q.nombre)
    robot.app.empezar_partida(p.a_dict())
    nuevo = robot.p
    assert nuevo is not p and not A.equipado(p)
    inventario = copy.deepcopy(nuevo.j.armas)
    opcion.accion()
    assert p.j.armas[A.ID] == antes and nuevo.j.armas == inventario
