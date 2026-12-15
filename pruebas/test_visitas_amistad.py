"""El tiempo compartido es voluntario. No hay encargo, pago ni premio."""
import pygame
import pytest

from juego import ciclo_vida as C, visitas_amistad as VA, prision_prologo as PP
from pruebas.test_infancia_integracion import nueva, elegir
from pruebas.test_amistad_infancia import adulto_en_prision, salir, fila, al_bar


def conocer(robot):
    p = nueva(robot)
    assert not VA.opciones(p)
    C.cuerpo(p)["edad_dias"] = 17 * C.ANIO
    p.reloj = 12 * 60
    assert p.sis.infancia.realizar("amistad")["ok"]
    assert VA.opciones(p)
    return p


@pytest.mark.parametrize("opcion", ["Invitar a ", "Pasar la noche en casa de "])
def test_elegir_la_casa_en_la_infancia(robot, opcion):
    p = conocer(robot)
    d = p.j.infancia.datos
    saldo = p.j.dinero, d["vales"], p.pos()
    antes = p.reloj
    amistad = d["amistad"]
    p.j.sueno = 15
    assert any(o.texto.startswith("Noche en casa con ") for o in p.app.pila[-1].elecciones())
    VA.opciones(p)[0].accion()
    menu = p.app.pila[-1]
    accion = next(o.accion for o in menu.opciones if o.texto.startswith(opcion))
    elegir(p.app, opcion)
    accion()
    assert p.reloj == pytest.approx(antes + 480)
    assert d["amistad"] == amistad + 1 and p.j.sueno == 0
    assert saldo == (p.j.dinero, d["vales"], p.pos())


def test_cancelar_o_perder_el_contacto_no_adelanta_el_reloj(robot):
    p = conocer(robot)
    antes = p.reloj
    VA.opciones(p)[0].accion()
    accion = p.app.pila[-1].opciones[0].accion
    robot.tecla(pygame.K_ESCAPE)
    accion()
    assert p.reloj == antes
    VA.opciones(p)[0].accion()
    fila(p)["cuerpo"]["muerto"] = True
    p.app.pila[-1].opciones[0].accion()
    assert not VA.opciones(p) and p.reloj == antes


def test_noche_incompleta_no_cuenta(robot, monkeypatch):
    p = conocer(robot)
    d = p.j.infancia.datos
    antes = d["amistad"]
    monkeypatch.setattr(p.sis.infancia, "_avanzar_reloj", lambda minutos: 479)
    VA.opciones(p)[0].accion()
    p.app.pila[-1].opciones[0].accion()
    assert d["amistad"] == antes


@pytest.mark.parametrize("visita", [False, True])
def test_despues_de_prision_desde_el_telefono(robot, visita):
    p = adulto_en_prision(robot, 40)
    assert not VA.opciones(p)
    salir(robot, p)
    al_bar(p)
    p.reloj = 12 * 60
    if "casa_abuela" not in p.j.propiedades:
        p.j.propiedades.append("casa_abuela")
    pid = p.j.infancia.datos["amistad_persona"]["id"]
    r = p.j.relaciones[pid]
    antes = r["afinidad"]
    sitio = p.pos()
    robot.tecla(pygame.K_m)
    elegir(p.app, "Noche en casa con ")
    elegir(p.app, "Pasar la noche en casa de " if visita else "Invitar a ")
    assert p.reloj == pytest.approx(20 * 60)
    assert r["amistad"] == antes + 1 and p.pos() == sitio
    p.j.estrellas = 1
    assert not VA.opciones(p)


def test_de_la_visita_a_la_reunion_y_la_eleccion_final(robot):
    p = conocer(robot)
    d = p.j.infancia.datos
    f = fila(p)
    d["amistad"] = f["afecto"] = 99
    VA.opciones(p)[0].accion()
    elegir(p.app, "Invitar a ")
    assert d["amistad"] == f["afecto"] == 100
    p.dia += 365
    C.dia(p)
    p.sis.infancia._actualizar_etapa()
    assert PP.ingresar(p.sis.infancia)
    robot.tecla(pygame.K_ESCAPE)
    p.sis.infancia.bloquear()
    q = salir(robot, p)
    pid = d["amistad_persona"]["id"]
    assert p.j.relaciones[pid]["afinidad"] == 100
    assert q.ciclo_vida is f["cuerpo"]
    assert p.sis.nucleo.ultima_decision(f["cuerpo"], f, q)
    assert f["cuerpo"]["ultima_decision"] == "acepta"
