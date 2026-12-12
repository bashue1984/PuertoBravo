"""El móvil nativo sigue su ruta: el micrófono no inventa un cuerpo ni un éxito."""
import copy
import json

import pygame
import pytest

from juego import cifrado, misiones_seguimiento as S
from juego.entidades import Persona
from juego.menus import Dialogo, Menu
from pruebas.test_182_trucos import _partida, _poner


def _inicio(robot):
    p = _partida(robot, trucos=False, vida_realista=False, invulnerable=True)
    m = next(m for m in p.datos['misiones'] if m['id'] == 'eo1')
    p.iniciar_mision(m)
    robot.saltar_dialogos()
    ms = p.mision
    assert ms['def'] is m and m['pasos'][ms['paso']]['tipo'] == 'seguir'
    o = S.objetivo(p)
    assert o is not None and o.movil is ms['movil']
    p.j.x, p.j.y = o.x + 10000., o.y + 10000.
    p.objetivo = o
    return p, ms, o


@pytest.mark.parametrize('arma', ['punos', 'pistola', 'subfusil', 'granada', 'molotov',
                                 'especial_somnifero', 'mina_incendiaria', 'lanzallamas'])
def test_atacar_objetivo_real_cualquier_distancia_sin_dano_ruido_ni_consumo(robot, arma):
    p, ms, o = _inicio(robot)
    # Native registrations, including special equipment, remain the source.
    assert arma in p.armas_d
    if arma != 'punos':
        p.dar_arma(arma, 12)
    p.j.arma = arma
    previo = copy.deepcopy(p.j.armas)
    personas, vehiculos = list(p.personas), list(p.vehiculos)
    stats, puntos = dict(p.j.stats), p.j.puntos_busqueda
    ruta = copy.deepcopy(o.movil['ruta'])
    robot.tecla(pygame.K_SPACE)
    r = S.estado(p)
    assert r and r['movil'] == o.movil['seguimiento_id'] and r['mision'] == 'eo1'
    assert o.movil['ruta'] == ruta and o.movil['i'] == 0 and o.movil['visto']
    assert not p.explosiones and p.j.armas == previo and p.j.stats == stats
    assert p.j.puntos_busqueda == puntos and p.personas == personas and p.vehiculos == vehiculos
    assert not isinstance(o, Persona) and not hasattr(o, 'salud')
    assert 'Micrófono y localizador' in robot.dicho()
    p.j.t_ataque = 0.
    p.atacar()
    assert S.estado(p) is r and p.j.armas == previo and not p.explosiones
    assert not p.cfg['permitir_trucos'] and not p.j.trucos.get('usos')


def test_ctrl_desde_vehiculo_y_repeticion_automatica_reusan_mismo_microfono(robot):
    p, ms, o = _inicio(robot)
    v = p.crear_vehiculo('sedan', *p.pos(), 0, 'aparcado')
    v.robado = False
    p._subir(v, False, callar=True)
    p.dar_arma('subfusil', 80)
    p.j.arma = 'subfusil'
    previo = copy.deepcopy(p.j.armas)
    robot.tecla(pygame.K_LCTRL)
    r = S.estado(p)
    assert r and p.j.veh is v
    robot.frames(50, mantener=(pygame.K_LCTRL,))
    assert S.estado(p) is r and p.j.armas == previo and not p.explosiones
    assert p.mision is ms and not v.muerto


def test_ruta_real_llega_a_dialogo_nativo_sin_perseguir_ni_pagar_antes(robot):
    p, ms, o = _inicio(robot)
    dinero = p.j.dinero
    p.atacar()
    paso = ms['paso']
    ms0 = copy.deepcopy(o.movil)
    p.actualizar_mision(0.)
    assert o.movil == ms0
    # The native mover takes its actual route vertices; no position/route edits.
    for _ in range(20000):
        if ms['paso'] != paso:
            break
        p.actualizar_mision(.5)
        assert p.j.dinero == dinero
    assert ms['paso'] == paso + 1
    destino = p.lugares[ms['def']['pasos'][paso]['destino']]
    assert (o.x, o.y) == pytest.approx((destino.x, destino.y), abs=3.)
    assert isinstance(robot.app.pila[-1], Dialogo)
    assert robot.app.pila[-1] is ms['pantalla'] and S.objetivo(p) is None
    robot.saltar_dialogos()
    assert p.mision is None and p.completadas.count('eo1') == 1
    cobrado = p.j.dinero
    p.actualizar_mision(20.)
    assert p.j.dinero == cobrado


def test_microfono_no_oculta_al_jugador_demasiado_cercano(robot):
    p, ms, o = _inicio(robot)
    p.atacar()
    o.movil['espera'] = 0.
    for _ in range(10):
        p.j.x, p.j.y = o.x, o.y
        p.actualizar_mision(.25)
        if p.mision is None:
            break
    assert p.mision is None and isinstance(robot.app.pila[-1], Menu)
    assert 'se ha dado cuenta' in robot.app.pila[-1].titulo
    assert not p.completadas


def test_seguimiento_sin_microfono_conserva_perdida_nativa_por_distancia(robot):
    p, ms, o = _inicio(robot)
    o.movil['visto'] = True
    for _ in range(50):
        p.actualizar_mision(.5)
        if p.mision is None:
            break
    assert p.mision is None and 'Has perdido de vista' in robot.app.pila[-1].titulo


@pytest.mark.parametrize('protegido', [False, True])
def test_dispositivo_comun_desactivado_recupera_perdida_nativa_y_proteccion_es_opcional(robot, protegido):
    from juego import vigilancia_bugs as V
    p, ms, o = _inicio(robot)
    p.atacar()
    registro = S.registro(p)
    if protegido:
        p.cfg['permitir_trucos'] = True
        _poner(p, 'bugs_protegidos')
    assert V.desactivar(p, registro['bug']) is (not protegido)
    assert S.registro(p) is registro
    assert bool(S.estado(p)) is protegido
    ruta = copy.deepcopy(o.movil['ruta'])
    for _ in range(50):
        p.actualizar_mision(.5)
        if p.mision is None:
            break
    assert o.movil['ruta'] == ruta
    if protegido:
        assert p.mision is ms and o.movil['lejos'] == 0
        p.truco_alternar('bugs_protegidos')
        assert V.desactivar(p, registro['bug'])
    else:
        assert p.mision is None and 'Has perdido de vista' in robot.app.pila[-1].titulo


def test_otro_blanco_y_referencia_vieja_no_plantan_ni_cambian_de_victima(robot, monkeypatch):
    p, ms, o = _inicio(robot)
    q = Persona('enemigo', p.j.x + 1, p.j.y, 'Blanco distinto')
    q.salud, q.activo, q.hostil = 100., True, True
    p.personas.append(q)
    p.objetivo = q
    monkeypatch.setattr('juego.combate.random.random', lambda: 0.)
    p.atacar()
    assert q.salud < 100 and S.estado(p) is None
    p.abandonar_mision()
    p.objetivo, p.j.t_ataque = o, 0.
    salud = q.salud
    p.atacar()
    p.danar_persona(o, 1000)
    assert q.salud == salud and S.estado(p) is None and o.muerto


def test_guardado_cifrado_restaura_misma_ruta_token_y_avanza_fuera_de_mapa(robot, tmp_path):
    p, ms, o = _inicio(robot)
    p.atacar()
    for _ in range(20):
        p.actualizar_mision(.5)
    movil, r = json.loads(json.dumps(o.movil)), copy.deepcopy(S.estado(p))
    ruta = tmp_path / 'seguimiento.pbs'
    cifrado.escribir_json(str(ruta), p.a_dict(), cifrado=True)
    robot.app.empezar_partida(cifrado.leer_json(str(ruta)))
    p = robot.p
    nuevo = S.objetivo(p)
    assert nuevo is not o and nuevo.movil == movil and S.estado(p) == r
    assert nuevo not in p.personas
    origen = p.mundo.id
    p.cambiar_mapa('monteferro', 300., 300.)
    assert S.estado(p) == r and S.objetivo(p) is None
    ms = p.mision
    for _ in range(20):
        p.actualizar_mision(5.)
    assert json.loads(json.dumps(ms['movil'])) != movil
    movil = json.loads(json.dumps(ms['movil']))
    fuera = p.a_dict()
    robot.app.empezar_partida(fuera)
    p = robot.p
    assert S.estado(p) == r and S.objetivo(p) is None
    p.cambiar_mapa(origen, 100., 100.)
    assert S.objetivo(p).movil == movil
    p.actualizar_mision(.5)
    assert p.mision['movil'] != movil


@pytest.mark.parametrize('campo', ['mision', 'paso', 'mapa', 'movil'])
def test_identidad_guardada_incoherente_no_recrea_objetivo(robot, campo):
    p, ms, o = _inicio(robot)
    p.atacar()
    d = p.a_dict()
    d['mision_seguimiento']['seguimiento_microfono'][campo] = 'ajeno'
    robot.app.empezar_partida(d)
    assert robot.p.mision is None and S.objetivo(robot.p) is None


def test_partida_antigua_limpia_estado_y_mundo_parado_pausa_ruta(robot):
    p, ms, o = _inicio(robot)
    p.atacar()
    p.cfg['permitir_trucos'] = True
    _poner(p, 'velocidad_mundo')
    p.tru()['velocidad'] = 0.
    previo = copy.deepcopy(o.movil)
    robot.frames(30)
    assert o.movil == previo
    d = p.a_dict()
    d.pop('mision_seguimiento')
    p.cargar_dict(d)
    assert p.mision is None and S.estado(p) is None and S.objetivo(p) is None


@pytest.mark.parametrize('modo', ['servidor', 'amigos', 'anfitrion', 'enlace'])
def test_solo_local_no_interfiere_con_identidad_ni_red(robot, monkeypatch, modo):
    p, ms, o = _inicio(robot)
    if modo == 'servidor':
        p.en_servidor = True
    elif modo == 'amigos':
        monkeypatch.setattr(p, 'online_activo', lambda: True)
    elif modo == 'anfitrion':
        monkeypatch.setattr(p, 'es_anfitrion', lambda: True)
    else:
        monkeypatch.setattr(p.app, 'enlace', object())
    assert S.objetivo(p) is None and S.estado(p) is None
    assert S.atacar(p) and not ms.get('seguimiento_microfono')
