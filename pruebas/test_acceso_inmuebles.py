"""Los títulos admiten compra y gestión antes del desbloqueo. El viaje conserva sus requisitos."""
import copy
import math

import pygame
import pytest

from ayudas import al_juego, elegir
from juego import ciclo_vida as C, combate_interiores as CI, epocas as EP, menus_juego as MJ
from juego import patrimonio_epocas as P, vidas_epocas as V
from juego.menus import Menu
from pruebas.test_182_trucos import _poner
from pruebas.test_historica import partida, ir, pasado
from pruebas.test_lugares_desde_dentro import _ir


def _nueva(robot):
    p = partida(robot)
    p.cfg["horarios"] = "nada"
    p.j.dinero = 10 ** 7
    p.cancelar_gps()
    assert "nc00" not in p.completadas and EP.actual(p) is None
    return p


def _catalogo(robot, p):
    robot.tecla(pygame.K_m)
    movil = p.app.pila[-1]
    assert sum(o.texto == "Empresa entre épocas" for o in movil.opciones) == 1
    assert not any(o.texto == "Vida y familia de 1929" for o in movil.opciones)
    elegir(robot, "Empresa entre épocas")
    assert not any(o.texto == "Preparar o recuperar carga" for o in p.app.pila[-1].opciones)
    elegir(robot, "Inmuebles de la otra época")


def test_comprar_y_dirigir_antes_de_conocer_la_otra_vida(robot):
    p = _nueva(robot)
    l = p.lugares["nc_hielo"]
    cuerpo, mundo, pos = C.cuerpo(p), p.mundo, p.pos()
    precio, saldo = P.precio(p, l), p.j.dinero
    assert l.id not in p.j.visitados and not p.lugar_abierto(l)
    _catalogo(robot, p)
    elegir(robot, P.nombre_remoto(p, p.mapas[l.mapa].nombre, l.mapa))
    elegir(robot, P.nombre_remoto(p, l.nombre, l.mapa))
    detalle = elegir(robot, "Comprar el inmueble")
    assert p.j.dinero == saldo - precio and P.propio(p, l.id)
    assert p.app.pila[-1] is detalle
    precios = p.hon_emp(l)["precios"]
    elegir(robot, "Cambiar precios")
    assert p.hon_emp(l)["precios"] != precios and p.app.pila[-1] is detalle
    assert C.cuerpo(p) is cuerpo and p.mundo is mundo and p.pos() == pos
    assert l.id not in p.j.visitados and V.PASADO not in V.actual(p)["perfiles"]
    al_juego(robot)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    al_juego(robot)
    assert P.propio(p, l.id) and "nc00" not in p.completadas
    _catalogo(robot, p)


def _gps_cerrado(p, l):
    anterior = p.gps
    p.gps_a_lugar(l, elegido=True)
    assert p.gps is anterior, "CONSERVA_RUTA"


@pytest.mark.parametrize("ident", ["nc_panaderia", "pb1929_hospital"])
def test_escritura_no_abre_1929_y_el_diario_si(robot, ident):
    p = _nueva(robot)
    l = p.lugares[ident]
    assert P.comprar(p, l)
    actual, cuerpo, pos = p.mundo, C.cuerpo(p), p.pos()
    p.gps_a_lugar("bar_gaviota")
    _gps_cerrado(p, l)
    assert "El baúl de la notaría" in robot.dicho()
    anterior = p.gps
    marca = {"mapa": l.mapa, "x": l.x, "y": l.y, "nombre": l.nombre}
    assert not p.gps_a_marcador(marca)
    assert p.gps is anterior and "final_marca" not in anterior
    _ir(robot, p, l)
    assert p.mundo is actual and p.pos() == pos and C.cuerpo(p) is cuerpo
    assert V.PASADO not in V.actual(p)["perfiles"]
    p.completadas.extend(["m01", "nc00"])
    p.gps_a_lugar(l, elegido=True)
    assert p.gps["final"] == l.id
    p.cancelar_gps()
    _ir(robot, p, l)
    assert p.mundo.id == l.mapa and EP.actual(p) == 1929
    assert math.dist(p.pos(), (l.x, l.y)) < 15 and l.id in p.j.propiedades


def test_el_titulo_no_sustituye_la_mision_del_cuarto(robot):
    p = _nueva(robot)
    l = p.lugares["nc_cuarto_ugarte"]
    assert P.comprar(p, l)
    p.completadas.extend(["m01", "nc00"])
    _gps_cerrado(p, l)
    ir(p, "nc_casa_ugarte")
    assert l.id in p.j.propiedades and not p.lugar_abierto(l)
    antes = p.pos()
    _ir(robot, p, l)
    assert p.pos() == antes
    p.j.x, p.j.y = l.x, l.y
    MJ.lugar(p, l)
    assert p.app.pila[-1] is p and not CI.abrir(p, l)
    p.completadas.append("nc01")
    p.gps_a_lugar(l, elegido=True)
    assert p.gps["dest"] == (l.x, l.y)
    MJ.lugar(p, l)
    assert isinstance(p.app.pila[-1], Menu)
    assert any("Descansar" in o.texto or "Dormir" in o.texto for o in p.app.pila[-1].opciones)


def test_compra_en_1929_respeta_las_quince_misiones_y_la_ruta_guardada(robot):
    p = _nueva(robot)
    pasado(p)
    l = p.lugares["pl_control"]
    p.j.dinero = P.precio(p, l) + 1
    assert P.comprar(p, l)
    ir(p, "casa_abuela")
    _poner(p, "teletransporte_u")
    p.cfg["mundo_se_abre"] = False
    p.gps_a_lugar(l, elegido=True)
    assert p.gps["final"] == l.id
    p.cfg["mundo_se_abre"] = True
    p.completadas[:] = [m["id"] for m in p.datos["misiones"][:14]]
    assert p.sis.mundo_abierto.cerrada(l.mapa)
    mundo, pos = p.mundo, p.pos()
    _gps_cerrado(p, l)
    assert p.truco_u() and p.pos() == pos
    _ir(robot, p, l)
    assert p.mundo is mundo and p.pos() == pos
    assert "15 misiones" in robot.dicho()
    p.cancelar_gps()
    p.completadas.append(p.datos["misiones"][14]["id"])
    assert not p.sis.mundo_abierto.cerrada(l.mapa)
    _ir(robot, p, l)
    assert p.mundo.id == l.mapa and l.id in p.j.propiedades


def test_taxi_a_un_lugar_propio_cerrado_no_cobra_ni_mueve(robot):
    p = _nueva(robot)
    l = p.lugares["almacen_rusa"]
    assert P.comprar(p, l) and not p.lugar_abierto(l)
    saldo, pos = p.j.dinero, p.pos()
    MJ.menu_viaje(p)
    elegir(robot, "Mis casas y negocios")
    lista = p.app.pila[-1]
    lista.i = next(i for i, o in enumerate(lista.opciones) if getattr(o, "lugar", None) is l)
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and p.j.dinero == saldo and p.pos() == pos
    assert "Está cerrado" in robot.dicho()


def test_control_detecta_una_guia_a_1929_antes_del_diario(robot, monkeypatch):
    p = _nueva(robot)
    l = p.lugares["nc_panaderia"]
    assert P.comprar(p, l)
    monkeypatch.setattr(EP, "motivo_destino", lambda *_: "")
    with pytest.raises(AssertionError, match="CONSERVA_RUTA"):
        _gps_cerrado(p, l)
