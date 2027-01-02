"""Intro toma solo el vehículo seleccionado y consulta titulares sin cruzar la ciudad."""
import json
import pygame
import pytest

from juego import inventario, seleccion_robo, vehiculos_inventario as VI, flota_guardada
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _partida
from pruebas.test_vehiculos_inventario import _coche, _montar


@pytest.mark.parametrize("origen", ["q", "tab", "b"])
def test_recoger_a_distancia_conserva_el_original_y_el_duplicado(robot, origen):
    p = _partida(robot)
    v = p.crear_vehiculo("sedan", p.j.x + 50, p.j.y, 1, None, "Lejos")
    v.salud = 38
    anterior = p.pos()
    saldo = p.j.dinero
    p.cfg["convertir_duplicados"] = True
    if origen != "q":
        p.cfg["radar_filtro"] = "vehiculos"
        robot.tecla(pygame.K_TAB)
        if origen == "b":
            robot.tecla(pygame.K_b)
    else:
        seleccion_robo.anotar(p, v, origen)
    assert seleccion_robo.obtener_seleccion(p) is v
    v.x += 600
    robot.tecla(pygame.K_RETURN)
    assert v not in p.vehiculos and p.pos() == anterior and not p.j.veh
    primera = VI.registros(p)["sedan"]
    assert primera["nombre"] == "Lejos" and primera["salud"] == 38
    otro = p.crear_vehiculo("sedan", p.j.x + 140, p.j.y, 1, None, "Gemelo")
    seleccion_robo.anotar(p, otro, origen)
    robot.tecla(pygame.K_KP_ENTER)
    assert "Este tipo de vehículo ya está en tu inventario." in robot.dicho()
    assert otro in p.vehiculos and not otro.muerto and p.j.dinero == saldo
    assert VI.registros(p)["sedan"] is primera
    assert _montar(robot, "Lejos").salud == 38


def test_al_volante_no_baja_ni_pierde_encargo_ni_toma_prestado(robot):
    p = _partida(robot)
    propio = _coche(p)
    v = p.crear_vehiculo("helicoptero", p.j.x + 100, p.j.y, 1, None)
    v.queroseno = 22
    v.prestado_de = "alguien"
    seleccion_robo.anotar(p, v, "q")
    robot.tecla(pygame.K_RETURN)
    assert v in p.vehiculos and not VI.registros(p)
    v.prestado_de = None
    p.mision = {"veh_objetivo": v}
    assert not VI.guardar_seleccion(p, v) and p.mision["veh_objetivo"] is v
    p.mision = None
    seleccion_robo.anotar(p, v, "q")
    robot.tecla(pygame.K_RETURN)
    assert VI.registros(p)["helicoptero"]["datos"]["queroseno"] == 22
    assert p.j.veh is propio and propio in p.vehiculos and v not in p.vehiculos


def test_eleccion_caducada_o_gps_automatico_no_toma_nada(robot):
    p = _partida(robot)
    otro = p.crear_vehiculo("sedan", p.j.x + 20, p.j.y, 1, None)
    p.fijar_gps(otro.x, otro.y, "Otra", auto=True, sigue=otro)
    v = p.crear_vehiculo("sedan", p.j.x + 40, p.j.y, 1, None)
    seleccion_robo.anotar(p, v, "q")
    p.quitar_vehiculo(v)
    robot.tecla(pygame.K_RETURN)
    assert otro in p.vehiculos and not VI.registros(p)


@pytest.mark.parametrize("gps", [True, False])
def test_consulta_sin_moverse_ni_intercambiar_titulos(robot, gps):
    p = _partida(robot)
    l = p.lugares["bar_gaviota"]
    p.j.x, p.j.y = l.x + 75, l.y
    antes = p.pos(), list(p.j.propiedades)
    if gps:
        p.gps_a_lugar(l, elegido=True)
    else:
        seleccion_robo.anotar(p, l, "tab")
    robot.tecla(pygame.K_RETURN)
    assert l.nombre in robot.dicho() and ("Titular" in robot.dicho() or "dueño" in robot.dicho() or "titular" in robot.dicho())
    assert p.app.pila[-1] is p and (p.pos(), p.j.propiedades) == antes
    p.j.x, p.j.y = l.x, l.y
    seleccion_robo.anotar(p, l, "tab")
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is not p


def test_trasladar_compras_antiguas_y_recargar(robot):
    p = _partida(robot, mundo_se_abre=True)
    p.j.barcos = [dict(modelo="lancha", nombre="Ola", salud=55, en="muelle", carga=["red"], litros=23),
                  dict(modelo="lancha", nombre="Ola dos", salud=60, en="muelle")]
    p.j.garajes["casa_abuela"] = [dict(modelo="sedan", salud=45, nombre="Rayo")]
    p.j.hangares["pista"] = dict(naves=[dict(modelo="helicoptero", nombre="Ave", queroseno=36)], debe=0)
    p.j.hangares["cerrado"] = dict(naves=[dict(modelo="avioneta")], debe=20)
    v = p.crear_vehiculo("taxi", p.j.x + 50, p.j.y, 1, None, "Luz")
    p.hacer_mio(v)
    saldo = p.j.dinero
    inventario.abrir(p)
    elegir(robot, "Vehículos")
    elegir(robot, "Guardar los vehículos que ya tienes")
    assert set(VI.registros(p)) == {"sedan", "lancha", "helicoptero", "taxi"}
    assert v not in p.vehiculos and len(p.j.barcos) == 1 and p.j.barcos[0]["nombre"] == "Ola dos"
    assert not p.j.garajes["casa_abuela"] and not p.j.hangares["pista"]["naves"]
    assert len(p.j.hangares["cerrado"]["naves"]) == 1
    assert not flota_guardada.trasladar(p) and saldo == p.j.dinero
    p.j.barcos.clear()
    assert p.sis.mundo_abierto._cumple(dict(requiere="barco"))
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    nave = _montar(robot, "Ola")
    assert nave._barco_inventario["carga"] == ["red"] and nave.salud == 55
    robot.tecla(pygame.K_f)
    assert not p.j.barcos and not p.j.veh
    assert _montar(robot, "Ave").queroseno == 36
