"""El mismo dilema para ambas rondas. Cuenta la conducta sostenida, no la etiqueta."""
import json

import pygame
import pytest

from juego import aprender_estrella as AE, ultratumba as U
from juego.entidades import Persona
from juego import ciclo_vida as C, discernimiento as D, karma_vidas as K, predicacion, rondas_cabildo
from pruebas.test_agenda_municipal import elegir
from pruebas.test_cabildos import ciudad
from pruebas.test_nucleo_leal import partida, persona
from pruebas.test_predicacion import _paso, _propuesta, _vecino


@pytest.mark.parametrize("faccion", rondas_cabildo.TIPOS)
def test_hablar_con_la_ronda_y_cambiar_de_rumbo(robot, monkeypatch, faccion):
    p = ciudad(robot)
    r = _paso(p)
    agente = r.equipos[faccion][0]
    agente.postura_ronda = "pacifista"
    menu = _propuesta(robot, p, agente)
    monkeypatch.setattr(D.AZAR, "random", lambda: .5)
    elegir(robot, "Enseñar las oraciones de la Estrella a ")
    assert C.cuerpo(p, agente)["camino_estrella"]
    assert not predicacion.afiliacion(p, agente) and K.balance(p) == 1
    assert not any(o.texto.startswith(("Unirme a ", "Escuchar su propuesta")) for o in menu.opciones)
    elegir(robot, "Escuchar su camino")
    assert "Madre/Padre" in p.app.voz.registro[-1]
    robot.tecla(pygame.K_ESCAPE)
    otra = r.equipos[faccion][1]
    otra.x, otra.y = p.mundo.punto_libre(agente.x + 35, agente.y)
    vecino = _vecino(p, agente, "Lena")
    monkeypatch.setattr(predicacion.AZAR, "random", lambda: 0.)
    r.predica.paso(p, {faccion: [agente]}, 30., {agente})
    assert not predicacion.afiliacion(p, vecino)


@pytest.mark.parametrize("faccion", ["psiquiatria", "inquisicion", "humanista", "cristiana"])
def test_una_decada_no_un_dia_y_recuperacion_sin_borrar_el_pasado(robot, monkeypatch, faccion):
    p = partida(robot)
    a, b = persona(p), persona(p)
    assert D.transmitir(p, a, faccion, "pacifista")
    assert D.transmitir(p, b, faccion, "extrema")
    vidas = [C.cuerpo(p, q) for q in (a, b)]
    monkeypatch.setattr(D.AZAR, "random", lambda: .5)
    def pasar(dias):
        p.dia += int(dias)
        C.dia(p)
    pasar(1)
    assert not any(K.balance(p, q) for q in (a, b, p.j))
    pasar(C.ANIO * 10 - 1)
    assert K.destino(p, a) == "cielo" and K.destino(p, b) == "infierno"
    assert [c["moralidad"] for c in vidas] == [10, -10]
    assert not D.escuchar(p, b)
    assert D.escuchar(p, a)
    monkeypatch.setattr(D.AZAR, "random", lambda: 0.)
    assert D.escuchar(p, b, True)
    assert not D.adepto(p, b) and K.destino(p, b) == "infierno"
    assert not D.transmitir(p, b, faccion)
    pasar(C.ANIO * 11)
    assert K.destino(p, b) == "cielo" and vidas[1]["moralidad"] == 1
    assert not K.balance(p)
    assert all(len(c["karma_vidas"]["anos"]) <= 20 for c in vidas)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    nuevo = robot.app.partida
    assert any((q.ciclo_vida or {}).get("camino_estrella") for q in nuevo.personas)


def test_ensenanza_entre_vecinos_y_respeto_a_la_negativa(robot, monkeypatch):
    p = partida(robot)
    p.personas.clear()
    a, b = persona(p, nombre="Rita"), persona(p, nombre="Leo")
    assert D.transmitir(p, a, "humanista", "defensa")
    c = C.cuerpo(p, b)
    c["oracion_estrella"] = "practica"
    monkeypatch.setattr(predicacion.AZAR, "random", lambda: 0.)
    predica = predicacion.Predica()
    predica.paso(p, {}, 60., set())
    assert not D.adepto(p, b)
    c.pop("oracion_estrella")
    predica.paso(p, {}, 0., set())
    assert not D.adepto(p, b)
    predica.paso(p, {}, 60., set())
    assert c["ensenanza_local"] == "humanista"
    assert not K.balance(p, a) and not K.balance(p, b)
    p.sis.nucleo.estado()[predicacion.CLAVE] = False
    assert not D.seguir(p, c, 10000)
    assert not K.balance(p, b)


@pytest.mark.parametrize("grupo", rondas_cabildo.TIPOS)
def test_una_invitacion_deja_el_id_real_no_el_nombre(robot, monkeypatch, grupo):
    p = ciudad(robot)
    equipo = _paso(p)
    a = equipo.equipos[grupo][0]
    otro = equipo.equipos[grupo][1]
    otro.nombre = a.nombre
    b = _vecino(p, a, "Teresa")
    monkeypatch.setattr(predicacion.AZAR, "random", lambda: 0.)
    equipo.predica.paso(p, {grupo: [a]}, 16., {a})
    c = C.cuerpo(p, b)
    assert c["origen_doctrina"] == grupo
    assert c["guia_doctrina"] == C.cuerpo(p, a)["id"] != C.cuerpo(p, otro)["id"]
    assert not D.transmitir(p, b, grupo, guia=otro)
    assert c["guia_doctrina"] == C.cuerpo(p, a)["id"]
    assert not K.balance(p, a) and not K.balance(p, b)


def test_seguimiento_del_que_aprende_y_del_que_declina(robot, monkeypatch):
    p = partida(robot)
    p.personas.clear()
    personas = []
    for respuesta in ("aprendida", "practica", "ninguna"):
        q = Persona("civil", *p.pos(), "Peatón")
        p.personas.append(q)
        c = C.cuerpo(p, q)
        c["edad_dias"] = 32 * C.ANIO
        monkeypatch.setattr(AE.AZAR, "choice", lambda opciones: respuesta)
        assert AE.ensenar(p, q)
        assert c.get("nombre") and c["nombre"] != "Peatón" and q.ficha
        assert not q.ficha.get("presentado")
        assert not AE.ensenar(p, q)
        personas.append(q)
    assert K.balance(p) == 1
    assert len({C.cuerpo(p, q)["id"] for q in personas}) == 3
    p.dia += 3650
    C.dia(p)
    assert [K.destino(p, q) for q in personas] == ["cielo", "libre", "libre"]
    assert K.balance(p) == 1
    for q in personas:
        assert C.cerrar_cuerpo(p, C.cuerpo(p, q))
    vida = C.cuerpo(p, personas[0])
    recuerdo = U.consultar(p)["almas"]["vida:" + vida["id"]]
    assert recuerdo["nombre"] == vida["nombre"] and recuerdo["reino"] == "cielo"


def test_sin_medallas_ni_acusaciones_al_aprender_sin_maestro_conocido(robot):
    p = partida(robot)
    a = persona(p, nombre="Lía")
    assert D.transmitir(p, a, "humanista", "extrema")
    c = C.cuerpo(p, a)
    assert not c.get("guia_doctrina") and c["origen_doctrina"] == "humanista"
    assert K.balance(p, a) == 0
    p.sis.nucleo.estado()[predicacion.CLAVE] = False
    assert not D.transmitir(p, persona(p), "humanista", "defensa")
