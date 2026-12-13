"""Entradas reales, física nativa y preferencias independientes por medio."""
import json
import math

import pygame
import pytest

from juego import agua_libre as A, config, movilidad_personal as MP, movimiento_modos as MM
from juego import equipo_especial as E, menus_juego, i18n, vuelo_libre as VL
from juego.entidades import Jugador
from juego.menus import Menu, Opcion
from pruebas.ayudas.menus import _camino, _ir_a
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_conduccion_cardinal import _escenario
from pruebas.test_movilidad_personal import _jetpack, _elevar
from pruebas.test_vuelo_libre import _preparar, _hasta


def _pulsar(p, tecla, repetida=False):
    p.app.evento_tecla(pygame.event.Event(
        pygame.KEYDOWN, key=tecla, mod=0, unicode="", repeat=repetida))


def _fluido(robot, medio):
    if medio == "agua":
        p = _partida(robot, vida_realista=False, movimiento_agua="brujula")
        p.cambiar_mapa("mar", 900, 900)
        assert A.caer_al_agua(p, 900, 900)
        paso = lambda dt: A.nadar(p, dt)
    else:
        p = _jetpack(robot, vida_realista=False, movimiento_aire="brujula")
        _elevar(robot)
        paso = lambda dt: MP.paso(p, dt)
    p.j.rumbo = 0.
    assert MM.modo(p) == medio
    return p, paso


@pytest.mark.parametrize("medio", ["tierra", "agua", "aire"])
def test_ultima_pulsacion_cambia_rumbo_sin_diagonal_y_antigua_no_reclama(robot, medio):
    p, v = _escenario(robot, medio)
    _pulsar(p, pygame.K_UP)
    p.conducir(.1)
    v.vel = min(4., p.velocidad_maxima(v))
    velocidad = v.vel
    _pulsar(p, pygame.K_RIGHT)
    assert v.rumbo == 90. and v.vel == velocidad
    x, y = v.x, v.y
    p.conducir(.05)
    assert v.x > x and v.y == pytest.approx(y)
    p.app.teclas.discard(pygame.K_RIGHT)
    velocidad, x, y = v.vel, v.x, v.y
    p.conducir(.05)
    assert v.rumbo == 90. and 0 < v.vel < velocidad
    assert v.x > x and v.y == pytest.approx(y)
    _pulsar(p, pygame.K_UP, repetida=True)
    assert v.rumbo == 90.
    p.app.teclas.discard(pygame.K_UP)
    _pulsar(p, pygame.K_UP)
    assert v.rumbo == 0.


def test_borde_nuevo_gana_a_tecla_antigua_aunque_el_conjunto_no_cambie(robot):
    p, v = _escenario(robot)
    _pulsar(p, pygame.K_UP)
    _pulsar(p, pygame.K_RIGHT)
    assert v.rumbo == 90.
    # Una liberación y nueva pulsación entre dos fotogramas es un borde real.
    p.app.teclas.discard(pygame.K_UP)
    _pulsar(p, pygame.K_UP)
    assert p.app.teclas >= {pygame.K_UP, pygame.K_RIGHT}
    assert v.rumbo == 0.
    _pulsar(p, pygame.K_RIGHT, repetida=True)
    assert v.rumbo == 0.


@pytest.mark.parametrize("medio", ["tierra", "agua", "aire"])
def test_opuesta_frena_hasta_cero_incluso_por_debajo_del_umbral_nativo(robot, medio):
    p, v = _escenario(robot, medio)
    v.rumbo, v.vel = 0., .2
    y = v.y
    _pulsar(p, pygame.K_DOWN)
    assert v.rumbo == 0. and v.vel == .2
    p.conducir(.1)
    assert v.vel == 0 and v.rumbo == 0. and v.y >= y
    p.conducir(.05)
    assert v.vel > 0 and v.rumbo == 180.
    assert v.vel <= p.velocidad_maxima(v)


@pytest.mark.parametrize("preferencia", ["giro", "brujula"])
def test_manual_vehiculo_inmediato_repeticion_y_tiempo_combustible_una_vez(robot, preferencia):
    p, v = _escenario(robot, combustible=True)
    p.cfg["movimiento_vehiculo"] = preferencia
    _poner(p, "pasos_manuales_libres")
    posicion, reloj, litros = p.pos(), p.t, p.litros(v)
    _pulsar(p, pygame.K_UP)
    despues = (p.pos(), v.vel, p.litros(v))
    assert p.pos() != posicion and 0 < v.vel <= p.velocidad_maxima(v)
    assert p.litros(v) < litros and p.t == reloj
    _pulsar(p, pygame.K_UP, repetida=True)
    _pulsar(p, pygame.K_UP)
    assert (p.pos(), v.vel, p.litros(v)) == despues
    p.conducir(MM.AJ("pulso_segundos"))
    assert (p.pos(), v.vel, p.litros(v)) == despues
    p.conducir(.05)
    assert p.pos() != despues[0] and p.litros(v) < despues[2]


@pytest.mark.parametrize("medio", ["agua", "aire"])
def test_fluido_acelera_gira_con_rapidez_escalar_y_desliza_sin_tecla_antigua(robot, medio):
    p, paso = _fluido(robot, medio)
    inicio = p.pos()
    _pulsar(p, pygame.K_UP)
    paso(.1)
    primero = p.j.y - inicio[1]
    paso(.1)
    segundo = p.j.y - inicio[1] - primero
    assert 0 < primero < segundo
    velocidad = p._marcha_fluida["velocidad"]
    _pulsar(p, pygame.K_RIGHT)
    assert p.j.rumbo == 90. and p._marcha_fluida["velocidad"] == velocidad
    x, y = p.pos()
    paso(.1)
    assert p.j.rumbo == 90. and p.j.x > x and p.j.y == pytest.approx(y)
    assert p._marcha_fluida["velocidad"] >= velocidad
    velocidad, x, y = p._marcha_fluida["velocidad"], p.j.x, p.j.y
    p.app.teclas.discard(pygame.K_RIGHT)
    paso(.1)
    assert 0 < p._marcha_fluida["velocidad"] < velocidad
    assert p.j.rumbo == 90. and p.j.x > x and p.j.y == pytest.approx(y)
    for _ in range(100):
        paso(.05)
    assert p._marcha_fluida["velocidad"] == 0.
    quieto = p.pos()
    paso(.1)
    assert p.pos() == quieto


@pytest.mark.parametrize("medio", ["agua", "aire"])
def test_fluido_opuesta_conserva_rumbo_hasta_parar_y_luego_invierte(robot, medio):
    p, paso = _fluido(robot, medio)
    _pulsar(p, pygame.K_UP)
    for _ in range(10):
        paso(.05)
    velocidad = p._marcha_fluida["velocidad"]
    _pulsar(p, pygame.K_DOWN)
    y = p.j.y
    paso(.05)
    assert 0 < p._marcha_fluida["velocidad"] < velocidad
    assert p.j.rumbo == 0. and p.j.y > y
    for _ in range(10):
        paso(.05)
    assert p.j.rumbo == 180. and p._marcha_fluida["velocidad"] > 0


@pytest.mark.parametrize("medio", ["agua", "aire"])
def test_fluido_manual_no_duplica_movimiento_ni_costes(robot, medio):
    p, paso = _fluido(robot, medio)
    _poner(p, "pasos_manuales_libres")
    inicio = p.pos()
    _pulsar(p, pygame.K_UP)
    despues = (p.pos(), p.aguante, p.aire, MP.guardar(p)["combustible"])
    assert p.pos() != inicio
    _pulsar(p, pygame.K_UP, repetida=True)
    paso(MM.AJ("pulso_segundos"))
    assert (p.pos(), p.aguante, p.aire, MP.guardar(p)["combustible"]) == despues
    paso(.05)
    assert p.pos() != despues[0]


@pytest.mark.parametrize("medio", ["agua", "aire"])
@pytest.mark.parametrize("preferencia", ["giro", "brujula"])
def test_fluido_incapacitado_no_hereda_inercia_ni_pulsaciones(robot, medio, preferencia):
    p, paso = _fluido(robot, medio)
    _pulsar(p, pygame.K_UP)
    paso(.1)
    p.cfg[MM.CLAVES[medio]] = preferencia
    _poner(p, "pasos_manuales_libres")
    E.estado(p.j)["dormido"] = 10.
    punto, rumbo = p.pos(), p.j.rumbo
    _pulsar(p, pygame.K_RIGHT)
    paso(.05)
    assert p.pos() == punto and p.j.rumbo == rumbo


@pytest.mark.parametrize("medio", ["agua", "aire"])
def test_fluido_giros_conserva_marcha_relativa_sin_modificar_otra_opcion(robot, medio):
    p, paso = _fluido(robot, medio)
    p.cfg[MM.CLAVES[medio]] = "giro"
    p.cfg["movimiento"] = "brujula"
    _pulsar(p, pygame.K_RIGHT)
    assert p.j.rumbo == 45.
    punto = p.pos()
    paso(.1)
    assert p.pos() == punto
    p.app.teclas.discard(pygame.K_RIGHT)
    _pulsar(p, pygame.K_UP)
    paso(.1)
    assert p.j.x > punto[0] and p.j.y > punto[1]
    assert p.j.x - punto[0] == pytest.approx(p.j.y - punto[1])
    assert p.cfg["movimiento"] == "brujula"


@pytest.mark.parametrize("conservar", [False, True])
def test_avion_en_tierra_usa_conduccion_y_solo_d_cambia_a_vuelo(robot, conservar):
    p, v = _preparar(robot)
    p.cfg["movimiento_vehiculo"], p.cfg["movimiento_aire"] = "brujula", "giro"
    _pulsar(p, pygame.K_RIGHT)
    p.conducir(.05)
    assert MM.modo(p) == "tierra" and v.rumbo == 90. and v.alt == 0
    p.app.teclas.clear()
    robot.tecla(pygame.K_d)
    assert v.alt == 0. and MM.modo(p) == "tierra"
    _hasta(robot, lambda: v.fase == "vuelo")
    assert MM.modo(p) == "aire" and MM.preferencia(p) == "giro"
    if conservar:
        _poner(p, VL.ATERRIZAJE)
    assert p.vuelo_aterrizar(v)
    _hasta(robot, lambda: v.alt == 0., segundos=30)
    if not conservar:
        assert p.j.veh is None and MM.modo(p) == "pie"
        p._subir(v, False, callar=True)
    assert p.j.veh is v and v.fase == "tierra"
    assert MM.modo(p) == "tierra" and MM.preferencia(p) == "brujula"


def test_espiritu_en_mar_conserva_movimiento_a_pie_y_no_inventa_vuelo(robot):
    from pruebas.test_espiritu_acciones import preparar
    p = preparar(robot)
    p.cambiar_mapa("mar", 900, 900)
    p.cfg["movimiento"], p.cfg["movimiento_agua"], p.cfg["movimiento_aire"] = "giro", "brujula", "brujula"
    assert MM.modo(p) == "pie"
    rumbo = p.j.rumbo
    _pulsar(p, pygame.K_RIGHT)
    assert p.j.rumbo == (rumbo + 90.) % 360
    assert not MP.activo(p) and p.j.veh is None


def test_mando_ejes_y_botones_respetan_bordes_sin_diagonal_ni_doble_pulso(robot):
    p, v = _escenario(robot)
    md = p.app.mando
    md.simulado = True
    _poner(p, "pasos_manuales_libres")
    md.eje("ly", -1.)
    md.actualizar(.05)
    assert v.vel > 0 and v.rumbo == 0.
    despues = p.pos(), v.vel
    p.conducir(.05)
    assert (p.pos(), v.vel) == despues
    secuencia = p.app._movimiento_secuencia
    md.actualizar(.05)
    assert p.app._movimiento_secuencia == secuencia
    md.eje("ly", 0.)
    md.eje("lx", 1.)
    md.actualizar(.05)
    assert v.rumbo == 90.
    md.eje("lx", 0.)
    md.actualizar(.05)
    # Las dos acciones mantenidas llegan antes de un fotograma.
    md.mapa["coche"]["a"], md.mapa["coche"]["b"] = "acelerar", "frenar"
    md.boton("a", True)
    md.boton("b", True)
    secuencia = p.app._movimiento_secuencia
    md.boton("b", True)
    md.actualizar(.05)
    assert p.app._movimiento_secuencia == secuencia
    assert MM.direccion(p, p.app.teclas) == pygame.K_DOWN
    md.boton("b", False)
    md.actualizar(.05)
    assert MM.direccion(p, p.app.teclas) is None
    md.boton("a", False)
    md.actualizar(.05)
    md.boton("a", True)
    assert MM.direccion(p, p.app.teclas) == pygame.K_UP


def test_menu_y_cambio_de_cuerpo_no_recuperan_direccion_mantenida(robot):
    p, v = _escenario(robot)
    _pulsar(p, pygame.K_UP)
    p.conducir(.1)
    menu = Menu(p.app, "Pausa", [Opcion("Volver", ayuda="Volver.")])
    p.app.abrir(menu)
    p.app.cerrar(menu)
    _pulsar(p, pygame.K_UP, repetida=True)
    velocidad = v.vel
    p.conducir(.05)
    assert v.vel < velocidad
    p.app.teclas.discard(pygame.K_UP)
    _pulsar(p, pygame.K_UP)
    p.conducir(.05)
    assert MM.direccion(p, p.app.teclas) == pygame.K_UP
    original = p.j
    nuevo = Jugador()
    nuevo.veh, nuevo.mapa = v, original.mapa
    p.j = nuevo
    try:
        assert MM.direccion(p, p.app.teclas) is None
        p.app.teclas.discard(pygame.K_UP)
        _pulsar(p, pygame.K_UP)
        assert MM.direccion(p, p.app.teclas) == pygame.K_UP
    finally:
        p.j = original


def test_cuatro_preferencias_migran_validan_y_persisten(tmp_path):
    ruta = tmp_path / "opciones.json"
    ruta.write_text(json.dumps({"movimiento": "giro", "movimiento_vehiculo": "brujula"}), encoding="utf-8")
    cfg = config.Config(str(ruta))
    assert [cfg[k] for k in MM.CLAVES.values()] == ["giro", "brujula", "brujula", "giro"]
    cfg["movimiento_agua"], cfg["movimiento_aire"] = "giro", "brujula"
    assert cfg.guardar()
    nueva = config.Config(str(ruta))
    assert [nueva[k] for k in MM.CLAVES.values()] == ["giro", "brujula", "giro", "brujula"]
    ruta.write_text(json.dumps({"movimiento_agua": "diagonal", "movimiento_aire": 9}), encoding="utf-8")
    nueva = config.Config(str(ruta))
    assert nueva["movimiento_agua"] == nueva["movimiento_aire"] == "brujula"


@pytest.mark.parametrize("clave", ["movimiento_agua", "movimiento_aire"])
def test_opciones_f1_reales_independientes_y_traducidas(robot, clave):
    app = robot.app
    opcion = _camino(menus_juego.opciones(app, abrir=False, construir=True), clave)[-1]
    menu = Menu(app, "Movement", [opcion])
    app.abrir(menu)
    _ir_a(robot, menu, opcion, opcion.texto)
    otras = {k: app.cfg[k] for k in MM.CLAVES.values() if k != clave}
    robot.tecla(pygame.K_F1)
    dicho = robot.dicho()
    assert ("latest arrow" if i18n.actual() == "en" else "última flecha") in dicho
    robot.tecla(pygame.K_RIGHT)
    assert app.cfg[clave] == "giro"
    assert otras == {k: app.cfg[k] for k in otras}


@pytest.mark.parametrize("medio", ["agua", "aire"])
def test_fluido_misma_duracion_distintas_cadencias_y_limite_nativo(robot, medio):
    p, paso = _fluido(robot, medio)
    _pulsar(p, pygame.K_UP)
    inicio = p.pos()
    for _ in range(40):
        paso(.1)
    distancia = math.dist(inicio, p.pos())
    rapidez = p._marcha_fluida["velocidad"]
    p.j.x, p.j.y = inicio
    p._marcha_fluida = None
    for _ in range(80):
        paso(.05)
    assert math.dist(inicio, p.pos()) == pytest.approx(distancia, abs=1e-8)
    assert p._marcha_fluida["velocidad"] == pytest.approx(rapidez)
    tope = 1.7 if medio == "agua" else MP.SPEED * p.mod_necesidades()
    assert rapidez == pytest.approx(tope) and distancia <= 4 * tope


def test_mando_mantenido_en_menu_necesita_un_borde_fisico_nuevo(robot):
    p, v = _escenario(robot)
    md = p.app.mando
    md.simulado = True
    _poner(p, "pasos_manuales_libres")
    md.eje("ly", -1.)
    md.actualizar(.05)
    p.conducir(.05)  # Consume el pulso, sin añadir otro paso.
    menu = Menu(p.app, "Pausa", [Opcion("Volver", ayuda="Volver.")])
    p.app.abrir(menu)
    md.actualizar(.05)  # El conjunto mantenido del juego queda vacío en el menú.
    p.app.cerrar(menu)
    secuencia, velocidad = p.app._movimiento_secuencia, v.vel
    md.actualizar(.05)
    assert p.app._movimiento_secuencia == secuencia
    p.conducir(.05)
    assert v.vel < velocidad
    md.eje("ly", 0.)
    md.eje("ly", -1.)  # El centro y la nueva presión llegan antes del siguiente fotograma.
    md.actualizar(.05)
    assert p.app._movimiento_secuencia > secuencia
    assert MM.direccion(p, p.app.teclas) == pygame.K_UP


def test_borde_del_cuerpo_anterior_no_controla_vehiculo_al_entrar(robot):
    p = _partida(robot, movimiento="brujula", movimiento_vehiculo="brujula")
    _pulsar(p, pygame.K_UP)
    v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    v.motor_apagado, v.arranque_hasta, v.vel = False, None, 0.
    p.conducir(.05)
    assert v.vel == 0.
    p.app.teclas.discard(pygame.K_UP)
    _pulsar(p, pygame.K_UP)
    p.conducir(.05)
    assert v.vel > 0.


@pytest.mark.parametrize("vuelo", ["giro", "brujula"])
def test_misma_entrada_continua_al_despegar_y_usa_preferencia_aerea(robot, vuelo):
    p, v = _preparar(robot)
    p.cfg["movimiento_vehiculo"], p.cfg["movimiento_aire"] = "brujula", vuelo
    _pulsar(p, pygame.K_UP)
    p.conducir(.05)
    assert v.vel > 0 and MM.modo(p) == "tierra"
    robot.tecla(pygame.K_d)
    secuencia = p.app._movimiento_secuencia
    _hasta(robot, lambda: v.fase == "vuelo")
    assert p.app._movimiento_secuencia == secuencia
    assert MM.modo(p) == "aire" and MM.preferencia(p) == vuelo
    assert pygame.K_UP in MM.entrada(p, p.app.teclas)
    velocidad = v.vel
    p.conducir(.05)
    assert v.vel > velocidad
    assert MM.dueno(p)[1] is v


def test_cambiar_a_giros_no_resucita_entrada_anterior_a_menu(robot):
    p, v = _escenario(robot)
    _pulsar(p, pygame.K_UP)
    p.conducir(.1)
    menu = Menu(p.app, "Pausa", [Opcion("Volver", ayuda="Volver.")])
    p.app.abrir(menu)
    p.cfg["movimiento_vehiculo"] = "giro"
    p.app.cerrar(menu)
    velocidad = v.vel
    _pulsar(p, pygame.K_UP, repetida=True)
    p.conducir(.05)
    assert v.vel < velocidad
    p.app.teclas.discard(pygame.K_UP)
    _pulsar(p, pygame.K_UP)
    velocidad = v.vel
    p.conducir(.05)
    assert v.vel > velocidad


@pytest.mark.parametrize("manual", [False, True])
@pytest.mark.parametrize("mando", [False, True])
def test_movimiento_interior_conserva_dueno_y_mapa_fisico_canonico(robot, manual, mando):
    from pruebas.test_combate_interiores import preparar, abrir
    p, l = preparar(robot)
    p.cfg["movimiento"] = "brujula"
    if manual:
        _poner(p, "pasos_manuales_libres")
    exterior, mapa = p.pos(), p.mundo
    escena = abrir(p, l)
    inicio = escena.xy
    if mando:
        md = p.app.mando
        md.simulado = True
        assert md.contexto() == "pie"
        md.eje("ly", -.7)
        md.actualizar(.05)
    else:
        _pulsar(p, pygame.K_UP)
    if manual:
        assert escena.xy[1] > inicio[1]
    robot.frames(10, dt=.05)
    assert escena.xy[1] > inicio[1] and escena.xy[0] == pytest.approx(inicio[0])
    assert p.pos() == exterior and p.mundo is mapa
    assert p.app._movimiento_duenos[pygame.K_UP][2] is escena.mundo
    with escena.contexto():
        assert MM.dueno(p)[2] is escena.mundo
    menu = Menu(p.app, "Pausa interior", [Opcion("Volver", ayuda="Volver.")])
    p.app.abrir(menu)
    if mando:
        md.actualizar(.05)
    p.app.cerrar(menu)
    quieto = escena.xy
    if mando:
        md.actualizar(.05)
    else:
        _pulsar(p, pygame.K_UP, repetida=True)
    robot.frames(3, dt=.05)
    assert escena.xy == quieto and p.pos() == exterior
    p.app.cerrar(escena)
    assert MM.dueno(p)[2] is mapa and p.pos() == exterior


def test_vehiculo_interior_sigue_aparcado_con_pulso_manual(robot):
    from pruebas.test_combate_interiores import preparar, abrir
    p, l = preparar(robot)
    _poner(p, "edificios_desde_vehiculo", "pasos_manuales_libres")
    p.cfg["movimiento_vehiculo"] = "brujula"
    v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    exterior = p.pos(), v.vel
    escena = abrir(p, l)
    dentro = escena.xy
    _pulsar(p, pygame.K_UP)
    robot.frames(3, dt=.05)
    assert escena.xy == dentro and (p.pos(), v.vel) == exterior
    assert p.j.veh is v
