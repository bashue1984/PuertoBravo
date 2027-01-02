"""Los habituales de una dirección son peatones reales con una sola vida."""
import json

import pygame
import pytest

from juego import combate_interiores as CI, ciclo_vida as C, necesidades_npc as N, nucleo_estado as NE
from juego.personal_interiores import clave
from pruebas.test_interiores_fisicos import preparar, elegir
from pruebas.test_necesidades_npc import _persona
from pruebas.test_tiempo_juntos import detener


def _entrar(p, lid):
    l = p.lugares[lid]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    assert CI.abrir(p, l)
    return p.app.pila[-1]


def _habituales(s):
    personal = s.p.sis.interiores_fisicos.personal
    return [q for q in s.gente if personal.habitante(s.l, q)]


@pytest.mark.parametrize("lid", ["piso_centro", "pb_imprenta", "bomberos", "recta"])
def test_j_comer_pasar_tiempo_e_invitar_en_la_sala(robot, lid):
    p, _ = preparar(robot)
    detener(p)
    s = _entrar(p, lid)
    habituales = _habituales(s)
    assert len(habituales) == (2 if lid == "recta" else 1)
    assert len({s.posiciones[q] for q in habituales}) == len(habituales)
    q = habituales[0]
    assert N.oculto(p, q) and p.persona_para_hablar() is None
    assert s.mundo.ruta(*s.xy, *s.posiciones[q])
    s.xy = s.posiciones[q]
    robot.tecla(pygame.K_j)
    elegir(robot, "Invitar al núcleo: ")
    assert not NE.miembro(p, q)
    for n in range(10):
        elegir(robot, "Comer con " if n % 2 else "Pasar tiempo con ")
        assert q.ficha["confianza"] == (n + 1) * 10
    elegir(robot, "Invitar al núcleo: ")
    assert NE.ficha(p, q)["vida"] is q.ciclo_vida
    assert NE.ficha(p, q)["mapa_alta"] == s.l.mapa
    assert not any(NE.miembro(p, otro) for otro in habituales[1:])
    p.app.cerrar(p.app.pila[-1])
    p.app.cerrar(s)
    assert _habituales(_entrar(p, lid)) == habituales


def test_un_solo_guardado_de_cada_persona_y_ninguna_sustitucion(robot):
    p, _ = preparar(robot)
    s = _entrar(p, "recta")
    q, otro = _habituales(s)
    cid = C.cuerpo(p, q)["id"]
    q.ficha["confianza"] = 60
    q.tr_bolsillo["dinero"] = q.dinero = 17
    otro.muerto, otro.salud = True, 0
    d = json.loads(json.dumps(p.a_dict()))
    assert clave(s.l) not in d["jugador"]["interiores_fisicos"].get("personal", {})
    p.app.cerrar(s)
    p.app.empezar_partida(d)
    p = robot.p
    s = _entrar(p, "recta")
    nuevo, = _habituales(s)
    assert NE.identidad(p, nuevo) == cid and nuevo.ficha["confianza"] == 60
    assert nuevo.dinero == nuevo.tr_bolsillo["dinero"] == 17
    assert sum(NE.identidad(p, a) == cid for a in p.personas) == 1
    nuevo.estado = "sigue"
    p.app.cerrar(s)
    assert nuevo in p.personas and not N.oculto(p, nuevo)
    assert not _habituales(_entrar(p, "recta"))


def test_recluta_de_banda_sale_por_la_puerta_y_no_se_duplica(robot):
    p, _ = preparar(robot)
    p.j.territorios, p.j.dinero, p.j.reputacion = ["centro"], 5000, 30
    s = _entrar(p, "pb_imprenta")
    q, = _habituales(s)
    cid = NE.identidad(p, q)
    q.ficha.update(edad=30, caracter="chulo", confianza=70)
    s.xy = s.posiciones[q]
    robot.tecla(pygame.K_j)
    elegir(robot, "Proponerle que se una a tu banda")
    assert p.app.pila[-1] is s and q.tipo == "aliado" and q.de_banda
    d = json.loads(json.dumps(p.a_dict()))
    assert N.dentro(p, q) is s.l and q in s.gente
    p.app.cerrar(s)
    assert not N.oculto(p, q) and q in p.personas
    p.app.empezar_partida(d)
    p = robot.p
    robot.frames(2, dt=.05)
    aliado, = [a for a in p.personas if getattr(a, "bid", None) == q.bid]
    assert NE.identidad(p, aliado) == cid
    assert not N.oculto(p, aliado)
    assert d["necesidades_npc"]["miembros"][str(q.bid)]["cuerpo"]["necesidades_lugar"] is None
    assert not _habituales(_entrar(p, s.l.id))
    assert sum(NE.identidad(p, a) == cid for a in p.personas) == 1


def test_cada_pista_conserva_su_pareja_al_cambiar_de_localidad(robot):
    p, _ = preparar(robot)
    pistas = [l for l in p.lugares.values() if l.tipo == "carrera" and CI.es_edificio(l)]
    equipos = {}
    for l in pistas:
        s = _entrar(p, l.id)
        pilotos = _habituales(s)
        assert len(pilotos) == 2
        assert all(q.ficha["oficio"] == ("Piloto de lancha" if p.mundo.tipo == "mar" else "Piloto de carreras")
                   for q in pilotos)
        equipos[l.id] = {NE.identidad(p, q) for q in pilotos}
        p.app.cerrar(s)
    assert {"mar_boya", "recta", "sl_glorieta", "mf_curva", "vs_era"} <= equipos.keys()
    assert len(set.union(*equipos.values())) == 2 * len(pistas)
    s = _entrar(p, "recta")
    assert {NE.identidad(p, q) for q in _habituales(s)} == equipos["recta"]


def test_visita_antigua_no_desaparece_al_alejarse_ni_se_queda_en_tu_casa(robot):
    p, _ = preparar(robot)
    d = json.loads(json.dumps(p.a_dict()))
    d["jugador"].pop("interiores_fisicos", None)
    p.app.empezar_partida(d)
    p = robot.p
    s = _entrar(p, "piso_centro")
    q, = _habituales(s)
    cid = NE.identidad(p, q)
    p.app.cerrar(s)
    p.j.x += 130
    p._poblar()
    assert q not in p.personas
    s = _entrar(p, s.l.id)
    nuevo, = _habituales(s)
    assert NE.identidad(p, nuevo) == cid
    p.app.cerrar(s)
    p.j.propiedades.append(s.l.id)
    assert not _habituales(_entrar(p, s.l.id))
    assert nuevo in p.personas and not N.oculto(p, nuevo)


def test_no_reemplaza_a_los_ocupantes_ni_puebla_ruinas_o_casas_privadas(robot):
    p, tienda = preparar(robot)
    l = p.lugares["bomberos"]
    q = _persona(p, lugar=l)
    q.necesidades_lugar, q.necesidades_mapa = l.id, l.mapa
    s = _entrar(p, l.id)
    assert s.gente == [q]
    p.app.cerrar(s)
    for lid in (tienda.id, "fabrica", "mansion", "casa_padres", "casa_abuela"):
        s = _entrar(p, lid)
        assert not _habituales(s)
        p.app.cerrar(s)
