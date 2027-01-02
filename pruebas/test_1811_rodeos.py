"""Rodear lo que estorba a pie y en coche, cruzar mirando los dos carriles, el aviso al bajar a la calzada y el GPS que
espera al acabar un desvío. Cada opción, con lo de antes."""
import math

import pygame
import pytest

from juego import config, mundo as M, opciones_dep, rodeos
from juego.entidades import Vehiculo
from pruebas.ayudas import partida
from pruebas.ayudas.menus import cambiar_opciones

B = M.B


def _sin_coches(p):
    for v in list(p.vehiculos):
        p.quitar_vehiculo(v)


def _coche(p, x, y, d, vel=0.0, ia=None):
    v = p.crear_vehiculo("sedan", x, y, d, ia)
    v.vel, v.rumbo = vel, d * 90.0
    return v


def test_las_opciones_se_explican_y_viajan_con_la_partida(robot):
    partida(robot)
    claves = ("rodear_a_pie", "rodear_parados", "cruzar_aviso", "gps_tras_desvio")
    for clave, c in cambiar_opciones(robot, claves).items():
        assert c.ayuda and c.seccion == "Movimiento y conducción" and c.despues in config.OPCIONES[clave] and clave in opciones_dep.FOTO


# ------------------------------------------------------------------ a pie
def _tras_el_edificio(p):
    """Un punto de la acera con un edificio entre él y el de la calle paralela."""
    m = p.mundo
    for i in range(1, m.NX - 2):
        for k in range(1, m.NY - 2):
            x, y = i * B + 7.5, k * B + 45.0
            fin = (x + B - 15.0, y)
            if not m.sobre_vias(x, y) and m.superficie(x + 6, y) == "pared" and m.superficie(*fin) == "acera" and m.superficie(x + 40, y) == "pared":
                return (x, y), fin
    pytest.skip("no hay una manzana cerrada")


def _paseo(p, fin, segundos=90):
    p.gps["ruta"] = [fin]
    p.paseo_auto = True
    for _ in range(int(segundos * 20)):
        p.t += 0.05
        p.gps["ruta"] = [fin]
        p.caminar(0.05)
        if not p.paseo_auto or math.hypot(p.j.x - fin[0], p.j.y - fin[1]) < 3:
            break
    return math.hypot(p.j.x - fin[0], p.j.y - fin[1])


def test_caminando_solo_rodea_el_edificio(robot):
    p = partida(robot)
    _sin_coches(p)
    ini, fin = _tras_el_edificio(p)
    p.j.x, p.j.y = ini
    p.fijar_gps(*fin, "Un sitio", callar=True)
    assert _paseo(p, fin) < 3 and p.paseo_auto and "lo rodeas" in robot.dicho()


def test_con_parar_se_queda_como_antes(robot):
    p = partida(robot, rodear_a_pie="parar")
    _sin_coches(p)
    ini, fin = _tras_el_edificio(p)
    p.j.x, p.j.y = ini
    p.fijar_gps(*fin, "Un sitio", callar=True)
    assert _paseo(p, fin) > 20 and not p.paseo_auto and "Hay un obstáculo y no puedo seguir solo" in robot.dicho()


def test_el_camino_no_atraviesa_nada_y_sin_salida_no_insiste():
    class Plano:
        def superficie(self, x, y):
            return "pared" if abs(x - 10) < 2 and abs(y) < 12 else "acera"

        def sobre_vias(self, x, y):
            return False
    m = Plano()
    puntos = [(0.0, 0.0)] + rodeos.camino_a_pie(m, 0.0, 0.0, 20.0, 0.0, 1.0, 5000)
    assert math.hypot(puntos[-1][0] - 20, puntos[-1][1]) < 1
    for (ax, ay), (bx, by) in zip(puntos, puntos[1:]):
        assert all(m.superficie(ax + (bx - ax) * k / 40, ay + (by - ay) * k / 40) == "acera" for k in range(41))
    m.superficie = lambda x, y: "acera" if math.hypot(x, y) < 1 else "pared"
    assert rodeos.camino_a_pie(m, 0.0, 0.0, 20.0, 0.0, 1.5, 5000) == []


# ------------------------------------------------------------------ cruzar
def _al_bordillo(p):
    """En la acera este de una avenida, a punto de cruzarla hacia el oeste. Devuelve el eje y la altura."""
    m = p.mundo
    i, k = next((i, k) for i in range(1, m.NX - 1) for k in range(1, m.NY - 1)
                if not m.sobre_vias(i * B, k * B + 45) and m.superficie(i * B + 7, k * B + 45) == "acera" and m.superficie(i * B - 7, k * B + 45) == "acera")
    x, y = i * B, k * B + 45.0
    p.j.x, p.j.y, p.j.rumbo = x + 6.4, y, 270.0
    return x, y


def test_caminando_solo_mira_tambien_el_otro_carril(robot):
    p = partida(robot)
    _sin_coches(p)
    x, y = _al_bordillo(p)
    paso = (x + 5.9, y)
    assert not p.paseo_espera_trafico(*paso)
    v = _coche(p, x - 3, y + 45, 2, 10.0, "trafico")                # por el carril del otro lado, a cuatro segundos y medio
    assert p.paseo_espera_trafico(*paso)
    v.y = y - 10                                                     # ya ha pasado
    p.t += 0.1
    assert not p.paseo_espera_trafico(*paso)


def test_con_trafico_sin_fin_no_espera_para_siempre(robot):
    p = partida(robot)
    _sin_coches(p)
    x, y = _al_bordillo(p)
    v = _coche(p, x - 3, y + 30, 2, 10.0, "trafico")
    esperas = 0
    while p.paseo_espera_trafico(x + 5.9, y) and esperas < 1000:
        p.t += 0.1
        v.y -= 1.0
        if v.y < y:
            v.y = y + 30
            p.sis.rodeos.olvidar_trafico()
        esperas += 1
    assert 100 < esperas < 400


@pytest.mark.parametrize("modo, dice, baja", [("avisar", True, True), ("parar", True, False), ("no", False, True)])
def test_andando_tu_avisa_antes_de_bajar(robot, modo, dice, baja):
    p = partida(robot, cruzar_aviso=modo, movimiento="brujula", atropello_escena=False)
    _sin_coches(p)
    p.personas.clear()
    x, y = _al_bordillo(p)
    p.j.x = x + 7.5
    v = _coche(p, x + 3, y - 30, 0, 9.0)
    v.ia = "trafico"
    antes = len(robot.app.voz.registro)
    for _ in range(8):
        v.y, v.vel = y - 30, 9.0
        p.sis.rodeos._vistos = {}
        p.j.salud = 100
        robot.frames(4, mantener=(pygame.K_LEFT,))
    dicho = " ".join(str(t) for t in robot.app.voz.registro[antes:])
    assert ("Viene un vehículo por la izquierda" in dicho) == dice, dicho
    assert (p.j.x < x + 6) == baja


# ------------------------------------------------------------------ en coche
def _calle(p, **hueco):
    """Tú, en el carril de una avenida hacia el norte, y uno parado delante."""
    _sin_coches(p)
    p.personas.clear()
    m = p.mundo
    i = next(i for i in range(1, m.NX - 1) if not m.sobre_vias(i * B + 3, B + 45) and m.dir_valida(i, 1, 0))
    x, y = m.carril("V", i, 0), B + 14.0
    v = _coche(p, x, y, 0)
    p.hacer_mio(v, callar=True)
    p._subir(v, False, callar=True)
    v.x, v.y, v.vel = x, y, 5.0
    o = _coche(p, x, y + hueco.get("a", 30.0), 0)
    return v, o


def _conducir(p, v, segundos, teclas=frozenset({pygame.K_UP})):
    p.app.teclas = set(teclas)
    lados = [v.x]
    for _ in range(int(segundos * 20)):
        p.t += 0.05
        p.conducir(0.05)
        lados.append(v.x)
        if v.y > 2 * B - 9:
            break
    p.app.teclas = set()
    return min(lados)


def test_adelanta_al_parado_y_vuelve_a_su_carril(robot):
    p = partida(robot, conduccion="asistida", frenada_auto=True, rodear_parados="siempre")
    v, o = _calle(p)
    salud, x0 = v.salud, v.x
    izquierda = _conducir(p, v, 20)
    assert v.y > o.y + 8 and izquierda < x0 - 5 and abs(v.x - x0) < 0.5 and v.salud == salud and "Adelantas por la izquierda" in robot.dicho()


@pytest.mark.parametrize("caso", ["no", "piloto", "cruce", "frente", "gente"])
def test_no_adelanta_si_no_debe(robot, caso):
    p = partida(robot, conduccion="asistida", frenada_auto=True, rodear_parados=caso if caso in ("no", "piloto") else "siempre")
    v, o = _calle(p, a=66.0 if caso == "cruce" else 30.0)
    if caso == "frente":
        _coche(p, v.x - 6, o.y + 6, 2)                                # parado en el carril contrario
    if caso == "gente":
        from juego.entidades import Persona
        q = Persona("peaton", v.x - 6, o.y)
        p.personas.append(q)
    x0 = v.x
    assert _conducir(p, v, 8) > x0 - 1 and v.y < o.y
    assert p.sis.rodeos.adelanta is None


def test_no_adelanta_a_la_fila_del_semaforo(robot, monkeypatch):
    p = partida(robot, conduccion="asistida", frenada_auto=True)
    v, o = _calle(p)
    o.ia = "trafico"
    monkeypatch.setattr(type(p), "_semaforo_rojo", lambda self, q: q is o)
    x0 = v.x
    assert _conducir(p, v, 8) > x0 - 1


# ------------------------------------------------------------------ el GPS tras un desvío
def _desvio(p):
    x, y = p.pos()
    p.fijar_gps(x + 300, y + 300, "el puerto", callar=True)
    v = Vehiculo(p.modelos["sedan"], x + 2, y)
    p.vehiculos.append(v)
    p.hacer_mio(v, callar=True)
    p.fijar_gps(v.x, v.y, v.nombre, desvio=True, cosa=v, callar=True)
    p._subir(v, False, callar=True)
    p.j.veh.vel = 0
    p._recalcular_gps()
    return v


def test_de_serie_sigue_enseguida(robot):
    p = partida(robot, piloto_gps=False)
    _desvio(p)
    assert p.gps["nombre"] == "el puerto" and not p.gps.get("espera") and "El GPS vuelve a el puerto" in robot.dicho()


def test_espera_a_la_g(robot):
    p = partida(robot, piloto_gps=False, gps_tras_desvio="esperar")
    _desvio(p)
    assert p.gps["espera"] is True and "El GPS espera. Con la G" in robot.dicho()
    antes = len(robot.app.voz.registro)
    robot.frames(150)
    assert not any("metros" in str(t) and "puerto" in str(t) for t in robot.app.voz.registro[antes:])
    robot.tecla(pygame.K_g)
    assert "espera" not in p.gps and "El GPS sigue hacia el puerto" in robot.dicho()


def test_con_pausa_sigue_solo(robot):
    p = partida(robot, piloto_gps=False, gps_tras_desvio="pausa")
    _desvio(p)
    assert p.gps["espera"] > p.t
    p._gps(0.1)
    assert p.gps.get("espera")
    p.t += rodeos.AJ("gps_pausa") + 1
    p._gps(0.1)
    assert "espera" not in p.gps and "El GPS sigue hacia el puerto" in robot.dicho()


def test_el_piloto_no_arranca_mientras_el_gps_espera(robot):
    p = partida(robot, conduccion="asistida", piloto_gps=True, gps_tras_desvio="esperar")
    v = _desvio(p)
    assert p.piloto_en_pausa and not p.piloto_completo() and "El piloto se para aquí" in robot.dicho()
    robot.tecla(pygame.K_y)
    assert p.piloto_completo() and "espera" not in p.gps and p.j.veh is v
