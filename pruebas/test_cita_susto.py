"""Una civil del núcleo puede contestar y ponerse a salvo aunque se haya asustado en la calle."""
import json

import pygame
import pytest

from juego import combate_interiores, foro_183c, menus_charla, menus_juego, necesidades_npc as N, nucleo_estado as NE
from juego.menus import Menu
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_cita_nucleo import _pasajera
from pruebas.test_182_trucos import _poner
from pruebas.test_183_foro_c import _en_su_coche
from pruebas.test_184_epocas import _a_new_calder, _a_puerto_bravo
from pruebas.test_nucleo_leal import miembro, partida, persona


def _llamar(robot):
    robot.tecla(pygame.K_m)
    _elegir(robot, "Núcleo leal")
    _elegir(robot, "Pilar")
    assert "Llamada del núcleo leal con Pilar" in robot.app.pila[-1].titulo, robot.dicho()[-160:]


def _calle(robot):
    p = partida(robot)
    l = p.lugares["casa_padres"]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    m = _pasajera(p)
    m["nombre"] = "Pilar"
    _llamar(robot)
    _elegir(robot, "Pedir una cita en persona")
    assert p.app.pila[-1] is p
    q, = [a for a in p.personas if NE.ficha(p, a) is m]
    assert p.persona_para_hablar() is q
    return p, q, m


def _huida_antigua(q):
    # Una partida anterior podía conservar «huye» aun con la salud entera.
    q.x += 23
    q.estado, q.t_estado = "huye", 10.


@pytest.mark.parametrize("recargar", [False, True])
def test_segunda_llamada_desde_casa_tras_susto_exterior(robot, recargar):
    p, q, m = _calle(robot)
    _huida_antigua(q)
    ident = m["id"]
    if recargar:
        p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
        p = robot.p
        m = NE.miembros(p)[ident]
        q, = [a for a in p.personas if NE.ficha(p, a) is m]
        assert q.estado == "quieto" and q.t_estado == 0
    menus_juego.lugar(p, p.lugares["casa_padres"])
    _elegir(robot, "Combatir dentro del edificio")
    sala = p.app.pila[-1]
    assert isinstance(sala, combate_interiores.Escena)
    _llamar(robot)
    assert q not in sala.visitantes
    _elegir(robot, "Pedir una cita en persona")
    assert p.app.pila[-1] is sala, robot.dicho()[-160:]
    assert q in sala.visitantes and q.estado == "quieto" and q.t_estado == 0
    with sala.contexto():
        assert p.persona_para_hablar() is q
        p.susto_por_tiros(*p.pos())
    robot.tecla(pygame.K_j)
    assert isinstance(p.app.pila[-1], Menu) and "Pilar" in p.app.pila[-1].titulo
    assert [a for a in p.personas if NE.identidad(p, a) == ident] == [q]


def test_el_ruido_no_corta_la_bienvenida_ni_inmuniza_a_los_transeuntes(robot):
    p, q, m = _calle(robot)
    otra = persona(p, nombre="Julia")
    otra.estado = "quieto"
    p.susto_por_tiros(*p.pos())
    assert otra.estado == "huye"
    assert q.estado == "quieto"
    robot.tecla(pygame.K_j)
    assert isinstance(p.app.pila[-1], Menu) and "Pilar" in p.app.pila[-1].titulo
    robot.tecla(pygame.K_ESCAPE)
    q.x += 23
    p.susto_por_tiros(q.x, q.y)
    assert q.estado == "quieto"


def test_no_se_traslada_a_quien_no_puede_acudir(robot):
    p, q, m = _calle(robot)
    q.x += 23
    _llamar(robot)
    menu = robot.app.pila[-1]
    estado = q.x, q.y, q.estado, q.t_estado
    for campo in ("rehen", "dormido", "hostil", "muerto"):
        setattr(q, campo, True)
        _elegir(robot, "Pedir una cita en persona")
        assert robot.app.pila[-1] is menu and (q.x, q.y, q.estado, q.t_estado) == estado
        setattr(q, campo, False)
    m["vida"]["muerto"] = True
    _elegir(robot, "Pedir una cita en persona")
    assert robot.app.pila[-1] is menu and (q.x, q.y, q.estado, q.t_estado) == estado
    assert [a for a in p.personas if NE.ficha(p, a) is m] == [q]


def test_el_herido_se_retira_salvo_con_invencibilidad_compartida(robot):
    p, q, _ = _calle(robot)
    p.cfg["permitir_trucos"] = False
    q.salud = 10.
    p.susto_por_tiros(*p.pos())
    assert q.estado == "huye" and not N.disponible_para_servicio(p, q)
    NE.calmar(p, q)
    assert q.estado == "huye"
    p.cfg["permitir_trucos"] = True
    _poner(p, "invencible")
    p.sis.nucleo.al_cargar()
    p.susto_por_tiros(*p.pos())
    assert q.estado == "quieto" and q.salud == 10.


def test_puede_despedirse_sin_entrar_en_panico(robot):
    p, q, _ = _calle(robot)
    q.estado = "sigue"
    p.decidir_accion_ia(q, "se_va")
    assert q.estado == "quieto" and q.sigue_hasta is None


def test_rellamada_tras_huida_guardada_en_otra_epoca(robot):
    p = partida(robot)
    _a_new_calder(p)
    q = miembro(p, nombre="Carmen")
    ident = NE.identidad(p, q)
    _a_puerto_bravo(p)
    fila, = [f for f in N._estado(p)["mapas"]["new_calder"]
             if f["cuerpo"].get("ciclo_vida", {}).get("id") == ident]
    fila["estado"] = "huye"
    menus_charla.conocidos(p)
    _elegir(robot, "Llamar a Carmen")
    _elegir(robot, "Invitar a Carmen")
    llegada, = [a for a in p.personas if NE.identidad(p, a) == ident]
    assert llegada.estado == "quieto" and fila not in N._estado(p)["mapas"]["new_calder"]


def test_al_unirse_al_nucleo_deja_de_acelerar_por_el_tiroteo(robot):
    p = partida(robot)
    pers, _, _, c, _ = _en_su_coche(robot, p)
    p._t_disparo_delito = p.t
    foro_183c.en_camino(p)
    assert foro_183c.huye(p)
    p.relacion(pers["id"])["afinidad"] = 100
    assert p.sis.nucleo.agregar_social(pers["id"])
    assert not foro_183c.huye(p)
    c.pop("t_tiroteo")
    c.pop("huye_hasta")
    foro_183c.en_camino(p)
    assert not foro_183c.huye(p) and "t_tiroteo" not in c


def test_retirada_medica_durante_la_cita_en_el_interior(robot):
    p, q, _ = _calle(robot)
    menus_juego.lugar(p, p.lugares["casa_padres"])
    _elegir(robot, "Combatir dentro del edificio")
    sala = p.app.pila[-1]
    _llamar(robot)
    _elegir(robot, "Pedir una cita en persona")
    v = p.sis.interiores_fisicos.visitas
    p.cfg["permitir_trucos"] = False
    with sala.contexto():
        q.estado = "huye"
        v.paso(sala, .05)
        assert q.estado == "quieto" and v.rutas[q]["cita"]
        q.salud, q.estado = 10., "huye"
        v.paso(sala, .05)
        assert q.estado == "huye" and not v.rutas[q].get("cita")
