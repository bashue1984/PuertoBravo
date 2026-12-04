"""Entrega desde el móvil y el trato nativo, con custodia y callbacks reales."""
import json

import pytest

from juego import justicia_entrega as E, menus_juego, menus_justicia, justicia_npc as J
from pruebas.test_cheats_justicia_npc import _base, _actor
from pruebas.test_182_trucos import _poner, _cerrar


def buscado(robot):
    p = _base(robot)
    p.cfg['justicia_carcel'] = False
    p.j.dinero = 5000
    p.poner_busqueda(1)
    p.actualizar_policia(0)
    assert p.j.estrellas == 1
    return p


def test_menu_trato_confesion_antes_de_esposas_y_custodia_real_una_vez(robot):
    p = buscado(robot)
    p.cfg['permitir_trucos'] = True
    _poner(p, 'no_detienen')
    p._trato_policia()
    m = p.app.pila[-1]
    i = next(i for i, o in enumerate(m.opciones) if o.texto == E.tr('Dejar que te detengan'))
    accion = m.opciones[i-1].accion
    assert m.opciones[i-1].texto == E.tr('Confesar y solicitar rehabilitación')
    antes = p.dia * 1440 + p.reloj
    assert accion()
    assert p.j.stats['detenciones'] == 1 and p.j.stats['entregas_voluntarias'] == 1
    assert p.j.stats['rehabilitaciones_voluntarias'] == 1
    assert p.dia * 1440 + p.reloj - antes == pytest.approx(12 * 60)
    assert p.j.dinero < 5000 and p.truco('no_detienen')
    _cerrar(robot)
    p.poner_busqueda(1)
    p.actualizar_policia(0)
    assert not accion() and p.j.stats['detenciones'] == 1


def test_movil_real_no_inventa_agente_y_entrega_fisica_exige_altura(robot):
    p = buscado(robot)
    menus_juego.movil(p)
    m = p.app.pila[-1]
    next(o for o in m.opciones if o.texto == E.tr('Policía: denuncias y entrega voluntaria')).accion()
    llamada = p.app.pila[-1]
    assert not llamada.opciones[0].accion()
    assert not p.rendido and p.j.stats['detenciones'] == 0
    q = _actor(p, 'policia', dx=1)
    assert llamada.opciones[0].accion() and p.rendido['rehabilitacion']
    p.caida = {'alt': 100.0}
    assert not p.agente_detiene(q, 1., 2.)
    assert p.rendido and p.j.stats['detenciones'] == 0
    p.caida = None
    assert p.agente_detiene(q, 1., 1.3)
    assert p.j.stats['detenciones'] == 1


@pytest.mark.parametrize('bloqueo', ['servidor', 'enlace', 'transicion', 'sin_busqueda', 'menu_cerrado'])
def test_confesion_no_funciona_en_estado_cambiado_ni_acusacion_sin_probar(robot, bloqueo):
    p = buscado(robot)
    vivo = [True]
    opcion = E.opcion(p, detenido=True, vigencia=lambda: vivo[0])
    if bloqueo == 'servidor': p.en_servidor = True
    elif bloqueo == 'enlace': p.app.enlace = object()
    elif bloqueo == 'transicion': p.transicion = True
    elif bloqueo == 'sin_busqueda': p.limpiar_busqueda(hablar=False)
    else: vivo[0] = False
    assert not opcion.accion() and p.j.stats['detenciones'] == 0
    p.en_servidor, p.app.enlace, p.transicion = False, None, False


def test_fuego_pnj_mismo_incidente_no_suma_por_cada_tick_ni_recarga(robot):
    from juego import incendios_persistentes as F, equipo_especial as Q
    p = _base(robot)
    p.cfg['permitir_trucos'] = True
    _poner(p, 'fuego_propagable')
    q, victima = _actor(p, 'enemigo', dx=20), _actor(p, dx=8)
    F.ignite(p, victima.x, victima.y, radius=2, damage=2, owner=q)
    F.step(p, .25)
    puntos = J._estado(q)['puntos']
    assert puntos == 1 and victima.salud < 100
    saved = json.loads(json.dumps(F.dump(p)))
    ficha = json.loads(json.dumps(Q.estado(q)))
    F.step(p, .25)
    F.load(p, saved)
    q.equipo_especial = ficha
    F.step(p, .5)
    assert J._estado(q)['puntos'] == puntos and victima.salud < 99.5


def test_entrega_grave_conserva_causa_real_y_conformidad_nativa(robot):
    p = buscado(robot)
    p.cfg['justicia_carcel'] = True
    p.poner_busqueda(5)
    p.actualizar_policia(0)
    assert E.solicitar(p, detenido=True)
    causa = p.jus_causa()
    assert causa and causa['entrega_voluntaria'] and causa['nivel'] == 5
    assert p.j.stats['detenciones'] == p.j.stats['entregas_voluntarias'] == 1
    assert not p.j.stats.get('rehabilitaciones_voluntarias', 0)
    assert json.loads(json.dumps(p.jus()))['causa']['entrega_voluntaria']
    normal, conformidad = p.jus_pide(causa, culpable=True)
    assert 0 < conformidad <= normal and causa['cargos']


def test_retencion_injusta_jugador_registra_oficial_sin_condena_ni_borrar_otro_delito(robot):
    from juego import denuncias_npc as D, equipo_especial as Q
    p = buscado(robot)
    oficial, mentiroso = _actor(p, 'policia', dx=1), _actor(p, dx=2)
    c = D.inventar(p, p.j, mentiroso)
    assert c and not c.get('detencion')
    dinero, armas, puntos, estrellas = p.j.dinero, dict(p.j.armas), p.j.puntos_busqueda, p.j.estrellas
    assert E.retener_por_denuncia(p, oficial, c['id'])
    assert c['detencion']['agente'] == Q.fuente_id(oficial)
    assert c['detencion']['fase'] == 'libre' and c['detencion']['horas_cumplidas'] == 8
    assert (p.j.dinero, p.j.armas, p.j.puntos_busqueda, p.j.estrellas) == (dinero, armas, puntos, estrellas)
    assert not p.jus_causa() and p.j.stats['retenciones_por_denuncia'] == 1
    _cerrar(robot)
    assert not E.retener_por_denuncia(p, oficial, c['id'])


def test_retencion_forzada_respeta_truco_y_distancia_sin_inventar_arresto(robot):
    from juego import denuncias_npc as D
    p = _base(robot)
    oficial, mentiroso = _actor(p, 'policia', dx=1), _actor(p, dx=2)
    c = D.inventar(p, p.j, mentiroso)
    p.cfg['permitir_trucos'] = True
    _poner(p, 'no_detienen')
    assert not E.retener_por_denuncia(p, oficial, c['id']) and not c.get('detencion')
    p.truco_alternar('no_detienen')
    oficial.x += 100
    assert not E.retener_por_denuncia(p, oficial, c['id']) and not c.get('detencion')


@pytest.mark.parametrize('declaracion', ['Declararte inocente', 'No decir nada: que hable tu abogado'])
def test_juicio_real_permite_retirar_confesion_y_no_impone_conformidad(robot, monkeypatch, declaracion):
    from pruebas.test_181_justicia_carcel import _partida, _en_libertad, _ir_al_juzgado, _elegir, _hasta_elegir
    p = _partida(robot)
    c = _en_libertad(robot, p)
    c['entrega_voluntaria'] = True
    p.limpiar_busqueda(hablar=False)
    p.dia, p.reloj = c['juicio'], 9 * 60.
    vistos = []
    original = p.jus_sentencia
    def sentencia(causa, culpable=False, perdon=False):
        vistos.append(culpable)
        return original(causa, culpable, perdon)
    monkeypatch.setattr(p, 'jus_sentencia', sentencia)
    _ir_al_juzgado(robot, p)
    _elegir(robot, 'Entrar a tu juicio')
    _hasta_elegir(robot)
    _elegir(robot, declaracion)
    assert not c['entrega_voluntaria']
    _hasta_elegir(robot)
    _elegir(robot, 'No decir nada más')
    _hasta_elegir(robot)
    assert vistos == [False]


@pytest.mark.parametrize('bloqueo', ['dormido', 'buscado'])
def test_agente_sin_autoridad_no_recibe_entrega_del_jugador(robot, bloqueo):
    p = buscado(robot)
    oficial = _actor(p, 'policia', dx=1)
    if bloqueo == 'dormido':
        oficial.dormido = True
    else:
        victima = _actor(p, dx=2)
        p.herir_por_otro(victima, 1, oficial)
        assert J.denunciado(p, oficial)
    assert not E.solicitar(p) and not p.rendido
    assert p.j.stats['detenciones'] == 0


@pytest.mark.parametrize('modalidad', ['menor', 'juicio', 'acusacion', 'rehabilitacion'])
def test_muerte_natural_durante_custodia_no_inventa_liberacion_juicio_o_rehabilitacion(robot, monkeypatch, modalidad):
    from pruebas.test_ciclo_vida import _base as vida
    from pruebas.test_171_calle import _al_descubierto
    from juego import ciclo_vida as C, denuncias_npc as D
    p = vida(robot, monkeypatch)
    _al_descubierto(p)
    p.cfg['justicia_carcel'] = modalidad == 'juicio'
    cuerpo = C.cuerpo(p)
    C._terminal(cuerpo, 'vejez')
    cuerpo['agonia']['restante'] = 8 * 60 + .5 if modalidad == 'rehabilitacion' else .5
    if modalidad == 'acusacion':
        oficial, mentiroso = _actor(p, 'policia', dx=1), _actor(p, dx=2)
        c = D.inventar(p, p.j, mentiroso)
        assert E.retener_por_denuncia(p, oficial, c['id'])
        assert c['detencion']['fase'] == 'interrumpida' and c['detencion']['horas_cumplidas'] is None
    else:
        p.poner_busqueda(5 if modalidad == 'juicio' else 1)
        p.actualizar_policia(0)
        assert E.solicitar(p, detenido=True)
    assert cuerpo['muerto'] and C.estado(p)['muerte_pendiente']
    assert not p.transicion and not p.jus_causa() and p.app.pila[-1] is p
    assert p.j.stats['detenciones'] == 1 and not p.j.stats.get('rehabilitaciones_voluntarias', 0)
