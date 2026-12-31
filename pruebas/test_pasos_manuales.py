"""Pulsaciones de flechas: respuesta inmediata y cadencia sostenida sin aceleración."""
import math
from types import SimpleNamespace

import pygame
import pytest

from juego.menus import Menu, Opcion


def partida(robot, activo=True):
    p = robot.nueva_partida()
    p.cfg["permitir_trucos"] = True
    p.cfg["movimiento"], p.cfg["correr_alternar"] = "brujula", False
    for k in ("sucesos", "patrullas_calle", "ambulancias"):
        p.cfg[k] = False
    p.personas, p.vehiculos = [], []
    p.t_evento = p.t_poblar = 1e9
    # Un tramo real despejado para comparar distancias sin el azar del tráfico.
    punto = next((x, y) for x in range(20, 400, 10) for y in range(20, 400, 10)
                 if all(p.mundo.transitable(x + dx, y + dy) for dx in range(-2, 3) for dy in range(-2, 21)))
    p.j.x, p.j.y = punto
    if activo:
        p.truco_alternar("pasos_manuales_libres")
    return p


@pytest.mark.parametrize("modo", ("flecha", "gps", "interior"))
def test_correr_por_defecto_sigue_el_rumbo_real_sin_cambiar_las_restricciones(robot, modo):
    p = partida(robot, activo=False)
    inicio = p.pos()
    destino = inicio[0], inicio[1] + 18
    if modo == "flecha":
        p.app.teclas.add(pygame.K_UP)
    elif modo == "gps":
        p.gps = {"ruta": [destino]}
        p.paseo_auto = True
        p.t_paseo_atasco = 0.
    for correr, agachado, velocidad in [(False, False, 2.6), (True, False, 6.), (True, True, 1.3)]:
        p.j.x, p.j.y = inicio
        p.cfg["correr_por_defecto"], p.j.agachado = correr, agachado
        for _ in range(24):
            p.caminar(1 / 24, hacia=destino if modo == "interior" else None)
        assert math.dist(inicio, p.pos()) == pytest.approx(velocidad)


@pytest.mark.parametrize("corre", (False, True))
def test_pasos_cada_pulsacion_mueve_y_suena_sin_fotograma_ni_espera(robot, corre):
    p = partida(robot)
    if corre:
        p.app.teclas.add(pygame.K_LSHIFT)
    inicio, reloj, tiempo, metros, pie = p.pos(), p.reloj, p.t, p.j.stats["metros_pie"], p.pie
    for n in range(5):
        robot.tecla(pygame.K_UP)
        assert p.j.y - inicio[1] == pytest.approx((n + 1) * (1.5 if corre else .85))
        assert p.pie != pie
        pie = p.pie
    assert p.reloj == reloj and p.t == tiempo
    assert p.j.stats["metros_pie"] - metros == pytest.approx(7.5 if corre else 4.25)


@pytest.mark.parametrize("corre", (False, True))
def test_pasos_mantener_y_repetir_no_multiplica_distancia_o_cadencia(robot, corre):
    p = partida(robot)
    if corre:
        p.app.teclas.add(pygame.K_LSHIFT)
    inicio = p.pos()
    velocidad = p._velocidad_pie(corre)
    p.app.inyectar(pygame.K_UP, soltar=False)
    inmediato = p.pos()
    for _ in range(5):
        p.app.inyectar(pygame.K_UP, soltar=False)
        p.app.evento_tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP, mod=0, unicode="", repeat=True))
    assert p.pos() == inmediato
    robot.frames(40, dt=.03)
    assert p.j.y - inicio[1] == pytest.approx(velocidad * 1.2)
    p.app.teclas.discard(pygame.K_UP)
    antes = p.pos()
    robot.tecla(pygame.K_UP)
    assert p.j.y - antes[1] == pytest.approx(1.5 if corre else .85)


def test_pasos_nueva_pulsacion_reinicia_espera_y_agachado_no_corre(robot):
    p = partida(robot)
    p.j.agachado = True
    p.app.teclas.add(pygame.K_LSHIFT)
    inicio, aguante, tiempo = p.pos(), p.aguante, p.t
    for _ in range(3):
        robot.tecla(pygame.K_UP)
    assert p.j.y - inicio[1] == pytest.approx(2.55)
    assert p.j.agachado and not p.corriendo_ahora() and p.aguante == aguante
    # Una pulsación suelta no obliga a esperar el tiempo adelantado por la anterior.
    assert p.t == tiempo


def test_pasos_colision_real_pared_y_vehiculo_no_se_atraviesan(robot):
    p = partida(robot)
    # Encuentra el borde real de una fachada a intervalos menores que el paso.
    x, y = next((x, y) for x in range(15, 500) for y in range(15, 150)
                if p.mundo.transitable(x, y) and p.mundo.superficie(x, y + 1) == "pared")
    p.j.x, p.j.y = x, y
    for _ in range(5):
        robot.tecla(pygame.K_UP)
        assert p.mundo.transitable(*p.pos()) and p.j.y < y + 1
    p.j.x, p.j.y = p.mundo.punto_libre(20, 30)
    v = p.crear_vehiculo("sedan", p.j.x, p.j.y + 1.2, 0, "aparcado")
    antes = p.pos()
    robot.tecla(pygame.K_UP)
    assert p.j.y < v.y and p.j.veh is None
    assert math.dist(antes, p.pos()) <= .85 + 1e-6


def test_pasos_giros_diagonal_y_atras_respetan_controles(robot):
    p = partida(robot)
    p.cfg["movimiento"] = "giro"
    inicio, rumbo = p.pos(), p.j.rumbo
    robot.tecla(pygame.K_RIGHT)
    assert p.pos() == inicio and p.j.rumbo == pytest.approx((rumbo + 45) % 360)
    p.j.rumbo = 0
    robot.tecla(pygame.K_DOWN)
    assert p.j.y - inicio[1] == pytest.approx(-.85)
    p.cfg["movimiento"] = "brujula"
    inicio = p.pos()
    p.app.teclas.add(pygame.K_RIGHT)
    robot.tecla(pygame.K_UP)
    assert math.dist(inicio, p.pos()) == pytest.approx(.85)
    assert p.j.x > inicio[0] and p.j.y > inicio[1]


def test_pasos_apagado_menus_vehiculo_y_limites_locales(robot):
    p = partida(robot, False)
    inicio = p.pos()
    robot.tecla(pygame.K_UP)
    assert p.pos() == inicio
    p.truco_alternar("pasos_manuales_libres")
    for modo in ("pendiente", "servidor", "amigos", "maestro"):
        p.app.enlace = object() if modo == "pendiente" else None
        p.en_servidor = modo == "servidor"
        p.red = SimpleNamespace(conectado=True) if modo == "amigos" else None
        p.cfg["permitir_trucos"] = modo != "maestro"
        robot.tecla(pygame.K_UP)
        assert p.pos() == inicio
    p.app.enlace, p.en_servidor, p.red = None, False, None
    p.cfg["permitir_trucos"] = True
    menu = Menu(p.app, "Menú de prueba", [Opcion("Estado", ayuda="Leer estado.")])
    p.app.abrir(menu)
    robot.tecla(pygame.K_UP)
    assert p.pos() == inicio
    p.app.cerrar(menu)
    v = p.crear_vehiculo("sedan", *inicio, 0, None)
    p._subir(v, False, callar=True)
    antes = p.pos()
    robot.tecla(pygame.K_UP)
    assert p.pos() != antes and p.j.veh is v
    assert 0 < v.vel <= p.velocidad_maxima(v)


def test_evento_remapeado_conserva_borde_y_repeticion(robot):
    p = partida(robot)
    from juego import teclado
    teclado.cambiar(p.cfg, pygame.K_UP, pygame.K_w)
    antes = p.pos()
    p.app.inyectar(pygame.K_w, soltar=False)
    despues = p.pos()
    assert despues[1] > antes[1]
    p.app.evento_tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_w, mod=0, unicode="w", repeat=True))
    assert p.pos() == despues


@pytest.mark.parametrize("cambio", ("mapa", "menu", "vehiculo"))
def test_paso_manual_interrumpe_subpasos_tras_cambio_real_de_contexto(robot, monkeypatch, cambio):
    p = partida(robot)
    caminar = p.caminar
    llamadas, destino = [], []
    def avanzar(dt, manual=False):
        llamadas.append(dt)
        caminar(dt, manual=manual)
        if len(llamadas) == 1:
            if cambio == "mapa":
                p.cambiar_mapa("mar", 1200, 800)
            elif cambio == "menu":
                p.app.abrir(Menu(p.app, "Interrupción", [Opcion("Volver", ayuda="Volver al juego.")]))
            else:
                v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
                p._subir(v, False, callar=True)
            destino.append(p.pos())
    monkeypatch.setattr(p, "caminar", avanzar)
    robot.tecla(pygame.K_UP)
    assert len(llamadas) == 1 and p.pos() == destino[0]
    assert p._paso_manual_credito is None
