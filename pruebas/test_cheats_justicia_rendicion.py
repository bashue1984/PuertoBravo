"""Confesión propia, agente real, escolta y cumplimiento sin premios inventados."""
import copy
import json

import pytest

from juego import justicia_npc as J, justicia_npc_custodia as C
from juego import equipo_especial as E, necesidades_npc as N
from juego.entidades import Persona
from pruebas.test_cheats_justicia_npc import _base, _actor
from pruebas.test_182_trucos import _poner


def escena(robot):
    p = _base(robot)
    l = next(l for l in p.mundo.lugares.values() if l.tipo == 'comisaria')
    q = _actor(p)
    q.x, q.y = p.mundo.punto_libre(l.x + 6, l.y)
    victima = _actor(p)
    victima.x, victima.y = q.x + 1, q.y
    p.j.x, p.j.y = q.x + 200, q.y
    victima.dormido = True
    p.herir_por_otro(victima, 1, q)
    assert J.nivel(p, q) == 0
    return p, q, l


def policia(p, q):
    agente = Persona('policia', q.x, q.y, 'Agente real')
    agente.arma, agente.t_disparo = 'pistola', 0.
    p.personas.append(agente)
    return agente


def ingresar(p, q, l):
    assert J.confesar(p, q)
    a = policia(p, q)
    inicio = q.x, q.y
    for _ in range(1400):
        p.agente_auxilia(a, .1)
        if C._custodia(q).get('fase') == 'custodia':
            break
    assert C._custodia(q)['fase'] == 'custodia'
    assert (q.x, q.y) != inicio and q.dist(l.x, l.y) <= 2.5
    assert N.dentro(p, q) is l and not q.muerto and q in p.personas
    return a


def test_confesion_es_deliberada_y_sin_policia_no_hay_arresto_ni_amnistia(robot):
    p, q, l = escena(robot)
    antes = len(p.personas), p.j.dinero, copy.deepcopy(p.j.stats)
    assert J._estado(q)['confesables'] and not J.denunciado(p, q)
    assert J.confesar(p, q) and J.denunciado(p, q)
    assert J.sometido(p, q) and q not in p._agresores(q.x, q.y, 40)
    p.pasar_horas(24)
    assert C._custodia(q)['fase'] == 'entrega' and J.nivel(p, q) == 1
    assert not J.confesar(p, q)
    assert (len(p.personas), p.j.dinero, p.j.stats) == antes


def test_agente_real_escolta_y_custodia_cumplida_solo_una_vez(robot):
    p, q, l = escena(robot)
    antes = p.j.dinero, copy.deepcopy(p.j.stats), q.salud
    ingresar(p, q, l)
    c = C._custodia(q)
    assert c['incautada'] == 'pistola' and q.arma is None
    assert 0 < c['pena'] < c['pena_sin_rebaja'] and c['programa_requerido'] == 240
    assert J.nivel(p, q) == 1 and not c['rehabilitado']
    q.hambre = q.sed = q.sueno = q.suciedad = 90
    p.pasar_horas((c['pena'] - 1) / 60)
    assert c['fase'] == 'custodia' and J.nivel(p, q) == 1
    assert q.hambre < 90 and q.sueno < 90 and q.salud == antes[2]
    p.pasar_horas(1 / 60)
    assert c['fase'] == 'libre' and J.reformado(p, q) and J.nivel(p, q) == 0
    assert not N.oculto(p, q) and q in p.personas and not q.muerto
    assert not J.confesar(p, q)
    p.pasar_horas(24)
    assert (p.j.dinero, p.j.stats, q.salud) == antes


def test_cop_muro_altura_incapacidad_no_fingen_esposas(robot, monkeypatch):
    p, q, l = escena(robot)
    assert J.confesar(p, q)
    a = policia(p, q)
    a.alt = 100
    assert not J.agente_rendicion(p, a, 2)
    a.alt = 0
    E.estado(a)['aturdido'] = 10
    assert not J.agente_rendicion(p, a, 2)
    E.estado(a)['aturdido'] = 0
    with monkeypatch.context() as m:
        m.setattr(p.mundo, 'superficie', lambda x, y: 'pared')
        assert not J.agente_rendicion(p, a, 2)
    assert C._custodia(q)['fase'] == 'entrega' and C._custodia(q)['esposas'] == 0
    assert J.agente_rendicion(p, a, 1.2)
    assert C._custodia(q)['fase'] == 'entrega'
    a.x += 10
    assert J.agente_rendicion(p, a, .1)
    assert C._custodia(q)['esposas'] == 0


def test_custodia_guardado_real_identidad_y_carga_antigua_limpia(robot):
    p, q, l = escena(robot)
    ingresar(p, q, l)
    p.pasar_horas(1)
    token, tiempo = E.fuente_id(q), C._custodia(q)['tiempo']
    d = json.loads(json.dumps(N.guardar(p)))
    p.personas = []
    N.cargar(p, d)
    N.restaurar(p)
    restaurado = next(q for q in p.personas if E.fuente_id(q) == token)
    assert C._custodia(restaurado)['tiempo'] == tiempo and N.dentro(p, restaurado) is l
    N.restaurar(p)
    assert sum(E.fuente_id(q) == token for q in p.personas) == 1
    N.cargar(p, None)
    assert not J.sometido(p, restaurado) and J.nivel(p, restaurado) == 0


def test_decision_moral_no_cada_frame_y_nunca_en_red(robot, monkeypatch):
    p, q, l = escena(robot)
    llamadas = []
    monkeypatch.setattr(C.random, 'random', lambda: llamadas.append(True) or 0.)
    J.avanzar(p, 29)
    assert not llamadas and not J.sometido(p, q)
    J.avanzar(p, 1)
    assert llamadas == [True] and J.sometido(p, q)
    for _ in range(100):
        J.avanzar(p, .01)
    assert llamadas == [True]
    p.app.enlace = object()
    try:
        antes = copy.deepcopy(E.estado(q))
        assert not J.confesar(p, q) and not J.agente_rendicion(p, policia(p, q), 10)
        J.avanzar(p, 10000)
        assert E.estado(q) == antes
    finally:
        p.app.enlace = None


def test_custodia_mundo_cero_pausa_fotogramas_pero_salto_explicito_cuenta(robot):
    p, q, l = escena(robot)
    ingresar(p, q, l)
    p.cfg['permitir_trucos'] = True
    _poner(p, 'velocidad_mundo')
    p.tru()['velocidad'] = 0
    antes = C._custodia(q)['tiempo'], p.reloj
    robot.frames(20, dt=.05)
    assert (C._custodia(q)['tiempo'], p.reloj) == antes
    p.pasar_horas(1)
    assert C._custodia(q)['tiempo'] == pytest.approx(antes[0] + 60)


def test_custodia_en_otro_mapa_avanza_sin_copias_y_no_revive_muertos(robot):
    p, q, l = escena(robot)
    ingresar(p, q, l)
    origen, token = p.mundo.id, E.fuente_id(q)
    pena = C._custodia(q)['pena']
    destino = next(m for m in p.mapas.values() if m.id != origen and m.tipo == 'ciudad')
    p.cambiar_mapa(destino.id, *destino.punto_libre(30, 30))
    assert not any(getattr(a, 'equipo_especial', {}).get('id_fuente') == token for a in p.personas)
    p.pasar_horas(pena / 60)
    p.cambiar_mapa(origen, *p.mapas[origen].punto_libre(l.x + 5, l.y))
    mismos = [a for a in p.personas if getattr(a, 'equipo_especial', {}).get('id_fuente') == token]
    assert len(mismos) == 1 and J.reformado(p, mismos[0]) and J.nivel(p, mismos[0]) == 0
    mismos[0].muerto, mismos[0].salud = True, 0
    p.cambiar_mapa(destino.id, *destino.punto_libre(30, 30))
    p.cambiar_mapa(origen, *p.mapas[origen].punto_libre(l.x + 5, l.y))
    assert not any(getattr(a, 'equipo_especial', {}).get('id_fuente') == token for a in p.personas)


def test_cuidados_de_custodia_evitan_hambre_durante_servicio_no_despues(robot, monkeypatch):
    from juego import ciclo_vida as CV

    p, q, l = escena(robot)
    ingresar(p, q, l)
    p.personas = [q]
    p.cfg['vida_realista'] = True
    p.cfg['brotes_ficticios'] = p.cfg['brotes_delictivos'] = False
    p.cfg['velocidad_edad'] = 1.
    q.ciclo_vida = CV.nuevo_cuerpo(p, edad=30)
    q.ciclo_vida['limite_dias'] = 90 * CV.ANIO
    q.dormido = q.inconsciente = False
    q.t_gas = 0.
    q.tr_bolsillo = {'dinero': 0, 'objetos': []}
    q.dinero = 0
    q.necesidades_compras = 0
    # El salto cruza medianoches: una vez libre, sigue buscando comida, agua
    # y descanso. En esta escena no hay servicios abiertos fuera del centro;
    # quedarse sin dinero no bastaría, pues también existen cuidados gratis.
    cerrados = set()

    def abierto(lugar):
        if lugar is l:
            return True
        cerrados.add(lugar.id)
        return False

    monkeypatch.setattr(p, 'lugar_abierto', abierto)
    assert CV.etapa(p, q) == 'adulto' and not q.ciclo_vida['enfermedad']
    assert C.atendido(p, q)
    q.hambre = q.sed = q.sueno = q.suciedad = 95.
    salud = q.salud
    p.pasar_horas(1)
    assert C._custodia(q)['fase'] == 'custodia'
    assert q.salud == salud and q.hambre < 95 and q.sed < 95
    restante = C._custodia(q)['pena'] - C._custodia(q)['tiempo']
    sueno_al_salir = max(0., q.sueno - restante*100/480)
    sueno_despues = min(100., sueno_al_salir + 48*60*N.SUENO_POR_MINUTO)
    p.pasar_horas(restante/60 + 48)
    assert C._custodia(q)['fase'] == 'libre' and not N.oculto(p, q)
    assert N._libre(p, q) and cerrados and not q.necesidades_npc.get('fase')
    assert q.tr_bolsillo == {'dinero': 0, 'objetos': []} and q.dinero == 0
    assert q.necesidades_compras == 0 and not getattr(q, 'necesidades_ayuda_dia', None)
    assert q.hambre > 95 and q.sed == 100 and q.sueno == pytest.approx(sueno_despues)
    assert 10 <= q.salud < salud  # las 48 horas libres no reciben cuidados del centro
