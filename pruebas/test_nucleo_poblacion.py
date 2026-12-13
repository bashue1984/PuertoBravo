"""La población lejana no descarta al miembro real ni sus pertenencias."""
import copy
import json

import pytest

from juego import ciclo_vida as C, necesidades_npc as N, nucleo_estado as NE
from juego import nucleo_espiritu as NS
from juego.entidades import Persona
from pruebas.test_183_foro856_banda import _partida


def escenario(robot):
    p = _partida(robot, adultos=True, permitir_trucos=False, vida_realista=False)
    p.j.estrellas = p.j.puntos_busqueda = 0
    p.t_evento = p.t_policia = 1e9
    x, y = p.pos()
    destino = max((p.mundo.punto_libre(a, b) for a, b in
                   ((30, 30), (p.mundo.ancho - 30, 30),
                    (30, p.mundo.alto - 30), (p.mundo.ancho - 30, p.mundo.alto - 30))),
                  key=lambda xy: (xy[0] - x) ** 2 + (xy[1] - y) ** 2)
    q = Persona("civil", *destino, "Persona lejana del núcleo")
    q.estado, q.vel = "quieto", 0.
    q.ficha = {"confianza": 100}
    q.dinero, q.arma = 83, "pistola"
    q.tr_bolsillo = {"dinero": 83, "objetos": [], "municion": 7,
                    "arma_metadatos": {"procedencia": "propia"}}
    p.personas.append(q)
    assert q.dist(*p.pos()) > 110 and p.sis.nucleo.agregar(q)
    assert q.tag is None and not q.necesidades_npc.get("fase")
    return p, q


def fotograma(robot, p):
    p.t_poblar = 0.
    robot.frames(1, dt=.05)


def actuales(p, ident):
    return [q for q in N.actores(p) if NE.identidad(p, q) == ident]


def test_poblacion_lejana_conserva_cuerpo_bolsillo_y_guardado(robot):
    p, q = escenario(robot)
    ident, bienes, salud = NE.identidad(p, q), copy.deepcopy(q.tr_bolsillo), q.salud
    fotograma(robot, p)
    assert q in p.personas, "CORE_DISTANCE_RETENTION"
    assert q.tr_bolsillo == bienes and q.salud == salud and actuales(p, ident) == [q]
    datos = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(datos)
    p = p.app.partida
    gente = actuales(p, ident)
    assert len(gente) == 1 and gente[0].tr_bolsillo == bienes and gente[0].salud == salud
    assert N.conservar(p, gente[0])
    origen, xy = p.mundo.id, p.pos()
    destino = next(m for m in p.mapas.values() if m.id != origen and m.tipo == "ciudad")
    p.cambiar_mapa(destino.id, *destino.punto_libre(30, 30))
    assert not actuales(p, ident)
    p.cambiar_mapa(origen, *xy)
    gente = actuales(p, ident)
    assert len(gente) == 1 and gente[0].tr_bolsillo == bienes and gente[0].salud == salud
    fotograma(robot, p)
    assert actuales(p, ident) == gente


@pytest.mark.parametrize("caso", ["ordinario", "necesidades", "sin_vida", "muerto", "cuerpo_muerto"])
def test_retenido_solo_el_cuerpo_actual_vivo_y_autorizado(robot, caso):
    p, q = escenario(robot)
    if caso == "ordinario":
        p.j.comunidad.nucleo["miembros"].clear()
    elif caso == "necesidades":
        q.necesidades_id = "otra-persona"
    elif caso == "sin_vida":
        NE.ficha(p, q).pop("vida")
    elif caso == "muerto":
        q.muerto = True
    else:
        q.ciclo_vida["muerto"] = True
    assert not N.conservar(p, q)
    fotograma(robot, p)
    assert q not in p.personas


def test_reencarnacion_no_conserva_un_cuerpo_anterior(robot):
    p, q = escenario(robot)
    anterior = copy.deepcopy(C.cuerpo(p, q))
    assert NS.entrar(p, q) and NS.reencarnar(p, q)
    viejo = Persona("civil", q.x, q.y, q.nombre)
    viejo.ciclo_vida, viejo.necesidades_id = anterior, q.necesidades_id
    viejo.estado, viejo.vel = "quieto", 0.
    p.personas.append(viejo)
    assert NE.historica(p, viejo) and not N.conservar(p, viejo)
    fotograma(robot, p)
    assert viejo not in p.personas and q in p.personas


def test_copia_nativa_del_cuerpo_actual_se_vincula_sin_reemplazar_al_actor(robot):
    p, q = escenario(robot)
    r = NE.ficha(p, q)
    bolsillo = copy.deepcopy(q.tr_bolsillo)
    q.ciclo_vida = copy.deepcopy(q.ciclo_vida)
    assert q.ciclo_vida is not r["vida"] and not N.conservar(p, q)
    fotograma(robot, p)
    assert q in p.personas and q.ciclo_vida is r["vida"]
    assert N.conservar(p, q) and q.tr_bolsillo == bolsillo
    assert actuales(p, r["cuerpo"]) == [q]
