"""El núcleo conserva control autónomo y bienes durante una visita espiritual."""
import copy

import pygame

from juego import ciclo_vida as C, necesidades_npc as N, nucleo_estado as NE
from juego import inventario_npc as I, posesion_estado as PE
from juego.partida import Partida
from pruebas.test_posesion_estado import host
from pruebas.test_espiritu_acciones import preparar


def miembro(p):
    q = host(p)
    q.ficha = {"confianza": 100}
    assert p.sis.nucleo.agregar(q)
    return q


def test_visita_no_dirige_movimiento_ataque_ni_suspende_ia(robot, monkeypatch):
    p = preparar(robot, True)
    q = miembro(p)
    objetivo = host(p)
    objetivo.x, objetivo.y = q.x + 1, q.y
    assert p.sis.posesion.entrar(q)
    assert PE.controlado(p, q) and not PE.dirigido(p, q)
    p.objetivo = objetivo
    pos, salud, municion = (q.x, q.y), objetivo.salud, q.tr_bolsillo["municion"]
    p.app.teclas.update((pygame.K_UP, pygame.K_SPACE))
    p.sis.posesion.mover(.05)
    p.atacar()
    assert (q.x, q.y) == pos and objetivo.salud == salud
    assert q.tr_bolsillo["municion"] == municion
    vistos = []
    nativo = N.persona
    def persona(partida, actor, dt):
        vistos.append(actor)
        return nativo(partida, actor, dt)
    monkeypatch.setattr(N, "persona", persona)
    p.actualizar_personas(.05, entorno=False)
    assert q in vistos
    assert not p.sis.posesion.controlar_persona(q, .05)


def test_liberar_nucleo_no_transfiere_y_segunda_visita_bendice(robot):
    p = preparar(robot, True)
    q = miembro(p)
    assert p.sis.posesion.entrar(q)
    bienes = copy.deepcopy(q.tr_bolsillo), q.dinero, q.arma
    dinero = p.j.dinero
    r = NE.ficha(p, q)
    assert r["visitas_espiritu"] == 1 and r["bendicion"] and not r["ilimitado"]
    assert not I.transferir(p, q)
    assert p.sis.posesion.liberar()
    assert (q.tr_bolsillo, q.dinero, q.arma) == bienes and p.j.dinero == dinero
    assert r["bendicion"] and not I.transferir(p, q)
    assert p.sis.posesion.entrar(q)
    assert r["visitas_espiritu"] == 2 and r["ilimitado"]
    assert p.sis.posesion.liberar()
    assert (q.tr_bolsillo, q.dinero, q.arma) == bienes and p.j.dinero == dinero


def test_cargar_visita_nativa_no_cuenta_otra_bendicion(robot):
    p = preparar(robot, True)
    q = miembro(p)
    assert p.sis.posesion.entrar(q)
    ident = C.cuerpo(p, q)["id"]
    d = copy.deepcopy(p.a_dict())
    nueva = Partida(p.app, guardado=d)
    assert nueva.j.posesion.datos.get("fase") == "activa"
    p.app.partida = nueva
    p.app.pila[:] = [nueva]
    nueva.intro_pendiente = False
    nueva.al_entrar()
    nueva.sis.posesion.vigilar()
    actor = nueva.sis.posesion.actor()
    assert actor is not None and C.cuerpo(nueva, actor)["id"] == ident
    assert nueva.sis.posesion.supervisando()
    assert NE.ficha(nueva, actor)["visitas_espiritu"] == 1
    assert not NE.ficha(nueva, actor)["ilimitado"]


def test_visita_pasiva_conserva_controlador_de_familiar(robot):
    p = preparar(robot, True)
    q = miembro(p)
    q.tag = "controlador_familiar_prueba"
    assert p.sis.posesion.entrar(q)
    p.sis.posesion.vigilar()
    assert p.sis.posesion.supervisando()
    assert not p.sis.posesion.controlar_persona(q, .05)
    assert p.sis.posesion.liberar()
    assert q.tag == "controlador_familiar_prueba"
