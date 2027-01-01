"""Los pactos del Infierno son voluntarios, personales y ajenos a las peticiones de apoyo."""
import json

import pytest

from juego import ciclo_vida as C, hechiceros_npc as H, magia, pactos_infierno as P, ultratumba as U
from juego.entidades import Persona
from pruebas.test_nucleo_leal import partida, miembro, _poner


def _base(robot):
    p = partida(robot, pacifismo=False, influencias_hostiles=True, invulnerable=False)
    p.j.x, p.j.y = 100., 90.
    q = Persona("enemigo", 109., 90., "Ocaso")
    q.hostil, q.estado, q.activo = True, "ataca", True
    q.t_disparo = 99.
    p.personas.append(q)
    assert P._calle(p) and P._agresor(p, q)
    return p, q, p.sis.hechiceros_npc


def _invocar(robot):
    p, q, s = _base(robot)
    assert H.elegir_maldad(p, q, hechicero=True) and H.es_hechicero(p, q)
    s.considerar(q, .1)
    clave = H.decision(p, q)["contacto"]
    assert s.aliados[clave]["alma"] is U.consultar(p)["almas"][clave]
    return p, q, s, clave


def test_ataque_de_barrio_invoca_en_juego_y_el_aliado_ataca_a_ambos(robot, monkeypatch):
    p, q, s = _base(robot)
    q.tipo, q.avisado = "banda", True
    civil = Persona("civil", 108., 90.)
    p.personas.append(civil)
    monkeypatch.setattr(P.AZAR, "randrange", lambda n: 0)
    robot.frames(2)
    assert H.es_hechicero(p, q) and len(s.aliados) == 1
    clave = H.decision(p, q)["contacto"]
    assert s.aliados[clave]["autor"] is q and U.influye(p, clave)
    antes, vida, estrellas = civil.salud, p.j.salud, p.j.estrellas
    a = magia.ficha(p, magia.GUARDIA)
    p.eventos.emitir("tiempo", minutos=0., dt=a["intervalo"])
    assert civil.salud == antes - a["fuerza"] and p.j.salud == vida
    s.paso(0, dt=a["intervalo"])
    assert p.j.salud < vida and p.j.estrellas == estrellas
    s.paso(0, dt=a["duracion"])
    assert not s.aliados and not H.es_hechicero(p, civil)
    assert not C.cuerpo(p).get("magia") and not p.sis.sombras.guardias


def test_una_eleccion_por_cuerpo_sin_reclasificar_por_voz_ni_nombre(robot, monkeypatch):
    p, q, s = _base(robot)
    monkeypatch.setattr(P.AZAR, "randrange", lambda n: 1)
    s.considerar(q, .05)
    assert H.maldad_voluntaria(p, q) and not H.es_hechicero(p, q)
    assert H.elegir_maldad(p, q, hechicero=True) and not H.es_hechicero(p, q)
    assert not s.aliados
    c = json.loads(json.dumps(C.cuerpo(p, q)))
    assert H.maldad_voluntaria(p, cuerpo=c)
    c["id"] = "otro"
    assert not H.maldad_voluntaria(p, cuerpo=c)
    civil = Persona("civil", 108., 90., q.nombre)
    p.personas.append(civil)
    for caso in ("fragmentos", "grito", "espiritu"):
        civil.crisis_cotidiana = dict(tipo=caso, en_silencio=True, preferencia="espacio")
        assert not H.elegir_maldad(p, civil, hechicero=True)
        assert not H.maldad_voluntaria(p, civil)
    assert not U.consultar(p)


def test_guarda_contacto_personal_sin_duplicar_espiritu_y_respeta_su_retiro(robot):
    p, q, s, clave = _invocar(robot)
    ident = C.cuerpo(p, q)["id"]
    guardado = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(guardado)
    p = p.app.partida
    q, = [o for o in p.personas if (getattr(o, "ciclo_vida", None) or {}).get("id") == ident]
    assert H.es_hechicero(p, q) and H.decision(p, q)["contacto"] == clave
    s = p.sis.hechiceros_npc
    assert not s.aliados
    s.considerar(q, 40.)
    s.considerar(q, .1)
    assert len(s.aliados) == 1 and s.aliados[clave]["alma"] is U.consultar(p)["almas"][clave]
    _poner(p, "inmortal")
    assert U.auxilio(p, clave, "escuchar")
    assert U.auxilio(p, clave, "proteger")
    s.paso(0, dt=3.)
    assert not s.aliados and not H.es_hechicero(p, q) and H.maldad_voluntaria(p, q)


def test_solo_el_espiritu_que_acepta_y_solo_una_invocacion(robot):
    p, q, s = _base(robot)
    e = U.inicializar(p)
    for a in e["almas"].values():
        a.update(rebelde=True, prefiere_paz=False, acepta_pacto=False)
    clave = next(iter(e["almas"]))
    e["almas"][clave]["acepta_pacto"] = True
    otro = Persona("enemigo", 110., 90.)
    otro.hostil, otro.activo = True, True
    p.personas.append(otro)
    for actor in (q, otro):
        assert H.elegir_maldad(p, actor, hechicero=True)
        s.considerar(actor, .1)
        assert H.decision(p, actor)["contacto"] == clave
    assert list(s.aliados) == [clave]
    e["almas"][clave]["acepta_pacto"] = False
    s.paso(0, dt=3.)
    assert not s.aliados


@pytest.mark.parametrize("cambio", ["pacifismo", "influencias_hostiles", "vida_realista", "servidor", "salto", "inactivo"])
def test_detenido_no_ataca_y_al_perder_permiso_desaparece(robot, cambio):
    p, q, s, clave = _invocar(robot)
    inicio = p.j.salud
    espera = s.aliados[clave]["espera"]
    s.paso(0., dt=0.)
    assert s.aliados[clave]["espera"] == espera
    if cambio == "servidor":
        p.en_servidor = True
    elif cambio == "inactivo":
        q.hostil = False
    elif cambio != "salto":
        p.cfg[cambio] = cambio == "pacifismo"
    s.paso(60., dt=0. if cambio == "salto" else 3.)
    assert not s.aliados and p.j.salud == inicio


def test_respeta_nucleo_menores_misiones_y_trucos_del_jugador(robot):
    p, q, s, clave = _invocar(robot)
    aliado = miembro(p)
    menor, mision = Persona("civil", 109., 90.), Persona("civil", 108., 90.)
    menor.edad, mision.tag = 15, "mision"
    conocida = Persona("civil", 110., 90., "Paloma")
    p.personas.extend([menor, mision, conocida])
    _poner(p, "invencible")
    grupo = (aliado, menor, mision, conocida, p.j)
    antes = [o.salud for o in grupo]
    s.paso(0, dt=3.)
    assert [o.salud for o in grupo] == antes
    assert not H.elegir_maldad(p, aliado, hechicero=True)
    p.eventos.emitir("antes_cambiar_mapa")
    assert not s.aliados
