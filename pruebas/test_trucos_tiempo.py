"""El antiguo control de Retroceso con tiempo del jugador independiente."""
import math
from types import SimpleNamespace

import pygame
import pytest

from juego import cifrado, menus_trucos, trucos, trucos_tiempo as TT
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_cheats import _calle_despejada


def iniciar(robot, activo=True):
    p = _partida(robot, invulnerable=True)
    _calle_despejada(p)
    if activo:
        _poner(p, 'velocidad_mundo')
    return p


def test_retroceso_control_antiguo_cinco_puntos_limites_y_sonidos_del_autor(robot, monkeypatch):
    p = iniciar(robot)
    assert p.tru()['velocidad'] == 25
    p.j.foco = 0
    sonido, original = [], robot.app.son
    def sonar(nombre, *a, **kw):
        canal = original(nombre, *a, **kw)
        sonido.append((nombre, canal))
        return canal
    monkeypatch.setattr(robot.app, 'son', sonar)
    robot.tecla(pygame.K_BACKSPACE)
    m = robot.app.pila[-1]
    assert isinstance(m, TT.VelocidadMundo) and p.j.foco == 0
    reloj, pos = p.reloj, p.pos()
    for tecla, esperado, cue in ((pygame.K_RIGHT,30,'truco_activar'),
                                (pygame.K_LEFT,25,'truco_desactivar'),
                                (pygame.K_HOME,0,'truco_desactivar'),
                                (pygame.K_RIGHT,5,'truco_activar'),
                                (pygame.K_END,500,'truco_activar')):
        sonido.clear()
        robot.tecla(tecla)
        assert p.tru()['velocidad'] == esperado
        assert [n for n,_ in sonido] == [cue]
        assert sonido[0][1] is not None and sonido[0][1].vol > 0
        assert str(esperado) in m.opciones[0].texto
    sonido.clear()
    robot.tecla(pygame.K_RIGHT)
    assert p.tru()['velocidad'] == 500 and [n for n,_ in sonido] == ['menu_borde']
    robot.tecla(pygame.K_HOME)
    robot.tecla(pygame.K_LEFT)
    assert p.tru()['velocidad'] == 0
    robot.tecla(pygame.K_F1)
    assert 'cinco puntos' in robot.app.voz.registro[-1] and 'No gasta concentración' in robot.app.voz.registro[-1]
    robot.frames(10, dt=.05)
    assert p.reloj == reloj and p.pos() == pos and p.j.foco == 0
    robot.tecla(pygame.K_RETURN)
    assert robot.app.pila[-1] is p and p.tru()['velocidad'] == 0


def test_retroceso_espacio_cien_desactiva_foco_temporal_y_no_dispara_al_volver(robot):
    p = iniciar(robot)
    p.dar_arma('uzi',200)
    p.j.arma = 'uzi'
    antes = p.j.armas['uzi']['cargador']
    p.lento = True
    robot.tecla(pygame.K_BACKSPACE)
    menu = robot.app.pila[-1]
    robot.tecla(pygame.K_DOWN)
    assert menu.i == 1
    robot.tecla(pygame.K_END)
    assert menu.i == len(menu.opciones)-1 and p.tru()['velocidad'] == 25
    robot.tecla(pygame.K_SPACE)
    assert robot.app.pila[-1] is p and p.tru()['velocidad'] == 100 and not p.lento
    assert pygame.K_SPACE not in robot.app.teclas
    robot.frames(15,dt=.05)
    assert p.j.armas['uzi']['cargador'] == antes


@pytest.mark.parametrize('indice,esperado',[(1,25),(2,100),(3,0)])
def test_retroceso_preajustes_y_escape_no_activan_interruptor(robot,indice,esperado):
    p = iniciar(robot,False)
    m = menus_trucos._ajustar_velocidad(p,trucos.POR_ID['ajustar_velocidad'])
    assert isinstance(m,TT.VelocidadMundo)
    m.i = indice
    robot.tecla(pygame.K_RETURN)
    assert p.tru()['velocidad'] == esperado and not p.truco_guardado('velocidad_mundo')
    m = TT.abrir(p)
    robot.tecla(pygame.K_RIGHT)
    valor = p.tru()['velocidad']
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is p and p.tru()['velocidad'] == valor
    assert not p.truco_guardado('velocidad_mundo')


@pytest.mark.parametrize('valor',[0,5,200,500])
def test_retroceso_valor_guardado_cifrado_se_conserva_al_reactivar(robot,tmp_path,valor):
    p = iniciar(robot)
    p.tru()['velocidad'] = valor
    archivo = tmp_path/'tiempo.pbs'
    cifrado.escribir_json(str(archivo),p.a_dict(),cifrado=True)
    assert cifrado.esta_cifrado(str(archivo))
    robot.app.empezar_partida(cifrado.leer_json(str(archivo)))
    p = robot.p
    assert p.tru()['velocidad'] == valor
    p.truco_alternar('velocidad_mundo')
    p.truco_alternar('velocidad_mundo')
    assert p.tru()['velocidad'] == valor
    robot.tecla(pygame.K_BACKSPACE)
    assert isinstance(robot.app.pila[-1],TT.VelocidadMundo)
    assert TT.porcentaje(p) == valor


def test_retroceso_cero_persistente_sin_foco_y_tiempo_lento_normal_apagado(robot):
    p = iniciar(robot)
    p.j.foco = 0
    p.lento = True
    p.tru()['velocidad'] = 0
    reloj, tiempo = p.reloj,p.t
    robot.frames(200,dt=.05)
    assert p.reloj == reloj and p.t == tiempo and p.tru()['velocidad'] == 0
    assert not p.lento and p.j.foco > 0
    p.truco_alternar('velocidad_mundo')
    p.j.foco = 100
    robot.tecla(pygame.K_BACKSPACE)
    assert robot.app.pila[-1] is p and p.lento
    assert p._paso_lento(.05) == pytest.approx(.02)
    assert p.j.foco == pytest.approx(99)
    robot.tecla(pygame.K_BACKSPACE)
    assert not p.lento


@pytest.mark.parametrize('modo',['servidor','amigos','anfitrion','enlace','opciones'])
def test_retroceso_guarda_local_y_callback_viejo_no_muta(robot,monkeypatch,modo):
    p = iniciar(robot)
    m = TT.abrir(p)
    valor = p.tru()['velocidad']
    if modo == 'servidor':
        p.en_servidor = True
    elif modo == 'amigos':
        monkeypatch.setattr(p,'online_activo',lambda:True)
    elif modo == 'anfitrion':
        monkeypatch.setattr(p,'es_anfitrion',lambda:True)
    elif modo == 'enlace':
        p.app.enlace = SimpleNamespace()
    else:
        p.cfg['permitir_trucos'] = False
    assert not p.truco('velocidad_mundo')
    m.ajustar(1)
    m.preajuste(100)
    assert p.tru()['velocidad'] == valor and p.truco_guardado('velocidad_mundo')
    p.app.cerrar(m)
    p.j.foco = 0
    p.alternar_lento()
    assert robot.app.pila[-1] is p and not p.lento


@pytest.mark.parametrize('velocidad',[0,5,500])
def test_retroceso_jugador_y_cadencia_mantenida_iguales_al_cien(robot,velocidad):
    p = iniciar(robot)
    p.dar_arma('uzi',200)
    p.j.arma = 'uzi'
    p.cfg['correr_alternar'] = False
    inicio = p.pos()
    resultados = []
    for valor in (100,velocidad):
        p.tru()['velocidad'] = valor
        p.j.x,p.j.y = inicio
        p.j.t_ataque = 0
        antes = p.j.armas['uzi']['cargador']
        reloj, tiempo = p.reloj,p.t
        robot.tecla(pygame.K_SPACE)
        robot.frames(20,mantener=(pygame.K_UP,pygame.K_SPACE),dt=.05)
        resultados.append((math.dist(inicio,p.pos()),antes-p.j.armas['uzi']['cargador']))
        assert p.t-tiempo == pytest.approx(valor/100)
        if valor == 0:
            assert p.reloj == reloj
    assert resultados[0][0] > 1 and resultados[0][1] > 1
    assert resultados[1][0] == pytest.approx(resultados[0][0])
    assert resultados[1][1] == resultados[0][1]


def test_retroceso_valores_invalidos_y_limites_no_muta_al_leer(robot):
    p = iniciar(robot)
    for valor, esperado in [(True,25),(None,25),('mal',25),(float('nan'),25),
                            (float('inf'),25),(-5,0),(700,500),(33.3,33.3)]:
        p.tru()['velocidad'] = valor
        assert TT.porcentaje(p) == esperado
        assert p.tru()['velocidad'] is valor
    assert '33.3' in TT.VelocidadMundo(p).etiqueta()
    # El control histórico usa posiciones de cinco puntos. Abrirlo conserva
    # valores externos fraccionarios; la primera flecha ajusta a esa cuadrícula.
    m = TT.abrir(p)
    assert p.tru()['velocidad'] == 33.3
    m.ajustar(1)
    assert p.tru()['velocidad'] == 40
    m.ajustar(-1)
    assert p.tru()['velocidad'] == 35


@pytest.mark.parametrize('en_vehiculo', [False, True])
def test_retroceso_marmota_comparte_interruptor_y_ayuda_con_trucos(robot, en_vehiculo):
    p = iniciar(robot)
    if en_vehiculo:
        x, y = p.pos()
        vehiculo = p.crear_vehiculo('sedan', x, y, 0, None)
        p._subir(vehiculo, False, callar=True)
    definicion = trucos.POR_ID['dia_marmota']
    robot.tecla(pygame.K_BACKSPACE)
    m = robot.app.pila[-1]
    assert isinstance(m, TT.VelocidadMundo)
    opciones = [o for o in m.opciones if o.texto.startswith(definicion['nombre'] + ':')]
    assert len(opciones) == 1 and opciones[0].ayuda == definicion['ayuda']
    m.i = m.opciones.index(opciones[0])
    robot.tecla(pygame.K_F1)
    assert definicion['ayuda'] in robot.app.voz.registro[-1]
    reloj, velocidad = p.reloj, p.tru()['velocidad']
    robot.tecla(pygame.K_RETURN)
    assert p.truco_guardado('dia_marmota') and p.truco('dia_marmota')
    assert p.tru()['activos'].count('dia_marmota') == 1
    assert p.reloj == reloj and p.tru()['velocidad'] == velocidad
    robot.tecla(pygame.K_ESCAPE)
    categoria = next(c for c in trucos.CATEGORIAS if c['id'] == definicion['categoria'])
    menus_trucos.menu_categoria(p, categoria)
    cheats = robot.app.pila[-1]
    opciones = [o for o in cheats.opciones if o.texto.startswith(definicion['nombre'] + ':')]
    assert len(opciones) == 1 and opciones[0].texto.endswith('sí')
    cheats.i = cheats.opciones.index(opciones[0])
    robot.tecla(pygame.K_LEFT)
    assert not p.truco_guardado('dia_marmota')
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_BACKSPACE)
    m = robot.app.pila[-1]
    opciones = [o for o in m.opciones if o.texto.startswith(definicion['nombre'] + ':')]
    assert len(opciones) == 1 and opciones[0].texto.endswith('no')
    p.cfg['permitir_trucos'] = False
    m.i = m.opciones.index(opciones[0])
    robot.tecla(pygame.K_RETURN)
    assert not p.truco_guardado('dia_marmota')
