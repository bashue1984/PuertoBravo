"""La invitación en la calle no abre una investigación ni inicia una guerra."""
import json

import pygame
import pytest

from juego import cabildos as C, choques_cabildo, predicacion as P, rondas_cabildo as R
from juego.entidades import Persona
from pruebas.test_agenda_municipal import elegir
from pruebas.test_cabildos import ciudad, hacer
from pruebas.test_historica import pasado


OPCION = "Guerra religiosa. Predicación"
LOCALIZAR = "Localizar a la patrulla. "


def _paso(p, dt=1.):
    p.sis.cabildos._calle(0, dt)
    return p.sis.cabildos.rondas


def _grupos(p, r):
    assert set(r.equipos) == set(R.TIPOS)
    agentes = {q for grupo in r.equipos.values() for q in grupo}
    assert len(agentes) == 4 and all(len(grupo) == 2 for grupo in r.equipos.values())
    assert {q for q in p.personas if q.tag == R.TAG and not q.muerto} == agentes
    assert all(q.activo and q.salud > 0 and p.mundo.transitable(q.x, q.y) for q in agentes)
    return agentes


def _propuesta(robot, p, q):
    p.j.x, p.j.y = q.x, q.y
    assert p.persona_para_hablar() is q
    robot.tecla(pygame.K_j)
    anterior = P.afiliacion(p, p.j)
    elegir(robot, "Escuchar su propuesta")
    assert P.afiliacion(p, p.j) == anterior
    return p.app.pila[-1]


@pytest.mark.parametrize("era", ("presente", "1929"))
def test_dos_patrullas_reales_con_gps_sin_asamblea_ni_duplicados(robot, era):
    p = ciudad(robot)
    if era == "1929":
        pasado(p)
    r = _paso(p)
    agentes = _grupos(p, r)
    assert not C.consultar(p) and not choques_cabildo.activo(p)
    posiciones = {q: (q.x, q.y) for q in agentes}
    _paso(p)
    assert _grupos(p, r) == agentes and any(posiciones[q] != (q.x, q.y) for q in agentes)
    m = C.menu(p)
    rutas = [o.texto for o in m.opciones if o.texto.startswith(LOCALIZAR)]
    assert len(rutas) == len(set(rutas)) == 2
    for tipo in R.TIPOS:
        elegir(robot, LOCALIZAR + R.titulo(tipo, era))
        assert p.gps["sigue"] in r.equipos[tipo] and p.gps["sigue"] in p.personas
    assert not C.consultar(p) and _grupos(p, r) == agentes


def test_el_interruptor_solo_retira_a_los_predicadores(robot):
    p = ciudad(robot)
    r = _paso(p)
    agentes = _grupos(p, r)
    m = C.menu(p)
    assert any(o.texto.startswith(OPCION) and o.texto.endswith(", activada") for o in m.opciones)
    elegir(robot, LOCALIZAR)
    objetivo = p.gps["sigue"]
    elegir(robot, OPCION)
    assert any(o.texto.startswith(OPCION) and o.texto.endswith(", desactivada") for o in m.opciones)
    assert not r.equipos and agentes.isdisjoint(p.personas)
    assert not p.gps or p.gps.get("sigue") is not objetivo
    assert not _paso(p).equipos and not choques_cabildo.activo(p)
    elegir(robot, OPCION)
    _grupos(p, _paso(p))
    assert not C.consultar(p)


def test_el_caso_sustituye_la_predicacion_y_conserva_sus_propias_acciones(robot):
    p = ciudad(robot)
    r = _paso(p)
    _grupos(p, r)
    hacer(p, "abrir")
    d = C.consultar(p)
    assert d["activa"] and r.caso is d
    agentes = _grupos(p, r)
    C.menu(p)
    elegir(robot, OPCION)
    assert _grupos(p, _paso(p)) == agentes and r.caso is d
    robot.tecla(pygame.K_ESCAPE)
    q = r.agente(d, "inquisicion")
    p.j.x, p.j.y = q.x, q.y
    robot.tecla(pygame.K_j)
    elegir(robot, "Examinar la orden")
    elegir(robot, "Acompañar a las familias")
    assert d["ayuda"] and d["rondas"]["inquisicion"]["final"] == "mediar"
    assert q not in p.personas and not P.afiliacion(p, p.j)
    hacer(p, "salir")
    assert not _paso(p).equipos


@pytest.mark.parametrize("tipo", R.TIPOS)
@pytest.mark.parametrize("aceptar", (True, False))
def test_j_acepta_o_rechaza_sin_ataque_ni_cambio_por_la_respuesta_antigua(robot, tipo, aceptar):
    p = ciudad(robot)
    r = _paso(p)
    q = r.equipos[tipo][0]
    antes = p.j.salud, p.j.estrellas, p.j.puntos_busqueda
    assert P.afiliacion(p, p.j) == ""
    m = _propuesta(robot, p, q)
    aceptar_opcion, rechazar_opcion = "Unirme a ", "Rechazar la invitación"
    respuesta = aceptar_opcion if aceptar else rechazar_opcion
    contraria = rechazar_opcion if aceptar else aceptar_opcion
    vieja = next(o.accion for o in m.opciones if o.texto.startswith(contraria))
    elegir(robot, respuesta)
    vieja()
    _paso(p)
    assert P.afiliacion(p, p.j) == (tipo if aceptar else "")
    assert not C.consultar(p) and not q.hostil and q.estado != "ataca"
    assert (p.j.salud, p.j.estrellas, p.j.puntos_busqueda) == antes


@pytest.mark.parametrize("cambio", ("alejarse", "asamblea", "cerrar"))
def test_la_invitacion_caduca_al_alejarse_cerrar_o_cambiar_de_caso(robot, cambio):
    p = ciudad(robot)
    r = _paso(p)
    q = r.equipos["inquisicion"][0]
    m = _propuesta(robot, p, q)
    firmar = next(o.accion for o in m.opciones if o.texto.startswith("Unirme a "))
    if cambio == "alejarse":
        p.j.x += 30
    elif cambio == "cerrar":
        robot.tecla(pygame.K_ESCAPE)
        assert p.app.pila[-1] is p
    else:
        hacer(p, "abrir")
    firmar()
    assert P.afiliacion(p, p.j) == ""
    assert bool(C.consultar(p).get("activa")) == (cambio == "asamblea")


def test_la_afiliacion_sobrevive_al_guardado_y_se_puede_dejar(robot):
    p = ciudad(robot)
    tipo = "psiquiatria"
    q = _paso(p).equipos[tipo][0]
    _propuesta(robot, p, q)
    elegir(robot, "Unirme a ")
    guardado = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(guardado)
    p = robot.app.partida
    r = _paso(p)
    assert P.afiliacion(p, p.j) == tipo and not C.consultar(p)
    _grupos(p, r)
    _propuesta(robot, p, r.equipos[tipo][0])
    elegir(robot, "Dejar el grupo.")
    assert P.afiliacion(p, p.j) == ""


def test_ninguna_predicacion_en_servidor_ni_en_el_tiempo_detenido(robot):
    p = ciudad(robot)
    assert not _paso(p, 0.).equipos
    r = _paso(p)
    agentes = _grupos(p, r)
    posiciones = [(q, q.x, q.y) for q in agentes]
    _paso(p, 0.)
    assert all((q.x, q.y) == (x, y) for q, x, y in posiciones)
    p.en_servidor = True
    try:
        _paso(p)
        assert not r.equipos and agentes.isdisjoint(p.personas)
        assert not _paso(p).equipos
    finally:
        p.en_servidor = False


def _vecino(p, q, nombre):
    vecino = Persona("civil", q.x, q.y, nombre)
    vecino.ficha = {"nombre": nombre, "edad": 31}
    p.personas.append(vecino)
    return vecino


def test_solo_invitan_al_vecino_cercano_y_no_al_jugador_ausente(robot, monkeypatch):
    p = ciudad(robot)
    r = _paso(p)
    tipo = "psiquiatria"
    q = r.equipos[tipo][0]
    lejos = p.mundo.punto_libre(q.x + 40, q.y)
    assert q.dist(*lejos) > 25
    p.j.x, p.j.y = lejos
    for agente in r.equipos["inquisicion"]:
        agente.x, agente.y = lejos
    vecino = _vecino(p, q, "Eva")
    ausente = _vecino(p, q, "Paz")
    ausente.x, ausente.y = p.mundo.punto_libre(q.x - 40, q.y)
    assert all(agente.dist(ausente.x, ausente.y) > 10 for agente in _grupos(p, r))
    monkeypatch.setattr(P.AZAR, "random", lambda: 0.)
    _paso(p)
    assert P.afiliacion(p, vecino) == tipo
    assert P.afiliacion(p, ausente) == P.afiliacion(p, p.j) == ""
    assert not q.hostil and not vecino.hostil and not C.consultar(p)


def test_esperas_independientes_por_patrulla_y_por_oyente_que_rehusa(robot, monkeypatch):
    p = ciudad(robot)
    r = _paso(p)
    q = r.equipos["inquisicion"][0]
    lejos = p.mundo.punto_libre(q.x + 40, q.y)
    assert q.dist(*lejos) > 25
    p.j.x, p.j.y = lejos
    for agente in r.equipos["psiquiatria"]:
        agente.x, agente.y = lejos
    primero = _vecino(p, q, "Leo")
    tiradas = []

    def decidir():
        tiradas.append(1)
        return .999 if len(tiradas) == 1 else 0.

    monkeypatch.setattr(P.AZAR, "random", decidir)
    _paso(p)
    assert len(tiradas) == 1 and not P.afiliacion(p, primero)
    segundo = _vecino(p, q, "Lola")
    _paso(p, 0.)
    _paso(p, 1.)
    assert len(tiradas) == 1 and not P.afiliacion(p, segundo)
    _paso(p, 16.)
    assert len(tiradas) == 2 and P.afiliacion(p, segundo) == "inquisicion"
    assert not P.afiliacion(p, primero)
    _paso(p, 16.)
    assert len(tiradas) == 2 and not P.afiliacion(p, primero)
    primero.x, primero.y = q.x, q.y
    _paso(p, 61.)
    assert len(tiradas) == 3 and P.afiliacion(p, primero) == "inquisicion"
    assert not q.hostil and not primero.hostil and not C.consultar(p)


def test_al_invitar_no_se_para_en_el_carril_si_hay_acera(robot):
    p = ciudad(robot)
    l = p.lugares["tienda_paco"]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    r = _paso(p)
    q = r.equipos["inquisicion"][0]
    q.x, q.y = l.x + 4.4, l.y
    assert p.mundo.superficie(q.x, q.y) == "calzada"
    assert p.mundo.superficie(*p.pos()) == "acera"
    _paso(p, .1)
    assert l.x + 4.1 < q.x < l.x + 4.4
    for _ in range(30):
        _paso(p, .1)
    assert p.mundo.superficie(q.x, q.y) == "acera" and r.cerca(r.caso, q)
    final = q.x, q.y
    _paso(p, .1)
    assert (q.x, q.y) == final
