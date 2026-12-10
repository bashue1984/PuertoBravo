"""Regresiones de los trucos integrados: entradas reales y tiempo del mundo (diciembre de 2026)."""
import math
import copy

import pygame
import pytest

from juego import menus_trucos as MT, mundo as M, trucos as T, trucos_mundo as TM
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner


@pytest.mark.parametrize("tipo", ["comisaria", "juzgado", "prision"])
def test_visita_justicia_recorre_y_sale_sin_crear_condena(robot, tipo):
    from juego import justicia, menus_juego, sistemas
    p = _partida(robot)
    _poner(p, "explorar_recintos_justicia")
    l = (next(l for l in p.lugares.values() if l.tipo == "comisaria") if tipo == "comisaria" else
         p.lugares[justicia.PRISION] if tipo == "prision" else p.lugares[justicia.JUZGADOS[0]["lugar"]])
    if l.mapa != p.mundo.id:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    antes = (copy.deepcopy(p.jus()), copy.deepcopy(p.j.stats), p.j.dinero, p.j.antecedentes)
    menus_juego.lugar(p, l)
    robot.tecla(pygame.K_RETURN)
    recorrido = robot.app.pila[-1]
    assert isinstance(recorrido, sistemas.Local)
    buscado = "calabozo" if tipo == "comisaria" else "detenidos" if tipo == "juzgado" else "celda"
    destino = next(i for i, (n, _, _) in enumerate(recorrido.habitaciones) if buscado in n)
    for _ in range(destino):
        robot.tecla(pygame.K_RIGHT)
    robot.tecla(pygame.K_RETURN)
    robot.tecla(pygame.K_F1)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is p and p.interior is None
    assert (p.jus(), p.j.stats, p.j.dinero, p.j.antecedentes) == antes
    assert p.jus_preso() is None and p.jus_causa() is None
    d = p.a_dict()
    robot.app.empezar_partida(d)
    assert robot.p.j.justicia == antes[0] and robot.p.truco_guardado("explorar_recintos_justicia")


def test_practica_ocio_reembolsa_perdida_sin_inventar_victoria_y_conserva_guardado(robot):
    from juego import ocio, ocio_juegos
    p = _partida(robot)
    _poner(p, "practicar_al_perder")
    antes = p.j.dinero
    ingresos = p.j.stats.get("dinero_ganado", 0)
    for ident in ocio.DE_PANTALLA:
        ctx = {"juego": ident, "apuesta": 23, "rival": {"tipo": "rival", "nombre": "Rival"}}
        assert p.pagar(23)
        # La pantalla común liquida todos estos juegos, con su guardia de una sola finalización.
        pantalla = ocio_juegos.JuegoSonoro(p.app, p, ctx)
        p.app.abrir(pantalla)
        pantalla.acabar("pierde", 12)
        pantalla.acabar("pierde", 12)
        assert p.j.dinero == antes and ocio.estado(p)["ganadas"].get(ident, 0) == 0
        assert ocio.estado(p)["jugadas"].get(ident, 0) == 0
        assert p.tru()["resultados_juegos"][ident] == {"practicas": 1, "victorias": 0}
    assert p.j.stats.get("dinero_ganado", 0) == ingresos
    assert p.pagar(23)
    ocio.terminar(p, {"juego": "billar", "apuesta": 23, "rival": {"tipo": "solo"}}, "gana", 10)
    assert p.j.dinero == antes + 23 and ocio.estado(p)["ganadas"]["billar"] == 1
    assert p.tru()["resultados_juegos"]["billar"] == {"practicas": 1, "victorias": 1}
    guardado = copy.deepcopy(p.tru()["resultados_juegos"])
    robot.app.empezar_partida(p.a_dict())
    assert robot.p.tru()["resultados_juegos"] == guardado
    assert "victorias" in MT._estado_txt(robot.p)


@pytest.mark.parametrize("juego", ["ruleta", "tragaperras", "blackjack"])
def test_practica_casino_perder_y_ganar_por_menu_real(robot, monkeypatch, juego):
    from juego import menus_extra, menus_juego
    p = _partida(robot)
    _poner(p, "practicar_al_perder")
    antes = p.j.dinero
    if juego == "ruleta":
        monkeypatch.setattr(menus_extra.random, "randint", lambda a, b: 0)
        menus_extra.ruleta(p)
        robot.tecla(pygame.K_RETURN)
        robot.tecla(pygame.K_RETURN)
        assert p.j.dinero == antes
        monkeypatch.setattr(menus_extra.random, "randint", lambda a, b: 1)
        robot.tecla(pygame.K_RETURN)
        assert p.j.dinero == antes + 10
    elif juego == "tragaperras":
        simbolos = iter(["cereza", "limón", "campana", "cereza", "cereza", "cereza"])
        monkeypatch.setattr(menus_juego.random, "choices", lambda *a, **k: [next(simbolos)])
        menus_juego._tragaperras(p)
        robot.tecla(pygame.K_RETURN)
        assert p.j.dinero == antes
        robot.tecla(pygame.K_RETURN)
        assert p.j.dinero == antes + 20
    else:
        cartas = iter([10, 9, 10, 9, 10, 1, 10, 10, 9])
        monkeypatch.setattr(menus_juego.random, "randint", lambda a, b: next(cartas))
        menus_juego._blackjack(p)
        robot.tecla(pygame.K_RETURN)
        robot.tecla(pygame.K_RETURN)
        assert p.j.dinero == antes
        robot.tecla(pygame.K_RETURN)
        assert p.j.dinero == antes + 30
    assert p.tru()["resultados_juegos"][juego] == {"practicas": 1, "victorias": 1}


@pytest.mark.parametrize("juego", ["domino", "chinos", "siete_y_media", "blackjack"])
def test_abandonar_mesa_devuelve_solo_apuesta_activa_una_vez(robot, juego):
    from juego import mesa, sistemas, menus_juego
    from juego.menus import Menu, Opcion
    p = _partida(robot)
    _poner(p, "practicar_al_perder")
    antes = p.j.dinero
    if juego == "blackjack":
        menus_juego._blackjack(p)
    else:
        {"domino": mesa.domino, "chinos": mesa.chinos, "siete_y_media": sistemas.siete_y_media}[juego](p, Menu, Opcion)
    robot.tecla(pygame.K_RETURN)
    # Un blackjack natural puede acabar al repartir: en ese caso ya está liquidado y no hay abandono.
    m = p.app.pila[-1]
    pendiente = not m.opciones[0].texto.startswith(("Apostar", "Jugar"))
    pagado = p.j.dinero
    robot.tecla(pygame.K_ESCAPE)
    if pendiente:
        assert p.j.dinero == antes
        m.cerrado()
        assert p.j.dinero == antes
    else:
        assert p.j.dinero == pagado


def test_practica_feria_no_repite_reembolso_ni_borra_premio(robot):
    from juego import pantallas, menus_extra
    p = _partida(robot)
    _poner(p, "practicar_al_perder")
    l = next(l for l in p.lugares.values() if l.tipo == "feria")
    antes = p.j.dinero
    menus_extra.feria(p, l)
    m = p.app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if "memoria" in o.texto.lower())
    robot.tecla(pygame.K_RETURN)
    pantalla = p.app.pila[-1]
    assert isinstance(pantalla, pantallas.SimonSonoro)
    pantalla.sec = [0, 1]
    pantalla._fin()
    pantalla._fin()
    assert p.j.dinero == antes and p.tru()["resultados_juegos"]["simon"]["practicas"] == 1
    menus_extra.feria(p, l)
    m = p.app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if "tiro" in o.texto.lower())
    robot.tecla(pygame.K_RETURN)
    pantalla = p.app.pila[-1]
    assert isinstance(pantalla, pantallas.TiroAlBlanco)
    pantalla.aciertos = 10
    pantalla._fin()
    pantalla._fin()
    assert p.j.dinero == antes - p.precio("feria_tiro", 20) + p.precio("tiro_premio_9", 200)
    assert p.tru()["resultados_juegos"]["tiro_feria"]["victorias"] == 1


def test_practica_apagada_y_red_no_reembolsa(robot):
    from juego import ocio
    p = _partida(robot)
    antes = p.j.dinero
    ctx = {"juego": "tenis", "apuesta": 10, "rival": {"tipo": "solo"}}
    assert p.pagar(10)
    ocio.terminar(p, ctx, "pierde")
    assert p.j.dinero == antes - 10 and "resultados_juegos" not in p.tru()
    _poner(p, "practicar_al_perder")
    p.app.enlace = ("localhost", 1, "", "")
    assert p.pagar(10)
    ocio.terminar(p, ctx, "pierde")
    assert p.j.dinero == antes - 20
    p.app.enlace = None


def test_practica_poquer_repone_solo_perdida_de_la_mano_y_cuenta_victoria(robot):
    from juego import ocio, ocio_poquer
    p = _partida(robot)
    _poner(p, "practicar_al_perder")
    rival = ocio.rivales_para(p, "poquer")[0]
    mesa = ocio_poquer.Mesa(p, {"entrada": 200, "ciega": 5}, [rival])
    for ganar in (False, True):
        mesa.nueva_mano()
        for j in mesa.jugadores:
            j.update(fichas=150, total=50, fuera=False, todo=False)
        mesa.mesa_cartas = [(2, 0), (5, 1), (7, 2), (9, 3), (11, 0)]
        mesa.yo()["mano"] = [(14, 0), (14, 1)] if ganar else [(3, 1), (4, 2)]
        mesa.jugadores[1]["mano"] = [(3, 1), (4, 2)] if ganar else [(14, 0), (14, 1)]
        mesa.fin_mano()
        assert mesa.yo()["fichas"] == (250 if ganar else 200)
    assert p.tru()["resultados_juegos"]["poquer"] == {"practicas": 1, "victorias": 1}


def test_practica_loteria_devuelve_precio_pagado_una_vez_y_conserva_premio(robot, monkeypatch):
    from juego import loteria
    p = _partida(robot)
    _poner(p, "practicar_al_perder")
    p.reloj = 600
    ganador = loteria.premiado(p, p.dia)
    perdedor = ganador[:-1] + str((int(ganador[-1]) + 1) % 10)
    l = next(l for l in p.lugares.values() if l.tipo == "loteria")
    antes = p.j.dinero
    assert loteria.comprar(p, perdedor, l) and loteria.comprar(p, ganador, l)
    coste = p.j.boletos[0]["coste"]
    precio = p.precio
    monkeypatch.setattr(p, "precio", lambda clave, defecto: 999 if clave == "boleto_loteria" else precio(clave, defecto))
    p.reloj = loteria.HORA_SORTEO + 1
    loteria.al_dia(p)
    premio = loteria.premio(p, next(b for b in p.j.boletos if b["n"] == ganador))[0]
    cobrado, pendiente = loteria.comprobar(p, l, hablar=False)
    assert cobrado == premio and pendiente == 0
    assert p.j.dinero == antes - coste + premio
    assert p.tru()["resultados_juegos"]["loteria"] == {"practicas": 1, "victorias": 1}
    saldo = p.j.dinero
    loteria.comprobar(p, l, hablar=False)
    assert p.j.dinero == saldo


def test_practica_consola_tras_perder_vidas_no_inventa_record_y_salida_cuenta_una_vez(robot):
    from juego import menus_vida_prot, vida_protagonista
    p = _partida(robot)
    _poner(p, "practicar_al_perder")
    definicion = next(d for d in vida_protagonista.JUEGOS if d["tipo"] == "esquivar")
    pantalla = menus_vida_prot.JuegoEsquivar(p, definicion)
    p.app.abrir(pantalla)
    pantalla.vidas = 1
    pantalla.obstaculo = {"c": pantalla.carril, "t": .01, "total": 1}
    pantalla.t_ping = 1
    robot.frames(1, dt=.05)
    assert pantalla.acabado and pantalla.vidas == 0
    assert p.vp()["records"].get(definicion["id"], 0) == 0
    assert p.tru()["resultados_juegos"]["consola_" + definicion["id"]] == {"practicas": 1, "victorias": 0}
    pantalla.acabar(salir=True)
    assert p.tru()["resultados_juegos"]["consola_" + definicion["id"]]["practicas"] == 1


def test_contacto_a_pie_necesita_espacio_y_no_se_repite_mantenido(robot):
    p = _partida(robot, invulnerable=True)
    _poner(p, "detonar_vehiculo_al_tocar")
    x, y = _calle_despejada(p)
    v = p.crear_vehiculo("sedan", x + 1, y, 0)
    robot.frames(3)
    assert v in p.vehiculos and not v.muerto
    gun = next(k for k, a in p.armas_d.items() if a.get("automatica") and not a.get("truco"))
    p.dar_arma(gun, 60)
    p.j.arma = gun
    ammo = dict(p.j.armas[gun])
    robot.tecla(pygame.K_SPACE)
    assert v not in p.vehiculos
    otro = p.crear_vehiculo("sedan", x + 1, y, 0)
    robot.frames(8, mantener=(pygame.K_SPACE,))
    assert otro in p.vehiculos and not otro.muerto
    assert p.j.armas[gun] == ammo
    robot.frames(1)
    robot.tecla(pygame.K_SPACE)
    assert otro not in p.vehiculos
    robot.frames(1)
    robot.tecla(pygame.K_SPACE)                  # sin contacto vuelve a su ataque normal
    assert p.j.armas[gun]["cargador"] < ammo["cargador"]


@pytest.mark.parametrize("modelo", ["sedan", "lancha", "helicoptero", "avioneta"])
def test_contacto_explosivo_no_dana_vehiculo_propio_ni_tripulacion(robot, modelo):
    p = _partida(robot, fuego_amigo=True)
    robot.app.vuelo_en_pruebas = True
    p.cfg["vuelo_real"] = True
    x, y = _calle_despejada(p)
    v = p.crear_vehiculo(modelo, x, y, 0)
    p._subir(v, False, callar=True)
    v.vel, v.rumbo, v.t_choque = 10, 0, 0
    if v.modelo.get("vuela"):
        v.fase, v.alt = "vuelo", 100.0
    otro = p.crear_vehiculo(modelo, x, y + 2, 0)
    if otro.modelo.get("vuela"):
        otro.fase, otro.alt = "vuelo", 100.0
    aliado = Persona("aliado", x, y, "Pasajero protegido")
    v.pasajeros = [aliado]
    p.personas.append(aliado)
    antes = (v.salud, v.ardiendo, getattr(v, "motor_apagado", False), p.j.salud, aliado.salud)
    _poner(p, "choque_explosivo")
    p._choques_jugador(v)                        # entrada real de la colisión, tras la integración del movimiento
    assert otro not in p.vehiculos and v in p.vehiculos and p.j.veh is v
    assert (v.salud, v.ardiendo, getattr(v, "motor_apagado", False), p.j.salud, aliado.salud) == antes
    assert not aliado.muerto and p._tr_contacto_explosion is None
    p.danar_vehiculo(v, 10)
    assert v.salud < antes[0]                    # el contexto no crea invulnerabilidad para armas posteriores


def test_contacto_distingue_altura_parado_separacion_y_trucos_independientes(robot):
    p = _partida(robot, invulnerable=True)
    robot.app.vuelo_en_pruebas = True
    p.cfg["vuelo_real"] = True
    x, y = _calle_despejada(p)
    h = p.crear_vehiculo("helicoptero", x, y, 0)
    h.fase, h.alt = "vuelo", 100.0
    _poner(p, "detonar_vehiculo_al_tocar")
    robot.tecla(pygame.K_SPACE)
    assert h in p.vehiculos                     # la misma coordenada no es contacto a cien metros
    p._subir(h, False, callar=True)
    h.fase, h.alt = "vuelo", 100.0
    h.vel, h.rumbo, h.t_choque = 10, 0, 0
    suelo = p.crear_vehiculo("sedan", x, y + 2, 0)
    _poner(p, "choque_explosivo")
    p._choques_jugador(h)
    assert suelo in p.vehiculos
    otro = p.crear_vehiculo("helicoptero", x, y + 2, 0)
    otro.fase, otro.alt = "vuelo", 100.0
    h.vel = 0
    p._choques_jugador(h)
    assert otro in p.vehiculos
    h.vel = -10                                 # retrocede: ya se aleja del aparato que hay delante
    p._choques_jugador(h)
    assert otro in p.vehiculos
    h.vel = 10
    p.cfg["permitir_trucos"] = False
    p._choques_jugador(h)
    assert otro in p.vehiculos
    p.cfg["permitir_trucos"] = True
    p._choques_jugador(h)
    assert otro not in p.vehiculos and suelo in p.vehiculos


@pytest.mark.parametrize("objetivo", ["ninguno", "muerto", "fuera"])
def test_mayus_u_sin_destino_no_cierra_ni_empieza_paseo(robot, objetivo):
    p = _partida(robot)
    _poner(p, "teletransporte_u")
    p.gps = None
    p.objetivo = None
    if objetivo != "ninguno":
        q = Persona("civil", p.j.x + 20, p.j.y, "Destino")
        p.objetivo = q
        if objetivo == "muerto":
            q.muerto = True
            p.personas.append(q)
    antes = (p.pos(), p.tru()["usos"], getattr(p, "paseo_auto", False))
    robot.tecla(pygame.K_u, pygame.KMOD_SHIFT)
    robot.tecla(pygame.K_u, pygame.KMOD_SHIFT)
    assert robot.app.pila[-1] is p
    assert (p.pos(), p.tru()["usos"], getattr(p, "paseo_auto", False)) == antes
    assert "No tienes nada fijado con la Q ni ningún destino en el GPS." in robot.dicho()


def test_mayus_u_destino_real_y_usos_solo_al_teletransportarse(robot):
    p = _partida(robot)
    _poner(p, "teletransporte_u")
    q = Persona("civil", *p.mundo.punto_libre(p.j.x + 80, p.j.y), "Destino")
    p.personas.append(q)
    p.objetivo = q
    usos = p.tru()["usos"]
    robot.tecla(pygame.K_u, pygame.KMOD_SHIFT)
    assert math.dist(p.pos(), (q.x, q.y)) < 10
    assert p.tru()["usos"] == usos + 1
    p.personas.remove(q)                                    # un objetivo retirado no oculta un GPS válido
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "hospital")
    p.gps_a_lugar(l, callar=True)
    robot.tecla(pygame.K_u, pygame.KMOD_SHIFT)
    assert math.dist(p.pos(), (l.x, l.y)) < 15
    assert p.tru()["usos"] == usos + 2


def test_u_sin_truco_y_al_volante_conserva_su_accion(robot):
    p = _partida(robot)
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "hospital")
    p.gps_a_lugar(l, callar=True)
    antes = p.pos()
    robot.tecla(pygame.K_u)
    assert p.paseo_auto and p.pos() == antes
    p.parar_paseo()
    v = p.crear_vehiculo("sedan", *p.pos(), 0, "aparcado")
    p._subir(v, False, callar=True)
    _poner(p, "teletransporte_u")
    v.vel = 0
    rumbo, pos = v.rumbo, p.pos()
    robot.tecla(pygame.K_u)
    assert p.j.veh is v and p.pos() == pos
    assert (v.rumbo - rumbo) % 360 == 180


def _calle_despejada(p):
    p.j.x, p.j.y = p.mundo.punto_libre(M.B, M.B + 20)
    p.cfg["movimiento"] = "brujula"
    p.cfg["conduccion"] = "libre"
    p.cfg["frenada_auto"] = False
    p.cfg["piloto_gps"] = False
    p.reloj = 600
    p.lento = False
    p.resumen_pendiente = False
    p.objetivo = p.gps = None
    p.j.estrellas = 0
    return p.pos()


def test_velocidad_del_mundo_no_cambia_el_paso_del_jugador(robot):
    p = _partida(robot)
    _calle_despejada(p)
    _poner(p, "velocidad_mundo")
    origen = p.pos()
    distancias = []
    for velocidad in (0, 25, 100, 500):
        p.j.x, p.j.y = origen
        p.tru()["velocidad"] = velocidad
        reloj, tiempo = p.reloj, p.t
        robot.frames(8, mantener=(pygame.K_UP,), dt=0.05)
        distancias.append(math.dist(origen, p.pos()))
        assert p.reloj - reloj == pytest.approx(0.2 * velocidad / 100)
        assert p.t - tiempo == pytest.approx(0.4 * velocidad / 100)
    assert distancias[0] > 0.8
    assert distancias == pytest.approx([distancias[0]] * 4)


@pytest.mark.parametrize("modelo", ["sedan", "lancha", "helicoptero", "avioneta"])
def test_velocidad_del_mundo_no_cambia_los_mandos_de_cada_vehiculo(robot, modelo):
    p = _partida(robot)
    _calle_despejada(p)
    if modelo == "lancha":
        from juego import agua_libre
        p.cambiar_mapa("mar", 900, 900)
        assert p.mundo.superficie(*p.pos()) == "agua" and agua_libre.agua_real(p)
        p.personas = []
        for otro in list(p.vehiculos):
            p.quitar_vehiculo(otro)
        p.t_poblar = p.t_evento = 1e9
    v = p.crear_vehiculo(modelo, *p.pos(), 0, "aparcado")
    p._subir(v, False, callar=True)
    robot.app.vuelo_en_pruebas = True
    p.cfg["vuelo_real"] = True
    _poner(p, "velocidad_mundo")
    origen = (v.x, v.y)
    recorridos = []
    for velocidad in (0, 25, 100, 500):
        p.tru()["velocidad"] = velocidad
        v.x, v.y = origen
        v.rumbo, v.vel, v.arranque_hasta, v.motor_apagado = 0, 0, None, False
        if v.modelo.get("vuela"):
            v.fase, v.alt, v.queroseno = "vuelo", 300.0, 100.0
        if modelo == "lancha":
            assert agua_libre.en_agua(p, v) and not p.en_el_aire()
        reloj = p.reloj
        robot.frames(8, mantener=(pygame.K_UP,), dt=0.05)
        assert p.j.veh is v and not v.muerto
        if modelo == "lancha":
            assert p.mundo.superficie(v.x, v.y) == "agua" and agua_libre.en_agua(p, v)
        recorridos.append(math.dist(origen, (v.x, v.y)))
        assert p.reloj - reloj == pytest.approx(0.2 * velocidad / 100)
    assert recorridos[0] > 0.1, (modelo, recorridos)
    assert recorridos == pytest.approx([recorridos[0]] * 4), (modelo, recorridos)


def test_cero_no_dispara_plazos_vencidos_del_mundo_y_se_puede_reanudar(robot):
    p = _partida(robot, bomberos_acuden=False)
    _calle_despejada(p)
    _poner(p, "velocidad_mundo", "fuego_propagable")
    p.tru()["velocidad"] = 0
    x, y = p.pos()
    q = Persona("enemigo", x + 30, y, "Enemigo detenido")
    q.hostil, q.arma, q.estado, q.t_disparo = True, "pistola", "ataca", 0
    p.personas.append(q)
    v = p.crear_vehiculo("sedan", x + 80, y, 0, "aparcado")
    v.ardiendo = 0.0                                     # llamarlo con dt=0 también lo haría explotar
    fuego = TM.prender(p, x + 60, y, "Prueba de tiempo")
    fuego["t_propaga"] = 0
    p.t_poblar = p.t_evento = p.tr_t_recoger = 0
    antes = (p.reloj, p.t, q.x, q.y, q.t_disparo, fuego["t"], len(p.personas), len(p.vc_fuegos))
    robot.frames(12, mantener=(pygame.K_UP,), dt=0.05)
    assert (p.reloj, p.t, q.x, q.y, q.t_disparo, fuego["t"], len(p.personas), len(p.vc_fuegos)) == antes
    assert p.t_poblar == p.t_evento == p.tr_t_recoger == 0
    assert not v.muerto and v.ardiendo == 0
    p.tru()["velocidad"] = 100
    robot.frames(1, dt=0.05)
    assert v.muerto and p.reloj > antes[0]


def test_cero_permite_choques_sucesivos_sin_doble_bolsillo_ni_dano_propio(robot):
    from pruebas.test_182_trucos import _enemigo
    p = _partida(robot, fuego_amigo=True)
    _calle_despejada(p)
    _poner(p, "velocidad_mundo", "choque_explosivo", "robar_agresores")
    p.tru()["velocidad"] = 0
    v = p.crear_vehiculo("sedan", *p.pos(), 0)
    p._subir(v, False, callar=True)
    salud, saldo, reloj = v.salud, p.j.dinero, p.t
    for vuelta in range(2):
        blanco = p.crear_vehiculo("sedan", v.x, v.y + 2, 0)
        q = _enemigo(p, blanco.x, blanco.y, salud=200)
        p.personas.remove(q)                    # el camino de pasajeros que aún no se han bajado
        q.tr_atacante, q.tr_bolsillo = True, {"dinero": 17, "objetos": [], "municion": 0}
        q.dinero = 17
        blanco.pasajeros = [q]
        v.rumbo, v.vel = 0, 8
        robot.frames(1, mantener=(pygame.K_UP,), dt=.05)
        assert blanco not in p.vehiculos and q.muerto and q.tr_robo_tomado
        assert p.j.dinero == saldo + 17 * (vuelta + 1)
        assert p.j.veh is v and v.salud == salud and p.t == reloj
        robot.frames(15, dt=.05)
    assert p.j.dinero == saldo + 34 and v.salud == salud


def test_cero_cooldown_nitro_y_confirmacion_salto_usan_tiempo_del_jugador(robot):
    from juego import tuneo, acrobacias
    p = _partida(robot)
    _calle_despejada(p)
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = 0
    v = p.crear_vehiculo("sedan", *p.pos(), 0)
    p._subir(v, False, callar=True)
    v.mejoras = {tuneo.ident_efecto("nitro"): 1}
    v.vel = 4
    robot.tecla(pygame.K_s)
    assert v.mejoras["nitro_usado"] == 1
    reloj = p.t
    robot.frames(int((max(tuneo.AJ("nitro_segundos"), tuneo.AJ("nitro_espera")) + .2) / .05), dt=.05)
    v.vel = 4
    robot.tecla(pygame.K_s)
    assert v.mejoras["nitro_usado"] == 2 and p.t == reloj
    p.salir_vehiculo(forzado=True)
    h = p.crear_vehiculo("helicoptero", *p.pos(), 0)
    p._subir(h, False, callar=True)
    p.app.vuelo_en_pruebas = True
    p.cfg["vuelo_real"] = True
    h.fase, h.alt = "vuelo", 300
    p.vuelo_borde(h)
    assert p.app.pila[-1] is not p
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p
    robot.frames(85, dt=.05)
    p.vuelo_borde(h)
    assert p.app.pila[-1] is not p and p.t == reloj
    robot.tecla(pygame.K_ESCAPE)
    p.j.paracaidas = 1
    p.saltar_del_aparato()
    assert p.j.veh is h and p.caida is None
    robot.frames(int((acrobacias.AJP("confirmar") + .2) / .05), dt=.05)
    p.saltar_del_aparato()                       # caducó: vuelve a pedir la segunda pulsación
    assert p.j.veh is h and p.caida is None and p.t == reloj
    p.saltar_del_aparato()
    assert p.j.veh is None and p.caida is not None


def test_cero_recoge_pecios_y_tanda_activa_sin_adelantar_plazos(robot):
    from juego import limpieza, pecios
    p = _partida(robot, limpieza_agua=True)
    p.cambiar_mapa("mar", 1300.0, 1400.0)
    robot.frames(2)
    v = p.crear_vehiculo("lancha", *p.pos(), 0)
    p._subir(v, False, callar=True)
    z = next(z for z in limpieza.ZONAS if z["id"] == "bahia_cala")
    p.empezar_limpieza(z, True)
    t = p.trabajo
    assert t and t["fase"] == "ronda" and t["piezas"]
    for pieza in t["piezas"]:
        pieza["x"], pieza["y"] = v.x + 200, v.y + 200
    _poner(p, "velocidad_mundo", "recoger_hallazgos", "capacidad_ilimitada", "aire_infinito")
    p.tru()["velocidad"] = 0
    p.aire = 1
    p._t_vertido = p.tr_t_recoger = p.t_poblar = 0
    antes = (p.t, p.reloj, p._t_vertido, p.tr_t_recoger, p.t_poblar)
    dinero = p.j.dinero
    recibos = {pe["id"] + ":" + c["id"] for pe in pecios.PECIOS if pe["mapa"] == "mar" for c in pe["cosas"]}
    euros = sum(c["euros"] for pe in pecios.PECIOS if pe["mapa"] == "mar" for c in pe["cosas"])
    robot.frames(2, dt=.05)
    assert (p.t, p.reloj, p._t_vertido, p.tr_t_recoger, p.t_poblar) == antes
    assert p.trabajo is None and t["n"] == t["total"] and not t["piezas"]
    assert set(p.j.pecios) == recibos and p.j.dinero == dinero + euros + t["ganado"]
    assert p.aire == 100 and p.j.veh is v and p.limpieza_estado()["rondas"] == 1
    bolsillo, saldo = copy.deepcopy(p.j.mochila), p.j.dinero
    robot.frames(10, dt=.05)
    assert p.j.mochila == bolsillo and p.j.dinero == saldo and p.limpieza_estado()["rondas"] == 1
    assert (p.t, p.reloj, p._t_vertido, p.tr_t_recoger, p.t_poblar) == antes


def test_cero_conserva_disparo_mantenido_y_arranque_propio(robot):
    p = _partida(robot)
    _calle_despejada(p)
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = 0
    arma = next(a for a in p.armas_d.values() if a.get("tipo") == "fuego" and a.get("automatica") and not a.get("truco"))
    p.dar_arma(arma["id"], 100)
    p.j.arma = arma["id"]
    balas = p.j.armas[p.j.arma]["cargador"]
    robot.frames(20, mantener=(pygame.K_SPACE,), dt=0.05)
    assert p.j.armas[p.j.arma]["cargador"] < balas - 1
    v = p.crear_vehiculo("sedan", *p.pos(), 0, "aparcado")
    p._subir(v, False, callar=True)
    v.motor_apagado, v.arranque_hasta = True, p.t + 0.2
    reloj = p.t
    robot.frames(8, mantener=(pygame.K_UP,), dt=0.05)
    assert not v.motor_apagado and v.arranque_hasta is None and v.vel > 0
    assert p.t == reloj


def test_cero_se_elige_en_el_menu_se_guarda_y_apagado_no_para_el_mundo(robot):
    p = _partida(robot)
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = 10
    MT.SUBMENUS["ajustar_velocidad"](p, T.POR_ID["ajustar_velocidad"])
    robot.tecla(pygame.K_LEFT)
    assert p.tru()["velocidad"] == 5
    robot.tecla(pygame.K_LEFT)
    assert p.tru()["velocidad"] == 0
    robot.tecla(pygame.K_ESCAPE)
    robot.app.empezar_partida(p.a_dict())
    p = robot.p
    assert p.truco("velocidad_mundo") and p.tru()["velocidad"] == 0
    reloj = p.reloj
    robot.frames(2, dt=0.05)
    assert p.reloj == reloj
    p.truco_alternar("velocidad_mundo")
    robot.frames(2, dt=0.05)
    assert p.reloj > reloj and p.tru()["velocidad"] == 0
    _poner(p, "velocidad_mundo")
    p.cfg["permitir_trucos"] = False
    reloj = p.reloj
    robot.frames(2, dt=0.05)
    assert p.reloj > reloj and p.tru()["velocidad"] == 0


def _borrado_carpeta(monkeypatch, tmp_path):
    from juego import menus_partidas as MJ, rutas
    # El prefijo de pytest ya es largo: conserva los hermanos reales sin superar MAX_PATH.
    data = tmp_path / "G" / "PuertoBravo cheats" / "data"
    monkeypatch.setattr(rutas, "DATA", str(data))
    monkeypatch.setattr(MJ, "CARPETA", "partidas")
    monkeypatch.setattr(MJ, "ANTERIORES", "anteriores")
    return data


def _borrado_archivo(path):
    from juego import cifrado
    path.parent.mkdir(parents=True, exist_ok=True)
    cifrado.escribir_json(str(path), {"resumen": "Partida de prueba"}, cifrado=path.suffix == ".pbs")
    return path


def _borrado_elegir(robot, texto):
    menu = robot.app.pila[-1]
    filas = [i for i, o in enumerate(menu.opciones) if o.texto == texto]
    assert len(filas) == 1
    menu.i = filas[0]
    robot.tecla(pygame.K_RETURN)


def test_borrar_partidas_opciones_no_y_escape_conservan_todos_los_archivos(robot, monkeypatch, tmp_path):
    from juego import menus_juego as MJ
    data = _borrado_carpeta(monkeypatch, tmp_path)
    path = _borrado_archivo(data / "partidas/partida_1.pbs")
    original = path.read_bytes()
    MJ.opciones(robot.app)
    _borrado_elegir(robot, "Partidas guardadas")
    ajustes = robot.app.pila[-1]
    _borrado_elegir(robot, "Borrar todas las partidas guardadas")
    confirmacion = robot.app.pila[-1]
    assert confirmacion.i == 0 and confirmacion.opciones[0].texto == "No, conservar las partidas"
    robot.tecla(pygame.K_F1)
    robot.tecla(pygame.K_RETURN)
    assert robot.app.pila[-1] is ajustes and path.read_bytes() == original
    _borrado_elegir(robot, "Borrar todas las partidas guardadas")
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is ajustes and path.read_bytes() == original


def test_borrar_partidas_todas_las_ranuras_copias_y_vidas_solo_en_instalacion_actual(robot, monkeypatch, tmp_path):
    from juego import menus_juego as MJ, saved_games as SG
    data = _borrado_carpeta(monkeypatch, tmp_path)
    conocidos = [_borrado_archivo(data / "partidas" / sub / ("partida_" + r + ext))
                 for sub in ("", "anteriores") for r in MJ.RANURAS for ext in (".json", ".pbs")]
    vida = "vida_01234567-89ab-4cde-8123-456789abcdef.pbs"
    conocidos.append(_borrado_archivo(data / "partidas/vidas_anteriores" / vida))
    ajenos = [data / n for n in (
        "partidas/notas.json", "partidas/partida_999.json", "partidas/partida_1.pbd",
        "partidas/subcarpeta/partida_1.pbs", "partidas/vidas_anteriores/vida_no_es_uuid.pbs",
        "partidas/vidas_anteriores/" + vida.replace(".pbs", ".json"),
        "config/opciones.pbc", "servidor/personajes/partida_1.pbs", "docs/partida_1.pbs")]
    ajenos += [data.parent.parent / "PuertoBravo/data/partidas/partida_1.pbs",
               tmp_path / "Documents/work/backup/partidas/partida_1.pbs",
               tmp_path / "Documents/work/backup/partidas/vidas_anteriores" / vida]
    intactos = {p: _borrado_archivo(p).read_bytes() for p in ajenos}
    info = SG.inventory()
    assert (info["slots"], info["current"], info["backups"], info["lives"]) == (12, 24, 24, 1)
    robot.app.pila.clear()
    MJ.principal(robot.app)
    principal = robot.app.pila[-1]
    assert any(o.texto == "Continuar" for o in principal.opciones)
    MJ.menu_cargar(robot.app)
    cargar = robot.app.pila[-1]
    assert any(o.texto.startswith("Copia anterior") for o in cargar.opciones)
    SG.confirm(robot.app)
    confirmar = robot.app.pila[-1].opciones[1].accion
    _borrado_elegir(robot, "Sí, borrar estas partidas y sus copias")
    assert all(not p.exists() for p in conocidos)
    assert all(p.read_bytes() == contenido for p, contenido in intactos.items())
    assert not any(o.texto == "Continuar" for o in principal.opciones)
    assert not any(o.texto.startswith("Copia anterior") for o in cargar.opciones)
    assert sum(": vacía" in o.texto for o in cargar.opciones) == 10
    assert "Borrados 49 archivos" in robot.dicho()
    nueva = _borrado_archivo(data / "partidas/partida_1.pbs")
    confirmar()
    assert nueva.exists()  # Una confirmación ya consumida no borra partidas posteriores.


def test_borrar_partidas_fallo_parcial_informa_ruta_y_no_finge_borrado(robot, monkeypatch, tmp_path):
    from pathlib import Path
    from juego import saved_games as SG
    data = _borrado_carpeta(monkeypatch, tmp_path)
    bloqueado = _borrado_archivo(data / "partidas/partida_1.pbs")
    otro = _borrado_archivo(data / "partidas/partida_2.pbs")
    original, unlink = bloqueado.read_bytes(), Path.unlink
    def fallar(path, *args, **kwargs):
        if path == bloqueado:
            raise PermissionError("archivo ocupado")
        return unlink(path, *args, **kwargs)
    monkeypatch.setattr(Path, "unlink", fallar)
    SG.confirm(robot.app)
    _borrado_elegir(robot, "Sí, borrar estas partidas y sus copias")
    assert bloqueado.read_bytes() == original and not otro.exists()
    assert "Borrados 1 archivos" in robot.dicho()
    assert str(bloqueado) in robot.dicho() and "PermissionError" in robot.dicho()


def test_borrar_partidas_partida_activa_y_confirmacion_caducada_no_borran(robot, monkeypatch, tmp_path):
    from juego import saved_games as SG
    p = _partida(robot)
    data = _borrado_carpeta(monkeypatch, tmp_path)
    path = _borrado_archivo(data / "partidas/partida_auto.pbs")
    original = path.read_bytes()
    pantallas = tuple(robot.app.pila)
    SG.confirm(robot.app)
    assert tuple(robot.app.pila) == pantallas and "Vuelve al menú principal" in robot.dicho()
    robot.app.volver_al_menu()
    SG.confirm(robot.app)
    confirmacion = robot.app.pila[-1]
    si = confirmacion.opciones[1].accion
    monkeypatch.setattr(robot.app, "partida", p)
    si()
    assert path.read_bytes() == original
    monkeypatch.setattr(robot.app, "partida", None)
    monkeypatch.setattr(robot.app, "enlace", object())
    si()
    assert path.read_bytes() == original
    monkeypatch.setattr(robot.app, "enlace", None)
    robot.tecla(pygame.K_ESCAPE)
    si()
    assert path.read_bytes() == original


def test_borrar_partidas_confirmacion_no_cambia_de_instalacion(robot, monkeypatch, tmp_path):
    from juego import rutas, saved_games as SG
    data = _borrado_carpeta(monkeypatch, tmp_path)
    primero = _borrado_archivo(data / "partidas/partida_1.pbs")
    otro_data = tmp_path / "otra/data"
    segundo = _borrado_archivo(otro_data / "partidas/partida_1.pbs")
    SG.confirm(robot.app)
    monkeypatch.setattr(rutas, "DATA", str(otro_data))
    _borrado_elegir(robot, "Sí, borrar estas partidas y sus copias")
    assert primero.exists() and segundo.exists()
    assert "Borrados 0 archivos" in robot.dicho()


@pytest.mark.parametrize("campo,valor", [("CARPETA", "../otra"), ("ANTERIORES", ".."), ("RANURAS", ["../otra"]), ("CARPETA", "C:\\otra")])
def test_borrar_partidas_rechaza_componentes_fuera_de_la_carpeta(monkeypatch, tmp_path, campo, valor):
    from juego import menus_partidas as MJ, saved_games as SG
    data = _borrado_carpeta(monkeypatch, tmp_path)
    path = _borrado_archivo(data / "partidas/partida_1.pbs")
    monkeypatch.setattr(MJ, campo, valor)
    with pytest.raises(SG.UnsafeSavePath):
        SG.inventory()
    assert SG.delete_known_saves()["deleted"] == 0 and path.exists()


@pytest.mark.parametrize("donde", ["data", "partidas", "anteriores", "vidas_anteriores"])
def test_borrar_partidas_rechaza_junctions_reales_sin_tocar_destino(monkeypatch, tmp_path, donde):
    import os
    import subprocess
    from juego import actualizador as A, saved_games as SG
    data = _borrado_carpeta(monkeypatch, tmp_path)
    enlace = {"data": data, "partidas": data / "partidas", "anteriores": data / "partidas/anteriores",
              "vidas_anteriores": data / "partidas/vidas_anteriores"}[donde]
    fuera = tmp_path / "original"
    vida = "vida_01234567-89ab-4cde-8123-456789abcdef.pbs"
    protegidos = [_borrado_archivo(fuera / n) for n in ("partida_1.pbs", "partidas/partida_1.pbs", vida)]
    bytes_antes = {p: p.read_bytes() for p in protegidos}
    enlace.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        r = subprocess.run([A.de_windows("cmd.exe"), "/d", "/c", "mklink", "/J", str(enlace), str(fuera)],
                           capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=20)
        assert r.returncode == 0, r.stderr
    else:
        enlace.symlink_to(fuera, target_is_directory=True)
    try:
        assert SG._redirected(enlace)
        resultado = SG.delete_known_saves()
        assert resultado["deleted"] == 0 and (resultado["rejected"] or resultado["failed"])
        assert all(p.read_bytes() == b for p, b in bytes_antes.items())
    finally:
        if os.name == "nt":
            enlace.rmdir()  # Solo el enlace creado dentro de tmp_path, nunca su destino.
        else:
            enlace.unlink()


def test_borrar_partidas_rechaza_archivo_enlace_y_revalida_antes_de_borrar(monkeypatch, tmp_path):
    from pathlib import Path
    import stat
    from types import SimpleNamespace
    from juego import saved_games as SG
    data = _borrado_carpeta(monkeypatch, tmp_path)
    path = _borrado_archivo(data / "partidas/partida_1.pbs")
    original = path.read_bytes()
    lstat = Path.lstat
    # Simula el metadato del sistema: no exige el privilegio de crear enlaces de Windows.
    monkeypatch.setattr(Path, "lstat", lambda p, *a, **k: SimpleNamespace(st_mode=stat.S_IFLNK) if p == path else lstat(p, *a, **k))
    info = SG.inventory()
    assert not info["files"] and info["rejected"] == [str(path)]
    monkeypatch.setattr(Path, "lstat", lstat)
    redirected = SG._redirected
    inventario = SG.inventory
    def cambiado():
        info = inventario()
        monkeypatch.setattr(SG, "_redirected", lambda p: p == path.parent or redirected(p))
        return info
    monkeypatch.setattr(SG, "inventory", cambiado)
    resultado = SG.delete_known_saves()
    assert resultado["deleted"] == 0 and resultado["failed"]
    assert path.read_bytes() == original


def test_borrar_partidas_inventario_no_crea_directorios(monkeypatch, tmp_path):
    from juego import saved_games as SG
    data = _borrado_carpeta(monkeypatch, tmp_path)
    assert not data.exists()
    info = SG.inventory()
    assert info["files"] == [] and not data.exists()
