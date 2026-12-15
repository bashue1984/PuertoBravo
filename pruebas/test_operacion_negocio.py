"""Financiación, transformación y origen de las ventas por título."""
import copy

import pygame
import pytest

from juego import menus_imperio as MI, menus_lugar as ML, negocio_legalidad as NL
from juego import mundo_compartido as MC, trucos_mundo as TM
from juego.menus import Menu
from pruebas.test_180_locales import _elegir
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_186_negocios_mas import _mio
from pruebas.test_comercio_local import tienda, pedido, comprar, foto


def cambiar(p, l, modo):
    antes = NL.firma(p, l)
    assert NL.cambiar(p, l, modo, antes)
    assert NL.firma(p, l) == (antes[0], modo, antes[2] + 1)
    assert not NL.cambiar(p, l, modo, antes)


@pytest.mark.parametrize("lid,abrir", [("almacen_contrabando", MI.contrabando),
                                       ("nave_exportacion", MI.exportacion),
                                       ("taller_armas", MI.taller_armas)])
def test_plazos_nativos_sin_entrada_en_local_criminal(robot, lid, abrir):
    p = _partida(robot)
    _poner(p, "negocios_a_plazos")
    l = p.lugares[lid]
    p.j.dinero = p.j.banco = 0
    abrir(p, l)
    m = p.app.pila[-1]
    assert isinstance(m, Menu)
    assert any(o.texto.startswith("Comprar con hipoteca") for o in m.opciones)
    anterior = next(o.accion for o in m.opciones if o.texto.startswith("Comprarlo a plazos"))
    _elegir(robot, "Comprarlo a plazos")
    deuda = TM.deuda_total(p)
    assert deuda >= l.get("precio") and p.j.dinero == p.j.banco == 0
    assert p.imp_tuyo(l) and l.id not in p.j.propiedades
    assert p.imp()["locales"].count(l.id) == 1
    cambiar(p, l, "legal")
    anterior()
    assert TM.deuda_total(p) == deuda
    p.j.dinero = deuda
    TM._plazos(p)
    assert p.j.dinero == 0 and TM.deuda_total(p) == 0
    assert p.imp_tuyo(l) and NL.legalizado(p, l)


def test_oferta_inicial_sigue_al_comprador_y_caduca_al_cambiar_de_cuerpo(robot):
    p = _partida(robot)
    _poner(p, "negocios_a_plazos")
    l = p.lugares["nave_exportacion"]
    p.j.dinero = 100000
    p.j.ciclo_vida.clear()
    MI.exportacion(p, l)
    m = p.app.pila[-1]
    compra = next(o.accion for o in m.opciones if o.texto.startswith("Comprar la nave"))
    plazos = next(o.accion for o in m.opciones if o.texto.startswith("Comprarlo a plazos"))
    cuerpo = p.j.ciclo_vida["jugador"]
    assert cuerpo["id"]
    cuerpo["id"] = "otro-comprador"
    compra()
    plazos()
    assert not p.imp_tuyo(l) and not TM.deuda_total(p) and p.j.dinero == 100000
    robot.tecla(pygame.K_ESCAPE)
    MI.exportacion(p, l)
    _elegir(robot, "Comprar la nave")
    assert p.imp_tuyo(l) and p.j.dinero == 100000 - l.get("precio")


def test_hipoteca_normal_es_del_local_y_no_se_duplica(robot, monkeypatch):
    p = _partida(robot, trucos=False)
    p.j.dinero = 10000000
    l = p.lugares["almacen_contrabando"]
    monkeypatch.setattr(p, "hon_credito_motivo", lambda tipo: "")
    antes = p.j.dinero
    entrada, cuota, n = p.hon_hipoteca_datos(l)
    MI.contrabando(p, l)
    _elegir(robot, "Comprar con hipoteca")
    assert p.imp_tuyo(l) and antes - p.j.dinero == entrada
    assert not p.hon_hipoteca(l)
    assert [(c["lugar"], c["cuota"], c["quedan"]) for c in p.j.creditos] == [(l.id, cuota, n)]


def test_dos_sentidos_desde_el_menu_y_un_solo_pedido_diario(robot):
    p = _partida(robot, trucos=False)
    p.j.dinero = 10000000
    l = p.lugares["almacen_contrabando"]
    assert p.imp_comprar(l)[0]
    p.con()["cajas"], p.con()["valor"] = 3, 600.
    # La primera lectura del menú genera las rutas del día. Inclúyelas en la
    # instantánea para comprobar que ninguna conversión las vuelve a sortear.
    p.con_rutas_hoy()
    antes = copy.deepcopy(p.con())
    MI.contrabando(p, l)
    _elegir(robot, "Gestionar actividad y mercancía")
    _elegir(robot, "Convertir en negocio legítimo")
    assert not p.con_vender(l, 1)[0] and p.con() == antes
    negro, dinero = p.hon()["negro"], p.j.dinero
    _elegir(robot, "Gestionar actividad y mercancía")
    a = NL.articulo(p, l)
    _elegir(robot, "Adquirir y preparar")
    assert p.j.dinero == dinero - a["coste"]
    assert NL.ficha(p, l)["lotes"]["legal"]["modo"] == "legal"
    vender = next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith("Vender "))
    _elegir(robot, "Vender ")
    vender()
    assert p.j.dinero == dinero - a["coste"] + a["venta"]
    assert p.hon()["negro"] == negro
    _elegir(robot, "Convertir en negocio criminal")
    assert p.con() == antes and NL.oferta(p, l) is None
    p.dia += 1
    _elegir(robot, "Gestionar actividad y mercancía")
    _elegir(robot, "Adquirir y preparar")
    _elegir(robot, "Vender ")
    assert p.hon()["negro"] == negro + a["venta"]


def test_negocio_normal_clasifica_solo_su_ingreso_y_conserva_deuda(robot):
    p, l = _mio(robot, "pb_lavado")
    otro = p.lugares["pb_cine"]
    p.j.propiedades.append(otro.id)
    ML._negocio(p, l)
    _elegir(robot, "Gestionar actividad y mercancía")
    _elegir(robot, "Convertir en negocio criminal")
    assert NL.criminal(p, l) and not NL.criminal(p, otro)
    p.j.cobro_negocios = "mano"
    negro, dinero = p.hon()["negro"], p.j.dinero
    NL.repartir(p, {l.id: 400, otro.id: 600})
    assert p.hon()["negro"] == negro + 400 and p.j.dinero == dinero + 1000
    cambiar(p, l, "legal")
    NL.repartir(p, {l.id: 400, otro.id: 600})
    assert p.hon()["negro"] == negro + 400 and p.j.dinero == dinero + 2000


def test_imprenta_legal_gana_sin_redada_ni_dinero_negro(robot, monkeypatch):
    p, l = _mio(robot, "pb_imprenta")
    e = p.sis.negocios_mas.estado(l)
    e["produce"] = True
    p.hon_emp(l)["tapadera"] = True
    cambiar(p, l, "legal")
    assert not p.hon_emp(l)["tapadera"]
    negro, dinero = p.hon()["negro"], p.j.dinero
    monkeypatch.setattr("juego.negocios_mas.random.random", lambda: 0.)
    p.sis.negocios_mas._al_dia(p.dia + 1)
    assert e["produce"] and p.j.dinero > dinero and p.hon()["negro"] == negro


def test_caja_conserva_origen_despues_de_reconversion_y_cobra_una_vez(tienda):
    p, l, c = tienda
    p.j.propiedades.append(l.id)
    caducado = pedido(p, l, c)
    cambiar(p, l, "criminal")
    previa = foto(p)
    assert not comprar(p, l, c, s=caducado)["ok"] and foto(p) == previa
    primera = comprar(p, l, c)
    assert primera["ok"] and primera["procedencia_negocio"]["modo"] == "criminal"
    cambiar(p, l, "legal")
    segunda = comprar(p, l, c)
    assert segunda["ok"] and segunda["procedencia_negocio"]["modo"] == "legal"
    assert [x["procedencia_negocio"]["modo"] for x in p.j.encima] == ["criminal", "legal"]
    negro, dinero = p.hon()["negro"], p.j.dinero
    s = pedido(p, l, c, "caja", "")
    assert c.cobrar(l, solicitud=s)["ok"]
    assert c.cobrar(l, solicitud=s)["ok"]
    assert p.j.dinero == dinero + primera["precio"] + segunda["precio"]
    assert p.hon()["negro"] == negro + primera["precio"] and c.caja(l)["saldo"] == 0


def test_lote_anterior_no_se_reetiqueta_y_persiste_en_el_mundo(robot):
    p, l = _mio(robot, "pb_cine")
    cambiar(p, l, "criminal")
    pedido = NL.oferta(p, l)
    assert NL.tramitar(p, l, pedido)
    venta = NL.oferta(p, l)
    cambiar(p, l, "legal")
    assert not NL.tramitar(p, l, venta) and not NL.oferta(p, l)
    captura = MC.capturar(p.j)
    assert captura["negocios_operacion_datos"] == NL.datos(p)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = p.app.partida
    l = p.lugares[l.id]
    assert NL.legalizado(p, l)
    cambiar(p, l, "criminal")
    assert not NL.tramitar(p, l, venta)
    assert NL.tramitar(p, l, NL.oferta(p, l))
    assert NL.ficha(p, l)["ultima_venta"]["generacion"] == 1


def test_menu_cerrado_y_titulo_perdido_no_convierten(robot):
    p, l = _mio(robot, "pb_cine")
    ML._negocio(p, l)
    _elegir(robot, "Gestionar actividad y mercancía")
    convertir = next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith("Convertir en negocio criminal"))
    robot.tecla(pygame.K_ESCAPE)
    convertir()
    assert not NL.convertido(p, l)
    p.j.propiedades.remove(l.id)
    assert not NL.cambiar(p, l, "criminal", NL.firma(p, l))
