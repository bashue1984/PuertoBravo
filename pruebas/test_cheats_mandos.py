"""Pulsación, mantenimiento y teletransporte compartido por las entradas reales."""
import math

import pygame
import pytest

from juego.entidades import Persona
from juego import trucos_mundo as TM
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_cheats import _calle_despejada


@pytest.mark.parametrize("montado", [False, True])
def test_rafaga_alterna_nativa_y_cadencia_comunitaria_mundo_parado(robot, montado):
    p = _partida(robot, invulnerable=True, disparo_alterno=True)
    _calle_despejada(p)
    _poner(p, "ataques_manuales_libres", "velocidad_mundo", "sin_busqueda")
    p.tru()["velocidad"] = 0
    if montado:
        v = p.crear_vehiculo("sedan", *p.pos(), 0)
        p._subir(v, False, callar=True)
        p.cfg["ventanillas"] = "realista"
        robot.tecla(pygame.K_p, pygame.KMOD_SHIFT)
        assert v.ventanillas  # La cadencia se mide con la ventana realmente abierta.
    p.dar_arma("uzi", 80)
    p.j.arma = "uzi"
    tecla = pygame.K_LCTRL if montado else pygame.K_SPACE
    antes = p.j.armas["uzi"]["cargador"]
    reloj = p.reloj
    robot.tecla(tecla)
    assert p.rafaga_activa(montado) and p.j.armas["uzi"]["cargador"] == antes - 1
    # Una repetición del teclado no equivale a otra pulsación que apague la ráfaga.
    p.app.evento_tecla(pygame.event.Event(pygame.KEYDOWN, key=tecla, mod=0, repeat=True))
    assert p.rafaga_activa(montado)
    p.app.teclas.discard(tecla)
    robot.frames(20, dt=.02)
    disparadas = antes - p.j.armas["uzi"]["cargador"]
    assert 5 <= disparadas <= 6 and p.reloj == reloj
    robot.tecla(tecla)
    assert not p.rafaga_activa(montado)
    despues = p.j.armas["uzi"]["cargador"]
    robot.frames(20, dt=.02)
    assert p.j.armas["uzi"]["cargador"] == despues


@pytest.mark.parametrize('ident', ['punos', 'navaja', 'pistola', 'revolver', 'granada', 'molotov'])
@pytest.mark.parametrize('montado', [False, True])
def test_taps_manuales_inmediatos_y_mantener_cadencia(robot, monkeypatch, ident, montado):
    p = _partida(robot, invulnerable=True)
    _calle_despejada(p)
    _poner(p, 'ataques_manuales_libres', 'armas_desde_vehiculo', 'velocidad_mundo', 'sin_busqueda')
    p.tru()['velocidad'] = 0
    if montado:
        v = p.crear_vehiculo('sedan', *p.pos(), 0)
        p._subir(v, False, callar=True)
        p.cfg["ventanillas"] = "realista"
        robot.tecla(pygame.K_p, pygame.KMOD_SHIFT)
        assert v.ventanillas  # La cadencia se mide con la ventana realmente abierta.
    p.dar_arma(ident, 40)
    p.j.arma = ident
    ataques = []
    original = p.atacar
    def atacar():
        antes = p.j.t_ataque
        original()
        if antes <= 0 and p.j.t_ataque > 0:
            ataques.append(p._t_audio)
    monkeypatch.setattr(p, 'atacar', atacar)
    tecla = pygame.K_LCTRL if montado else pygame.K_SPACE
    robot.tecla(tecla)
    robot.tecla(tecla)
    assert len(ataques) == 2 and ataques == [0, 0]
    # Event repeats are held input, never new manual attacks.
    p.app.teclas.add(tecla)
    p.app.evento_tecla(pygame.event.Event(pygame.KEYDOWN, key=tecla, mod=0, repeat=True))
    assert len(ataques) == 2
    p.app.teclas.discard(tecla)
    cadencia = p.arma()['cadencia']
    reloj = p.reloj
    robot.frames(math.ceil(cadencia * 3.1 / .025), mantener=(tecla,), dt=.025)
    assert len(ataques) >= 4
    assert all(b-a >= cadencia-.000001 for a,b in zip(ataques[1:], ataques[2:]))
    assert p.reloj == reloj


@pytest.mark.parametrize('montado', [False, True])
def test_automaticas_no_aceleran_con_taps_y_siguen_mantenidas(robot, montado):
    p = _partida(robot, invulnerable=True)
    _calle_despejada(p)
    _poner(p, 'ataques_manuales_libres', 'velocidad_mundo', 'sin_busqueda')
    p.tru()['velocidad'] = 0
    if montado:
        v = p.crear_vehiculo('sedan', *p.pos(), 0)
        p._subir(v, False, callar=True)
        p.cfg["ventanillas"] = "realista"
        robot.tecla(pygame.K_p, pygame.KMOD_SHIFT)
        assert v.ventanillas  # La cadencia se mide con la ventana realmente abierta.
    p.dar_arma('uzi', 80)
    p.j.arma = 'uzi'
    tecla = pygame.K_LCTRL if montado else pygame.K_SPACE
    antes = p.j.armas['uzi']['cargador']
    robot.tecla(tecla)
    robot.tecla(tecla)
    assert p.j.armas['uzi']['cargador'] == antes-1
    robot.frames(20, mantener=(tecla,), dt=.02)
    disparados = antes-p.j.armas['uzi']['cargador']
    assert 5 <= disparados <= 6


def test_manual_apagado_sin_municion_y_guardado(robot):
    p = _partida(robot)
    _calle_despejada(p)
    p.dar_arma('pistola', 0)
    p.j.arma = 'pistola'
    p.j.armas['pistola'].update(cargador=3, reserva=0)
    robot.tecla(pygame.K_SPACE)
    robot.tecla(pygame.K_SPACE)
    assert p.j.armas['pistola']['cargador'] == 2
    _poner(p, 'ataques_manuales_libres')
    robot.tecla(pygame.K_SPACE)
    robot.tecla(pygame.K_SPACE)
    robot.tecla(pygame.K_SPACE)
    assert p.j.armas['pistola']['cargador'] == 0
    d = p.a_dict()
    p.app.empezar_partida(d)
    assert p.app.partida.truco('ataques_manuales_libres')


@pytest.mark.parametrize('modelo,volador', [('sedan',False), ('autobus',False), ('helicoptero',False), ('sedan',True), ('lancha',True)])
def test_mayus_u_vehiculo_conserva_control_altura_y_pasajero(robot, modelo, volador):
    p = _partida(robot)
    x,y = _calle_despejada(p)
    _poner(p, 'teletransporte_u', 'sin_busqueda', 'alcance_mapa')
    v = p.crear_vehiculo(modelo,x,y,0)
    p._subir(v,False,callar=True)
    if volador:
        _poner(p,'volar_con_cualquiera')
        TM.volar_sincronizar(p)
    if v.modelo.get('vuela'):
        p.vuelo_prep(v)
        v.fase, v.alt = 'vuelo', 88
    pasajero = Persona('aliado',x,y,'Acompañante')
    p.personas.append(pasajero)
    q = Persona('enemigo',*p.mundo.punto_libre(x+120,y),'Destino')
    p.personas.append(q)
    for _ in range(3):
        p.fijar(any_=True)
        if p.objetivo is q:
            break
    assert p.objetivo is q
    salud, rumbo, alt = v.salud, v.rumbo, getattr(v,'alt',None)
    robot.tecla(pygame.K_u,pygame.KMOD_SHIFT)
    assert p.j.veh is v and math.dist(p.pos(),(q.x,q.y)) < 10
    assert math.dist((pasajero.x,pasajero.y),p.pos()) < .01
    assert (v.salud,v.rumbo,getattr(v,'alt',None)) == (salud,rumbo,alt)
    pos = p.pos()
    robot.tecla(pygame.K_u)
    assert p.pos() == pos and p.j.veh is v
    assert (v.rumbo-rumbo)%360 == 180


def test_barco_teletransporte_agua_y_destino_invalido_no_te_baja(robot):
    p = _partida(robot)
    mar = next(m for m in p.mapas.values() if m.tipo == 'mar')
    p.cambiar_mapa(mar.id,*mar.punto_libre(100,100))
    _poner(p,'teletransporte_u')
    v = p.crear_vehiculo('lancha',*p.pos(),0)
    p._subir(v,False,callar=True)
    destino = mar.punto_libre(v.x+80,v.y+20)
    p.gps = dict(dest=destino,nombre='Agua segura')
    robot.tecla(pygame.K_u,pygame.KMOD_SHIFT)
    assert p.j.veh is v and p.pos() == destino
    p.gps, p.objetivo = None, None
    robot.tecla(pygame.K_u,pygame.KMOD_SHIFT)
    assert p.j.veh is v and p.pos() == destino


def test_u_a_pie_siempre_conserva_paseo_y_no_crashea_sin_destino(robot):
    p = _partida(robot)
    _poner(p,'teletransporte_u')
    p.gps, p.objetivo = None,None
    robot.tecla(pygame.K_u)
    assert p.app.pila[-1] is p and not getattr(p, 'paseo_auto', False)
    l = next(l for l in p.mundo.lugares.values() if l.tipo == 'hospital')
    p.gps_a_lugar(l,callar=True)
    pos = p.pos()
    robot.tecla(pygame.K_u)
    assert p.paseo_auto and p.pos() == pos
