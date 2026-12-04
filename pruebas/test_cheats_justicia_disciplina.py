"""Denuncia separada de culpa, revisión real y responsabilidad individual."""
import copy
import json

import pytest

from juego import denuncias_npc as D, justicia_npc as J
from juego import justicia_npc_custodia as C, justicia_npc_disciplina as S
from juego import equipo_especial as E, necesidades_npc as N, trucos_policia as TP
from pruebas.test_cheats_justicia_npc import _actor, _base
from pruebas.test_cheats_justicia_rendicion import escena, policia


def caso_falso(robot):
    p = _base(robot)
    l = next(l for l in p.mundo.lugares.values() if l.tipo == 'comisaria')
    acusado = _actor(p)
    acusado.x, acusado.y = p.mundo.punto_libre(l.x + 6, l.y)
    p.j.x, p.j.y = acusado.x + 200, acusado.y
    acusador = _actor(p)
    testigo = _actor(p)
    acusador.x = testigo.x = acusado.x
    acusador.y = testigo.y = acusado.y
    agente = policia(p, acusado)
    c = D.inventar(p, acusado, acusador)
    assert E.fuente_id(testigo) in c['coartadas']
    assert c['estado'] == 'investigando' and J.nivel(p, acusado) == 0
    return p, acusado, acusador, testigo, agente, c, l


def escoltar(p, acusado, agente, c, l):
    assert C.retener_por_denuncia(p, acusado, agente, c['id'])
    for _ in range(1400):
        p.agente_auxilia(agente, .1)
        if C._custodia(acusado)['fase'] == 'retenido':
            break
    assert C._custodia(acusado)['fase'] == 'retenido'
    assert N.dentro(p, acusado) is l and acusado.dist(l.x, l.y) <= 2.5
    assert c['detencion']['agente'] == E.fuente_id(agente)


def revisar(p, testigo, c):
    independiente = policia(p, testigo)
    assert D.agente(p, independiente, 3.1)
    assert c['estado'] == 'falsa_demostrada'
    return independiente


def test_revision_independiente_libera_con_arma_y_conserva_delito_ajeno(robot):
    p, q, acusador, testigo, a, c, l = caso_falso(robot)
    assert J.infraccion(p, q, 1, 'otro_hecho', 'otro_hecho_acreditado')
    antes = p.j.dinero, p.j.puntos_busqueda, q.salud
    escoltar(p, q, a, c, l)
    assert q.arma is None and J.nivel(p, q) == 1
    assert not D.agente(p, a, 10)  # el propio arrestador no puede resolver su caso
    revisar(p, testigo, c)
    assert C._custodia(q)['fase'] == 'libre' and not J.reformado(p, q)
    assert q.arma == 'pistola' and J._estado(q)['puntos'] == 1
    assert J._estado(acusador)['puntos'] == J._estado(a)['puntos'] == 2
    assert not J._estado(a).get('agresores') and not J._estado(acusador).get('agresores')
    assert not getattr(a, 'tr_atacante', False) and S._ficha(p, a)['estado'] == 'amonestado'
    assert (p.j.dinero, p.j.puntos_busqueda, q.salud) == antes
    registros = copy.deepcopy(p.j.honra['disciplina_npc'])
    for _ in range(3):
        assert C.revisar_detencion(p, c['id'], injusta=True)
    assert p.j.honra['disciplina_npc'] == registros and J._estado(a)['puntos'] == 2


def test_sospecha_no_es_culpa_retencion_acotada_y_caso_sigue_abierto(robot):
    p, q, acusador, testigo, a, c, l = caso_falso(robot)
    escoltar(p, q, a, c, l)
    assert not C.revisar_detencion(p, c['id'], injusta=True)
    assert not S.sancionar(p, dict(c, estado='falsa_demostrada'))
    p.pasar_horas(7.9)
    assert C._custodia(q)['fase'] == 'retenido' and J.nivel(p, q) == 0
    p.pasar_horas(.1)
    assert C._custodia(q)['fase'] == 'libre' and q.arma == 'pistola'
    D.paso(p, .1)
    assert c['estado'] == 'investigando' and not S._estado(p)
    p.pasar_horas(41)
    D.paso(p, .1)
    assert c['estado'] == 'sin_pruebas'
    assert not S.sancionar(p, c) and not S._estado(p)
    assert J.nivel(p, a) == J.nivel(p, q) == J.nivel(p, acusador) == 0


def test_decision_imprudente_solo_cerca_una_vez_y_nunca_por_nombre(robot, monkeypatch):
    p, q, acusador, testigo, a, c, l = caso_falso(robot)
    llamadas = []
    monkeypatch.setattr(C.random, 'random', lambda: llamadas.append(True) or 0.)
    a.hostil = True
    a.alt = 20
    assert not C.considerar_detencion(p, q, a, c['id'], .1) and not llamadas
    a.alt = 0
    for _ in range(12):
        assert C.considerar_detencion(p, q, a, c['id'], .1)
    assert not c.get('detencion') and llamadas == [True]
    a.x += 10
    assert not C.considerar_detencion(p, q, a, c['id'], .1)
    a.x -= 10
    for _ in range(13):
        assert C.considerar_detencion(p, q, a, c['id'], .1)
    assert c.get('detencion') and llamadas == [True]
    assert not C.considerar_detencion(p, q, a, c['id'], .1) and llamadas == [True]
    reemplazo = policia(p, q)
    reemplazo.nombre = a.nombre
    assert not D.registrar_detencion(p, c['id'], reemplazo, q)
    assert c['detencion']['agente'] == E.fuente_id(a)


def test_responsabilidad_espera_al_mismo_agente_y_persiste_sin_duplicarlo(robot):
    p, q, acusador, testigo, a, c, l = caso_falso(robot)
    escoltar(p, q, a, c, l)
    token = E.fuente_id(a)
    cuerpo = N.guardar_persona(a)
    p.personas.remove(a)
    revisar(p, testigo, c)
    reemplazo = policia(p, testigo)
    reemplazo.nombre = a.nombre
    assert not S.aplicar(p, reemplazo) and J.nivel(p, reemplazo) == 0
    assert p.j.honra['disciplina_npc'][token]['pendientes'] == [c['id']]
    p.j.honra = json.loads(json.dumps(p.j.honra))
    N.cargar_persona(a, json.loads(json.dumps(cuerpo)))
    p.personas.append(a)
    assert S.aplicar(p, a) and J._estado(a)['puntos'] == 2
    assert S.aplicar(p, a) and J._estado(a)['puntos'] == 2
    assert sum(E.fuente_id(x) == token for x in p.personas) == 1


@pytest.mark.parametrize('vengativo', [False, True])
def test_dos_hallazgos_probados_terminan_carrera_sin_condenar_por_rumor(robot, monkeypatch, vengativo):
    p, q, acusador, testigo, a, c, l = caso_falso(robot)
    escoltar(p, q, a, c, l)
    p.pasar_horas(8)
    segundo = _actor(p)
    segundo.x, segundo.y = a.x, a.y
    acusador.x = testigo.x = a.x
    acusador.y = testigo.y = a.y
    c2 = D.inventar(p, segundo, acusador)
    assert C.retener_por_denuncia(p, segundo, a, c2['id'])
    # Ambos arrestos ocurrieron antes de que una revisión acreditara la falta.
    independiente = policia(p, testigo)
    monkeypatch.setattr(S.random, 'random', lambda: 0.)
    for actual in (c, c2):
        if actual is c2:
            a.hostil = vengativo
        actual['declaraciones'].append(E.fuente_id(testigo))
        assert D._resolver_caso(p, actual, independiente)
    assert S._ficha(p, a)['faltas'] == 2 and S._ficha(p, a)['destituido']
    assert S._ficha(p, a)['estado'] == ('rebelde' if vengativo else 'destituido')
    assert a.tipo == 'civil' and a.arma is None and TP.rebelde(p, a) == vengativo
    assert not C._leal(p, a) and S._ficha(p, a)['arma_retirada'] == 'pistola'


def test_agente_vengativo_puede_rebelarse_tras_hallazgo_real_sin_disparar_a_inocentes(robot, monkeypatch):
    p, q, acusador, testigo, a, c, l = caso_falso(robot)
    escoltar(p, q, a, c, l)
    a.hostil = True
    monkeypatch.setattr(S.random, 'random', lambda: 0.)
    revisar(p, testigo, c)
    assert S.rebelde(p, a) and TP.rebelde(p, a)
    a.x, a.y = acusador.x, acusador.y
    salud = q.salud, testigo.salud
    a.t_disparo = 0
    assert J.persona(p, a, .1)
    assert acusador.salud < 100 and (q.salud, testigo.salud) == salud
    assert a._tr_conflictos_objetivo is acusador


def test_hecho_guardado_no_recrea_victima_y_no_acepta_puntos_inventados(robot):
    p, autor, l = escena(robot)
    h = D._estado(p)['hechos'][0]
    assert not J.denunciado(p, autor)
    victima = next(q for q in p.personas if E.fuente_id(q) == h['victima'])
    p.personas.remove(victima)
    cantidad = len(p.personas)
    assert J.aplicar_hecho(p, autor, 999, h['tipo'], h['evento'], h['victima'])
    assert J._estado(autor)['puntos'] == 1 and len(p.personas) == cantidad
    assert J.aplicar_hecho(p, autor, 1, h['tipo'], h['evento'], h['victima'])
    assert not J.aplicar_hecho(p, autor, 1, h['tipo'], 'inexistente', h['victima'])
    assert not J.aplicar_hecho(p, autor, 1, 'otra_falta', h['evento'], h['victima'])
    assert J._estado(autor)['puntos'] == 1 and not J._estado(autor).get('agresores')
    J._estado(autor)['confesables'] = []
    assert not J.aplicar_hecho(p, autor, 1, h['tipo'], h['evento'], h['victima'])


def test_retencion_jugador_necesita_esposas_reales_y_revision_independiente(robot, monkeypatch):
    from pruebas.test_cheats_entrega_jugador import _cerrar
    p = _base(robot)
    acusador, testigo = _actor(p, dx=1), _actor(p, dx=2)
    a = policia(p, acusador)
    c = D.inventar(p, p.j, acusador)
    assert E.fuente_id(testigo) in c['coartadas']
    a.hostil = True
    monkeypatch.setattr(C.random, 'random', lambda: 0.)
    dinero, armas, puntos = p.j.dinero, copy.deepcopy(p.j.armas), p.j.puntos_busqueda
    for _ in range(11):
        assert C.considerar_detencion(p, p.j, a, c['id'], .1)
    assert not c.get('detencion')
    for _ in range(2):
        assert C.considerar_detencion(p, p.j, a, c['id'], .1)
    assert c['detencion']['acusado'] == 'jugador' and c['detencion']['agente'] == E.fuente_id(a)
    assert c['detencion']['horas_cumplidas'] == 8 and c['estado'] == 'investigando'
    assert (p.j.dinero, p.j.armas, p.j.puntos_busqueda) == (dinero, armas, puntos)
    _cerrar(robot)
    a.hostil = False
    revisar(p, testigo, c)
    assert S._ficha(p, a)['faltas'] == 1 and J._estado(a)['puntos'] == 2
    assert C.revisar_detencion(p, c['id'], injusta=True)
    assert S._ficha(p, a)['faltas'] == 1
    assert (p.j.dinero, p.j.armas, p.j.puntos_busqueda) == (dinero, armas, puntos)


@pytest.mark.parametrize('red', ['servidor', 'enlace'])
def test_no_custodia_ni_responsabilidad_remota(robot, red):
    p, q, acusador, testigo, a, c, l = caso_falso(robot)
    antes = copy.deepcopy(p.j.honra), copy.deepcopy(E.estado(q))
    if red == 'servidor':
        p.en_servidor = True
    else:
        p.app.enlace = object()
    try:
        assert not C.retener_por_denuncia(p, q, a, c['id'])
        assert not C.considerar_detencion(p, q, a, c['id'], .1)
        assert not C.revisar_detencion(p, c['id'], injusta=True)
        assert not S.sancionar(p, c)
        assert (p.j.honra, E.estado(q)) == antes
    finally:
        p.en_servidor, p.app.enlace = False, None
