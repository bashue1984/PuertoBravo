"""Ducharse no activa trucos, no equivale a descansar y no quita la búsqueda."""
import pygame
import pytest

from juego import aparatos_casa, menus_lugar, menus_lugares, menus_trucos, sistemas
from pruebas.test_182_trucos import _partida, _poner, _elegir
from pruebas.test_183_issue83_mudanza import _pareja, _vivir_alli, _partida as _partida_pareja
from pruebas.test_cheats import _calle_despejada


def test_en_tienda_la_busqueda_sobrevenida_impide_dormir_y_guardar_pero_permite_la_ducha(robot, monkeypatch):
    p = _partida(robot, vida_realista=True)
    _calle_despejada(p)
    _poner(p, "ultima_casa_y_tienda")
    p.j.suciedad, p.j.salud = 100, 40
    menus_trucos._tienda_campana(p, None)
    m = p.app.pila[-1]
    acciones = {o.texto: o.accion for o in m.opciones}
    p.j.estrellas = 3
    reloj = p.reloj
    acciones["Guardar la partida"]()
    acciones["Descansar"]()
    assert p.app.pila[-1] is m and p.reloj == reloj and p.j.salud == 40
    with monkeypatch.context() as ctx:
        ctx.setattr(p.app, "enlace", object())
        acciones["Ducharte"]()
        assert p.j.suciedad == 100
    acciones["Ducharte"]()
    assert p.j.suciedad == 0 and p.j.estrellas == 3
    p.j.suciedad = 50
    robot.tecla(pygame.K_ESCAPE)
    acciones["Ducharte"]()
    assert p.j.suciedad == 50


@pytest.mark.parametrize("vehiculo", [False, True])
def test_ducha_en_casa_propia_se_accede_sin_esconderse_ni_descansar(robot, vehiculo):
    p = _partida(robot, vida_realista=True)
    _calle_despejada(p)
    l = next(x for x in p.lugares.values() if x.tipo == "casa" and x.mapa == p.mundo.id)
    if l.id not in p.j.propiedades:
        p.j.propiedades.append(l.id)
    p.j.x, p.j.y = l.x, l.y
    if vehiculo:
        _poner(p, "edificios_desde_vehiculo")
        v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
        p._subir(v, False, callar=True)
    p.j.estrellas, p.j.suciedad, p.j.salud = 5, 100, 40
    assert p.sucio() and not p.truco("sin_suciedad")
    menus_lugar.lugar(p, l)
    assert "Ducharte" in {o.texto for o in p.app.pila[-1].opciones}
    assert not any(o.texto.startswith("Esconderte hasta") for o in p.app.pila[-1].opciones)
    if not vehiculo:
        reloj = p.reloj
        _elegir(robot, "Descansar ocho horas")
        assert p.reloj == reloj and p.j.salud == 40
    _elegir(robot, "Ducharte")
    assert p.j.suciedad == 0 and p.j.estrellas == 5 and not p.truco("sin_suciedad")
    if vehiculo:
        assert p.j.veh is v
    p.j.suciedad = 99
    _elegir(robot, "Recorrer la casa")
    interior = p.app.pila[-1]
    assert isinstance(interior, sistemas.Interior)
    interior.i = next(i for i, h in enumerate(interior.habitaciones) if h[2] == "bano")
    robot.tecla(pygame.K_RETURN)
    if p.app.pila[-1] is not interior:
        _elegir(robot, "Ducharte")
    assert p.j.suciedad == 0 and p.j.estrellas == 5


def test_ducha_en_casa_compartida_solo_mientras_conviven(robot):
    p = _partida_pareja(robot, vida_realista=True)
    pers, pid, r = _pareja(p)
    l = _vivir_alli(p, pers)
    p.j.estrellas, p.j.suciedad = 1, 100
    menus_lugar._casa(p, l)
    accion = next(o.accion for o in p.app.pila[-1].opciones if o.texto == "Ducharte")
    accion()
    assert p.j.suciedad == 0 and p.j.estrellas == 1
    p.j.suciedad, p.j.convive = 100, None
    accion()
    assert p.j.suciedad == 100


def test_ducha_del_gimnasio_sigue_cobrando_sin_quitar_busqueda(robot):
    p = _partida(robot, vida_realista=True)
    l = next(x for x in p.lugares.values() if x.tipo == "gimnasio")
    p.j.dinero, p.j.gimnasio_dia = 1000, -1
    p.j.estrellas, p.j.suciedad = 3, 100
    menus_lugares.gimnasio(p, l)
    _elegir(robot, "Ducharte en los vestuarios")
    assert p.j.suciedad == 0 and p.j.estrellas == 3 and p.j.dinero < 1000


def test_tienda_en_vuelo_con_busqueda_no_baja_el_helicoptero(robot):
    p = _partida(robot, vida_realista=True, vuelo_real=True)
    _poner(p, "ultima_casa_y_tienda", "edificios_desde_vehiculo")
    v = p.crear_vehiculo("helicoptero", *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    v.alt, v.fase, v.vel = 80., "vuelo", 0.
    p.j.estrellas, p.j.suciedad = 4, 100
    antes = (v.x, v.y, v.alt, v.fase, p.reloj, p.j.estrellas)
    menus_trucos._tienda_campana(p, None)
    _elegir(robot, "Ducharte")
    assert p.j.suciedad == 0 and p.j.veh is v and not p.truco("sin_suciedad")
    assert antes == (v.x, v.y, v.alt, v.fase, p.reloj, p.j.estrellas)


def test_el_acceso_directo_respeta_el_suministro_de_agua_y_la_titularidad(robot, monkeypatch):
    p = _partida(robot, vida_realista=True)
    l = next(x for x in p.lugares.values() if x.tipo == "casa" and x.mapa == p.mundo.id)
    p.j.propiedades = [l.id]
    p.j.estrellas, p.j.suciedad = 3, 100
    menus_lugar._casa(p, l)
    opcion = next(o for o in p.app.pila[-1].opciones if o.texto == "Ducharte")
    with monkeypatch.context() as ctx:
        ctx.setattr(aparatos_casa, "suministro", lambda partida, tipo: tipo != "agua")
        opcion.accion()
        assert p.j.suciedad == 100 and p.j.estrellas == 3
    p.j.propiedades.clear()
    opcion.accion()
    assert p.j.suciedad == 100 and p.j.estrellas == 3
