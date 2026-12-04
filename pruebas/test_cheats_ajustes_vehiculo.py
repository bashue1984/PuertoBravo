"""Edición numérica accesible, límites, persistencia individual y nitro lleno."""
import copy

import pygame
import pytest

from juego import ajustes_vehiculo as AV, menus_trucos as MT, sistemas, tuneo, trucos_mundo as TM
from juego.menus import EntradaTexto
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_cheats import _calle_despejada


def _vehiculo(robot):
    p = _partida(robot, invulnerable=True)
    _calle_despejada(p)
    v = p.crear_vehiculo('sedan', *p.pos(), 0)
    p._subir(v,False,callar=True)
    return p,v


def _escribir(robot, texto):
    pantalla = robot.app.pila[-1]
    assert isinstance(pantalla,EntradaTexto)
    pantalla.texto = ''
    robot.app.evento_texto(texto)
    robot.tecla(pygame.K_RETURN)


def test_ajustes_pasos_entrada_exacta_y_extremos_por_menu(robot):
    p,v = _vehiculo(robot)
    modelo = copy.deepcopy(p.modelos['sedan'])
    MT._ajustar_vehiculo(p,{})
    principal = robot.app.pila[-1]
    principal.i = 1                                      # aceleración
    robot.tecla(pygame.K_RETURN)
    detalle = robot.app.pila[-1]
    detalle.i = 1
    robot.tecla(pygame.K_RIGHT)                         # paso0.5 ->2.5
    detalle.i = 0
    antes = v.modelo['acel']
    robot.tecla(pygame.K_RIGHT)
    assert v.modelo['acel'] == antes+2.5
    detalle.i = 2
    robot.tecla(pygame.K_RETURN)
    _escribir(robot,'3,25')
    detalle.i = 0
    robot.tecla(pygame.K_RIGHT)
    assert v.modelo['acel'] == antes+2.5+3.25
    robot.tecla(pygame.K_RETURN)
    _escribir(robot,'42,75')
    assert v.modelo['acel'] == 42.75
    for indice,clave in enumerate(AV.CAMPOS):
        while robot.app.pila[-1] is not principal:
            robot.tecla(pygame.K_ESCAPE)
        principal.i = indice
        robot.tecla(pygame.K_RETURN)
        detalle = robot.app.pila[-1]
        detalle.i = 3
        robot.tecla(pygame.K_RETURN)
        assert AV.valor(v,clave) == AV.CAMPOS[clave][1]
        detalle.i = 4
        robot.tecla(pygame.K_RETURN)
        assert AV.valor(v,clave) == AV.CAMPOS[clave][2]
    assert p.modelos['sedan'] == modelo
    assert p.tru()['ajustes_pasos']['acel'] == 3.25


@pytest.mark.parametrize('texto',['nan','inf','-1','6000','no es un número'])
def test_entrada_invalida_no_dana_el_vehiculo(robot,texto):
    p,v = _vehiculo(robot)
    MT._ajustar_vehiculo(p,{})
    robot.tecla(pygame.K_RETURN)
    robot.tecla(pygame.K_RETURN)
    antes = copy.deepcopy(v.modelo)
    _escribir(robot,texto)
    assert v.modelo == antes
    assert not isinstance(robot.app.pila[-1],EntradaTexto)
    assert 'Escribe un número entre' in robot.dicho()


def test_ajustes_guardan_coche_aparcado_garaje_y_copia_que_vuela(robot):
    p,v = _vehiculo(robot)
    AV.poner(v,'acel',35.25)
    AV.poner(v,'salud',2345)
    sistemas.poner(v, {'motor': 2})              # una mejora real no borra la resistencia escrita
    assert v.salud_max == 2345
    d = p.a_dict()
    assert d['veh']['ajustes_truco'] == dict(acel=35.25,salud=2345)
    p.app.empezar_partida(d)
    p,v = robot.p,robot.p.j.veh
    assert v.modelo['acel'] == 35.25 and v.salud_max == 2345
    aparcado = p._veh_fuera_dict(v)
    garaje = p._ficha_garaje(v)
    garaje['salud'] = 1172.5
    p.j.garajes['prueba_ajustes'] = [garaje]
    from juego.misvehiculos import lista_mis_vehiculos
    ficha = next(f for f in lista_mis_vehiculos(p) if f.get('datos') is garaje)
    assert 'estado 50 por ciento' in ficha['texto'].lower()
    del p.j.garajes['prueba_ajustes']
    for ficha in (aparcado,garaje):
        copia = p._veh_de_dict(ficha)
        assert copia.modelo['acel'] == 35.25 and copia.salud_max == 2345
        p.quitar_vehiculo(copia)
    _poner(p,'volar_con_cualquiera')
    TM.volar_sincronizar(p)
    AV.poner(v,'freno',54.5)
    p.truco_alternar('volar_con_cualquiera')
    assert v.modelo['freno'] == 54.5 and not v.modelo.get('vuela')


def test_nitro_llena_agotado_no_gasta_y_apagado_vuelve_a_consumir(robot):
    p,v = _vehiculo(robot)
    k = tuneo.ident_efecto('nitro')
    sistemas.poner(v,{k:1,'nitro_usado':tuneo.AJ.entero('nitro_cargas')})
    assert tuneo.cargas(v) == 0 and not p.truco('nitro_infinito')
    _poner(p,'nitro_infinito','sin_busqueda','velocidad_mundo')
    p.tru()['velocidad'] = 0
    assert tuneo.cargas(v) == tuneo.cargas_totales(v) > 0
    otro = p.crear_vehiculo('sedan',v.x+100,v.y,0)
    sistemas.poner(otro,{k:1,'nitro_usado':1})
    for _ in range(tuneo.cargas_totales(v)+2):
        v.vel = 2
        robot.tecla(pygame.K_s)
        assert p._nitro_t > 0 and tuneo.cargas(v) == tuneo.cargas_totales(v)
        robot.frames(95,dt=.05)
        assert p._nitro_t <= 0 and tuneo.cargas(v) == tuneo.cargas_totales(v)
    assert otro.mejoras['nitro_usado'] == 1
    d = p.a_dict()
    assert d['veh']['mejoras']['nitro_usado'] == 0
    p.truco_alternar('nitro_infinito')
    v.vel = 2
    robot.tecla(pygame.K_s)
    assert tuneo.cargas(v) == tuneo.cargas_totales(v)-1
