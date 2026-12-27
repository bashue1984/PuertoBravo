"""Compra, uso, desgaste y persistencia de los trajes de sigilo sin conexión."""
import json

from juego import inventario, menus_lugares, necesidades_npc as N, vestuario
from juego import traje_sigilo as TS, traje_sigilo_estado as T
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_infancia_integracion import elegir
from pruebas.test_nucleo_espiritu import escenario


def tienda(p):
    l = next(l for l in p.lugares.values() if l.tipo == "ropa")
    p.j.x, p.j.y = l.x, l.y
    p.app.pila[:] = [p]
    return l


def test_compra_en_ropa_quitar_en_inventario_poner_en_armario_y_agotar_tras_cargar(robot):
    p = _partida(robot, trucos=False, horarios="apagado", vida_realista=False)
    l = tienda(p)
    p.j.dinero = 200
    ropa = vestuario.ropa_txt(p)
    menus_lugares.ropa(p, l)
    elegir(p.app, "Comprar y ponerte el traje")
    assert p.j.dinero == 200 - TS.precio(p) and T.activo(p)
    assert vestuario.ropa_txt(p) == "traje de sigilo"
    p.sis.ropa_usada._al_tiempo(minutos=33.5)
    assert T.minutos(p.j) == T.DURACION - 33.5
    p.app.pila[:] = [p]
    inventario.salud(p)
    elegir(p.app, "Quitarte el traje")
    p.sis.ropa_usada._al_tiempo(minutos=5000)
    assert not T.activo(p) and vestuario.ropa_txt(p) == ropa
    assert T.minutos(p.j) == T.DURACION - 33.5
    p.app.pila[:] = [p]
    vestuario.menu_vestirte(p)
    elegir(p.app, "Ponerte el traje")
    assert T.activo(p) and p.j.dinero == 200 - TS.precio(p)
    p.app.pila[:] = [p]
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    assert T.activo(p) and T.minutos(p.j) == T.DURACION - 33.5
    p.sis.ropa_usada._al_tiempo(minutos=T.DURACION)
    assert not T.activo(p) and T.ID not in p.j.equipo_especial
    assert not TS.opciones(p)


def test_dinero_insuficiente_y_ordenes_caducadas_sin_compra(robot, monkeypatch):
    p = _partida(robot, horarios="apagado")
    l = tienda(p)
    p.j.dinero = 0
    menus_lugares.ropa(p, l)
    elegir(p.app, "Comprar y ponerte el traje")
    assert not T.activo(p) and not T.minutos(p.j)
    p.j.dinero = 300
    p.app.pila[:] = [p]
    menus_lugares.ropa(p, l)
    orden = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Comprar y ponerte el traje"))
    p.app.pila[:] = [p]
    orden.accion()
    assert not T.activo(p) and p.j.dinero == 300
    TS._estrenar(p.j)
    monkeypatch.setattr(p, "en_servidor", True)
    assert not T.activo(p) and not TS.opciones(p, l)


def test_visita_a_tienda_paga_con_cartera_real_una_vez_y_guarda_los_minutos(robot):
    p = _partida(robot, horarios="apagado", vida_realista=False)
    l = tienda(p)
    q = Persona("civil", l.x, l.y, "Cliente")
    q.dinero = 68
    q.tr_bolsillo = {"dinero": 68}
    p.personas.append(q)
    visitas = p.sis.interiores_fisicos.visitas
    visitas._programar(l, q)
    visitas._exterior(.2)
    assert q._visita_local == "dentro" and T.activo(p, q)
    assert not TS.comprar_npc(p, q, l, q.tr_bolsillo)
    assert q.dinero == q.tr_bolsillo["dinero"] == 68 - TS.precio(p)
    p.sis.ropa_usada._al_tiempo(minutos=123)
    otro = Persona("civil", l.x, l.y, "Cliente")
    N.cargar_persona(otro, json.loads(json.dumps(N.guardar_persona(q))))
    assert T.activo(p, otro) and T.minutos(otro) == T.DURACION - 123


def test_truco_solo_para_jugador_y_nucleo_y_no_regala_el_traje(robot):
    p, aliado, _ = escenario(robot)
    l = tienda(p)
    otro = Persona("civil", l.x, l.y, "Cliente")
    p.personas.append(otro)
    _poner(p, T.TRUCO)
    assert not T.activo(p) and not T.activo(p, aliado)
    TS._estrenar(p.j)
    for q in (aliado, otro):
        q.x, q.y = l.x, l.y
        q.hostil = False
        q.dinero = 70
        q.tr_bolsillo = {"dinero": 70}
        assert TS.comprar_npc(p, q, l, q.tr_bolsillo)
    p.sis.ropa_usada._al_tiempo(minutos=T.DURACION)
    assert T.activo(p) and T.activo(p, aliado) and not T.activo(p, otro)
    p.truco_alternar(T.TRUCO)
    p.sis.ropa_usada._al_tiempo(minutos=20)
    assert T.minutos(aliado) == T.minutos(p.j) == T.DURACION - 20


def test_salto_de_reloj_gasta_una_vez_por_persona_incluso_como_conductor_o_pasajero(robot):
    p = _partida(robot, vida_realista=False)
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x + 3, y, 0, None)
    q, r = Persona("civil", x, y, "Pasajero"), Persona("civil", x, y, "Conductora")
    p.personas.append(q)
    v.pasajeros = [q]
    v.conductor = r
    for actor in (q, r, p.j):
        TS._estrenar(actor)
    p.pasar_horas(1)
    for actor in (q, r, p.j):
        assert T.minutos(actor) == T.DURACION - 60
