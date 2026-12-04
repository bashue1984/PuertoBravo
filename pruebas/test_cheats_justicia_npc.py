"""Búsqueda individual real: autores, testigos, respuesta, persistencia y límites."""
import copy
import json

import pytest

from juego import defensa_propia as D, equipo_especial as E, justicia_npc as J
from juego import necesidades_npc as N, trucos_conflictos as C, trucos_policia as P
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_171_calle import _al_descubierto


def _base(robot):
    p = _partida(robot, trucos=False, vida_realista=False, invulnerable=True,
                 helicoptero_policia=False, bomberos_acuden=False)
    _al_descubierto(p)
    p.t_policia = 1e9
    return p


def _actor(p, tipo='civil', dx=3):
    q = Persona(tipo, p.j.x + dx, p.j.y, 'Persona real')
    q.arma, q.salud, q.t_disparo = 'pistola', 100., 0.
    p.personas.append(q)
    return q


@pytest.mark.parametrize('tipo', ['civil', 'enemigo', 'banda', 'policia', 'aliado', 'familiar'])
def test_profesion_no_exime_agresion_real_y_umbral_es_el_nativo(robot, tipo):
    from juego.combate import UMBRAL
    p = _base(robot)
    q = _actor(p, tipo)
    victima = _actor(p, dx=6)
    saldo, jugador = p.j.dinero, (p.j.puntos_busqueda, p.j.estrellas)
    p.herir_por_otro(victima, 1, q)
    assert J.denunciado(p, q) and J.nivel(p, q) == 1 and victima.salud == 99
    assert q in p._agresores(q.x, q.y, 10)
    assert p.j.dinero == saldo and (p.j.puntos_busqueda, p.j.estrellas) == jugador
    assert J.descripcion(p, q).startswith(' ') and '1' in J.descripcion(p, q)
    for n, limite in enumerate(UMBRAL, 1):
        assert J.nivel_por_puntos(limite) == n
        assert J.nivel_por_puntos(limite - .01) == n - 1
    assert J.registrar(p, q, victima, puntos=1000, evento='otra_agresion')
    assert J.nivel(p, q) == len(UMBRAL)
    assert E.estado(q)['justicia_npc']['puntos'] == max(UMBRAL)


def test_ataque_fallido_real_cuenta_una_vez_sin_esperar_muerto(robot, monkeypatch):
    p = _base(robot)
    q, victima = _actor(p, 'enemigo'), _actor(p, dx=8)
    q.activo, q.hostil = True, True
    monkeypatch.setattr(C.random, 'random', lambda: .999)
    C.combatir(p, q, victima, .1)
    assert victima.salud == 100 and J.nivel(p, q) == 1
    puntos = E.estado(q)['justicia_npc']['puntos']
    p.herir_por_otro(victima, 1, q)
    assert victima.salud == 99 and E.estado(q)['justicia_npc']['puntos'] == puntos


def test_victima_puede_defenderse_sin_imputar_al_policia_legal(robot):
    p = _base(robot)
    agresor, victima, agente = _actor(p, 'enemigo'), _actor(p, dx=6), _actor(p, 'policia', dx=9)
    p.herir_por_otro(victima, 1, agresor)
    assert J.legal(p, victima, agresor)
    p.t += 1
    p.herir_por_otro(agresor, 1, victima)
    assert J.nivel(p, victima) == 0
    assert J.legal(p, agente, agresor)
    p.herir_por_otro(agresor, 1, agente)
    assert J.nivel(p, agente) == 0 and J.nivel(p, agresor) == 1
    otra = _actor(p, dx=12)
    p.herir_por_otro(otra, 1, agente)
    assert J.nivel(p, agente) == 1  # ser policía no autoriza dañar a otra persona


def test_ataque_jugador_denunciado_independiente_de_sus_asistencias(robot):
    p = _base(robot)
    p.cfg['defensa_propia'], p.cfg['sin_policia'] = False, True
    q = _actor(p, 'enemigo')
    assert D.recibir(p, q) is False
    assert J.denunciado(p, q) and p.j.puntos_busqueda == 0
    q2 = _actor(p, 'policia', dx=6)
    p.j.estrellas = 2
    D.recibir(p, q2)
    assert J.nivel(p, q2) == 0
    p.j.estrellas = 0
    q2.provocado = True
    D.recibir(p, q2)
    assert J.nivel(p, q2) == 0


@pytest.mark.parametrize('visto', [False, True])
def test_brote_delictivo_real_no_se_justifica_por_defensa_y_exige_testigo(robot, visto):
    from juego import ciclo_vida as V
    p = _base(robot)
    p.cfg['brotes_delictivos'] = True
    q = _actor(p, 'enemigo')
    q.provocado = True
    assert J.legal(p, q, p.j)
    testigo = _actor(p, dx=6)
    if not visto:
        testigo.x += 200
    antes = p.j.puntos_busqueda
    assert V.provocar_brote(p, q, criminal=True)
    assert q.plaga_denunciada is visto
    assert E.estado(q).get('justicia_npc', {}).get('puntos', 0) == (5 if visto else 0)
    assert J.nivel(p, q) == (2 if visto else 0) and p.j.puntos_busqueda == antes


def test_testigos_reales_dormidos_muros_altura_y_humo(robot, monkeypatch):
    p = _base(robot)
    q, victima, testigo = _actor(p, 'enemigo'), _actor(p, dx=6), _actor(p, dx=12)
    p.j.x += 200
    victima.dormido = testigo.dormido = True
    assert not J.observado(p, q, victima)
    testigo.dormido = False
    assert J.observado(p, q, victima)
    E.estado(testigo)['aturdido'] = 2
    assert not J.observado(p, q, victima)
    E.estado(testigo)['aturdido'] = 0
    testigo.alt = 100
    assert not J.observado(p, q, victima)
    testigo.alt = 0
    superficie = p.mundo.superficie
    pared = (q.x + testigo.x) / 2
    with monkeypatch.context() as m:
        m.setattr(p.mundo, 'superficie', lambda x,y: 'pared' if abs(x-pared)<.6 else superficie(x,y))
        assert not J.observado(p, q, victima)
    assert J.observado(p, q, victima)
    p._estallar(dict(arma='especial_humo', x=pared, y=q.y, z=0, radio=8, dano=0, jugador=False))
    assert not J.observado(p, q, victima)


def test_crimen_oculto_no_cuenta_y_victima_consciente_si_denuncia(robot):
    p = _base(robot)
    q, victima = _actor(p, 'enemigo'), _actor(p, dx=6)
    p.j.x += 200
    victima.dormido = True
    p.herir_por_otro(victima, 1, q)
    assert victima.salud == 99 and J.nivel(p, q) == 0
    victima.dormido = False
    p.t += 1
    p.herir_por_otro(victima, 1, q)
    assert victima.salud == 98 and J.nivel(p, q) == 1


def test_impacto_fatal_conserva_testimonio_previo_y_severidad_una_vez(robot):
    p = _base(robot)
    q, victima = _actor(p, 'enemigo'), _actor(p, dx=6)
    p.j.x += 200
    assert J.observado(p, q, victima)
    with J.con_evento(p, 'impacto:fatal', testigo=True):
        p.herir_por_otro(victima, 100, q)
        assert victima.muerto and E.estado(q)['justicia_npc']['puntos'] == 3
        assert not J.registrar(p, q, victima, puntos=3)
    assert E.estado(q)['justicia_npc']['puntos'] == 3 and p.j.puntos_busqueda == 0


def test_conductor_no_se_denuncia_a_traves_de_su_propia_patrulla(robot):
    p = _base(robot)
    q, victima = _actor(p), _actor(p, dx=6)
    v = p.crear_vehiculo('patrulla', q.x, q.y, 0, 'policia')
    v.pasajeros, v.ocupado = [q], True
    p.j.x += 200
    victima.dormido = True
    assert p.es_patrulla(v) and not J.observado(p, q, victima)
    pasajero = _actor(p, dx=4)
    v.pasajeros.append(pasajero)
    assert J.observado(p, q, victima)  # un segundo actor real sí puede denunciar


def test_evento_compartido_no_duplica_dano_y_restaura_contexto(robot):
    p = _base(robot)
    q, victima = _actor(p, 'enemigo'), _actor(p, dx=6)
    with J.con_evento(p, 'vehiculo:UUID:1'):
        p.herir_por_otro(victima, 1, q)
        assert not J.registrar(p, q, victima, testigo=True, evento=J.evento_actual(p))
        with pytest.raises(ValueError):
            with J.con_evento(p, 'otro', testigo=False):
                raise ValueError('restaurar')
        assert J.evento_actual(p) == 'vehiculo:UUID:1'
    assert J.evento_actual(p) is None and not hasattr(p, '_justicia_npc_testigo')
    assert E.estado(q)['justicia_npc']['puntos'] == 1


def test_conductor_real_se_trata_como_coche_hasta_desembarcar(robot):
    p = _base(robot)
    q, victima = _actor(p, 'enemigo'), _actor(p, dx=6)
    p.herir_por_otro(victima, 1, q)
    v = p.crear_vehiculo('sedan', q.x, q.y, 0, 'trafico')
    v.pasajeros = [q]
    assert q in p.personas and J.denunciado(p, q)
    assert q not in p._agresores(q.x, q.y, 30)
    v.pasajeros = []
    assert q in p._agresores(q.x, q.y, 30)


def test_registro_json_y_guardado_nativo_no_resucitan_ni_contaminan_otra_persona(robot):
    p = _base(robot)
    q, victima = _actor(p, 'enemigo'), _actor(p, dx=6)
    p.herir_por_otro(victima, 1, q)
    token = E.fuente_id(q)
    guardado = json.loads(json.dumps(N.guardar_persona(q)))
    q.equipo_especial = {}
    N.cargar_persona(q, guardado)
    assert E.fuente_id(q) == token and J.nivel(p, q) == 1
    otro = _actor(p, 'enemigo', dx=9)
    assert J.nivel(p, otro) == 0
    N.cargar_persona(q, {})
    assert J.nivel(p, q) == 0
    N.cargar_persona(q, guardado)
    p.personas.remove(q)
    assert not J.registrar(p, q, victima, testigo=True, evento='ausente')
    assert q not in p.personas


@pytest.mark.parametrize('conexion', ['servidor', 'pendiente', 'anfitrion'])
def test_no_mutacion_de_npc_en_red(robot, monkeypatch, conexion):
    p = _base(robot)
    q, victima = _actor(p, 'enemigo'), _actor(p, dx=6)
    if conexion == 'servidor': p.en_servidor = True
    elif conexion == 'pendiente': p.app.enlace = object()
    else: monkeypatch.setattr(p, 'es_anfitrion', lambda: True)
    antes = copy.deepcopy(getattr(q, 'equipo_especial', None))
    assert not J.registrar(p, q, victima, testigo=True) and not J.observado(p, q, victima)
    assert J.nivel(p, q) == 0 and J.descripcion(p, q) == ''
    assert getattr(q, 'equipo_especial', None) == antes
    p.en_servidor, p.app.enlace = False, None


def test_rebelde_sin_denuncia_no_atrae_agente_y_delito_observado_si(robot, monkeypatch):
    from pruebas.test_cheats_policia import _rebelde
    p = _base(robot)
    p.cfg['permitir_trucos'] = True
    q = _rebelde(p, monkeypatch)
    victima = _actor(p, dx=13)
    victima.dormido = True
    p.j.x += 200
    P._delito(p, q, victima)
    assert not J.denunciado(p, q)
    leal = Persona('policia', q.x + 5, q.y, 'Agente leal')
    leal.arma, leal.t_disparo = 'pistola', 0
    p.personas.append(leal)
    P.persona(p, leal, .1)
    assert getattr(leal, '_tr_conflictos_objetivo', None) is None
    p.t += 1
    victima.dormido = False
    P._delito(p, q, victima)
    assert J.denunciado(p, q) and q in p._agresores(q.x, q.y, 30)
    v = p.crear_vehiculo('sedan', q.x, q.y, 0, 'trafico')
    v.pasajeros = [q]
    P.persona(p, leal, .1)
    assert getattr(leal, '_tr_conflictos_objetivo', None) is None
    v.pasajeros = []
    P.persona(p, leal, .1)
    assert leal._tr_conflictos_objetivo is q and J.nivel(p, leal) == 0


@pytest.mark.parametrize('visto', [False, True])
def test_gas_real_conserva_denuncia_de_lanzamiento_y_no_cobra_cada_tick(robot, visto):
    p = _base(robot)
    q, victima = _actor(p, 'enemigo'), _actor(p, dx=15)
    q.arma, q.activo, q.hostil = 'especial_gas_indoloro', True, True
    p.j.x += 200
    victima.dormido = not visto
    assert E.turno_npc(p, q, .1, victima)
    assert len(p.explosiones) == 1
    e = p.explosiones[0]
    assert e['jn_testigo'] is visto and J.nivel(p, q) == int(visto)
    p.actualizar_combate(e['t'] + .01)
    assert victima.salud < 100
    saved = json.loads(json.dumps(E.guardar(p)))
    assert all(f['jn_testigo'] is visto for fs in saved.values() for f in fs)
    E.cargar(p, saved)
    victima.dormido = False
    anterior = victima.salud
    E.paso(p, .5)
    assert victima.salud < anterior and J.nivel(p, q) == int(visto)
    assert E.estado(q).get('justicia_npc', {}).get('puntos', 0) == int(visto)


def test_fuente_de_fuego_no_observada_no_inventa_denuncia_posterior(robot):
    from juego import incendios_persistentes as F
    p = _base(robot)
    p.cfg['permitir_trucos'] = True
    _poner(p, 'fuego_propagable')
    q, victima = _actor(p, 'enemigo'), _actor(p, dx=9)
    p.j.x += 200
    F.ignite(p, victima.x, victima.y, owner=q, culpable=False)
    F.step(p, .25)
    assert victima.salud < 100 and J.nivel(p, q) == 0
    assert not getattr(p, '_riesgo_sin_testigo', False)
