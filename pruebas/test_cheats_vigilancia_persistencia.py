"""Dispositivos ligados a cuerpos reales y serializadores nativos, sin reemplazos."""
import copy
import math

import pytest

from juego import vigilancia_bugs as V, equipo_especial as E, cifrado
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida


def _inicio(robot):
    return _partida(robot, trucos=False, vida_realista=False, combustible=False,
                    averias=False, vuelo_real=False, vuelo_combustible=False)


def _persona(p, nombre='Persona vigilada'):
    x, y = p.mundo.punto_libre(*p.pos())
    q = Persona('civil', x, y, nombre)
    p.personas.append(q)
    return q


def _cargar(robot, p, tmp_path):
    ruta = tmp_path / 'bugs.pbs'
    cifrado.escribir_json(str(ruta), p.a_dict(), cifrado=True)
    robot.app.empezar_partida(cifrado.leer_json(str(ruta)))
    return robot.p


def test_persona_camino_real_guardado_cifrado_y_mismo_nombre_no_suplantan(robot, tmp_path):
    p = _inicio(robot)
    q = _persona(p)
    r = V.plantar_objetivo(p, q)
    assert r and V.plantar_objetivo(p, q) is r
    token = E.estado(q)['id_fuente']
    inicio = q.x, q.y
    destinos = [(q.x + dx, q.y + dy) for dx, dy in ((3, 0), (-3, 0), (0, 3), (0, -3))]
    destino = next(xy for xy in destinos if p.mundo.transitable(*xy))
    p._andar_hacia(q, *destino, 3., .2)
    assert (q.x, q.y) != inicio
    assert V.posicion(p, r['id'])[:2] == (q.x, q.y)
    xy = q.x, q.y
    p = _cargar(robot, p, tmp_path)
    nuevo = V.resolver(p, r['id'])
    assert nuevo is not None and nuevo is not q and E.estado(nuevo)['id_fuente'] == token
    assert (nuevo.x, nuevo.y) == xy and not p.cfg['vida_realista']
    ajeno = _persona(p, nuevo.nombre)
    assert V.resolver(p, r['id']) is nuevo and ajeno is not nuevo
    p.herir_por_otro(nuevo, nuevo.salud + 1, None)
    assert nuevo.muerto and V.resolver(p, r['id']) is None
    p = _cargar(robot, p, tmp_path)
    assert V.resolver(p, r['id']) is None
    assert not any(E.estado(a).get('id_fuente') == token for a in p.personas)


@pytest.mark.parametrize('ia', ['trafico', 'aparcado'])
def test_vehiculo_normal_sin_realismo_conserva_dispositivo_y_cuerpo_guardado(robot, tmp_path, ia):
    p = _inicio(robot)
    punto = p._punto_llegada(*p.pos())
    assert punto is not None
    v = p.crear_vehiculo('sedan', *punto, ia)
    v.ocupado = ia == 'trafico'
    v.vel = 8. if ia == 'trafico' else 0.
    r = V.plantar_objetivo(p, v)
    assert r
    token = E.estado(v)['bug_portador']
    antes = v.x, v.y
    p.actualizar_vehiculos(.05)
    if ia == 'trafico':
        assert math.dist(antes, (v.x, v.y)) > 0
    assert V.posicion(p, r['id'])[:2] == (v.x, v.y)
    xy, salud = (v.x, v.y), v.salud
    p = _cargar(robot, p, tmp_path)
    nuevo = V.resolver(p, r['id'])
    assert nuevo is not None and nuevo is not v
    assert E.estado(nuevo)['bug_portador'] == token and nuevo.salud == salud
    assert (nuevo.x, nuevo.y) == xy and nuevo.ia == ia
    assert not p.cfg['averias'] and not p.cfg['combustible']
    ajeno = p.crear_vehiculo('sedan', nuevo.x, nuevo.y, 0, ia)
    p.quitar_vehiculo(nuevo)
    assert V.resolver(p, r['id']) is None and not E.estado(ajeno).get('bug_portador')


def test_portadores_fuera_de_mapa_no_dan_senal_y_vuelven_con_identidad(robot, tmp_path):
    p = _inicio(robot)
    q = _persona(p)
    v = p.crear_vehiculo('sedan', q.x + 12, q.y, 0, 'aparcado')
    filas = [V.plantar_objetivo(p, q), V.plantar_objetivo(p, v)]
    ids = [r['id'] for r in filas]
    tokens = [r['objetivo'] for r in filas]
    origen = p.mundo.id
    p.cambiar_mapa('monteferro', 100., 100.)
    assert all(V.posicion(p, ident) is None and V.resolver(p, ident) is None for ident in ids)
    p = _cargar(robot, p, tmp_path)
    assert all(V.posicion(p, ident) is None for ident in ids)
    p.cambiar_mapa(origen, 100., 100.)
    assert all(V.resolver(p, ident) is not None for ident in ids)
    assert [V.fila(p, ident)['objetivo'] for ident in ids] == tokens
    assert len([r for r in V.dispositivos(p) if r['id'] in ids]) == 2


def test_vehiculo_guardado_en_garaje_pausa_hasta_sacar_el_portador_exacto(robot):
    p = _inicio(robot)
    x, y = p.pos()
    v = p.crear_vehiculo('sedan', x + 6, y, 0, 'aparcado')
    r = V.plantar_objetivo(p, v)
    ficha = p._ficha_garaje(v)
    assert ficha['equipo_especial']['bug_portador'] == r['objetivo']
    p.quitar_vehiculo(v)
    assert V.posicion(p, r['id']) is None
    ajeno = p.crear_vehiculo('sedan', x + 6, y, 0, 'aparcado')
    assert V.resolver(p, r['id']) is None
    nuevo = p._veh_de_dict(ficha, x + 6, y)
    assert nuevo is not v and nuevo is not ajeno and V.resolver(p, r['id']) is nuevo


def test_edificio_real_no_sigue_al_jugador_al_cambiar_localidad(robot, tmp_path):
    p = _inicio(robot)
    l = next(o for o in V.objetivos(p) if getattr(o, 'id', None) == 'banco')
    r = V.plantar_objetivo(p, l)
    assert V.posicion(p, r['id'])[:2] == (l.x, l.y)
    p = _cargar(robot, p, tmp_path)
    assert V.resolver(p, r['id']) is p.lugares[l.id]
    original = copy.deepcopy(V.fila(p, r['id']))
    p.cambiar_mapa('monteferro', 100., 100.)
    assert V.resolver(p, r['id']) is None and V.posicion(p, r['id']) is None
    assert V.fila(p, r['id']) == original


def test_guardado_antiguo_sin_equipo_no_hereda_registro_de_otra_partida(robot):
    p = _inicio(robot)
    q = _persona(p)
    r = V.plantar_objetivo(p, q)
    d = p.a_dict()
    d['jugador'].pop('equipo_especial')
    d.pop('necesidades_npc')
    p.cargar_dict(d)
    assert V.dispositivos(p) == [] and V.resolver(p, r['id']) is None
    assert not E.estado(q).get('id_fuente')


def test_poblacion_conserva_portadores_activos_a_distancia_y_libera_desactivados(robot):
    p = _inicio(robot)
    q = _persona(p)
    v = p.crear_vehiculo('sedan', q.x + 6, q.y, 0, 'aparcado')
    fila_q, fila_v = V.plantar_objetivo(p, q), V.plantar_objetivo(p, v)
    esquinas = [(10., 10.), (10., p.mundo.alto - 10), (p.mundo.ancho - 10, 10.),
                (p.mundo.ancho - 10, p.mundo.alto - 10)]
    p.j.x, p.j.y = p.mundo.punto_libre(*max(esquinas, key=lambda xy: q.dist(*xy)))
    assert q.dist(*p.pos()) > 500 and v.dist(*p.pos()) > 500
    p._poblar()
    assert q in p.personas and v in p.vehiculos and not v.muerto
    assert V.resolver(p, fila_q['id']) is q and V.resolver(p, fila_v['id']) is v
    assert V.desactivar(p, fila_q['id']) and V.desactivar(p, fila_v['id'])
    p._poblar()
    assert q not in p.personas and v not in p.vehiculos
    assert V.resolver(p, fila_q['id']) is None and V.resolver(p, fila_v['id']) is None


def test_plaza_nativa_guardada_no_crea_doble_vehiculo_al_repoblar(robot, tmp_path):
    p = _inicio(robot)
    l = next(l for l in p.mundo.lugares.values() if l.get('vehiculo') in p.modelos)
    p.j.x, p.j.y = l.x, l.y
    p._poblar()
    clave = 'L:' + l.id
    v = p.plazas_activas[clave]
    assert v.plaza == clave
    r = V.plantar_objetivo(p, v)
    p = _cargar(robot, p, tmp_path)
    nuevo = V.resolver(p, r['id'])
    assert nuevo is not None and nuevo is not v and nuevo.plaza == clave
    assert p.plazas_activas[clave] is nuevo
    p._poblar()
    assert [v for v in p.vehiculos if v.plaza == clave] == [nuevo]
