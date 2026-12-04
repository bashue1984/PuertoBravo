"""J conserva encargos reales en vuelo y los siguientes solo nacen al completar el anterior."""
import pygame
import pytest

from juego import trucos_trabajos as TT, vuelo_pantalla as VP, vuelo as V
from juego.menus import Menu
from pruebas.test_182_trucos import _partida, _poner, _elegir
from pruebas.test_cheats_piloto import _vuela
from pruebas.test_171_calle import _al_descubierto


def _en_vehiculo(robot, modelo="taxi", mar=False):
    p = _partida(robot, sin_policia=True, vuelo_real=True, piloto_gps=False)
    robot.app.vuelo_en_pruebas = True
    if mar:
        m = next(m for m in p.mapas.values() if m.tipo == "mar")
        p.cambiar_mapa(m.id, m.ancho / 2, m.alto / 2)
    else:
        _al_descubierto(p)
    v = p.crear_vehiculo(modelo, p.j.x, p.j.y, 0, None)
    p._subir(v, False, callar=True)
    return p, v


def test_j_normal_sigue_alternando_y_el_menu_convertido_no_abandona(robot):
    p, v = _en_vehiculo(robot)
    robot.tecla(pygame.K_j)
    assert p.trabajo and robot.app.pila[-1] is p
    robot.tecla(pygame.K_j)
    assert p.trabajo is None
    robot.tecla(pygame.K_j)
    t = p.trabajo
    _poner(p, "volar_con_cualquiera")
    robot.frames(1)
    assert p.trabajo is t and t["tr_menu_j"]
    robot.tecla(pygame.K_j)
    assert isinstance(robot.app.pila[-1], Menu) and p.trabajo is t
    _elegir(robot, "Continuar el servicio")
    assert p.trabajo is t and p.j.veh is v
    p.truco_alternar("volar_con_cualquiera")
    robot.frames(1)
    assert not v.modelo.get("vuela")
    robot.tecla(pygame.K_j)
    assert p.trabajo is t
    _elegir(robot, "Terminar el servicio")
    robot.frames(3)
    assert p.trabajo is None and not getattr(p, "_tr_siguiente_trabajo", None)


@pytest.mark.parametrize("tipo", ("taxi", "ambulancia", "autobus", "helados", "bomberos", "grua", "paqueteria", "camion", "vigilante"))
def test_j_trabajo_de_cada_clase_conserva_encargo_y_altura(robot, tipo):
    # Selecciona el modelo oficial del oficio, no una aeronave con un trabajo inventado.
    modelo = next(m["id"] for m in robot.app.datos["vehiculos"] if m.get("trabajo") == tipo)
    p, v = _vuela(robot, modelo)
    robot.tecla(pygame.K_j)
    _elegir(robot, "Empezar el trabajo")
    t = p.trabajo
    assert t is not None and t["tipo"] == tipo and t["veh"] is v
    destino, fase, alt = t.get("lugar"), t.get("fase"), v.alt
    antes = p.j.stats.get("servicios", 0)
    robot.tecla(pygame.K_j)
    _elegir(robot, "Continuar el servicio")
    assert p.trabajo is t and t.get("lugar") is destino and t.get("fase") == fase
    assert v.alt == alt and p.j.stats.get("servicios", 0) == antes
    assert t.get("objetivo") is None or not t["objetivo"].muerto


def test_taxi_volando_recoge_y_entrega_de_verdad_sin_aterrizaje(robot):
    p, v = _vuela(robot, "taxi")
    robot.tecla(pygame.K_j)
    _elegir(robot, "Empezar el trabajo")
    t = p.trabajo
    p.cfg["piloto_gps"] = False
    v.x, v.y, v.vel = t["lugar"].x, t["lugar"].y, 0
    alt = v.alt
    antes = p.j.stats.get("carreras_taxi", 0)
    robot.frames(1)
    assert t["fase"] == "llevar" and v.alt == alt
    v.x, v.y = t["lugar"].x, t["lugar"].y
    robot.frames(1)
    assert p.j.stats["carreras_taxi"] == antes + 1 and t["hechas"] == 1
    assert p.trabajo is t and t["fase"] == "recoger" and v.alt == alt


@pytest.mark.parametrize("modelo", ("lancha", "moto_agua", "pesquero", "lancha_rapida", "remolcador", "catamaran"))
def test_barco_mensajero_conserva_oficio_y_entrega_al_convertirse(robot, modelo):
    p, v = _en_vehiculo(robot, modelo, mar=True)
    assert v.modelo.get("trabajo") == "mensajeria"
    robot.tecla(pygame.K_j)
    t = p.trabajo
    assert t is not None and t["tipo"] == "mensajeria" and t["veh"] is v
    _poner(p, "volar_con_cualquiera")
    robot.frames(1)
    # La conversión conserva el barco en superficie; D inicia el vuelo real.
    assert p.j.veh is v and p.trabajo is t and v.modelo.get("vuela")
    assert v.fase == "tierra" and v.alt == 0 and not p.en_el_aire()
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert p.j.veh is v and p.trabajo is t and t["veh"] is v
    assert v.alt > 0 and v.fase in ("despegue", "vuelo")
    for _ in range(600):
        robot.frames(1, mantener=(pygame.K_UP,))
        if v.fase == "vuelo":
            break
    assert v.fase == "vuelo" and p.trabajo is t
    assert p.en_el_aire()
    robot.tecla(pygame.K_j)
    _elegir(robot, "Continuar el servicio")
    assert p.j.veh is v and p.trabajo is t and t["veh"] is v
    v.x, v.y, v.vel = t["lugar"].x, t["lugar"].y, 0
    robot.frames(1)
    assert t["hechas"] == 1 and p.trabajo is t and v.alt > 0
    assert p.j.veh is v and t["veh"] is v


def test_pizza_continua_solo_tras_cuatro_entregas_y_una_vez(robot):
    p, v = _en_vehiculo(robot)
    _poner(p, "misiones_continuas")
    p.empezar_pizzas()
    primero = p.trabajo
    antes = p.j.stats["pizzas"]
    for n in range(4):
        l = p.trabajo["lugar"]
        v.x, v.y, v.vel = l.x, l.y, 0
        robot.frames(1)
        assert p.j.stats["pizzas"] == antes + n + 1
        if n < 3:
            assert p.trabajo is primero and not getattr(p, "_tr_siguiente_trabajo", None)
    saldo = p.j.dinero
    robot.frames(3)
    segundo = p.trabajo
    assert segundo and segundo is not primero and segundo["quedan"] == 4 and p.j.dinero == saldo
    robot.tecla(pygame.K_j)
    _elegir(robot, "Terminar el servicio")
    robot.frames(5)
    assert p.trabajo is None and p.j.dinero == saldo and p.j.stats["pizzas"] == antes + 4


@pytest.mark.parametrize("limite", ("apagado", "servidor", "amigos", "pendiente", "muerto", "cambio_vehiculo"))
def test_siguiente_encargo_no_sobrevive_limites_locales_o_abandono(robot, limite):
    p, v = _en_vehiculo(robot)
    _poner(p, "misiones_continuas")
    assert TT.completado(p, "pizza", {"veh": v})
    if limite == "apagado":
        p.truco_alternar("misiones_continuas")
    elif limite == "servidor":
        p.en_servidor = True
    elif limite == "amigos":
        p.online_activo = lambda: True
    elif limite == "pendiente":
        p.app.enlace = object()
    elif limite == "muerto":
        p.j.salud = 0
    else:
        p.salir_vehiculo(forzado=True)
    try:
        for _ in range(3):
            TT.paso(p)
        assert p.trabajo is None and getattr(p, "_tr_siguiente_trabajo", None) is None
    finally:
        p.app.enlace = None


def test_j_en_crucero_mantiene_travesia_y_trabajo_comercial_y_continua_al_llegar(robot):
    from pruebas.test_171_vuelo import _vuelo, _campo, _despegar, _volar_hasta_el_final
    p = _vuelo(robot, sin_policia=True)
    p.cfg["permitir_trucos"] = True
    _poner(p, "misiones_continuas")
    p.j.titulos["piloto"] = {"s": 6, "ok": 1}
    campo = _campo(p, tipo="aeropuerto")
    p.teletransportar(campo.x, campo.y)
    oferta = p.piloto_ofertas(campo)[0]
    assert p.piloto_aceptar(campo, oferta)
    t = p.vuelo_trabajo
    v = t["veh"]
    p._subir(v, False, callar=True)
    _despegar(robot, p, v)
    VP.plan_de_vuelo(p, None)
    robot.tecla(pygame.K_RETURN)
    c = robot.app.pila[-1]
    assert isinstance(c, VP.Crucero)
    c.plan = []
    robot.tecla(pygame.K_j)
    assert p.vuelo_trabajo is t and c in robot.app.pila
    _elegir(robot, "Continuar el servicio")
    assert robot.app.pila[-1] is c and not c.hecho and p.vuelo_trabajo is t
    _volar_hasta_el_final(robot, c)
    assert p.j.stats["vuelos_comerciales"] == 1 and p.vuelo_trabajo is None
    dinero = p.j.dinero
    robot.frames(3)
    assert p.vuelo_trabajo is not None and p.vuelo_trabajo is not t
    assert p.vuelo_trabajo["origen"] == oferta["destino"] and p.j.dinero == dinero
    assert p.j.stats["vuelos_comerciales"] == 1 and p.j.veh is None


@pytest.mark.parametrize("modelo", ["autobus", "helicoptero"])
def test_crucero_convertido_usa_tope_real_y_el_nativo_conserva_su_limite(robot, modelo):
    p, v = _vuela(robot, modelo)
    d = p.vuelo_destinos(v)[0]
    c = VP.Crucero(p, v, d)
    c.alt = 30.0
    if modelo == "autobus":
        assert c.aire_kmh() == pytest.approx(v.modelo["vel_max"] * 3.6)
    else:
        assert c.aire_kmh() == pytest.approx(c.a["crucero"] * V.AJ("bajo_lento") / 100)


def test_carrera_terminada_lejos_de_salida_pausa_una_vez_sin_premio_extra(robot):
    p, v = _en_vehiculo(robot)
    _poner(p, "misiones_continuas")
    carrera = next(c for c in p.datos["carreras"] if c.get("mapa", "puerto_bravo") == p.mundo.id and c.get("tipo") != "aire")
    p.empezar_carrera(carrera)
    t = p.trabajo
    while p.trabajo is t:
        v.x, v.y = t["puntos"][t["idx"]]
        v.vel = 0.0
        robot.frames(1)
    # Apartarse de la salida permite comprobar la pausa con cualquier trazado de serie.
    v.x, v.y = p.mundo.ancho * .9, p.mundo.alto * .9
    saldo, mensajes = p.j.dinero, len(p.app.voz.registro)
    robot.frames(5)
    assert p.trabajo is None and p.j.dinero == saldo
    assert sum("La continuación queda en pausa" in s for s in p.app.voz.registro[mensajes:]) == 1


def test_ronda_limpieza_continua_solo_despues_de_recoger_todas_las_piezas(robot):
    from juego import limpieza, pecios
    p, v = _en_vehiculo(robot, "lancha", mar=True)
    _poner(p, "misiones_continuas")
    p.j.pecios = [pe["id"] + ":" + c["id"] for pe in pecios.PECIOS for c in pe["cosas"]]
    z = next(z for z in limpieza.ZONAS if z["id"] == "bahia_cala")
    p.empezar_limpieza(z, True)
    anterior = p.trabajo
    assert anterior["piezas"] and p.limpieza_estado().get("rondas", 0) == 0
    _poner(p, "recoger_hallazgos")
    robot.frames(1)
    assert not anterior["piezas"] and p.limpieza_estado()["rondas"] == 1
    p.truco_alternar("recoger_hallazgos")
    saldo = p.j.dinero
    robot.frames(3)
    assert p.trabajo and p.trabajo is not anterior and p.trabajo["piezas"]
    assert p.limpieza_estado()["rondas"] == 1 and p.j.dinero == saldo


def test_opcion_se_guarda_pero_no_resucita_una_cola_transitoria_al_cargar(robot):
    p, v = _en_vehiculo(robot)
    assert not p.truco_guardado("misiones_continuas")
    _poner(p, "misiones_continuas")
    TT.completado(p, "pizza", {"veh": v})
    guardado = p.a_dict()
    robot.app.empezar_partida(guardado)
    p = robot.app.partida
    assert p.truco("misiones_continuas") and not getattr(p, "_tr_siguiente_trabajo", None)
    robot.frames(3)
    assert p.trabajo is None
