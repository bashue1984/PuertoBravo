"""Audio emitido, cadencia y proyectiles del jugador con el reloj detenido."""
import math
import numpy as np
import pygame
import pytest

from juego import trucos_mundo as TM
from pruebas.test_182_trucos import _partida, _poner, _enemigo
from pruebas.test_cheats import _calle_despejada


@pytest.mark.parametrize('velocidad', (0, 1, 5, 25, 100))
@pytest.mark.parametrize('montado', (False, True))
def test_disparo_audio_inmediato_y_cadencia_propia(robot, monkeypatch, velocidad, montado):
    p = _partida(robot, invulnerable=True)
    _calle_despejada(p)
    _poner(p, 'velocidad_mundo', 'armas_incendio', 'armas_desde_vehiculo', 'sin_busqueda')
    p.tru()['velocidad'] = velocidad
    if montado:
        v = p.crear_vehiculo('sedan', *p.pos(), 0)
        p._subir(v, False, callar=True)
    sonidos = []
    original = p.son
    def sonar(nombre, *a, **kw):
        c = original(nombre, *a, **kw)
        sonidos.append((nombre, c))
        return c
    monkeypatch.setattr(p, 'son', sonar)
    tecla = pygame.K_LCTRL if montado else pygame.K_SPACE
    for ident in ('pistola', 'uzi', 'lanzallamas', 'extintor'):
        p.dar_arma(ident, 30)
        p.j.arma, p.j.t_ataque = ident, 0
        arma = p.arma()
        cantidad = p.j.armas[ident]['cargador']
        sonidos.clear()
        robot.tecla(tecla)
        disparos = [(n,c) for n,c in sonidos if n == arma['sonido']]
        assert len(disparos) == 1, ident
        canal = disparos[0][1]
        assert not canal.fin and canal.vol > 0 and np.any(canal.muestra), ident
        assert p.j.armas[ident]['cargador'] == cantidad - 1
        reloj = p.reloj
        robot.frames(math.ceil(arma['cadencia']/.05) + 1, dt=.05)
        assert p.j.t_ataque <= 0, (ident, velocidad)
        if velocidad == 0:
            assert p.reloj == reloj
        robot.tecla(tecla)
        assert sum(n == arma['sonido'] for n,c in sonidos) == 2


@pytest.mark.parametrize('velocidad', (0, 1, 5, 25, 100))
def test_cohete_viaja_y_explota_en_tiempo_normal_antes_del_dano(robot, monkeypatch, velocidad):
    p = _partida(robot, invulnerable=True)
    x,y = _calle_despejada(p)
    _poner(p, 'velocidad_mundo', 'sin_busqueda')
    p.tru()['velocidad'] = velocidad
    q = _enemigo(p, x+20, y, salud=10000)
    q.activo, q.t_disparo = False, 1e6
    p.objetivo = q
    p.dar_arma('lanzacohetes', 5)
    p.j.arma = 'lanzacohetes'
    audio = []
    original = p.son
    def sonar(nombre, *a, **kw):
        c = original(nombre, *a, **kw)
        audio.append(nombre)
        return c
    monkeypatch.setattr(p, 'son', sonar)
    robot.tecla(pygame.K_SPACE)
    assert 'cohete' in audio and 'explosion' not in audio
    assert q.salud == 10000 and len(p.explosiones) == 1
    vuelo = p.explosiones[0]['t']
    antes = int(vuelo/.05)
    robot.frames(antes, dt=.05)
    assert q.salud == 10000 and len(p.explosiones) == 1
    robot.frames(1, dt=.05)
    assert q.salud < 10000 and not p.explosiones and 'explosion' in audio


def test_ecos_y_acustica_siguen_al_jugador_con_mundo_parado(robot):
    p = _partida(robot)
    _calle_despejada(p)
    _poner(p, 'velocidad_mundo')
    p.tru()['velocidad'] = 0
    p.cfg['eco_lugares'] = True
    p.mez.entorno = 'industrial'
    p.son('disparo_pistola', vol=.8)
    assert p.reflejos
    reloj, tiempo = p.reloj, p.t
    robot.frames(12, mantener=(pygame.K_UP,), dt=.05)
    assert not p.reflejos and p.mez.instante > 0
    assert p.reloj == reloj and p.t == tiempo


def test_manguera_propia_apaga_fuego_y_suena_con_mundo_parado(robot):
    p = _partida(robot, invulnerable=True, bomberos_acuden=False)
    x,y = _calle_despejada(p)
    _poner(p, 'velocidad_mundo')
    p.tru()['velocidad'] = 0
    v = p.crear_vehiculo('bomberos', x,y,0)
    p._subir(v, False, callar=True)
    fuego = TM.prender(p,x+3,y,'Prueba de manguera')
    fuego['fuerza'] = 1
    robot.tecla(pygame.K_x)
    assert p.vc_manguera and not p.vc_manguera['canal'].fin
    reloj = p.reloj
    robot.frames(10, dt=.05)
    assert fuego not in p.vc_fuegos and p.reloj == reloj
    robot.tecla(pygame.K_x)
    assert p.vc_manguera is None
