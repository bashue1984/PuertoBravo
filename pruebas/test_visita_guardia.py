"""Los turnos de Monteferro siguen al mismo guardia al entrar y salir."""
import json

import pygame
import pytest

from juego import combate_interiores as CI, identidad_prision as IP, inventario_npc, menus_charla, nucleo_estado as NE
from juego import seleccion_robo
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_guardias_nucleo import hablar, pedir_salida
from pruebas.test_mensajes_pareja import _casar, _alerta
from pruebas.test_peculio_nucleo import aceptar, anotar
from pruebas.test_poblacion_prision import guardias
from pruebas.test_regreso_monteferro import escapar, visitar


def _iris(robot, *, regalo=False):
    p, l = escapar(robot)
    p.j.semilla = 1
    s = visitar(robot, p, l)
    q = next(g for g in guardias(s) if g.prision_id == "guardia_galeria")
    q.dinero = 1234
    inventario_npc.preparar(p, q)["objetos"] = [{"id": "linterna", "cantidad": 2}]
    pedir_salida(robot, p, s, q)
    if regalo:
        p.j.dinero = 1000000
        hablar(robot, s, q)
        anotar(robot, "Dar dinero en mano", "1000000")
        aceptar(robot)
        assert p.j.dinero == 0 and q.dinero == 1001234
        robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p and IP.expediente(p, q.prision_id)["decision_guardia"] == "se_queda"
    p.reloj = 19 * 60
    return p, q.prision_id


def _llamar(robot, p):
    menus_charla.conocidos(p)
    _elegir(robot, "Llamar a Iris Costa")


def _unica(p, ident):
    q, = [a for a in p.personas if (NE.ficha(p, a) or {}).get("prision_id") == ident]
    assert q.ciclo_vida is NE.ficha(p, q)["vida"] and IP.escolta_voluntaria(p, q)
    assert not IP.disponible(p, ident)
    return q


def test_el_efectivo_se_queda_con_quien_lo_recibe_aunque_no_sea_del_nucleo(robot):
    p, l = escapar(robot)
    s = visitar(robot, p, l)
    q = next(g for g in guardias(s) if g.prision_id == "guardia_galeria")
    assert not NE.miembro(p, q)
    p.j.dinero = 300
    hablar(robot, s, q)
    anotar(robot, "Dar dinero en mano", "300")
    aceptar(robot)
    total = q.dinero
    for _ in range(3):
        robot.tecla(pygame.K_ESCAPE)
    s = visitar(robot, p, l)
    g, = [g for g in guardias(s) if g.prision_id == q.prision_id]
    assert g.dinero == g.tr_bolsillo["dinero"] == total


@pytest.mark.parametrize("recargar", [True, False])
def test_iris_vuelve_a_trabajar_con_su_dinero_y_objetos_tras_guardar(robot, recargar):
    p, ident = _iris(robot)
    _llamar(robot, p)
    _elegir(robot, "Invitar a pasar el rato")
    assert not any(t.startswith("Invitar a pasar el rato") for t in _textos(robot))
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    q = _unica(p, ident)
    assert q.dinero == 1234
    q.dinero += 1000000
    inventario_npc.preparar(p, q)
    if recargar:
        p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
        p = p.app.partida
    q = _unica(p, ident)
    assert q.dinero == 1001234
    p.reloj = 6 * 60
    p.eventos.emitir("tiempo", minutos=1, dt=0.)
    assert q not in p.personas and IP.disponible(p, ident)
    l = p.lugares["mf_prision"]
    p.teletransportar(l.x, l.y)
    s = visitar(robot, p, l)
    g, = [g for g in guardias(s) if g.prision_id == ident]
    assert g.dinero == g.tr_bolsillo["dinero"] == 1001234
    assert g.necesidades_lugar == l.id
    assert g.tr_bolsillo["objetos"] == [{"id": "linterna", "cantidad": 2}]
    assert IP.expediente(p, ident)["decision_guardia"] == "se_queda"


def test_regalo_real_y_fin_de_la_visita_con_la_prision_abierta(robot):
    p, ident = _iris(robot, regalo=True)
    _llamar(robot, p)
    assert any("Proponer la jubilación" in t for t in _textos(robot))
    _elegir(robot, "Invitar a pasar el rato")
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    q = _unica(p, ident)
    assert q.dinero == 1001234
    assert q.dist(*p.pos()) == 0
    p.objetivo = q
    seleccion_robo.anotar(p, q, "tab")
    assert p.persona_para_hablar() is q
    robot.tecla(pygame.K_j)
    assert p.app.pila[-1] is not p, robot.dicho()
    assert any(t.startswith("Pasar tiempo con Iris") for t in _textos(robot)), _textos(robot)
    robot.tecla(pygame.K_ESCAPE)
    l = p.lugares["mf_prision"]
    p.teletransportar(l.x, l.y)
    s = visitar(robot, p, l)
    assert not any(g.prision_id == ident for g in guardias(s))
    p.reloj = 6 * 60
    p.eventos.emitir("tiempo", minutos=1, dt=0.)
    g, = [g for g in guardias(s) if g.prision_id == ident]
    assert g.dinero == g.tr_bolsillo["dinero"] == 1001234
    assert q not in p.personas and IP.disponible(p, ident)


def test_iris_casada_contesta_el_aviso_y_regresa_con_su_vinculo_intacto(robot):
    p, s, iris = _casar(robot)
    ident, pid = iris.prision_id, p.j.pareja
    p.jus_fuga_hecha()
    CI.antes_transicion(p)
    p.sis.infancia.bloquear()
    p.reloj = 19 * 60
    _alerta(p)
    _llamar(robot, p)
    assert not p.j.relaciones[pid].get("aviso_noticias")
    _elegir(robot, "Invitar a pasar el rato")
    q = _unica(p, ident)
    assert q._vida_social_id == pid
    p.reloj = 6 * 60
    p.eventos.emitir("tiempo", minutos=1, dt=0.)
    assert q not in p.personas and IP.disponible(p, ident)
    assert p.persona_social(pid)["lugar"] == "mf_prision"
    assert p.j.pareja == pid and p.hon_estado_pareja() == "casados"


def test_jubilarse_durante_la_visita_mantiene_a_la_misma_guardia(robot):
    p, ident = _iris(robot)
    r = IP.expediente(p, ident)
    _llamar(robot, p)
    assert not any(t.startswith("Proponer la jubilación") for t in _textos(robot))
    _elegir(robot, "Invitar a pasar el rato")
    q = _unica(p, ident)
    r["retiro_cubierto"] = True
    r.setdefault("perfil_guardia", {})["quiere_jubilarse"] = True
    p.app.pila[-1].refrescar(False)
    _elegir(robot, "Proponer la jubilación")
    assert r["jubilado"]
    p.reloj = 6 * 60
    p.eventos.emitir("tiempo", minutos=1, dt=0.)
    assert _unica(p, ident) is q


def test_en_servicio_no_viaja_y_puede_preferir_seguir_trabajando(robot):
    p, ident = _iris(robot)
    p.reloj = 12 * 60
    r = IP.expediente(p, ident)
    r["retiro_cubierto"] = True
    r.setdefault("perfil_guardia", {})["quiere_jubilarse"] = False
    _llamar(robot, p)
    assert not any(t.startswith("Invitar a pasar el rato") for t in _textos(robot))
    _elegir(robot, "Proponer la jubilación")
    assert not r.get("jubilado") and IP.disponible(p, ident)
    assert not any(t.startswith("Proponer la jubilación") for t in _textos(robot))
