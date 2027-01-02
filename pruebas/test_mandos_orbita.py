"""Mismas elecciones a pie en la primera misión, la ciudad, el archivo y la estación."""
import pygame

from juego import trucos_tiempo
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _poner
from pruebas.test_cenit import _abrir
from pruebas.test_hogar_aurora import tripulacion
from pruebas.test_orbita import embarcar, partida
from pruebas.test_rompeolas import _ciudad, _enlace


def _delta(robot, *trucos):
    p = tripulacion(robot)
    if trucos:
        p.cfg["permitir_trucos"] = True
        _poner(p, *trucos)
    elegir(robot, "Viajar a Aurora")
    return p, p.app.pila[-1]


def test_primera_mision_la_ultima_eleccion_gana(robot):
    p, s = _delta(robot, "teletransporte_u")
    antes = p.mundo, p.j.veh, p.pos()
    robot.tecla(pygame.K_q)
    k = s.blanco
    assert k in s.patrulla
    robot.tecla(pygame.K_b)
    assert "Corsario" in robot.dicho()
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.pos == tuple(s.patrulla[k]["pos"]) != s.puntos[1]
    assert s.destino == 1 and not s.visitados
    robot.tecla(pygame.K_TAB)
    robot.tecla(pygame.K_u, pygame.KMOD_SHIFT)
    assert s.pos == s.puntos[1]
    robot.tecla(pygame.K_RETURN)
    assert s.destino == 4 and 1 in s.visitados
    robot.tecla(pygame.K_q)
    robot.tecla(pygame.K_l)
    elegir(robot, s.nombre(2))
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.pos == s.puntos[2] and (p.mundo, p.j.veh, p.pos()) == antes


def test_sin_trucos_andar_hasta_la_patrulla_y_detenerse(robot):
    p, s = _delta(robot)
    inicio = s.pos
    robot.tecla(pygame.K_q)
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.pos == inicio and "teletransporte" in robot.dicho()
    robot.tecla(pygame.K_u)
    robot.tecla(pygame.K_u)
    robot.frames(10)
    assert s.pos == inicio
    robot.tecla(pygame.K_u)
    robot.frames(100)
    assert s.pos == tuple(s.patrulla[s.blanco]["pos"]) and not s.pasos
    robot.tecla(pygame.K_t)
    robot.tecla(pygame.K_u)
    robot.frames(220)
    assert s.pos == s.puntos[1] and not s.pasos


def test_archivo_seleccion_inversa_y_tregua(robot):
    p, ciudad = _ciudad(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "teletransporte_u")
    s = _enlace(robot, ciudad)
    robot.tecla(pygame.K_q)
    primero = s.blanco
    robot.tecla(pygame.K_q, pygame.KMOD_SHIFT)
    assert s.blanco != primero
    robot.tecla(pygame.K_HOME)
    assert "Corsario" in robot.dicho()
    robot.tecla(pygame.K_u, pygame.KMOD_SHIFT)
    assert s.pos == tuple(s.patrulla[s.blanco]["pos"])
    robot.tecla(pygame.K_t)
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.pos == s.puntos[1] and not s.patrulla and not s.blanco


def test_cenit_radar_y_conversacion(robot):
    p, s = _abrir(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "teletransporte_u")
    robot.tecla(pygame.K_F6)
    robot.tecla(pygame.K_F6)
    robot.tecla(pygame.K_TAB)
    nombre, (_, xy, _, _) = next((n, f) for n, f in s.tripulacion.posiciones() if f[0] == s.clave)
    assert nombre in robot.dicho()
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.pos == xy
    robot.tecla(pygame.K_j)
    assert "Soy piloto" in robot.dicho()
    robot.tecla(pygame.K_n)
    assert nombre in robot.dicho()
    robot.tecla(pygame.K_F6, pygame.KMOD_SHIFT)
    robot.tecla(pygame.K_TAB, pygame.KMOD_SHIFT)
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.pos == s.puntos[len(s.paradas)]


def test_reloj_y_movil_dentro_de_la_expedicion(robot):
    p = partida(robot, viajeros_epocas=True)
    _poner(p, "teletransporte_u", "velocidad_mundo")
    s = embarcar(robot)
    inicio = s.pos
    robot.tecla(pygame.K_BACKSPACE)
    assert isinstance(p.app.pila[-1], trucos_tiempo.VelocidadMundo)
    robot.tecla(pygame.K_HOME)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s and trucos_tiempo.porcentaje(p) == 0
    t = s.tripulacion.t
    robot.tecla(pygame.K_m)
    assert p.app.pila[-1] is not s
    elegir(robot, "Paradas del recorrido")
    elegir(robot, s.nombre(2))
    robot.tecla(pygame.K_u)
    robot.frames(240)
    assert s.tripulacion.t == t and s.pos == s.puntos[2] != inicio
    robot.tecla(pygame.K_v)
    assert "Energía" in robot.dicho()
    robot.tecla(pygame.K_w)
    assert "norte" in robot.dicho().lower()


def test_instrucciones_y_estado_real_del_traje(robot):
    p, s = _delta(robot)
    assert "Control de Misión" in robot.dicho() and "emisor" in robot.dicho()
    robot.tecla(pygame.K_m)
    elegir(robot, "Informe de Control de Misión")
    assert p.app.pila[-1] is s and "segundo punto" in robot.dicho()
    robot.tecla(pygame.K_F1)
    assert "F6 cambia" in robot.dicho()
    robot.tecla(pygame.K_BACKSPACE)
    assert p.app.pila[-1] is s and not p.truco("velocidad_mundo")


def test_control_avisa_al_poner_y_al_quitar_el_traje_de_calle(robot):
    from pruebas.test_traje_orbital import _abrir as abrir_traje, _libre
    p, _ = _libre(robot)
    abrir_traje(robot)
    elegir(robot, "Ponerte el traje")
    assert "Control de Misión" in robot.dicho() and "absorbe 3" in robot.dicho()
    elegir(robot, "Quitarte el traje")
    assert "implantes en espera" in robot.dicho()


def test_cambiar_el_alcance_desde_el_movil_en_aurora(robot):
    p, s = _delta(robot)
    p.cfg["permitir_trucos"] = True
    robot.tecla(pygame.K_m)
    elegir(robot, "Trucos")
    opciones = p.app.pila[-1].opciones
    assert not p.truco("alcance_mapa")
    robot.tecla(pygame.K_RETURN)
    assert p.truco("alcance_mapa") and p.tru()["marcada"]
    assert s.alcance("distancia") >= len(s.mapa) - 1 and len(opciones) >= 8
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s


def test_salir_del_selector_no_pierde_la_baliza_y_el_contacto_no_reaparece(robot):
    p, s = _delta(robot, "teletransporte_u", "eliminar_al_contacto")
    robot.tecla(pygame.K_q)
    objetivo = tuple(s.patrulla[s.blanco]["pos"])
    robot.tecla(pygame.K_g)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.pos == objetivo and not s.blanco and not s.patrulla
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.pos == s.puntos[1]
