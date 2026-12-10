"""Issue 61 (subir con el motor apagado, el que dejaste apagado sigue apagado, el puente de un coche forzado) e issue 62
(el piloto del GPS no se va solo al destino siguiente y la voz no pide una media vuelta que no hace)."""
import pygame

from juego import conduccion


def _partida(robot):
    p = robot.nueva_partida()
    p.cfg["sucesos"] = False
    p.cfg["conduccion"] = "asistida"
    return p, p.j


def _coche(p, j, modelo="sedan"):
    v = p.crear_vehiculo(modelo, j.x + 3, j.y, 0, None)
    v.cerrado = False
    return v


# ---------------------------------------------------------------- issue 61
def test_de_serie_el_motor_arranca_al_subir(robot):
    p, j = _partida(robot)
    assert p.cfg["motor_al_subir"] is True
    v = _coche(p, j)
    p._subir(v, False, callar=True)
    assert not v.motor_apagado and v.canal is not None


def test_sin_la_opcion_se_sube_con_el_motor_apagado_y_se_arranca_con_mayusculas_e(robot):
    p, j = _partida(robot)
    p.cfg["motor_al_subir"] = False
    v = _coche(p, j)
    p._subir(v, False)
    assert v.motor_apagado and v.canal is None and "Motor apagado" in robot.dicho()
    robot.frames(40, mantener=(pygame.K_UP,))
    assert abs(v.vel) < 0.01                                   # no anda hasta que lo arrancas
    robot.tecla(pygame.K_e, pygame.KMOD_SHIFT)
    assert not v.motor_apagado and "Motor en marcha" in robot.dicho()


def test_el_que_dejaste_apagado_sigue_apagado_aunque_la_opcion_este_puesta(robot):
    p, j = _partida(robot)
    v = _coche(p, j)
    p._subir(v, False, callar=True)
    robot.tecla(pygame.K_e, pygame.KMOD_SHIFT)
    assert v.motor_apagado
    p.salir_vehiculo(forzado=True)
    p._subir(v, False)
    assert v.motor_apagado and v.canal is None and "Motor apagado" in robot.dicho()


def test_un_coche_forzado_pide_el_puente_y_uno_quitado_a_su_conductor_sigue_en_marcha(robot):
    p, j = _partida(robot)
    p.cfg["motor_al_subir"] = False
    v = _coche(p, j)
    v.puente = True                                            # lo que deja _forzar al abrir la cerradura
    p._subir(v, True, callar=True)
    assert v.motor_apagado
    robot.tecla(pygame.K_e, pygame.KMOD_SHIFT)
    assert v.motor_apagado and v.arranque_hasta is not None and "puente" in robot.dicho()
    segundos = conduccion._ajustes_motor(p.datos)["puente"]
    robot.frames(int(segundos * 30) + 15)
    assert not v.motor_apagado and v.canal is not None and "Motor en marcha" in robot.dicho()
    p.salir_vehiculo(forzado=True)
    w = _coche(p, j, "utilitario")
    w.en_marcha = True                                         # lo que deja la F al sacar al conductor
    p._subir(w, True, callar=True)
    assert not w.motor_apagado and w.canal is not None


def test_el_puente_esta_en_los_datos_y_en_el_editor():
    import json
    import os
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    c = json.load(open(os.path.join(raiz, "data", "datos", "vida.json"), encoding="utf-8"))["vehiculos_propios"][0]
    assert "motor_puente_segundos" in c
    from editor import esquema
    assert "motor_puente_segundos" in str(esquema.ESQUEMAS["ajuste_vehiculos"]["campos"])


# ---------------------------------------------------------------- issue 62
def test_conduciendo_el_piloto_la_voz_no_pide_frenar_y_pulsar_u(robot):
    p, j = _partida(robot)
    p.cfg["piloto_gps"] = True
    v = _coche(p, j)
    p._subir(v, False, callar=True)
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "tienda")
    p.gps_a_lugar(l, callar=True)
    from juego import mundo as M
    px, py = p.gps["ruta"][0]
    v.rumbo = (M.rumbo_a(px - v.x, py - v.y) + 180) % 360      # que el siguiente punto de la ruta quede detrás
    v.dir = M.dir_de_rumbo(v.rumbo)
    assert p.hace_falta_vuelta(v)
    _, texto = p._instruccion()
    assert "pulsa U" not in texto
    p.cfg["piloto_gps"] = False
    _, texto = p._instruccion()
    assert "Da media vuelta" in texto                           # conduciendo tú, sí


def test_al_llegar_si_el_gps_se_pone_solo_con_otro_destino_el_piloto_espera(robot):
    p, j = _partida(robot)
    p.cfg["piloto_gps"] = True
    v = _coche(p, j)
    p._subir(v, False, callar=True)
    lugares = [l for l in p.mundo.lugares.values() if l.tipo in ("tienda", "bar", "banco")]
    a, b = lugares[0], next(l for l in lugares[1:] if abs(l.x - lugares[0].x) + abs(l.y - lugares[0].y) > 80)
    p.fijar_gps(a.x, a.y, a.nombre, auto=True, callar=True)
    v.x, v.y = a.x, a.y                                        # ha llegado
    assert p.piloto_completo()
    p.fijar_gps(b.x, b.y, b.nombre, auto=True, callar=True)     # el paso siguiente de una misión
    assert not p.piloto_completo() and "El piloto se para aquí" in robot.dicho() and b.nombre in robot.dicho()
    robot.tecla(pygame.K_y)
    assert p.piloto_completo() and p.cfg["piloto_gps"] and "El piloto sigue hacia" in robot.dicho()


def test_el_fin_de_un_desvio_tambien_para_al_piloto_y_lo_que_marcas_tu_no(robot):
    p, j = _partida(robot)
    p.cfg["piloto_gps"] = True
    v = _coche(p, j)
    p._subir(v, False, callar=True)
    lugares = [l for l in p.mundo.lugares.values() if l.tipo in ("tienda", "bar", "banco")]
    a, b = lugares[0], next(l for l in lugares[1:] if abs(l.x - lugares[0].x) + abs(l.y - lugares[0].y) > 80)
    p.fijar_gps(b.x, b.y, b.nombre, auto=True, callar=True)     # la misión
    p.fijar_gps(a.x, a.y, a.nombre, callar=True)               # tu desvío
    assert p.gps["nombre"] == a.nombre and p.piloto_completo()
    v.x, v.y = a.x, a.y
    p._volver_del_desvio()
    assert p.gps["nombre"] == b.nombre and not p.piloto_completo()
    p.fijar_gps(a.x, a.y, a.nombre, callar=True)               # lo marcas tú: el piloto va sin esperar
    assert p.piloto_completo()
