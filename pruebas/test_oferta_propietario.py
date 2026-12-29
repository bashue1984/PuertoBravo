"""Oferta visible, precio confirmado y cambio de titular sin duplicar el pago."""
import pygame
import pytest

from juego import acceso_propietarios as AP, menus_lugar as ML, patrimonio_epocas as PE, sucesion_laboral as SL
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _partida

OFERTA = "Ofrecer comprar el negocio a su titular"


def preparar(robot, tipo="negocio"):
    p = _partida(robot, trucos=False)
    l = next(x for x in p.lugares.values() if x.tipo == tipo and x.mapa == p.mundo.id
             and x.id not in p.j.propiedades and PE.edificio(p, x))
    registro = {"negocio": l.id, "dinero": 97, "titular_negocio": {"vida_id": "titular-1"}}
    p.j.trucos.setdefault("vida", {})["Luz"] = registro
    p.j.dinero = PE.precio(p, l) * 2
    return p, l, registro


@pytest.mark.parametrize("visita", [False, True])
def test_oferta_en_negocio_y_en_telefono(robot, visita):
    p, l, dueño = preparar(robot)
    precio = PE.precio(p, l)
    if visita:
        ML._negocio(p, l)
    else:
        PE.menu_inmueble(p, l)
    padre = p.app.pila[-1]
    assert sum(o.texto == OFERTA for o in padre.opciones) == 1
    elegir(robot, OFERTA)
    assert "Luz" in p.app.pila[-1].titulo and str(precio) in p.app.pila[-1].titulo
    robot.tecla(pygame.K_ESCAPE)
    assert not AP.permite(p, l) and dueño["dinero"] == 97 and p.j.dinero == 2 * precio
    elegir(robot, OFERTA)
    elegir(robot, "No")
    elegir(robot, OFERTA)
    aceptar = next(o.accion for o in p.app.pila[-1].opciones if o.texto == "Sí")
    aceptar()
    aceptar()
    assert p.j.propiedades.count(l.id) == 1 and AP.permite(p, l)
    assert dueño["negocio"] == "" and "titular_negocio" not in dueño
    assert p.j.dinero == precio and dueño["dinero"] == 97 + precio
    assert p.j.empresa[l.id]["antiguo_propietario"]["nombre"] == "Luz"
    if not visita:
        assert p.app.pila[-1] is padre and not any(o.texto == OFERTA for o in padre.opciones)


def test_oferta_sin_fondos_o_titular_distinto_no_cobra(robot):
    p, l, dueño = preparar(robot, "taxi")
    PE.menu_inmueble(p, l)
    p.j.dinero = 0
    elegir(robot, OFERTA)
    elegir(robot, "Sí")
    assert not AP.permite(p, l) and dueño["dinero"] == 97
    p.j.dinero = saldo = 2 * PE.precio(p, l)
    elegir(robot, OFERTA)
    dueño["titular_negocio"]["vida_id"] = "titular-2"
    elegir(robot, "Sí")
    assert p.j.dinero == saldo and not AP.permite(p, l) and dueño["dinero"] == 97


def test_compra_al_jefe_activo_no_le_paga_dos_veces(robot):
    p, l, dueño = preparar(robot)
    dueño.clear()
    jefe = {"id": "jefa", "lugar": l.id, "nombre": "Ada", "dinero": 10}
    p.j.honra.setdefault(SL.CLAVE, {})[l.id] = jefe
    PE.menu_inmueble(p, l)
    elegir(robot, OFERTA)
    precio = PE.precio(p, l)
    elegir(robot, "Sí")
    assert jefe["dinero"] == 10 + precio and jefe["precio_pagado"] == precio
    assert jefe["empleo_temporal"]["nombre"] == "Ada" and AP.permite(p, l)


def test_cesion_voluntaria_no_gasta_dinero_ni_acepta_otro_titular(robot):
    from juego import oferta_propietario as OP
    p, l, dueño = preparar(robot)
    p.j.dinero = 0
    vendedor = OP.titular(p, l)
    dueño["titular_negocio"]["vida_id"] = "otra-identidad"
    assert not OP.ceder(p, l, vendedor) and not AP.permite(p, l)
    vendedor = OP.titular(p, l)
    assert OP.ceder(p, l, vendedor)
    assert not OP.ceder(p, l, vendedor)
    assert p.j.dinero == 0 and dueño["dinero"] == 97 and not dueño["negocio"]
    assert p.j.empresa[l.id]["antiguo_propietario"]["nombre"] == "Luz"
    assert PE.cartera(p)["titulos"][l.id]["empresa"]["encargado"]
    assert p.j.propiedades.count(l.id) == 1


def test_opcion_en_visita_a_una_parada(robot):
    p, parada, dueño = preparar(robot, "taxi")
    p.j.x, p.j.y = parada.x, parada.y
    ML.lugar(p, parada)
    elegir(robot, OFERTA)
    elegir(robot, "Sí")
    assert AP.permite(p, parada) and dueño["dinero"] == 97 + PE.precio(p, parada)


def test_tener_todos_los_negocios_no_excluye_los_sitios_para_quedar(robot):
    from juego import vinculos_encuentros
    p = _partida(robot, trucos=False)
    local = p.lugares["bar_puerto"]
    p.j.propiedades.append(local.id)
    f = dict(nombre="Sol", apellido="Rey", edad=28, genero="m", oficio="Comercial", caracter="amable", confianza=75)
    contacto = vinculos_encuentros.crear_ficha(p, "cliente-sol", f, local.x, local.y)
    assert contacto["lugar"] == local.id


def test_recuperar_negocio_cedido_paga_a_la_persona_y_no_duplica(robot):
    from juego import recuperar_regalo as RR
    p, l, dueño = preparar(robot)
    dueño.clear()
    p.ced()["cedidos"][l.id] = dict(tipo="sueno", pid="lucia", a="Lucía", era="comprado")
    p.j.dinero = saldo = 3 * RR.precio(p, l)
    coste = RR.precio(p, l)
    antes = p.sn("lucia")["ahorro"]
    PE.menu_inmueble(p, l)
    elegir(robot, OFERTA)
    elegir(robot, "Sí")
    assert p.j.propiedades.count(l.id) == 1 and l.id not in p.ced()["cedidos"]
    assert p.j.dinero == saldo - coste and p.sn("lucia")["ahorro"] == antes + coste
    assert p.j.empresa[l.id]["antiguo_propietario"]["nombre"] == "Lucía"


def test_local_publico_y_otro_propietario_con_mismo_nombre(robot):
    p, l, dueño = preparar(robot, "tienda")
    p.j.x, p.j.y = l.x, l.y
    ML.lugar(p, l)
    elegir(robot, OFERTA)
    p.j.trucos["vida"]["Luz"] = dict(dueño)
    saldo = p.j.dinero
    elegir(robot, "Sí")
    assert p.j.dinero == saldo and not AP.permite(p, l)


def test_nuevo_encargado_cobra_una_sola_nomina_tras_vender(robot):
    from juego import propietarios_contratados as PC
    p, l, titular = preparar(robot)
    assert PE.comprar(p, l)
    saldo = titular["dinero"]
    sueldo = PC.sueldo(p, l)
    assert sueldo > 0
    assert PC.abonar(p, l, 1, "unico") == sueldo
    assert PC.abonar(p, l, 1, "unico") == 0
    assert titular["dinero"] == saldo + sueldo
