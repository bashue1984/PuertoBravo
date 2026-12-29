"""Un apuro se desvía a un depósito real, una sola vez y sin gastar tiempo dos veces."""
import copy

import pygame
import pytest

from ayudas import elegir
from juego import bano, i18n, necesidades_npc, servicios_calle as SC
from juego.aspersores import ABONO, HIERBA
from juego.entidades import Persona
from pruebas.test_182_trucos import _poner
from pruebas.test_necesidades_npc import _persona
from pruebas.test_nucleo_regalos import _preparar as nucleo
from pruebas.test_recarga_aspersores import partida, cargas, filas


def mundo(robot, **opciones):
    p = partida(robot, ir_al_bano="realista", **opciones)
    p.j.bano.ganas, p.j.suciedad = 99., 4.
    return p


def vecino(p, arma=HIERBA):
    q = _persona(p)
    q.arma, q.ganas_bano, q.suciedad = arma, 99., 6.
    q.tr_bolsillo.update(municion=1, control_finito=True)
    return q


def test_activa_el_truco_desde_el_movil_y_solo_afecta_al_jugador(robot):
    p = mundo(robot)
    q = vecino(p)
    robot.tecla(pygame.K_m)
    elegir(robot, "Trucos")
    elegir(robot, "Sí, ver los trucos")
    elegir(robot, "Salud, cuerpo y habilidades")
    elegir(robot, "Recarga automática antes de un accidente")
    assert p.truco("bano_recarga_auto") and not p.cfg.v.get("bano_recarga_auto", False)
    p.j.arma = HIERBA
    antes = p.j.dinero, p.reloj, p.j.animo, p.j.puntos_busqueda
    p.sis.bano.bebe(30)
    assert cargas(p) == [0, 1] and p.j.suciedad == 4 and p.j.bano.ganas == 0
    assert antes == (p.j.dinero, p.reloj, p.j.animo, p.j.puntos_busqueda)
    assert p.armas_d[HIERBA]["nombre"] in robot.dicho()
    SC.beber_npc(p, q, 30)
    assert q.tr_bolsillo["municion"] == 1 and q.suciedad == 100


def test_prioriza_el_equipo_elegido_luego_el_mas_vacio_y_se_guarda(robot):
    p = mundo(robot, bano_recarga_auto=True)
    p.cfg["permitir_trucos"] = False
    p.j.arma = HIERBA
    p.j.armas[HIERBA]["cargador"] = 2
    p.sis.bano.pasar(15)
    assert cargas(p) == [0, 3] and p.j.bano.ganas == 0
    p.sis.bano.pasar(15)
    assert cargas(p) == [0, 3] and 0 < p.j.bano.ganas < 10
    p.j.arma = "punos"
    p.j.bano.ganas = 99
    p.sis.bano.pasar(15)
    assert cargas(p) == [1, 3] and p.j.arma == "punos"
    p.j.arma = HIERBA
    tope = p.armas_d[HIERBA]["cargador"]
    p.j.armas[HIERBA]["cargador"] = tope
    p.j.bano.ganas = 99
    p.sis.bano.pasar(15)
    assert cargas(p) == [2, tope] and p.j.suciedad == 4
    robot.app.empezar_partida(p.a_dict())
    assert cargas(robot.app.partida) == [2, tope]


@pytest.mark.parametrize("causa", ["llenos", "sin_equipo", "maquinaria", "infinita", "no", "apagada", "duerme", "sin_apuros"])
def test_sin_recarga_conserva_el_resultado_normal(robot, causa):
    p = mundo(robot, bano_recarga_auto=causa != "apagada")
    if causa == "llenos":
        for ident in (ABONO, HIERBA):
            p.j.armas[ident]["cargador"] = p.armas_d[ident]["cargador"]
    elif causa == "sin_equipo":
        p.j.arma = "punos"
        for ident in (ABONO, HIERBA):
            p.j.armas.pop(ident)
    elif causa == "maquinaria":
        p.cfg["maquinaria_campo"] = "no"
    elif causa == "infinita":
        _poner(p, "municion_infinita")
    elif causa in ("no", "sin_apuros"):
        p.cfg["ir_al_bano"] = causa
    antes = copy.deepcopy(p.j.armas)
    p.sis.bano.pasar(30, durmiendo=causa == "duerme")
    assert p.j.armas == antes
    if causa in ("no", "duerme", "sin_apuros"):
        assert p.j.suciedad == 4 and p.j.bano.ganas > 0
    else:
        assert p.j.suciedad == 100 and p.j.bano.ganas == 0


@pytest.mark.parametrize("ident", [ABONO, HIERBA])
def test_el_vecino_recarga_su_deposito_y_no_el_del_jugador(robot, ident):
    p = mundo(robot, bano_recarga_auto=True)
    _poner(p, "sin_bano", "municion_infinita")
    q = vecino(p, ident)
    SC.avanzar_npc(p, q, 12, False, "")
    assert q.ganas_bano == 0 and q.suciedad == 6 and q.tr_bolsillo["municion"] == 2
    assert cargas(p) == [0, 0]
    guardado = necesidades_npc.guardar_persona(q)
    otro = Persona("civil", *p.pos())
    necesidades_npc.cargar_persona(otro, guardado)
    assert otro.tr_bolsillo["municion"] == 2
    q.ganas_bano = 99
    q.tr_bolsillo["municion"] = p.armas_d[ident]["cargador"]
    SC.beber_npc(p, q, 40)
    assert q.suciedad == 100 and q.tr_bolsillo["municion"] == p.armas_d[ident]["cargador"]


def test_sin_deposito_real_el_vecino_no_recibe_equipo(robot):
    p = mundo(robot, bano_recarga_auto=True)
    for q in (vecino(p, "punos"), vecino(p, None), vecino(p, ABONO)):
        if q.arma == ABONO:
            del q.tr_bolsillo
        antes = copy.deepcopy(getattr(q, "tr_bolsillo", None))
        SC.beber_npc(p, q, 30)
        assert q.suciedad == 100 and getattr(q, "tr_bolsillo", None) == antes


def test_el_nucleo_comparte_el_truco_con_su_propio_equipo(robot):
    p, q = nucleo(robot)
    p.cfg["vida_realista"], p.cfg["ir_al_bano"] = True, "realista"
    _poner(p, "bano_recarga_auto")
    q.arma, q.ganas_bano = ABONO, 99
    SC.beber_npc(p, q, 30)
    assert q.ganas_bano == 0 and q.tr_bolsillo["municion"] == 1 and q.suciedad < 100


def test_recarga_manual_desde_el_inventario_y_el_destino_marcado(robot):
    p = mundo(robot, bano_recarga_auto=True)
    _poner(p, "teletransporte_u")
    p.j.bano.ganas = 75
    robot.tecla(pygame.K_i)
    elegir(robot, "Baños")
    elegir(robot, "Marcar baño portátil")
    robot.tecla(pygame.K_BACKQUOTE)
    robot.tecla(pygame.K_i)
    elegir(robot, "Baños")
    assert len(filas(p)) == 2
    otra = filas(p)[0].accion
    elegir(robot, "Recargar Pulverizador")
    assert cargas(p) == [0, 1] and p.j.bano.ganas == 0 and p.j.stats["banos"] == 1
    otra()
    assert cargas(p) == [0, 1] and not filas(p)


def test_cabina_retira_las_opciones_si_desaparece_del_mapa(robot):
    p = mundo(robot)
    l = SC.cerca(p)
    p.j.x, p.j.y = l.x, l.y
    robot.tecla(pygame.K_i)
    elegir(robot, "Baños")
    usar, recargar = p.app.pila[-1].opciones[:2]
    assert recargar in filas(p)
    p.mundo.lugares.pop(l.id)
    try:
        recargar.accion()
        usar.accion()
        assert cargas(p) == [0, 0] and p.j.bano.ganas == 99
    finally:
        p.mundo.lugares[l.id] = l


def test_f1_antes_del_umbral_explica_la_recarga_en_ingles(robot, monkeypatch):
    anterior = i18n.actual()
    try:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
        assert i18n.cargar("en") == "en"
        p = mundo(robot)
        p.j.bano.ganas = 5
        robot.tecla(pygame.K_i)
        m = p.app.pila[-1]
        m.i = next(i for i, o in enumerate(m.opciones) if o.texto == "Toilets")
        robot.tecla(pygame.K_F1)
        ayuda = robot.dicho().lower()
        assert str(bano.AJ.entero("muestra")) in ayuda and "refill" in ayuda and "cooperative" in ayuda
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", anterior)
        assert i18n.cargar(anterior) == anterior
