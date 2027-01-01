"""El bienestar depende de la entrega real en la cocina compartida."""
import copy

import pygame

from juego import ciclo_vida as C, familia_cuidados as FC, infancia_familia as F
from pruebas.ayudas import elegir
from pruebas.test_cesta_compras import _marcar
from pruebas.test_compras_familiares_automaticas import almacen, programar
from pruebas.test_confianza_infancia import inicio
from pruebas.test_infancia_compras import COMPRAS, abrir, familia, producto
from pruebas.test_infancia_familia_adulta import terminar_familia


def _comprobar(p, valor):
    familia = F._registros(p.sis.infancia)
    assert len(familia) == 3
    assert all(f["bienestar"] == valor for f in familia)
    assert all(f["cuerpo"]["cuidados_personales"]["bienestar"] == valor for f in familia)


def test_la_bolsa_no_cuenta_y_las_entregas_combinadas_suman_sin_repetir(familia, robot):
    p = familia
    producto(p, abrir(p), "pan").accion()
    assert not almacen(p) and all(f["bienestar"] == 50 for f in F._registros(p.sis.infancia))
    menu = abrir(p, COMPRAS[1])
    _marcar(robot, menu, producto(p, menu, "hist_bonbons"), pygame.K_RIGHT)
    _marcar(robot, menu, producto(p, menu, "hist_toffee"), pygame.K_RIGHT, pygame.K_RIGHT)
    robot.tecla(pygame.K_RETURN)
    assert sum(almacen(p).values()) == 5
    _comprobar(p, 55)
    compra = producto(p, abrir(p, COMPRAS[1]), "hist_bonbons")
    compra.varios(2)
    compra.varios(2)
    assert almacen(p)["hist_bonbons"] == 4
    _comprobar(p, 57)
    p.app.pila[-1].familia()
    resumen = p.app.pila[-1].opciones[0].texto
    assert resumen.count("Bienestar: 57%.") == 3
    assert "Bienestar" not in resumen.split(F._registros(p.sis.infancia)[0]["nombre"])[0]
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    _comprobar(robot.p, 57)
    terminar_familia(robot.p)
    _comprobar(robot.p, 57)


def test_entrega_unitaria_en_el_plan_familiar_y_sin_duplicar_tutora(familia):
    p = familia
    s = inicio(p)
    producto(p, abrir(p), "pan").accion()
    assert almacen(p)["pan"] == 1
    _comprobar(p, 51)
    a, b, tutora = F._registros(s)
    s.datos["familia_ids"].append(tutora["id"])
    a["cuerpo"]["muerto"] = True
    b["bienestar"] = 99
    assert F.abastecer(s, 2)
    assert [f["bienestar"] for f in (a, b, tutora)] == [51, 100, 53]


def test_la_cesta_cancelada_o_rechazada_no_premia(familia, robot):
    p = familia
    m = abrir(p, COMPRAS[1])
    elegir(robot, "Comprar todo")
    elegir(robot, "Cancelar")
    p.j.dinero = 0
    producto(p, m, "hist_bonbons").varios(5)
    assert not almacen(p) and all(f["bienestar"] == 50 for f in F._registros(p.sis.infancia))


def test_compra_total_a_credito_y_cuidados_posteriores(familia, robot):
    p = familia
    inicio(p)
    p.j.dinero = 0
    abrir(p, COMPRAS[1])
    elegir(robot, "Comprar todo")
    elegir(robot, "Confirmar compra")
    assert p.hon()["fiado"] > 0 and sum(almacen(p).values()) > 0
    puntos = min(100, 50 + sum(almacen(p).values()))
    _comprobar(p, puntos)
    terminar_familia(p)
    _comprobar(p, puntos)
    madre = F._registros(p.sis.infancia)[0]
    q = next(q for q, f in p._familia_actores.items() if f is madre)
    madre["bienestar"] = 100.
    madre["cuerpo"]["cuidados_personales"]["bienestar"] = 50.
    FC._beneficio(p, q, "alimentar", p.dia)
    assert madre["bienestar"] == FC._progreso(p, q)["bienestar"] == 100


def test_automaticas_hasta_el_cien_luego_guardar_y_recargar(familia, robot):
    p = familia
    avance = programar(p)
    p.j.dinero = 0
    for ident in COMPRAS:
        assert p.sis.infancia_compras.automatica(ident, avance)["ok"]
        _comprobar(p, min(100, 50 + sum(almacen(p).values())))
    _comprobar(p, 100)
    assert F.comer(p.sis.infancia) > 0
    _comprobar(p, 100)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    _comprobar(robot.p, 100)
    assert "cuidados_personales" not in C.cuerpo(robot.p)
