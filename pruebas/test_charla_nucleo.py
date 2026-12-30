"""Los aliados siguen siendo interlocutores sin convertirse en objetivos hostiles."""
import copy

import pygame
import pytest

from juego import charla, denuncias_npc, mente, nucleo_estado as NE, seleccion_robo
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_nucleo_leal import partida, miembro, persona


def _seleccion(p, q):
    p.objetivo = q
    seleccion_robo.anotar(p, q, "tab")


def _sin_amenazas(robot):
    filas = _textos(robot)
    assert "Saludar" in filas and "Despedirte" in filas
    assert not any(t.startswith(("Insultar", "Amenazar")) for t in filas)


@pytest.mark.parametrize("trucos", [False, True])
def test_lealtad_permanente_sin_amenaza_ni_represalias(robot, monkeypatch, trucos):
    p = partida(robot, trucos=trucos)
    q = miembro(p)
    q.ficha["ofendido"] = True
    _seleccion(p, q)
    robot.tecla(pygame.K_j)
    _sin_amenazas(robot)
    assert not q.ficha["ofendido"]
    _elegir(robot, "Saludar")
    f, dinero, estado = copy.deepcopy(q.ficha), p.j.dinero, q.estado
    for intento in ("insultar", "amenazar"):
        assert p.responder(q, intento) == charla.sin_agresion()
    for ia in (False, True):
        monkeypatch.setattr(p, "ia_disponible", lambda: ia)
        monkeypatch.setattr(charla.ia, "responder", lambda *a: pytest.fail("La amenaza llegó a la IA"))
        for texto in ("Eres idiota", "Dame la cartera", "Give me your money", "You idiot"):
            assert p.responder_libre(q, texto) == charla.sin_agresion()
    monkeypatch.setattr(charla.ia, "responder", lambda *a: {"accion": "se_enfada", "respuesta": "¡Fuera!"})
    assert p.responder_libre(q, "Hola") == charla.sin_agresion()
    assert not p.decidir_accion_ia(q, "se_enfada") and not p.pegarte(q) and not p.denunciar(q)
    assert (q.ficha, p.j.dinero, q.estado) == (f, dinero, estado)
    assert not q.hostil and not p.j.estrellas
    assert not denuncias_npc.inventar(p, q) and not denuncias_npc.inventar(p, p.j, q)
    assert not any("falsamente" in o.texto for o in denuncias_npc.opciones(p))


def test_menu_anterior_al_ingreso_y_homonimo(robot, monkeypatch):
    p = partida(robot)
    q = persona(p)
    p.hablar_con(q)
    viejas = [o for o in p.app.pila[-1].opciones if o.texto.startswith(("Insultar", "Amenazar"))]
    assert len(viejas) == 2 and p.sis.nucleo.agregar(q)
    monkeypatch.setattr(p, "reaccion_tras", lambda *a: pytest.fail("Se provocó una reacción"))
    for o in viejas:
        o.accion()
        _sin_amenazas(robot)
    assert not q.hostil and not q.ficha["ofendido"] and not p.j.estrellas
    robot.tecla(pygame.K_ESCAPE)
    otro = persona(p, nombre=q.nombre)
    p.hablar_con(otro)
    assert all(o.texto in _textos(robot) for o in viejas)
    assert p.responder(otro, "insultar") and otro.ficha["ofendido"]


def test_respuesta_de_la_voz_no_intimida_a_un_aliado(robot, monkeypatch):
    p = partida(robot)
    q = persona(p)
    charla.ficha(q)
    v = next(v for v in mente.VOCES if v.get("huye"))
    monkeypatch.setattr(mente, "voces_activas", lambda _: True)
    monkeypatch.setattr(p, "mv_nivel", lambda _: 100)
    q.ficha["mv_secreto"] = v["secreto"]
    assert any(voz is v for voz, _ in p.mv_respuestas_charla(q))
    assert p.sis.nucleo.agregar(q)
    assert not any(voz is v for voz, _ in p.mv_respuestas_charla(q))
    assert p.mv_responder(q, v) == charla.sin_agresion()
    assert not q.ficha.get("mv_usada") and q.estado != "huye"


def test_contacto_sin_cuerpo_y_aliado_fuera_del_penal(robot):
    p = partida(robot)
    pid = p.dato_adulto("personas")[0]["id"]
    p.relacion(pid)["afinidad"] = 100
    assert p.sis.nucleo.agregar_social(pid)
    q = persona(p)
    q.ficha["contacto_id"] = pid
    assert NE.interlocutor(p, q) and not getattr(q, "ciclo_vida", None)
    assert p.responder(q, "amenazar") == charla.sin_agresion()
    aliado = miembro(p, nombre="Iris Costa")
    aliado.tipo = "aliado"
    _seleccion(p, aliado)
    robot.tecla(pygame.K_j)
    assert aliado.nombre in p.app.pila[-1].titulo
    _sin_amenazas(robot)
    assert not any(t.startswith("Proponerle que se una a tu banda") for t in _textos(robot))
    assert p.recluta_motivo(aliado)[0]


def test_reclutar_a_un_miembro_de_la_calle_conserva_su_lealtad_y_sus_ordenes(robot):
    p = partida(robot)
    p.j.territorios, p.j.dinero, p.j.reputacion = ["centro"], 5000, 30
    q = miembro(p)
    charla.ficha(q).update(edad=30, caracter="chulo")
    assert p.reclutar_persona(q)[0]
    assert NE.banda(p, p.banda_ficha(q.bid)) is NE.ficha(p, q)
    robot.tecla(pygame.K_j)
    assert "Espérame aquí" in _textos(robot)
    assert not any(t.startswith(("Amenazar", "Insultar")) for t in _textos(robot))
    assert p.responder(q, "amenazar") == charla.sin_agresion()


def test_llamar_al_miembro_elegido_sin_confundirlo_con_el_agente_cercano(robot):
    p = partida(robot)
    q = miembro(p, nombre="Vero")
    q.x += 74
    otro = persona(p, tipo="policia", nombre="Agente")
    _seleccion(p, q)
    antes = p.pos(), q.x, q.y
    robot.tecla(pygame.K_j)
    assert q.nombre in p.app.pila[-1].titulo
    assert not any(t.startswith(("Insultar", "Amenazar", "Compartir", "Pasar tiempo")) for t in _textos(robot))
    _elegir(robot, "Saludar")
    assert q.ficha["frases"] == 1 and not otro.ficha.get("frases")
    assert antes == (p.pos(), q.x, q.y)
    _elegir(robot, "Colgar")
    p.sis.nucleo.menu()
    _elegir(robot, "Vero")
    assert "Vero" in p.app.pila[-1].titulo
    p.personas.remove(q)
    _elegir(robot, "Saludar")
    assert q.ficha["frases"] == 1
    robot.tecla(pygame.K_ESCAPE)
    p.personas.append(q)
    q.x, q.y = p.pos()
    robot.tecla(pygame.K_j)
    _sin_amenazas(robot)
    assert "Vero" in p.app.pila[-1].titulo
