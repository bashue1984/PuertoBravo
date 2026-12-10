"""Propiedad, obras, desmontaje definitivo y componentes en la partida real."""
import copy

import pygame
import pytest

from juego import rehabilitacion as R
from juego.menus import Menu
from pruebas.test_182_trucos import _partida


def _fabrica(robot, restaurada=True):
    p = _partida(robot, trucos=False, sin_policia=True)
    l = p.lugares["fabrica"]
    p.teletransportar(l.x, l.y)
    p.j.dinero = 500000
    assert R.comprar(p, l)
    if restaurada:
        assert R.restaurar(p, l)
    return p, l


def test_compra_obras_cobro_y_guardado_sin_cambiar_mapa_compartido(robot):
    p, l = _fabrica(robot, False)
    datos = copy.deepcopy(l.d)
    f = R.ficha(l)
    assert p.j.dinero == 500000 - f["precio"]
    assert not R.comprar(p, l) and p.j.propiedades.count(l.id) == 1
    assert p.ingreso_negocio(l) == 0 and l not in p.negocios_tuyos()
    antes = p.reloj
    assert R.restaurar(p, l)
    assert p.reloj == pytest.approx((antes + f["horas"] * 60) % 1440)
    assert p.j.dinero == 500000 - f["precio"] - f["obras"]
    assert not R.restaurar(p, l) and l in p.negocios_tuyos()
    assert p.ingreso_negocio(l) > 0 and p.hon_mejora_coste(l, {"coste": 10}) == f["precio"] // 10
    dinero, ingreso = p.j.dinero, p.ingreso_negocio(l)
    p._cobrar_negocios()
    assert p.j.dinero >= dinero + ingreso
    p.j.objetos[R.COMPONENTES] = 17
    guardado = copy.deepcopy(p.a_dict())
    assert guardado["jugador"]["rehabilitaciones"][l.id]["restaurado"] is True
    p.j.rehabilitaciones = {}
    p.j.objetos[R.COMPONENTES] = 0
    p.cargar_dict(guardado)
    assert R.restaurado(p, l) and p.j.objetos[R.COMPONENTES] == 17
    assert l.d == datos


def test_no_se_compra_ni_restaura_sin_dinero_o_desde_otro_lugar(robot):
    p = _partida(robot, trucos=False)
    l = p.lugares["fabrica"]
    p.j.dinero = 999999
    p.teletransportar(l.x + 150, l.y + 150)
    assert not R.comprar(p, l) and l.id not in p.j.propiedades
    p.teletransportar(l.x, l.y)
    p.j.dinero = 0
    assert not R.comprar(p, l)
    p.j.dinero = R.ficha(l)["precio"]
    assert R.comprar(p, l) and p.j.dinero == 0
    assert not R.restaurar(p, l) and not R.restaurado(p, l)


@pytest.mark.parametrize("modelo", ["sedan", "taxi", "lancha", "avioneta", "ferro_tranvia"])
def test_desmontaje_real_de_cada_clase_una_sola_vez_y_no_vuelve_guardado(robot, modelo):
    p, l = _fabrica(robot)
    p.cfg["vuelo_real"] = True
    p.app.vuelo_en_pruebas = True
    v = p.crear_vehiculo(modelo, l.x, l.y, 0, None)
    p.hacer_mio(v, callar=True)
    p._subir(v, False, callar=True)
    v.vel = 0
    if hasattr(v, "alt"):
        v.alt = 0
    p.trabajo = None
    antes = R.rendimiento(v)
    dinero = p.j.dinero
    assert R.reciclar(p, l, v) == antes
    assert p.j.veh is None and v not in p.vehiculos and v.muerto
    assert p.j.objetos[R.COMPONENTES] == antes and p.j.dinero == dinero
    assert R.reciclar(p, l, v) == 0 and p.j.objetos[R.COMPONENTES] == antes
    d = p.a_dict()
    assert "veh" not in d and d["jugador"]["objetos"][R.COMPONENTES] == antes
    assert all(x.get("modelo") != modelo for x in d.get("mis_vehiculos", []))


def test_confirmacion_no_entrega_y_confirmacion_vieja_no_sustituye_vehiculo(robot):
    p, l = _fabrica(robot)
    v = p.crear_vehiculo("sedan", l.x, l.y, 0, None)
    p._subir(v, False, callar=True)
    R.confirmar_reciclaje(p, l, v)
    assert isinstance(p.app.pila[-1], Menu)
    robot.tecla(pygame.K_RETURN)  # No, opción inicial.
    assert p.j.veh is v and v in p.vehiculos and not p.j.objetos.get(R.COMPONENTES)
    R.confirmar_reciclaje(p, l, v)
    m = p.app.pila[-1]
    p.salir_vehiculo(forzado=True)
    otro = p.crear_vehiculo("taxi", l.x, l.y, 0, None)
    p._subir(otro, False, callar=True)
    m.opciones[1].accion()
    assert p.j.veh is otro and v in p.vehiculos and otro in p.vehiculos
    assert not p.j.objetos.get(R.COMPONENTES)


def test_pasajeros_encargos_movimiento_y_altura_impiden_desmontaje(robot):
    from juego.entidades import Persona
    p, l = _fabrica(robot)
    v = p.crear_vehiculo("sedan", l.x, l.y, 0, None)
    p._subir(v, False, callar=True)
    v.vel = 10
    assert R.reciclar(p, l, v) == 0
    v.vel = 0
    v.alt = 20
    assert R.reciclar(p, l, v) == 0
    v.alt = 0
    v.tag = "mision"
    assert R.reciclar(p, l, v) == 0
    v.tag = None
    q = Persona("civil", v.x, v.y)
    q.veh = v
    p.personas.append(q)
    assert R.reciclar(p, l, v) == 0
    assert not p.j.objetos.get(R.COMPONENTES) and v in p.vehiculos


def test_edificio_y_componentes_visibles_por_menus_reales(robot):
    from juego import inventario, menus_juego
    p = _partida(robot, trucos=False)
    l = p.lugares["fabrica"]
    p.teletransportar(l.x, l.y)
    p.j.dinero = 500000
    menus_juego.lugar(p, l, ampliar_sin_menu=True)
    m = p.app.pila[-1]
    assert isinstance(m, Menu)
    opcion = next(o for o in m.opciones if "comprar, restaurar" in o.texto)
    assert opcion.ayuda
    opcion.accion()
    next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Comprar el edificio")).accion()
    assert l.id in p.j.propiedades and not R.restaurado(p, l)
    next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Restaurar y abrir")).accion()
    assert R.restaurado(p, l)
    assert any("Negocio restaurado" in o.texto for o in p.app.pila[-1].opciones)
    p.j.objetos[R.COMPONENTES] = 3
    inventario.herramientas(p)
    o = next(o for o in p.app.pila[-1].opciones if "Componentes de vehículos" in o.texto)
    assert o.accion is not None and "3" in o.texto


def test_estado_antiguo_no_concede_negocio_y_online_no_lo_modifica(robot):
    p = _partida(robot, trucos=False)
    l = p.lugares["fabrica"]
    p.teletransportar(l.x, l.y)
    d = p.a_dict()
    d["jugador"].pop("rehabilitaciones", None)
    p.j.rehabilitaciones = {l.id: {"restaurado": True}}
    p.cargar_dict(d)
    assert not R.restaurado(p, l) and p.j.rehabilitaciones == {}
    p.j.dinero = 999999
    p.en_servidor = True
    assert not R.comprar(p, l) and l.id not in p.j.propiedades


def test_componentes_del_desmontaje_reparan_otro_vehiculo_desde_inventario(robot):
    from juego import inventario
    p, l = _fabrica(robot)
    donante = p.crear_vehiculo("sedan", l.x, l.y, 0, None)
    p._subir(donante, False, callar=True)
    recuperados = R.reciclar(p, l, donante)
    assert recuperados >= 5
    receptor = p.crear_vehiculo("taxi", l.x, l.y, 0, None)
    receptor.salud = receptor.salud_max / 2
    receptor.litros = 4
    p._subir(receptor, False, callar=True)
    inventario.herramientas(p)
    next(o for o in p.app.pila[-1].opciones if "Componentes de vehículos" in o.texto).accion()
    p.app.pila[-1].opciones[0].accion()
    assert receptor.salud == receptor.salud_max and receptor.litros == 4
    assert p.j.objetos[R.COMPONENTES] == recuperados - 5
    p.app.pila[-1].opciones[0].accion()
    assert p.j.objetos[R.COMPONENTES] == recuperados - 5


def test_barco_propio_zarpado_y_desmontado_no_vuelve_por_remolque_o_guardado(robot):
    from juego import menus_lugares
    p, l = _fabrica(robot)
    embarcadero = p.lugares["emb_puerto"]
    ficha = {"modelo": "lancha", "nombre": "Barco para desmontar", "salud": 100, "en": embarcadero.id}
    p.j.barcos.append(dict(ficha))
    b = p.j.barcos.pop()
    menus_lugares._zarpar(p, embarcadero, b["modelo"], b["salud"], b["nombre"], b)
    v = p.j.veh
    assert v is not None and p.j.barco_actual
    p.cambiar_mapa(l.mapa, l.x, l.y)
    assert R.reciclar(p, l, v) > 0
    assert p.j.barco_actual is None and p.remolcar_barco(l.mapa, comprobar=False) == ""
    d = p.a_dict()
    p.cargar_dict(d)
    assert p.j.barco_actual is None and p.j.barcos == []
    assert p.remolcar_barco(l.mapa, comprobar=False) == ""


def test_prestamo_npc_no_se_desmonta_y_sueldo_del_negocio_usa_ingreso_restaurado(robot):
    from juego import menus_honrado
    from juego.honrado import AJ
    p, l = _fabrica(robot)
    v = p.crear_vehiculo("sedan", l.x, l.y, 0, None)
    p._subir(v, False, callar=True)
    v._rv_propietario = False
    assert R.reciclar(p, l, v) == 0 and v in p.vehiculos
    opciones = menus_honrado.opciones_negocio(p, l, lambda: None)
    encargado = next(o for o in opciones if o.texto.startswith("Encargado:"))
    sueldo = int(R.ficha(l)["ingresos"] * AJ("encargado_sueldo") / 100)
    assert sueldo > 0 and str(sueldo) in encargado.texto


@pytest.mark.parametrize("restaurada,propia,local,admitida", [
    (False, True, True, False),
    (True, False, True, False),
    (True, True, False, False),
    (True, True, True, True),
])
def test_restauracion_integra_barrio_plantilla_y_menu_solo_si_es_negocio_local(
        robot, monkeypatch, restaurada, propia, local, admitida):
    from juego import negocios_vida
    p, l = _fabrica(robot, restaurada)
    p.cfg["negocios_vida"] = True
    p.j.territorios.clear()
    otros = [next(q for q in p.lugares.values() if q.tipo == tipo and R.ficha(q) is None)
             for tipo in ("casa", "monumento")]
    p.j.propiedades = ([l.id] if propia else []) + [q.id for q in otros]
    datos = {q.id: copy.deepcopy(q.d) for q in [l] + otros}
    if not local:
        monkeypatch.setattr(R, "local", lambda partida: False)
    barrio = p.sis.apagones._barrio_de(l)
    assert p.sis.negocios.nivel_barrio(barrio)[1] == (1.0 if admitida else 0.95)
    assert bool(p.sis.negocios.opciones_lugar(l)) is admitida
    for q in otros:
        assert not p.sis.negocios.opciones_lugar(q)
    empleados = []
    for q in [l] + otros:
        p.hon_emp(q)["emp"] = 1
        empleado = p.sis.negocios.plantilla(q)[0]
        empleado["animo"] = 70
        empleados.append(empleado)
    monkeypatch.setattr(negocios_vida.random, "random", lambda: 0.0)
    p.sis.negocios._al_dia(p.dia + 1)
    assert empleados[0]["animo"] == (68 if admitida else 70)
    assert p.j.negocios_vida.faltan == ({l.id: 1} if admitida else {})
    assert [e["animo"] for e in empleados[1:]] == [70, 70]
    assert {q.id: q.d for q in [l] + otros} == datos


def test_fabrica_en_barrio_humilde_cobra_570_sin_sueldos_ni_impuesto_vencido(robot, monkeypatch):
    p, l = _fabrica(robot)
    p.cfg["negocios_vida"] = True
    p.cfg["negocios_mundo"] = False
    p.cfg["apagones"] = False
    p.cfg["averias_locales"] = False
    p.j.propiedades = [l.id]
    p.j.cobro_negocios = "mano"
    barrio = p.sis.apagones._barrio_de(l)
    p.j.territorios = [barrio]
    p.rec_barrio(barrio)["lealtad"] = 30.0
    # El tributo territorial es otra fuente de ingresos, fuera de esta cuenta.
    monkeypatch.setattr(p, "prot_tributo", lambda bid: 0)
    h = p.hon()
    assert h["cobro"] > p.dia and h["embargo"] == 0
    assert p.ingreso_negocio(l, detalle=True) == (600, 0)
    assert p.sis.negocios.nivel_barrio(barrio)[1] == 0.95  # 30 de lealtad + 8 del negocio.
    assert p.sis.negocios.factor(l) == 0.95
    assert p.sis.apagones.factor_negocio(l) == 1.0
    assert p.sis.desgaste.factor_negocio(l) == 1.0
    dinero, banco, caja = p.j.dinero, p.j.banco, h["caja"]
    impuestos = p.j.stats.get("impuestos_pagados", 0)
    ingresos = p.j.stats["dinero_ganado"]
    cobros = []
    repartir = p.repartir_ingresos_negocios

    def registrar(total):
        cobros.append(total)
        repartir(total)

    monkeypatch.setattr(p, "repartir_ingresos_negocios", registrar)
    p._cobrar_negocios()
    assert cobros == [570]  # Base 600, ajuste del barrio -30, sueldos 0, impuesto vencido 0.
    assert p.j.dinero - dinero == 570
    assert p.j.banco == banco
    assert h["caja"] - caja == 570
    assert p.j.stats["dinero_ganado"] - ingresos == 570
    assert p.j.stats.get("impuestos_pagados", 0) - impuestos == 0
