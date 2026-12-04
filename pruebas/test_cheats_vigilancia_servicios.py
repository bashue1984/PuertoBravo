"""Información de dispositivos reales, despacho y respuesta sin delitos inventados."""
import copy

import pytest

from juego import vigilancia_bugs as V, equipo_especial as E, justicia_npc as J
from juego.entidades import Persona
from pruebas.test_cheats_justicia_npc import _base
from pruebas.test_182_trucos import _poner


def _mundo(robot):
    p = _base(robot)
    p.personas.clear()
    for v in list(p.vehiculos):
        p.quitar_vehiculo(v)
    return p


def _npc(p, tipo='civil', dx=2.):
    q = Persona(tipo, p.j.x+dx, p.j.y, 'Persona de prueba')
    q.activo, q.hostil, q.arma = False, False, 'punos'
    q.dinero = 17
    p.personas.append(q)
    return q


@pytest.mark.parametrize('tipo,servicio', [('policia', 'policia'), ('medico', 'medico'), ('bombero', 'bomberos'), ('civil', 'npc')])
def test_todos_pueden_plantar_sin_encender_trucos_y_se_descubren_fisicamente(robot, tipo, servicio):
    p = _mundo(robot)
    q = _npc(p, tipo)
    r = V.plantar_npc(p, q, p.j)
    assert r and r['servicio'] == servicio and r['propietario'] == E.fuente_id(q)
    assert V.plantar_npc(p, q, p.j) is r and len(V._filas(p)) == 1
    assert not V.dispositivos(p) and not p.cfg['permitir_trucos']
    assert V.descubrir(p) == 1 and V.descubrir(p) == 0
    assert V.dispositivos(p) == [r]
    assert V.contramedida(p, r['id'], 'desactivar')
    assert not V.activo(p, r['id']) and not V.contramedida(p, r['id'], 'normal')


def test_npc_plantan_por_situacion_real_no_por_azar_y_no_con_tiempo_parado(robot):
    p = _mundo(robot)
    q = _npc(p)
    V.paso(p, 0)
    assert not V._estado(p)
    V.paso(p, 30.)
    assert not V._filas(p)
    q.hostil, q.provocado = True, True
    V.paso(p, 30.)
    assert len(V._filas(p)) == 1 and V._filas(p)[0]['objetivo'] == 'jugador'
    V.paso(p, 30.)
    assert len(V._filas(p)) == 1
    assert p.j.puntos_busqueda == J.nivel(p, q) == 0


def test_policia_planta_sobre_busqueda_existente_y_no_inventa_cargos(robot):
    p = _mundo(robot)
    q = _npc(p, 'policia')
    p.j.estrellas, p.j.puntos_busqueda = 1, 2
    V.paso(p, 30.)
    r = next(r for r in V._filas(p) if r['tipo'] == 'jugador')
    assert r['servicio'] == 'policia' and r['propietario'] == E.fuente_id(q)
    assert p.j.puntos_busqueda == 2 and not p.j.honra.get('denuncias')


def test_oportunidad_fisica_respeta_altura_pared_y_incapacidad(robot, monkeypatch):
    p = _mundo(robot)
    q = _npc(p)
    q.alt = 20
    assert V.plantar_npc(p, q, p.j) is None
    q.alt = 0
    original = p.mundo.superficie
    monkeypatch.setattr(p.mundo, 'superficie', lambda x,y: 'pared' if abs(x-(p.j.x+1)) < .3 else original(x,y))
    assert V.plantar_npc(p, q, p.j) is None
    monkeypatch.setattr(p.mundo, 'superficie', original)
    q.dormido = True
    assert V.plantar_npc(p, q, p.j) is None


def test_proteccion_del_jugador_no_blinda_los_dispositivos_ajenos(robot):
    p = _mundo(robot)
    q = _npc(p)
    propio = V.plantar_objetivo(p, q)
    ajeno = V.plantar_npc(p, q, p.j)
    p.cfg['permitir_trucos'] = True
    _poner(p, 'bugs_protegidos')
    assert not V.desactivar(p, propio['id'], q)
    V.descubrir(p)
    assert V.contramedida(p, ajeno['id'], 'desactivar')
    assert V.activo(p, propio['id'])
    p.truco_alternar('bugs_protegidos')
    assert V.desactivar(p, propio['id'], q)


def test_pista_real_impide_despiste_musica_y_mentiras_no_son_contacto(robot):
    p = _mundo(robot)
    q = _npc(p, 'policia')
    r = V.plantar_npc(p, q, p.j)
    V.descubrir(p)
    q.x -= 200
    p.j.estrellas, p.j.puntos_busqueda = 1, 2
    p.patrulla_enviada, p.t_evasion = True, 8.
    V.paso(p, 1.)
    assert V.contacto_policia(p)
    p.actualizar_policia(1.)
    assert p.t_evasion == 0 and p.j.puntos_busqueda == 2
    assert V.contramedida(p, r['id'], 'musica')
    V.paso(p, 1.)
    assert not V.contacto_policia(p) and r['informe'] is None
    p.actualizar_policia(1.)
    assert p.t_evasion == 1.
    assert V.contramedida(p, r['id'], 'falso')
    V.paso(p, 1.)
    assert r['informe']['falso'] and not V.contacto_policia(p)
    assert p.j.puntos_busqueda == 2 and not p.j.honra.get('denuncias')


@pytest.mark.parametrize('modelo,servicio', [('patrulla', 'policia'), ('ambulancia', 'medico'), ('bomberos', 'bomberos')])
def test_servicios_plantan_con_tripulacion_y_la_mentira_cambia_mando_nativo(robot, modelo, servicio):
    p = _mundo(robot)
    v = p.crear_vehiculo(modelo, p.j.x+3, p.j.y, 0, 'aparcado')
    assert V.plantar_npc(p, v, p.j) is None
    v.ocupado = True
    if modelo == 'patrulla':
        v.ia = 'policia'
    r = V.plantar_npc(p, v, p.j)
    assert r and r['servicio'] == servicio
    V.descubrir(p)
    p.j.x += 200  # la unidad no puede refutarlo viéndote delante
    assert V.contramedida(p, r['id'], 'falso')
    V.paso(p, 1.)
    antes = v.x, v.y, v.salud, p.j.puntos_busqueda
    mando = V.mando_vehiculo(p, v, .05)
    assert mando is not None and callable(mando[1])
    assert (v.x, v.y, v.salud, p.j.puntos_busqueda) == antes  # un mando, ningún movimiento adicional
    assert V.contramedida(p, r['id'], 'musica')
    assert V.mando_vehiculo(p, v, .05) is None
    assert not p.ambulancia and not p.vc_bomberos  # la mentira no fabrica víctimas ni incendios


def test_aviso_medico_usa_herido_real_y_acorta_salida_sin_curar_a_distancia(robot, monkeypatch):
    from juego import calle
    p = _mundo(robot)
    p.cfg['ambulancias'] = True
    q = _npc(p, 'medico')
    r = V.plantar_npc(p, q, p.j)
    p.j.salud = 60
    monkeypatch.setattr(calle.random, 'random', lambda: 0.)
    V.paso(p, 1.)
    assert r['informe']['tipo'] == 'persona'
    assert p.ambulancia and p.ambulancia['estado'] == 'espera' and p.ambulancia['t'] <= 2
    assert (p.ambulancia['x'], p.ambulancia['y']) == p.pos() and p.j.salud == 60


def test_aviso_bomberos_localiza_fuego_existente_y_no_lo_mueve(robot):
    p = _mundo(robot)
    p.cfg['bomberos_acuden'] = True
    q = _npc(p, 'bombero')
    r = V.plantar_npc(p, q, p.j)
    f = dict(x=p.j.x+4, y=p.j.y, t=60., fuerza=1., nombre='Fuego real')
    p.vc_fuegos.append(f)
    V.paso(p, 1.)
    assert r['informe']['tipo'] == 'fuego'
    assert p.vc_bomberos['fuego'] is f and p.vc_bomberos['t'] <= 2
    assert (f['x'], f['y']) == (p.j.x+4, p.j.y)


def test_red_y_tiempo_cero_no_plantan_ni_emitien_informes(robot):
    p = _mundo(robot)
    q = _npc(p, 'policia')
    r = V.plantar_npc(p, q, p.j)
    antes = copy.deepcopy(V._estado(p))
    p.j.estrellas = 1
    V.paso(p, 0.)
    assert V._estado(p) == antes
    p.en_servidor = True
    V.paso(p, 100.)
    assert V._estado(p) == antes and not V.dispositivos(p)
    assert not V.contacto_policia(p) and not V.activo(p, r['id'])
    assert V.plantar_objetivo(p, q) is None and V.plantar_npc(p, q, p.j) is None


def test_persona_sigue_informacion_lejana_sin_aplicar_dano_ni_doble_movimiento(robot):
    p = _mundo(robot)
    q = _npc(p, 'policia')
    r = V.plantar_npc(p, q, p.j)
    q.x -= 100
    p.j.estrellas = 1
    V.paso(p, 1.)
    antes, salud = (q.x, q.y), p.j.salud
    assert V.seguir_pista(p, q, .1)
    assert 0 < ((q.x-antes[0])**2+(q.y-antes[1])**2)**.5 <= .371
    assert p.j.salud == salud and r['informe']['objetivo'][0] == 'jugador'


def test_un_cuerpo_destruido_no_transmite_ni_cambia_a_otro_del_mismo_modelo(robot):
    p = _mundo(robot)
    q = _npc(p)
    v = p.crear_vehiculo('sedan', p.j.x+3, p.j.y, 0, 'aparcado')
    r = V.plantar_npc(p, q, v)
    assert V.resolver(p, r['id']) is v
    p.quitar_vehiculo(v)
    p.crear_vehiculo('sedan', v.x, v.y, 0, 'aparcado')
    V.paso(p, 1.)
    assert V.resolver(p, r['id']) is None and r['informe'] is None


@pytest.mark.parametrize('tipo', ['policia', 'medico', 'bombero'])
def test_rechazo_comprobado_premia_una_vez_y_adelanta_ascensos(robot, tipo):
    p = _mundo(robot)
    q = _npc(p, tipo)
    inicial = getattr(q, 'dinero', 0)
    r = V.plantar_npc(p, q, p.j)
    V.descubrir(p)
    assert V.contramedida(p, r['id'], 'falso')
    V.paso(p, 1.)
    assert not V.seguir_pista(p, q, .1)
    d = V.carrera(p, q)
    assert d['falsos'] == 1 and d['progreso'] == 2 and q.dinero == inicial + 200
    assert d['rango'] == 0 and p.j.dinero != q.dinero
    for _ in range(3):
        V.contramedida(p, r['id'], 'musica')
        V.contramedida(p, r['id'], 'falso')
        V.paso(p, 1.)
        V.seguir_pista(p, q, .1)
    assert d['falsos'] == 1 and q.dinero == inicial + 200
    # Un segundo aparato real, sobre otra persona, aporta otra comprobación.
    o = _npc(p, dx=3.)
    otro = V.plantar_npc(p, q, o)
    V.descubrir(p)
    V.contramedida(p, otro['id'], 'falso')
    V.paso(p, 1.)
    V.seguir_pista(p, q, .1)
    assert d['progreso'] == 4 and d['rango'] == 1 and d['falsos'] == 2
    assert q.dinero == inicial + 650
    assert 'avisos falsos rechazados: 2' in J.descripcion(p, q)


def test_no_premio_por_ignorar_o_por_tiempo_agotado_sin_comprobar(robot):
    p = _mundo(robot)
    q = _npc(p, 'policia')
    r = V.plantar_npc(p, q, p.j)
    V.descubrir(p)
    p.j.x += 200
    V.contramedida(p, r['id'], 'falso')
    V.paso(p, 1.)
    assert not V.carrera(p, q)
    assert V.seguir_pista(p, q, .05)
    assert not V.carrera(p, q)
    V.contramedida(p, r['id'], 'musica')
    assert not V.seguir_pista(p, q, .05) and not V.carrera(p, q)


def test_servicio_real_un_merito_frente_a_dos_por_refutar_y_guardado_es_finito(robot):
    from juego import necesidades_npc as N
    p = _mundo(robot)
    q = _npc(p, 'medico')
    assert V.servicio_completado(p, q, 'medico', 'caso-real')
    assert not V.servicio_completado(p, q, 'medico', 'caso-real')
    assert V.carrera(p, q)['progreso'] == 1
    ficha = N.guardar_persona(q)
    q2 = Persona('medico', q.x, q.y, q.nombre)
    N.cargar_persona(q2, ficha)
    p.personas.remove(q)
    p.personas.append(q2)
    assert V.carrera(p, q2)['progreso'] == 1
    assert not V.servicio_completado(p, q2, 'medico', 'caso-real')
    assert V.servicio_completado(p, q2, 'medico', 'otro-real')
    assert V.servicio_completado(p, q2, 'medico', 'tercer-real')
    assert not V.servicio_completado(p, q2, 'medico', 'cuarto-mismo-dia')
    assert V.carrera(p, q2)['progreso'] == 3
