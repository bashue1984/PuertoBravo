"""El mercader, las ventas y los incendios comparten inventario entre mapas."""
import json

import pygame

from juego import carga_epocas, ciclo_vida as C, estado_redes as ER, fuego_silvestre as FS
from juego import inventario, materiales_inventario as MI, menus_adultos as MA
from pruebas.ayudas import al_juego, elegir
from pruebas.test_184_epocas import _a_new_calder, _a_puerto_bravo
from pruebas.test_adultos import _activar
from pruebas.test_bienestar_salud import preparar, poner_lugar


def partida(robot):
    _activar(robot)
    p = preparar(robot)
    p.teletransportar(*ER.punto(p, "selva"))
    return p


def _accion(p, prefijo):
    return next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith(prefijo))


def test_ventas_finitas_sin_incendios_y_sin_repetir_cobro(robot):
    p = partida(robot)
    j = p.j
    p.cfg["fenomenos_locales"] = False
    assert not FS.habilitado(p)
    productos = p.sis.silvicultura.st().productos
    productos["aguarras"] = 1
    j.objetos["bidon"] = 1
    j.sustancias.update(alcohol=2, pastillas=3)
    assert set(MI.inventario(p)) == {"bidon", "alcohol", "aguarras"}
    inventario.abrir(p)
    elegir(robot, "Sustancias")
    assert _accion(p, "Vender Alcohol")
    elegir(robot, "Desechar una unidad de Alcohol")
    assert not any(o.texto.startswith(("Tirar", "Combinar")) for o in p.app.pila[-1].opciones)
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Vender Pastillas")
    vender = _accion(p, "Vender 3 por")
    robot.tecla(pygame.K_ESCAPE)
    vender()
    assert j.dinero == 500 and j.sustancias["pastillas"] == 3
    for k, (nombre, bolsa) in MI.inventario(p, todas=True).items():
        cantidad, precio, dinero = bolsa[k], MI._oferta(p, k), j.dinero
        assert precio > 0
        if k == "pastillas":
            assert precio < min(MI._precios(p, k))
        elegir(robot, "Vender " + nombre)
        aceptar = _accion(p, f"Vender {cantidad} por")
        bolsa[k] -= 1
        aceptar()
        assert bolsa[k] == cantidad - 1 and j.dinero == dinero
        bolsa[k] += 1
        aceptar()
        aceptar()
        assert bolsa[k] == 0 and j.dinero == dinero + cantidad * precio
    assert not MI.inventario(p, todas=True) and not j.efectos and not p.vc_fuegos
    assert j.stats["vendido"] == j.dinero - 500


def test_combinar_cancelar_revalidar_y_solo_consumir_al_prender(robot, monkeypatch):
    p = partida(robot)
    j = p.j
    j.objetos["bidon"] = 1
    j.sustancias["alcohol"] = 2
    MA.menu_sustancias(p)
    for confirmar in (False, True):
        elegir(robot, "Desechar una unidad de Alcohol")
        elegir(robot, "Combinar y prender")
        assert any(o.texto.startswith("Alcohol") and "Marcado" in o.texto for o in p.app.pila[-1].opciones)
        elegir(robot, "Bidón de gasolina")
        accion = _accion(p, "Confirmar fuego combinado")
        if not confirmar:
            robot.tecla(pygame.K_ESCAPE)
            accion()
            assert j.objetos["bidon"] == 1 and j.sustancias["alcohol"] == 2 and not p.vc_fuegos
            continue
        p.cfg["pacifismo"] = True
        accion()
        assert j.objetos["bidon"] == 1 and j.sustancias["alcohol"] == 2 and not p.vc_fuegos
        p.cfg["pacifismo"] = False
        with monkeypatch.context() as m:
            m.setattr(FS, "colilla", lambda *a: False)
            accion()
            assert j.objetos["bidon"] == 1 and j.sustancias["alcohol"] == 2
        accion()
        accion()
    assert not j.objetos["bidon"] and j.sustancias["alcohol"] == 1
    assert [f["intensidad"] for f in p.vc_fuegos] == [3] and not j.efectos


def test_mercader_viaja_con_la_mochila_y_respeta_edad_y_saldo(robot):
    p = partida(robot)
    j = p.j
    l = poner_lugar(p, "proveedor")
    MA.proveedor(p, l)
    assert all(_accion(p, p.sustancia(k)["nombre"]) for k in MI.VIAJERAS)
    al_juego(robot)
    MA.menu_sustancias(p)
    comprar = _accion(p, "Comprar Lágrima del Oráculo")
    j.dinero = 0
    comprar()
    assert not j.sustancias.get("lagrima_oraculo")
    j.dinero = 500
    cuerpo = C.cuerpo(p)
    cuerpo["edad_dias"] = 17 * C.ANIO
    comprar()
    assert not MI.opciones_mercader(p, lambda: None) and j.dinero == 500
    cuerpo["edad_dias"] = 29 * C.ANIO
    comprar()
    assert j.sustancias["lagrima_oraculo"] == 1 and j.dinero < 500
    dinero = j.dinero
    al_juego(robot)
    assert carga_epocas.guardar(p, "sustancia", "lagrima_oraculo")
    assert not carga_epocas.guardar(p, "sustancia", "lagrima_oraculo")
    _a_new_calder(p)
    al_juego(robot)
    assert C.cuerpo(p) is not cuerpo
    j.dinero = 500
    comprar()
    assert j.dinero == 500 and j.sustancias["lagrima_oraculo"] == 1
    MA.menu_sustancias(p)
    assert _accion(p, "Vender Lágrima del Oráculo") and _accion(p, "Desechar una unidad de Lágrima del Oráculo")
    elegir(robot, "Comprar Eco de Aurora")
    assert j.sustancias["eco_aurora"] == 1 and j.dinero < 500 and not j.efectos
    al_juego(robot)
    for k in MI.VIAJERAS:
        assert carga_epocas.guardar(p, "sustancia", k)
    _a_puerto_bravo(p)
    al_juego(robot)
    assert j.dinero == dinero and not carga_epocas.consultar(p)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    al_juego(robot)
    assert set(MI.inventario(p)) == set(MI.VIAJERAS)
    MA.menu_sustancias(p)
    elegir(robot, "Tomar eco de aurora")
    assert p.j.efectos[-1]["id"] == "eco_aurora" and not p.j.sustancias["eco_aurora"]
    assert p.j.sustancias["lagrima_oraculo"] == 1


def test_capitulo_tiene_permiso_y_resolucion_propios(robot):
    p = partida(robot)
    p.cfg["fenomenos_locales"] = False
    p.j.sustancias["lagrima_oraculo"] = 1
    p.j.objetos["bidon"] = 1
    assert all(o.texto.startswith("Vender") for o in MI.opciones_sustancias(p, lambda: None, solo_venta=True))
    permitido, eventos = True, []

    def resolver(marcas):
        eventos.append(marcas)
        for k in marcas:
            MI.inventario(p)[k][1][k] -= 1
        return True

    MI.abrir(p, "lagrima_oraculo", permiso=lambda: permitido, resolver=resolver)
    elegir(robot, "Bidón")
    prender = _accion(p, "Confirmar fuego combinado")
    permitido = False
    prender()
    assert not eventos
    permitido = True
    prender()
    prender()
    assert eventos == [{"lagrima_oraculo", "bidon"}]
    assert not MI.inventario(p) and not p.vc_fuegos
