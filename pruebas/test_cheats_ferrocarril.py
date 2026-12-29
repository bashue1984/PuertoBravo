"""El servicio ferroviario continúa en su vehículo físico y solo cobra tras sus paradas reales."""
import copy
import math

import pygame
import pytest

from juego import ferrocarril as F, trucos_ferrocarril as TF, trucos_mundo as TM, trucos_servicio_ferro as SF
from juego.menus import Menu, Opcion
from pruebas.test_182_trucos import _partida, _poner


def _servicio(robot, tipo, activo=True):
    p = _partida(robot, piloto_gps=True, vuelo_real=True, vuelo_combustible=True, sin_policia=True)
    robot.app.vuelo_en_pruebas = True
    p.j.titulos["ferroviario"] = {"s": 5, "ok": 1}
    if activo:
        _poner(p, "volar_con_cualquiera")
    if tipo == "tranvia":
        lugar = p.mundo.linea_tranvia()[0]
    else:
        lugar = F.estacion(p, p.mundo.id)
    p.teletransportar(lugar.x, lugar.y)
    oferta = F.ofertas(p, tipo)[0]
    oferta.update(hora=p.reloj, contrarreloj=False)
    F.empezar_oferta(p, oferta, lugar)
    c = robot.app.pila[-1]
    assert isinstance(c, F.Cabina) and c.en_anden and c.v == 0
    return p, c


@pytest.mark.parametrize("tipo,modelo", [("pasajeros", "ferro_regional"), ("tranvia", "ferro_tranvia"), ("mercancias", "ferro_mercancias")])
def test_cabina_real_conserva_servicio_guarda_vehiculo_y_pilota_hasta_aterrizar(robot, tipo, modelo):
    p, c = _servicio(robot, tipo)
    saldo = p.j.dinero
    servicios = {k: p.j.stats.get(k, 0) for k in ("servicios", "trenes_conducidos", "serv_maquinista", "serv_mercancias", "serv_tranviario")}
    if c.viajeros:
        assert c.a_bordo > 0
    viajeros = c.a_bordo
    robot.tecla(pygame.K_ESCAPE)
    menu = robot.app.pila[-1]
    assert isinstance(menu, Menu)
    menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto.startswith("Salir de la línea y volar"))
    accion = menu.opciones[menu.i].accion
    robot.tecla(pygame.K_F1)
    assert "Conservas el servicio" in robot.dicho() and "parada real" in robot.dicho()
    robot.tecla(pygame.K_RETURN)
    v = p.j.veh
    assert not c.hecho and c.a_bordo == viajeros and c not in robot.app.pila and robot.app.pila[-1] is p
    assert v is not None and v.modelo["id"] == modelo and v.nombre == c.mod["nombre"]
    assert v in p.vehiculos and v.modelo.get("vuela") and v.fase == "tierra"
    assert p.j.dinero == saldo and all(p.j.stats.get(k, 0) == n for k, n in servicios.items())
    assert not accion() and sum(q.modelo["id"] == modelo for q in p.vehiculos) == 1
    # Una carga real debe recuperar este modelo, no el utilitario de reserva.
    guardado = copy.deepcopy(p.a_dict())
    assert guardado["veh"]["modelo"] == modelo
    robot.app.empezar_partida(guardado)
    p = robot.app.partida
    for clave, valor in dict(piloto_gps=True, vuelo_real=True, vuelo_combustible=True, sin_policia=True).items():
        p.cfg[clave] = valor
    p.personas = []
    p.t_poblar = 1e9
    v = p.j.veh
    assert v is not None and v.modelo["id"] == modelo and v.nombre == c.mod["nombre"]
    assert sum(q.modelo["id"] == modelo for q in p.vehiculos) == 1
    robot.frames(5, mantener=(pygame.K_UP,))
    assert v.fase == "tierra" and v.alt == 0
    robot.tecla(pygame.K_d)
    for _ in range(600):
        robot.frames(1, mantener=(pygame.K_UP,))
        if v.fase == "vuelo":
            break
    assert v.fase == "vuelo" and v.alt > 0
    destino = p.mundo.punto_libre(v.x + 24, v.y + 16)
    p.fijar_gps(*destino, "Andén fuera de servicio", radio=2, callar=True)
    alt = v.alt
    for _ in range(900):
        robot.frames(1)
        if math.hypot(v.x - destino[0], v.y - destino[1]) <= 2:
            break
    assert math.hypot(v.x - destino[0], v.y - destino[1]) <= 2 and v.alt == alt
    robot.frames(3)                       # el piloto reconoce la llegada y frena antes de pedir aterrizaje
    assert abs(v.vel) < .01
    robot.p.cfg["menu_bajar_vehiculo"] = False  # salida directa, sin la pregunta del inventario
    robot.tecla(pygame.K_f)
    for _ in range(600):
        robot.frames(1)
        if p.j.veh is None:
            break
    assert p.j.veh is None and v.fase == "tierra" and v.alt == 0 and not v.muerto
    assert all(p.j.stats.get(k, 0) == n for k, n in servicios.items())
    assert not any(isinstance(s, F.Cabina) for s in robot.app.pila)
    assert SF.cargar(p) is not None and not SF.cargar(p).hecho


def test_salida_ferroviaria_no_aparece_apagada_y_rechaza_marcha_y_fuera_del_anden(robot):
    p, c = _servicio(robot, "pasajeros", activo=False)
    assert not TF.opciones(c, Opcion) and not TF.sacar(c) and not c.hecho
    _poner(p, "volar_con_cualquiera")
    assert TF.opciones(c, Opcion)
    c.v = 2
    antes = list(p.vehiculos), c.a_bordo, p.j.dinero
    assert not TF.sacar(c) and not c.hecho and p.j.veh is None
    c.v, c.en_anden, c.s = 0, False, 500
    assert not TF.sacar(c) and not c.hecho and p.j.veh is None
    assert (list(p.vehiculos), c.a_bordo, p.j.dinero) == antes


@pytest.mark.parametrize("frontera", ["servidor", "amigos", "anfitrion", "pendiente"])
def test_salida_ferroviaria_es_solo_local_incluso_con_menu_ya_abierto(robot, monkeypatch, frontera):
    p, c = _servicio(robot, "tranvia")
    accion = TF.opciones(c, Opcion)[0].accion
    if frontera == "servidor":
        monkeypatch.setattr(p, "en_servidor", True)
    elif frontera == "amigos":
        monkeypatch.setattr(p, "online_activo", lambda: True)
    elif frontera == "anfitrion":
        monkeypatch.setattr(p, "es_anfitrion", lambda: True)
    else:
        monkeypatch.setattr(p.app, "enlace", ("localhost", 12345))
    assert not TF.opciones(c, Opcion) and not accion()
    assert not c.hecho and p.j.veh is None


def test_tranvia_tomado_de_la_calle_se_retira_exactamente_una_vez(robot):
    from juego import transporte
    p = _partida(robot, sin_policia=True, vuelo_real=True)
    _poner(p, "volar_con_cualquiera")
    transporte.preparar(p)
    m, t = p.mundo, p.tranvias[0]
    otros = [q for q in p.tranvias if q is not t]
    parada = m.linea_tranvia()[2]
    t["s"], t["espera"] = m.via_marca(parada), 5.0
    x, y = m.via_punto(t["s"])
    p.j.x, p.j.y = x + 2.0, y
    robot.tecla(pygame.K_f)
    c = robot.app.pila[-1]
    assert isinstance(c, F.Cabina) and c.sv["tranvia_mundo"] is t
    assert TF.sacar(c)
    v = p.j.veh
    assert v.modelo["id"] == "ferro_tranvia" and v.robado
    assert all(q is not t for q in p.tranvias) and all(q in p.tranvias for q in otros)
    assert p.j.stats.get("trenes_robados", 0) == 0 and not TF.sacar(c)
    assert sum(q.modelo["id"] == "ferro_tranvia" for q in p.vehiculos) == 1
    assert SF.finalizar(c, "bajar") and p.j.stats["trenes_robados"] == 1


def test_modelos_ferroviarios_no_son_stock_de_calle_concesionario_ni_mercado(robot, monkeypatch):
    from juego import locales
    p = _partida(robot)
    ids = set(TF.MODELOS.values())
    for ident in ids:
        modelo = p.modelos[ident]
        assert modelo.get("ferroviario") and not modelo.get("precio") and not modelo.get("vuela")
        # Aunque un mod les ponga precio, la clase especializada sigue excluida.
        monkeypatch.setitem(modelo, "precio", 10000)
    assert not ids.intersection(m["id"] for m in TM._modelos_mercado(p))
    lugar = next(l for l in p.lugares.values() if l.tipo == "concesionario")
    assert not ids.intersection(m["id"] for m in locales.modelos_de(p, lugar))
    assert not ids.intersection(v.modelo["id"] for v in p.vehiculos)


@pytest.mark.parametrize("tipo", ["pasajeros", "mercancias", "tranvia"])
@pytest.mark.parametrize("continua", [False, True])
def test_servicio_volando_solo_avanza_en_parada_real_y_cobra_una_vez(robot, tipo, continua):
    p, c = _servicio(robot, tipo)
    if continua:
        _poner(p, "misiones_continuas")
    dinero, servicios = p.j.dinero, p.j.stats.get("servicios", 0)
    carga, viajeros = c.sv.get("carga"), c.a_bordo
    assert TF.sacar(c) and c.sv.get("carga") == carga and c.a_bordo == viajeros
    v = p.j.veh
    v.y += 100
    SF.paso(p, .05)
    assert not c.en_anden and not SF.atender(c) and c.k == 1 and c.s == 0
    assert not SF.finalizar(c, "fin") and p.j.dinero == dinero
    while not c.hecho:
        st = c.proxima_para() or c.proxima()
        assert st is not None
        l = st["lugar"]
        if l.mapa != p.mundo.id:
            p.cambiar_mapa(l.mapa, l.x, l.y)
        v.x, v.y, v.vel, v.alt, v.fase = l.x, l.y, 0., 80., "vuelo"
        antes = c.k
        assert not SF.atender(c) and c.k == antes       # misma coordenada, ochenta metros por encima: aún no es el andén
        v.alt, v.fase = 0., "tierra"
        assert SF.atender(c) and c.anden is st and c.k > antes
        assert st["retraso"] is not None and c.llegadas > 0
        if st is c.R["paradas"][-1]:
            if c.viajeros:
                assert c.a_bordo == 0 and st["abierta"]
            reloj = p.reloj
            SF.paso(p, max(0., c.t_embarque) + .1)
            SF.paso(p, 3.)
            assert c.hecho and p.reloj == reloj         # el tiempo de vuelo no se vuelve a sumar al liquidar
        else:
            SF.paso(p, max(0., c.t_embarque) + .1)
            v.y += 100
            SF.paso(p, .05)
    assert p.j.dinero > dinero and p.j.stats["servicios"] == servicios + 1
    assert p.j.veh is v and SF.cargar(p) is None
    cobrado = p.j.dinero
    assert not SF.finalizar(c, "fin") and p.j.dinero == cobrado
    assert bool(getattr(p, "_tr_siguiente_trabajo", None)) is continua
    if continua:
        from juego import trucos_trabajos as TT
        TT.paso(p)
        assert SF.cargar(p) is None                 # nunca dentro del mismo cierre ni antes del siguiente ciclo
        TT.paso(p)
        nueva = SF.cargar(p)
        assert nueva is not None and nueva is not c and not nueva.hecho
        assert nueva._tr_vehiculo_vuelo is v and p.j.stats["servicios"] == servicios + 1
        assert not getattr(p, "_tr_siguiente_trabajo", None)
        assert SF.finalizar(nueva, "bajar")
        assert not getattr(p, "_tr_siguiente_trabajo", None)       # abandonar no encadena ni vuelve a pagar


def test_servicio_altura_permitida_con_edificios_desde_vehiculo_y_no_a_distancia(robot):
    p, c = _servicio(robot, "tranvia")
    _poner(p, "edificios_desde_vehiculo")
    assert TF.sacar(c)
    v = p.j.veh
    v.x += 100
    SF.paso(p, .05)
    st = c.proxima_para()
    l = st["lugar"]
    v.x, v.y, v.vel, v.alt, v.fase = l.x + 100, l.y, 0., 80., "vuelo"
    assert not SF.atender(c)
    v.x = l.x
    assert SF.atender(c) and c.anden is st and v.alt == 80


def test_servicio_guardado_json_preserva_grafo_pasajeros_carga_y_movimiento(robot):
    import json
    p, c = _servicio(robot, "pasajeros")
    assert TF.sacar(c)
    v = p.j.veh
    v.alt, v.fase, v.vel, v.queroseno = 63., "vuelo", 17., 72.
    c.R["paradas"][0]["avisos"].add(123.)
    c.sucesos.append({"tipo": "prueba_guardado", "parada": c.R["paradas"][1]})
    c.sv["sucesos"] = c.sucesos
    estado = c.rng.getstate()
    original = (c.a_bordo, c.k, c.sv.get("carga"), c.t)
    guardado = json.loads(json.dumps(p.a_dict()))
    grafo = copy.deepcopy(guardado["jugador"]["trucos"]["ferro_servicio"]["datos"])
    robot.app.empezar_partida(guardado)
    p = robot.p
    cargada = SF.cargar(p)
    assert (cargada.a_bordo, cargada.k, cargada.sv.get("carga"), cargada.t) == original
    assert cargada.anden is cargada.R["paradas"][0]
    assert cargada.sucesos[-1]["parada"] is cargada.R["paradas"][1]
    assert cargada.R["paradas"][0]["avisos"] == {123.}
    assert guardado["jugador"]["trucos"]["ferro_servicio"]["datos"] == grafo
    assert cargada.rng.getstate() == estado
    assert (p.j.veh.alt, p.j.veh.fase, p.j.veh.vel, p.j.veh.queroseno) == (63., "vuelo", 17., 72.)
    assert len([v for v in p.vehiculos if v.modelo["id"] == "ferro_regional"]) == 1


def test_j_retorna_a_cabina_conserva_servicio_y_confirma_abandono(robot):
    p, c = _servicio(robot, "tranvia")
    robot.tecla(pygame.K_j)
    assert isinstance(robot.app.pila[-1], Menu)
    robot.tecla(pygame.K_ESCAPE)
    assert TF.sacar(c)
    v = p.j.veh
    l = c.anden["lugar"]
    v.x, v.y, v.vel, v.alt, v.fase = l.x, l.y, 0., 0., "tierra"
    antes = c.a_bordo, c.k, c.t, p.j.dinero
    assert SF.volver(c) and robot.app.pila[-1] is c and p.j.veh is None and v not in p.vehiculos
    assert (c.a_bordo, c.k, c.t, p.j.dinero) == antes and not c.hecho
    robot.tecla(pygame.K_j)
    m = robot.app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith("Dejar el servicio"))
    robot.tecla(pygame.K_RETURN)
    confirmacion = robot.app.pila[-1]
    assert isinstance(confirmacion, Menu) and confirmacion is not m
    robot.tecla(pygame.K_RETURN)                     # No: conserva la cabina y sus pasajeros
    assert not c.hecho and c.a_bordo == antes[0]
    robot.tecla(pygame.K_RETURN)
    confirmacion = robot.app.pila[-1]
    confirmacion.i = 1
    robot.tecla(pygame.K_RETURN)
    assert c.hecho and p.j.dinero == antes[3] and SF.cargar(p) is None


def test_servicio_no_recrea_vehiculo_destruido_ni_premia_baja(robot):
    p, c = _servicio(robot, "mercancias")
    assert TF.sacar(c)
    v, dinero = p.j.veh, p.j.dinero
    p.j.veh = None
    p.quitar_vehiculo(v)
    SF.paso(p, .05)
    assert c.hecho and SF.cargar(p) is None and p.j.dinero == dinero
    assert v not in p.vehiculos and not any(o.modelo["id"] == "ferro_mercancias" for o in p.vehiculos)


def test_servicio_guardado_no_adopta_otro_tren_del_mismo_modelo(robot):
    import json
    p, c = _servicio(robot, "pasajeros")
    assert TF.sacar(c)
    servicio = p.j.veh
    token = servicio.tr_ferro_token
    p.j.veh, p.ultimo_veh = None, servicio
    otro = p.crear_vehiculo(servicio.modelo["id"], servicio.x + 40, servicio.y, 0, None, "Otro tren")
    otro.salud = 411.
    p._subir(otro, False, callar=True)
    pos_otro = (otro.x, otro.y, otro.salud)
    guardado = json.loads(json.dumps(p.a_dict()))
    assert guardado["jugador"]["trucos"]["ferro_servicio"]["vehiculo"]["token"] == token
    assert "tr_ferro_token" not in guardado["veh"]
    assert p._veh_fuera_dict(servicio)["tr_ferro_token"] == token
    robot.app.empezar_partida(guardado)
    p = robot.p
    otro = p.j.veh
    cargada = SF.cargar(p)
    servicio = cargada._tr_vehiculo_vuelo
    assert otro is not servicio and otro.nombre == "Otro tren"
    assert (otro.x, otro.y, otro.salud) == pos_otro
    assert servicio.tr_ferro_token == token and servicio.nombre != otro.nombre
    for _ in range(3):
        assert SF.cargar(p)._tr_vehiculo_vuelo is servicio
    assert sum(getattr(v, "tr_ferro_token", None) == token for v in p.vehiculos) == 1
    otro.x += 500
    p._poblar()
    assert servicio in p.vehiculos and not servicio.muerto


def test_servicio_vuelta_a_cabina_guarda_sin_duplicar_viajeros_ni_reloj(robot):
    import json
    p, c = _servicio(robot, "tranvia")
    assert TF.sacar(c) and SF.volver(c)
    estado = (c.a_bordo, c.k, c.t, p.reloj, p.j.dinero)
    guardado = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(guardado)
    p = robot.p
    restaurada = SF.cargar(p)
    SF.paso(p, .05)
    assert robot.app.pila[-1] is restaurada and isinstance(restaurada, F.Cabina)
    assert (restaurada.a_bordo, restaurada.k, restaurada.t, p.reloj, p.j.dinero) == estado
    assert p.j.veh is None and not any(v.modelo.get("ferroviario") for v in p.vehiculos)
    SF.paso(p, .05)
    assert robot.app.pila.count(restaurada) == 1


def test_servicio_vuelo_guardado_sigue_al_quitar_truco_sin_aterrizar_de_golpe(robot):
    import json
    p, c = _servicio(robot, "mercancias")
    assert TF.sacar(c)
    v = p.j.veh
    v.alt, v.fase, v.vel, v.queroseno = 53., "vuelo", 13., 61.
    p.truco_alternar("volar_con_cualquiera")
    movimiento = v.alt, v.fase, v.vel, v.queroseno
    assert movimiento == (53., "aterrizando", 0., 61.)  # quitar el vuelo inicia el descenso controlado normal
    guardado = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(guardado)
    p = robot.p
    restaurada, v = SF.cargar(p), p.j.veh
    assert not p.truco("volar_con_cualquiera")
    assert restaurada is not None and not restaurada.hecho and restaurada._tr_vehiculo_vuelo is v
    assert v.modelo.get("vuela") and (v.alt, v.fase, v.vel, v.queroseno) == movimiento
    assert SF.menu_j(p) and isinstance(robot.app.pila[-1], Menu)


def test_servicio_destruido_antes_de_salir_del_mapa_no_reaparece_al_volver(robot):
    p, c = _servicio(robot, "pasajeros")
    assert TF.sacar(c)
    v, mapa = p.j.veh, p.mundo.id
    x, y = v.x, v.y
    destino = next(st["lugar"] for st in c.R["paradas"] if st.get("lugar") and st["lugar"].mapa != mapa)
    p.j.veh = None
    p.quitar_vehiculo(v)
    p.cambiar_mapa(destino.mapa, destino.x, destino.y)
    assert c.hecho and SF.cargar(p) is None
    p.cambiar_mapa(mapa, x, y)
    assert SF.cargar(p) is None and not any(q.modelo.get("ferroviario") for q in p.vehiculos)
