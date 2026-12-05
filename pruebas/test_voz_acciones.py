"""Live dispatch/cache/mixer checks; the synthesis fixture is not native voice-quality evidence."""
from types import SimpleNamespace

import pygame
import pytest

from juego import risa_personaje as R, mando, aprender_teclas, teclado
from juego.entidades import Persona
from pruebas.test_sonidos_personaje import entorno, _lista, _esperar, _renderizar
from pruebas.test_182_trucos import _poner


def tecla(p, k, mod=0):
    p.tecla(pygame.event.Event(pygame.KEYDOWN, key=k, mod=mod, unicode=''))


def terminar(p, s):
    _renderizar(p.app.mez, 6 * 44100)
    assert s['canal'].fin


def test_h_manual_no_inventa_derrota_y_comparte_canal_con_automaticas(entorno):
    p = entorno[0]
    s = _lista(p)
    q = Persona('civil', p.j.x + 1, p.j.y, 'Testigo')
    salud = q.salud
    p.personas = [q]
    tecla(p, pygame.K_h)
    canal = s['canal']
    assert canal is not None and not canal.fin and canal.largo <= 2.5 * 44100
    assert not getattr(q, '_risa_derrota_consumida', False) and q.salud == salud
    assert s['cuantos'] == 0
    canal.parar()
    assert not canal.activo and not canal.fin
    tecla(p, pygame.K_h)
    assert s['canal'] is canal
    assert not R.enemigo_derrotado(p, SimpleNamespace())
    terminar(p, s)
    p.app.paso(0)
    assert s['canal'] is canal  # No backlog from the busy manual press or automatic event.
    tecla(p, pygame.K_h)
    assert s['canal'] is not canal


def test_h_no_reproduce_una_peticion_no_preparada_mas_tarde(entorno):
    p = entorno[0]
    s = _lista(p)
    req = s['solicitudes']['corta']
    datos, req.datos = req.datos, None
    tecla(p, pygame.K_h)
    assert s['canal'] is None and s['cuantos'] == 0
    req.datos = datos
    p.app.paso(0)
    assert s['canal'] is None


def test_p_conserva_alto_y_ruido_y_grito_preparado_no_usa_efecto_generico(entorno, monkeypatch):
    p = entorno[0]
    s = _lista(p)
    eventos = []
    monkeypatch.setattr(p, 'sv_ruido', lambda n: eventos.append(n))
    monkeypatch.setattr(p, 'dar_alto', lambda: eventos.append('alto') or True)
    monkeypatch.setattr(p, 'caza_alto', lambda: pytest.fail('dar_alto already succeeded'))
    tecla(p, pygame.K_p)  # Lazy generation plus the established generic fallback.
    _esperar(s['grito'])
    assert s['grito'].datos is not None and s['grito'].frase[4]['maximo'] == 5
    assert eventos == ['grito', 'alto']
    ocupado = s['canal']
    tecla(p, pygame.K_p)
    assert s['canal'] is ocupado and eventos == ['grito', 'alto'] * 2
    terminar(p, s)
    monkeypatch.setattr(p, 'son', lambda *a, **k: pytest.fail('ready generated shout uses the shared voice channel'))
    tecla(p, pygame.K_p)
    assert eventos == ['grito', 'alto'] * 3
    assert not s['generico'] and s['canal'].largo <= 5 * 44100


@pytest.mark.parametrize('estado', ['muerto', 'sin_salud', 'dormido', 'aturdido', 'gas', 'transicion', 'sin_foco'])
def test_actor_incapaz_no_hace_acciones_de_voz(entorno, estado):
    p = entorno[0]
    s = _lista(p)
    if estado == 'muerto':
        p.j.muerto = True
    elif estado == 'sin_salud':
        p.j.salud = 0
    elif estado in ('dormido', 'aturdido'):
        p.j.equipo_especial[estado] = 5
    elif estado == 'gas':
        p.j.t_gas = 5
    elif estado == 'transicion':
        p.transicion = True
    else:
        p.cfg['callar_sin_foco'] = True
        p.app.con_foco = False
    assert not R.accion(p, 'risa') and not R.accion(p, 'grito')
    assert s['canal'] is None


def test_p_pesca_fuera_del_mar_y_sirena_h_claxon_shift_h(entorno, monkeypatch):
    p = entorno[0]
    _lista(p)
    hechos = []
    monkeypatch.setattr(p, 'empezar_pesca', lambda: hechos.append('pesca'))
    monkeypatch.setattr(p, 'alternar_sirena', lambda: hechos.append('sirena'))
    monkeypatch.setattr(p, 'rendirse', lambda: hechos.append('rendirse'))
    monkeypatch.setattr(p, 'tecla_coche', lambda ev, mayus: hechos.append(('coche', ev.key)))
    p.mundo.tipo = 'ciudad'
    p.pesca = object()
    tecla(p, pygame.K_p)
    p.pesca = None
    p.j.veh = SimpleNamespace(modelo={'sirena': True})
    tecla(p, pygame.K_p)
    tecla(p, pygame.K_h)
    tecla(p, pygame.K_h, pygame.KMOD_SHIFT)
    assert hechos == ['pesca', 'sirena', ('coche', pygame.K_h), 'rendirse']
    p.j.veh = None


def test_grito_generico_con_voces_apagadas_no_se_corta_en_el_siguiente_fotograma(entorno):
    p = entorno[0]
    _lista(p)
    p.cfg['voces_grabadas'] = False
    tecla(p, pygame.K_p)
    s = p.app._risa_personaje
    canal = s['canal']
    assert canal is not None and not canal.fin
    R.paso(p.app)
    assert s['canal'] is canal and canal.activo
    tecla(p, pygame.K_p)
    assert s['canal'] is canal


def test_menu_vehiculo_accion_explicita_y_identidad_capturada(entorno):
    p = entorno[0]
    s = _lista(p)
    veh = object()
    p.j.veh = veh
    cierres = []
    ops = R.opciones_menu(p, lambda: cierres.append(True), veh)
    ops[0].accion()
    assert cierres == [True] and s['canal'] is not None
    terminar(p, s)
    anterior = s['canal']
    p.j.veh = object()
    ops[0].accion()
    assert cierres == [True] and s['canal'] is anterior
    p.j.veh = None


def test_interior_actual_reloj_parado_y_escena_obsoleta(entorno):
    from juego import combate_interiores as CI
    p = entorno[0]
    s = _lista(p)
    l = next(l for l in p.mundo.lugares.values() if l.tipo in ('bar', 'comida', 'tienda'))
    p.j.x, p.j.y = l.x, l.y
    assert CI.abrir(p, l)
    escena = p.app.pila[-1]
    _poner(p, 'velocidad_mundo')
    p.tru()['velocidad'] = 0
    reloj = p.reloj
    escena.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_h, mod=0, unicode='h'))
    assert s['canal'] is not None
    p.app.paso(.05)
    assert p.reloj == reloj
    terminar(p, s)
    anterior = s['canal']
    p._combate_interior = None
    assert not R.accion(p, 'risa')
    assert s['canal'] is anterior


def test_mando_y_ayuda_remapeada_separan_risa_de_grito(entorno):
    p = entorno[0]
    assert mando.ACCIONES['gritar'][1] == pygame.K_p
    assert mando.ACCIONES['reir'][1] == pygame.K_h
    assert mando.ACCIONES['claxon'][1] == pygame.K_h
    assert 'reír' in aprender_teclas.que_hace(p, pygame.K_h, set())
    assert 'gritar' in aprender_teclas.que_hace(p, pygame.K_p, set())
    p.cfg['teclas'] = {str(pygame.K_h): pygame.K_b}
    assert teclado.traducir(p.cfg, pygame.K_b) == pygame.K_h


def test_menu_de_voz_conserva_interior_y_grita_a_sus_personas(entorno, monkeypatch):
    from juego import combate_interiores as CI
    from juego.menus import Menu, Opcion
    p = entorno[0]
    _lista(p)
    l = next(l for l in p.mundo.lugares.values() if l.tipo in ('bar', 'comida', 'tienda'))
    p.j.x, p.j.y = l.x, l.y
    assert CI.abrir(p, l)
    escena = p.app.pila[-1]
    personas = []
    monkeypatch.setattr(p, 'dar_alto', lambda: personas.append(p.personas) or True)
    p.app.abrir(Menu(p.app, 'Vehicle menu fixture', [Opcion('Test')]))
    ops = R.opciones_menu(p, lambda: R.volver_al_juego(p))
    ops[1].accion()
    assert p.app.pila[-1] is escena and not escena.terminada
    assert len(personas) == 1 and personas[0] == escena.gente
    _esperar(p.app._risa_personaje['grito'])
