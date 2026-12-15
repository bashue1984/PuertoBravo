"""Issue 166: el piloto automático y el freno motor con el tráiler cargado, bajarse a explorar a pie en la carretera y las
ventanillas en el viaje.

- El freno motor solo retiene sin acelerador; el piloto lo pone en las bajadas cuando se pasa de su velocidad y lo quita
  al caer claramente por debajo, y si lo cambias tú con la B, respeta lo que digas. Con carga máxima no se para ni bajando
  ni subiendo (juego/carretera_viaje.py).
- La F aparta el vehículo al arcén y te bajas a pie (juego/carretera_a_pie.py); Escape te sube en el mismo kilómetro.
- Mayúsculas P baja y sube las ventanillas en la carretera: bajadas, se oyen más el aire, el camino y el campo.
"""
import random

import pygame

from juego import carretera as C, carretera_a_pie as PIE, carretera_viaje as CV, config, opciones_dep as dep
from ayudas import partida
from ayudas.menus import cambiar_opciones

OPCIONES = ("carretera_bajarse", "carretera_bajarse_multa", "carretera_ventanillas")


def _al_volante(p, modelo="sedan"):
    x, y = p.pos()
    v = p.crear_vehiculo(modelo, x, y, 0, None)
    p.j.x, p.j.y = x, y
    p._subir(v, False, callar=True)
    return v


def _carga_maxima(p):
    """El encargo más pesado que da una central: una carga normal con todo el sobrepeso."""
    ton = int(C.AJT("peso_max") - C.AJT("tara")) + 6
    p.j.carretera.encargo = {"carga": "prueba", "nombre": "cajas de prueba", "tipo": "normal", "ton": ton, "destino": "vs_salida_sur",
                             "mapa": "villaseca", "km": 30, "paga": 1000, "sobrepeso": True, "estado": 100.0, "desde": 0, "plazo": None,
                             "empresa": False, "saltadas": 0, "pesado": False}
    return ton


def _viaje(robot, p, v, salida="vs_salida_norte", pendiente=None):
    """Un viaje sin tráfico ni sucesos, con el azar fijo; con `pendiente`, toda la carretera es esa cuesta."""
    C.AJ.n["suceso_cada_km"] = 0
    p.cfg["carretera_trafico"] = "sin"
    l = p.lug(salida)
    dest = p.lug(l.get("a_lugar"))
    vj = CV.Viaje(p, v, l, dest, p.mapas[dest.mapa], float(l.get("km", 20)) * 3, azar=random.Random(7))
    if pendiente is not None:
        for t in vj.ruta["tramos"]:
            t["pendiente"] = float(pendiente)
    robot.app.abrir(vj)
    return vj


def _tramo(vj, tipo):
    t = next(t for t in vj.ruta["tramos"] if t["tipo"] == tipo)
    vj.km = t["ini"] + 0.01
    vj.tramo_i = vj.ruta["tramos"].index(t)
    vj.parada_sig = len([q for q in vj.ruta["paradas"] if q["km"] < vj.km])
    return t


# ====================================================================== las opciones
def test_las_opciones_nuevas_estan_con_las_de_la_carretera(robot):
    for k in OPCIONES:
        assert config.POR_DEFECTO[k] is True and k in dep.FOTO, k
    partida(robot)
    cambios = cambiar_opciones(robot, OPCIONES)
    for k, c in cambios.items():
        assert c.ayuda and len(c.ayuda) > 60, k
        assert c.seccion.startswith("Movimiento y conducción"), (k, c.seccion)


# ====================================================================== el piloto y el freno motor
def test_el_piloto_con_carga_maxima_en_bajada_no_se_para(robot):
    p = partida(robot)
    v = _al_volante(p, "trailer")
    _carga_maxima(p)
    vj = _viaje(robot, p, v, pendiente=-6)                        # la bajada del puerto de los datos
    vj.vel = 75.0                                                 # por encima de lo que lleva el piloto
    robot.tecla(pygame.K_TAB)
    assert vj.auto
    km0, usado, velocidades = vj.km, False, []
    for _ in range(100):                                          # medio minuto de bajada
        robot.frames(10)
        usado = usado or vj.freno_motor
        velocidades.append(vj.vel)
    assert usado, "el piloto no ha puesto el freno motor en la bajada"
    assert min(velocidades[20:]) > 40, velocidades
    assert vj.km > km0 + 0.5 and not vj.hecho


def test_el_piloto_con_carga_maxima_arranca_en_la_bajada_parado(robot):
    p = partida(robot)
    v = _al_volante(p, "trailer")
    _carga_maxima(p)
    vj = _viaje(robot, p, v, pendiente=-8)
    vj.vel = 0.0
    vj.freno_motor = True
    robot.tecla(pygame.K_TAB)
    robot.frames(150)
    assert vj.vel > 10 and not vj.freno_motor, vj.vel


def test_con_carga_maxima_en_subida_el_piloto_avanza(robot):
    p = partida(robot)
    v = _al_volante(p, "trailer")
    _carga_maxima(p)
    vj = _viaje(robot, p, v, pendiente=8)
    vj.vel = 0.0
    robot.tecla(pygame.K_TAB)
    km0 = vj.km
    robot.frames(300)
    assert vj.vel >= C.AJ("reductora_vel") * 0.6, vj.vel
    assert vj.km > km0 + 0.1, (vj.km, km0)
    assert not vj.freno_motor


def test_la_b_con_el_piloto_respeta_lo_que_dice_el_jugador(robot):
    p = partida(robot)
    v = _al_volante(p, "trailer")
    _carga_maxima(p)
    vj = _viaje(robot, p, v, pendiente=-6)
    vj.vel = 75.0                                                 # por encima de lo que lleva el piloto: pone el freno motor
    robot.tecla(pygame.K_TAB)
    robot.frames(3)
    assert vj.freno_motor
    robot.tecla(pygame.K_b)
    assert not vj.freno_motor and "hasta que acabe este tramo" in robot.dicho()
    vj.vel = 75.0
    robot.frames(60)
    assert not vj.freno_motor, "el piloto ha vuelto a poner el freno motor que habías quitado"
    vj.fm_mano["t"] = 0.0                                         # pasa el rato: el piloto vuelve a llevarlo
    vj.vel = 75.0
    robot.frames(3)
    assert vj.freno_motor and "El piloto vuelve a llevar el freno motor" in robot.dicho()
    robot.tecla(pygame.K_b)                                       # quitado otra vez, y se acaba el tramo: manda el piloto
    assert not vj.freno_motor
    vj.tramo_i += 1
    vj.vel = 75.0
    robot.frames(2)
    assert vj.fm_mano is None


def test_el_freno_motor_no_frena_con_el_acelerador(robot):
    p = partida(robot)
    v = _al_volante(p, "trailer")
    _carga_maxima(p)
    vj = _viaje(robot, p, v, pendiente=0)
    vj.vel = 30.0
    vj.freno_motor = True
    robot.frames(30, mantener=(pygame.K_UP,))
    assert vj.vel > 30.0, vj.vel
    robot.frames(30)
    assert vj.vel < 30.0


# ====================================================================== bajarse a pie
def test_bajarse_en_el_arcen_explorar_y_volver_al_mismo_kilometro(robot):
    p = partida(robot, dinero=300)
    v = _al_volante(p)
    vj = _viaje(robot, p, v, salida="salida_norte")
    _tramo(vj, "autovia")
    vj.carril, vj.vel = 1, 60.0
    robot.tecla(pygame.K_f)
    assert robot.app.pila[-1] is vj and "carril derecho" in robot.dicho()
    vj.carril, vj.vel = 0, 10.0
    km = vj.km
    robot.tecla(pygame.K_f)
    pie = robot.app.pila[-1]
    assert isinstance(pie, PIE.Paseo) and vj.vel == 0 and "te bajas en el kilómetro" in robot.dicho()
    assert pie.cosas, "no hay nada que encontrar en la autovía"
    robot.tecla(pygame.K_F1)
    assert "Exploras a pie" in robot.dicho()
    for _ in range(6):
        robot.tecla(pygame.K_RIGHT)
    robot.frames(90, mantener=(pygame.K_UP,))
    assert pie.x > 8 and pie.y > 5
    robot.tecla(pygame.K_v)
    assert "El vehículo está a" in robot.dicho() and "detrás a la izquierda" in robot.dicho()
    robot.tecla(pygame.K_LEFT)
    pie.x = -PIE.AJP("calzada_m")
    robot.tecla(pygame.K_LEFT)
    assert "no la cruzas" in robot.dicho() and pie.x >= -PIE.AJP("calzada_m")
    c = pie.cosas[0]                                              # junto a una cosa, Intro la usa una vez; nada de dinero
    pie.x, pie.y = c["x"], c["y"] - 1
    t0 = vj.t_mundo
    robot.tecla(pygame.K_RETURN)
    assert c["usado"] and p.j.dinero == 300
    robot.tecla(pygame.K_RETURN)
    assert "Ya has estado aquí" in robot.dicho()
    robot.frames(10)
    assert vj.t_mundo > t0                                        # el tiempo corre a pie
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is vj and vj.paseo is None
    assert vj.km == km and "Vuelves andando" in robot.dicho() and "sigues el viaje en el kilómetro" in robot.dicho()
    robot.tecla(pygame.K_UP)
    robot.frames(20, mantener=(pygame.K_UP,))
    assert vj.vel > 0 and vj.km > km                              # y el viaje sigue


def test_con_el_piloto_la_f_le_pide_que_se_aparte_y_al_volver_sigue_puesto(robot):
    p = partida(robot)
    v = _al_volante(p, "trailer")
    vj = _viaje(robot, p, v, salida="salida_norte")
    _tramo(vj, "autovia")
    vj.carril, vj.vel = 1, 90.0
    robot.tecla(pygame.K_TAB)
    robot.tecla(pygame.K_f)
    assert vj.arcen and "El piloto se aparta" in robot.dicho()
    for _ in range(30):
        robot.frames(10)
        if robot.app.pila[-1] is not vj:
            break
    assert isinstance(robot.app.pila[-1], PIE.Paseo) and vj.carril == 0
    robot.tecla(pygame.K_f)                                       # junto al vehículo, la F también te sube
    assert robot.app.pila[-1] is vj and vj.auto and "El piloto automático sigue puesto" in robot.dicho()


def test_la_multa_por_dejarlo_mal_parado_y_sin_las_opciones(robot):
    p = partida(robot, dinero=1000)
    v = _al_volante(p)
    vj = _viaje(robot, p, v, salida="salida_norte")
    vj.vel = 0.0
    PIE.AJP.n.update({"multa_pct": 100, "multa_minutos": 0, "multa_metros": 20})
    p.cfg["carretera_bajarse_multa"] = False
    pie = vj.bajarse()
    pie.x = 60.0
    robot.frames(5)
    assert p.j.dinero == 1000 and not pie.multado
    p.cfg["carretera_bajarse_multa"] = True
    robot.frames(5)
    assert pie.multado and p.j.dinero < 1000 and "deja una multa" in robot.dicho()
    pie.volver()
    p.cfg["carretera_bajarse"] = False
    robot.tecla(pygame.K_f)
    assert robot.app.pila[-1] is vj and "solo se para en las paradas" in robot.dicho()
    p.en_servidor = True                                          # en línea no hay carretera, y tampoco se baja nadie a pie
    p.cfg["carretera_bajarse"] = True
    assert not PIE.puede(p)
    p.en_servidor = False


def test_lo_que_se_encuentra_depende_del_tramo():
    from juego import mundo as M
    d = M.cargar_datos()
    todos = PIE.hallazgos(d)
    assert len(todos) >= 10
    monte = {h["id"] for h in todos if PIE.sirve(h, "puerto_sube", False)}
    autovia = {h["id"] for h in todos if PIE.sirve(h, "autovia_dos", False)}
    assert "mirador_murete" in monte and "mirador_murete" not in autovia
    assert "camino_servicio" in autovia and "camino_servicio" not in monte
    assert "buho" in {h["id"] for h in todos if PIE.sirve(h, "nacional", True)} and "buho" not in {h["id"] for h in todos if PIE.sirve(h, "nacional", False)}
    for h in todos:                                               # nada da dinero
        assert not any(k in h for k in ("dinero", "euros", "paga")), h["id"]


# ====================================================================== las ventanillas
def test_las_ventanillas_cambian_el_volumen_de_lo_de_fuera(robot):
    p = partida(robot)
    v = _al_volante(p)
    vj = _viaje(robot, p, v, salida="salida_norte")
    vj.vel = 90.0
    robot.frames(3)
    cerradas = (vj.rodar.vol, vj.aire.vol, vj.ambiente.vol)
    assert cerradas[1] == 0.0
    robot.tecla(pygame.K_RETURN)
    assert "Ventanillas subidas" in robot.dicho()
    robot.tecla(pygame.K_p, mod=pygame.KMOD_LSHIFT)
    assert v.ventanillas and "Bajas las ventanillas" in robot.dicho() and vj.parar_en is None
    robot.frames(3)
    abiertas = (vj.rodar.vol, vj.aire.vol, vj.ambiente.vol)
    assert abiertas[0] > cerradas[0] * 1.3 and abiertas[1] > 0.1 and abiertas[2] > cerradas[2] * 3, (cerradas, abiertas)
    robot.tecla(pygame.K_RETURN)
    assert "Ventanillas bajadas" in robot.dicho()
    robot.tecla(pygame.K_p, mod=pygame.KMOD_LSHIFT)
    robot.frames(3)
    assert not v.ventanillas and vj.aire.vol == 0.0 and vj.ambiente.vol == C.AJ("ambiente_cerrado")
    p.cfg["carretera_ventanillas"] = False
    robot.tecla(pygame.K_p, mod=pygame.KMOD_LSHIFT)
    assert not v.ventanillas and "quitadas en Opciones" in robot.dicho()
