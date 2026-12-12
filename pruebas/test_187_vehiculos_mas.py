"""Issue 143 (1.8.6): más vehículos: cambio manual, carga, firme, suciedad y lavado, localizador, maletero y ancla."""
import random

import pygame

from juego import config, vehiculos_mas as VM


def _coche(p, modelo="sedan"):
    x, y, d = p.plaza_cercana()
    v = p.crear_vehiculo(modelo, x, y, d, None)
    p.j.x, p.j.y = x + 2, y
    p._subir(v, False, callar=True)
    return v


def test_las_opciones():
    assert config.POR_DEFECTO["cambio_manual"] is False
    for k in ("peso_carga", "firme", "suciedad_coche", "localizador_corte", "registro_maletero", "fondear"):
        assert config.POR_DEFECTO[k] is True, k


def test_el_cambio_manual(robot):
    p = robot.nueva_partida()
    v = _coche(p)
    vm = p.sis.vehiculos_mas
    tope = p.velocidad_maxima(v)
    assert not vm.tecla(pygame.K_UP, True)                      # automático: no es suya
    p.cfg["cambio_manual"] = True
    v.marcha_man = 1
    assert p.velocidad_maxima(v) < tope
    assert vm.tecla(pygame.K_UP, True) and vm.marcha(v) == 2 and "Segunda" in robot.dicho()
    v.marcha_man, v.vel = 5, 0.0
    assert vm.factor_acel(v) < 1                                 # en quinta parado, se ahoga


def test_la_carga_frena(robot):
    p = robot.nueva_partida()
    _coche(p)
    vm = p.sis.vehiculos_mas
    antes = vm.factor_carga()
    p.j.mochila = [{"id": "reloj"} for _ in range(10)]
    assert vm.factor_carga() < antes


def test_suciedad_y_lavado(robot):
    p = robot.nueva_partida()
    v = _coche(p)
    vm = p.sis.vehiculos_mas
    vm._al_tiempo(1, dt=0.1)
    v.x += 40
    vm._al_tiempo(1, dt=0.1)
    assert v.suciedad > 0
    v.suciedad = 90
    vm.lavar(True)
    assert v.suciedad == 0


def test_el_localizador_corta_el_motor(robot):
    p = robot.nueva_partida()
    v = _coche(p)
    vm = p.sis.vehiculos_mas
    v.localizador, v.t_corte = True, None
    p.j.estrellas = 2
    vm._al_tiempo(1, dt=0.1)
    p.t = v.t_corte + 1
    vm._al_tiempo(1, dt=0.1)
    assert v.motor_apagado and "cortado" in robot.dicho()
    v.vel = 0.0
    vm.buscar_localizador()
    assert not v.localizador and not v.motor_apagado


def test_el_registro_del_maletero(robot):
    p = robot.nueva_partida()
    vm = p.sis.vehiculos_mas
    p.j.mochila = [{"id": "reloj", "robado": True}]
    p.j.estrellas = 0
    VM.AJ.n["registro_pct"] = 100
    try:
        vm.registro(random.Random(1))
    finally:
        VM.AJ.n["registro_pct"] = VM.AJ._n["registro_pct"]
    assert not p.moc_robados() and p.j.estrellas > 0 or p.j.puntos_busqueda > 0
