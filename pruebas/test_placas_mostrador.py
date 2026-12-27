"""Solo el dueño del lote encontrado recibe confianza, una vez por placa real."""
import json

import pygame
import pytest

from juego import botin_caidos, control_actor, menus_lugar, placas_recuperadas as PR
from juego import suplantacion as S
from juego.entidades import Objeto, Persona
from pruebas.test_conducta_placas import caso, agente
from pruebas.test_posesion_controles import _preparar, _pulsar


def comisaria(p):
    return next(l for l in p.mundo.lugares.values() if l.tipo == "comisaria")


def entrar(p):
    l = comisaria(p)
    p.j.x, p.j.y = l.x, l.y
    menus_lugar.lugar(p, l)
    m = p.app.pila[-1]
    ops = [o for o in m.opciones if "Dejar las placas encontradas" in o.texto]
    assert len(ops) == 1 and ops[0].ayuda
    return m, ops[0]


def placa(p, q, culpa=False):
    o = Objeto(S.TIPO_PLACA, "Placa", q.x, q.y)
    o.tag = {"agente": "Agente", "g": "m", "culpa": culpa}
    p.objetos.append(o)
    return o


def test_mostrador_y_agente_comparten_confianza_y_no_recompensan_dos_veces(robot, monkeypatch):
    p, pl = caso(robot, 2)
    p.j.ciudadania = 20
    p.cfg["pacifismo"] = True
    q = agente(p)
    m, op = entrar(p)
    oidos = []
    monkeypatch.setattr(p, "decir", lambda t, *a, **kw: oidos.append(t))
    assert op.accion() and not op.accion() and p.app.pila[-1] is m
    assert not p.sup_tiene_placa() and not PR.entregar(p, q, pl)
    assert p.j.stats["placas_devueltas"] == p.j.stats["confianza_policia"] == 2
    assert p.j.ciudadania == 22 and not p.j.estrellas and not p.sup_caza_activa()
    assert "Confianza de la policía: 2 de 100." in oidos[-1]
    assert len([o for o in m.opciones if "Confianza de la policía:" in o.texto]) == 1
    assert not any("Dejar las placas encontradas" in o.texto for o in m.opciones)
    p.app.cerrar(m)
    p.salir_interior(silencio=True)
    q.x, q.y = p.pos()
    o = placa(p, q)
    p.recoger(o)
    p.recoger(o)
    assert p.sup()["placa"]["cantidad"] == 1
    PR.solicitar(p, q, p.sup()["placa"])
    p.app.pila[-1].opciones[0].accion()
    assert p.j.stats["placas_devueltas"] == p.j.stats["confianza_policia"] == 3
    assert p.j.ciudadania == 23 and not p.sup_tiene_placa()
    datos = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(datos)
    assert p.app.partida.j.stats["confianza_policia"] == 3
    assert not p.app.partida.sup_tiene_placa()


def test_puede_aplazar_y_no_gana_mas_de_cien(robot):
    p, pl = caso(robot, 3)
    p.j.stats["confianza_policia"] = 99
    antes = p.j.ciudadania = 20
    PR.solicitar(p, agente(p), pl)
    p.app.pila[-1].opciones[1].accion()
    m, op = entrar(p)
    assert op.accion()
    assert p.j.stats["confianza_policia"] == 100 and p.j.ciudadania == antes + 1
    assert p.j.stats["placas_devueltas"] == 3


def test_sigilo_evita_solicitud_automatica_y_permite_entrega_voluntaria(robot):
    p, pl = caso(robot)
    p.j.equipo_especial = {"traje_sigilo": {"puesto": True, "minutos": 10}}
    p._sup_placa(10.)
    assert not PR.preparando(p, pl) and not p.personas
    q = agente(p)
    assert not PR.agente(p, q, .1)
    assert p.sup_intro()
    p.app.pila[-1].opciones[0].accion()
    assert not p.sup_tiene_placa() and p.j.stats["confianza_policia"] == 1
    p.recoger(placa(p, q))
    p.personas.clear()
    m, op = entrar(p)
    assert op.accion() and p.j.stats["confianza_policia"] == 2


@pytest.mark.parametrize("cambio", ["cerrar", "huir", "red", "culpa", "descubierta", "caza", "sustituir", "buscado"])
def test_mostrador_revalida_donde_y_de_quien_es_el_lote(robot, cambio):
    p, pl = caso(robot)
    m, op = entrar(p)
    if cambio == "cerrar":
        p.app.cerrar(m)
    elif cambio == "huir":
        p.j.x += 80
    elif cambio == "red":
        p.en_servidor = True
    elif cambio == "culpa":
        pl["hallada"] = False
    elif cambio == "descubierta":
        pl["descubierta"] = True
    elif cambio == "caza":
        p.sup()["caza"] = True
    elif cambio == "sustituir":
        p.sup()["placa"] = dict(pl)
    else:
        p.poner_busqueda(1)
    antes = p.j.ciudadania, p.j.estrellas, p.j.puntos_busqueda
    assert not op.accion()
    assert p.sup()["placa"] and not p.j.stats.get("confianza_policia")
    assert antes == (p.j.ciudadania, p.j.estrellas, p.j.puntos_busqueda)


def test_npc_entrega_su_lote_sin_tocar_las_placas_del_jugador_ni_las_de_servicio(robot):
    p, pl = caso(robot)
    l = comisaria(p)
    q = Persona("civil", *p.pos(), "Visitante")
    p.personas.append(q)
    p.objetos.clear()
    o = placa(p, q)
    assert control_actor.recoger(p, q) and o not in p.objetos
    assert not PR.devolver_npc(p, q)
    p.j.policia["placa"] = 5678
    q.x, q.y = l.x, l.y
    q.equipo_especial = {"traje_sigilo": {"puesto": True, "minutos": 10}}
    p._sup_placa(2.)
    assert "placas_halladas" in q.tr_bolsillo
    q.equipo_especial["traje_sigilo"]["puesto"] = False
    p._sup_placa(2.)
    assert not PR.devolver_npc(p, q) and "placas_halladas" not in q.tr_bolsillo
    assert q.tr_bolsillo["placas_devueltas"] == q.tr_bolsillo["confianza_policia"] == 1
    assert p.j.policia["placa"] == 5678 and p.sup()["placa"] is pl
    assert not p.j.stats.get("confianza_policia")


def test_portador_poseido_pulsa_intro_y_no_recibe_la_confianza_el_espiritu(robot):
    p, q = _preparar(robot)
    p.cfg["placa_policia"], p.cfg["sin_policia"] = "normal", False
    assert p.sis.posesion.entrar(q)
    p.objetos.clear()
    o = placa(p, q)
    _pulsar(p, pygame.K_RETURN)
    assert o not in p.objetos and q.tr_bolsillo["placas_halladas"]["cantidad"] == 1
    l = comisaria(p)
    q.x, q.y = l.x, l.y
    p._sup_placa(2.)
    assert "placas_halladas" in q.tr_bolsillo
    _pulsar(p, pygame.K_RETURN)
    assert q.tr_bolsillo["confianza_policia"] == 1
    assert not p.j.stats.get("confianza_policia") and not p.sup_tiene_placa()


def test_el_autor_no_cobra_por_las_placas_de_sus_victimas(robot, monkeypatch):
    p, q = _preparar(robot)
    p.cfg["placa_policia"], p.cfg["sin_policia"] = "normal", False
    monkeypatch.setitem(S.AJ.n, "placa_prob", 100)
    for dirigido in (False, True):
        if dirigido:
            assert p.sis.posesion.entrar(q)
        muerto = agente(p)
        muerto.x, muerto.y, muerto.muerto = q.x, q.y, True
        p.objetos.clear()
        assert botin_caidos.ajeno(p, muerto, q)
        o = next(o for o in p.objetos if o.tipo == S.TIPO_PLACA)
        p.objetos[:] = [o]
        assert o.tag["culpa"] is dirigido
        assert not control_actor.recoger(p, q) and o in p.objetos
        assert not q.tr_bolsillo.get("placas_halladas")
    p.sup_coger_placa(o)
    assert not PR.encontrada(p.sup()["placa"])


def test_rechaza_lotes_invalidos_y_placas_antiguas_sin_origen():
    assert not PR.encontrada({"cantidad": 1})
    for n in (0, -1, True, 1.5, "2"):
        assert not PR.encontrada({"hallada": True, "cantidad": n})
