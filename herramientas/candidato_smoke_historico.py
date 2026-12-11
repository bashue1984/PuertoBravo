"""Sondas del barrio histórico sobre el App real, también en la copia compilada.

El lanzador carga este módulo antes de aislar sys.path. Las importaciones del
juego se resuelven después desde la distribución; no se importan pruebas.
"""
import copy
import math

COMPROBACIONES = (
    "heritage_native_entry",
    "heritage_native_floor_movement",
    "heritage_takeaway_native_purchase",
    "heritage_takeaway_replay",
    "heritage_floor_save_reload",
    "heritage_native_stairs",
    "heritage_table_service_native_purchase",
    "heritage_table_service_replay",
    "heritage_closed_native_lift_exit",
    "heritage_vehicle_engine_off_flight_preserved",
)


def _al_juego(app, pygame):
    for _ in range(16):
        if app.pila and app.pila[-1] is app.partida:
            return
        app.inyectar(pygame.K_ESCAPE)
    raise RuntimeError("No se pudo regresar al juego desde el servicio")


def _situar(p, ident):
    l = p.lugares[ident]
    if p.mundo.id != l.mapa:
        raise RuntimeError("El recorrido no llegó al mapa de " + ident)
    p.j.x, p.j.y = l.x, l.y
    if p.j.veh is not None:
        p.j.veh.x, p.j.veh.y = l.x, l.y
    return l


def _puerta(p, pygame, elegir, ident):
    from juego import menus_lugar, navegacion_interiores as N

    l = _situar(p, ident)
    menus_lugar.lugar(p, l)
    m = p.app.pila[-1]
    if not isinstance(m, N.PasoInterior):
        raise RuntimeError("No se abrió la puerta nativa: " + ident)
    elegir(p.app, pygame, m.opciones[0].texto)
    return l


def _estado(p):
    return copy.deepcopy((p.j.dinero, p.j.encima, p.sis.comercio_local.datos,
                          p.dia, p.reloj, p.j.hambre, p.j.sed, p.j.salud))


def _oferta(p, l, producto, modo):
    ofertas = p.sis.comercio_local.ofertas(l, l.id, modo)
    return next(o for o in ofertas if o["id"] == producto)


def _pedido(p, pygame, elegir, lugar, producto, modo):
    from juego import menus_lugar, menus_comercio_local as M

    l = _situar(p, lugar)
    menus_lugar.lugar(p, l)
    if not isinstance(p.app.pila[-1], M.MenuComercio):
        raise RuntimeError("No se abrió el servicio nativo: " + lugar)
    elegir(p.app, pygame, "Comprar para llevar" if modo == "llevar" else "Sentarme y consultar")
    elegir(p.app, pygame, p.producto(producto)["nombre"])
    m = p.app.pila[-1]
    if not isinstance(m, M.MenuPedido):
        raise RuntimeError("No se abrió el pedido nativo: " + producto)
    return l, m


def ejecutar(app, pygame, recibo, comprobar, elegir):
    from juego import ciclo_vida as C, encuentros

    _al_juego(app, pygame)
    p = app.partida
    p.cfg["horarios"] = "apagado"
    p.cfg["vida_realista"] = True
    p.cfg["permitir_trucos"] = False
    C.cuerpo(p).update(edad_dias=25 * C.ANIO, limite_dias=150 * C.ANIO)
    p.j.dinero = 10000
    p.j.hambre = p.j.sed = 80
    p.j.salud = 50
    p.dia, p.reloj = 1, 600
    entrada = p.lugares["lyons_entrada"]
    p.salir_interior(silencio=True)
    if p.mundo.id != entrada.mapa:
        p.cambiar_mapa(entrada.mapa, entrada.x, entrada.y)
    _puerta(p, pygame, elegir, entrada.id)
    llegada = p.lugares["lyons_vestibulo"]
    comprobar(recibo, "heritage_native_entry",
              app.pila[-1] is p and p.mundo.id == llegada.mapa
              and p.mundo.tipo == "interior" and p.mundo.localidad == entrada.mapa
              and p.pos() == (llegada.x, llegada.y))

    _situar(p, "lyons_alimentacion")
    inicio = p.pos()
    app.inyectar(pygame.K_UP, soltar=False)
    try:
        for _ in range(3):
            app.paso(.1)
    finally:
        app.teclas.discard(pygame.K_UP)
    comprobar(recibo, "heritage_native_floor_movement",
              app.pila[-1] is p and p.pos() != inicio and p.mundo.transitable(*p.pos()))

    l, menu = _pedido(p, pygame, elegir, "lyons_alimentacion", "hist_scone", "llevar")
    oferta = _oferta(p, l, "hist_scone", "llevar")
    anterior = _estado(p)
    caja = p.sis.comercio_local.caja(l)
    cantidad = sum(x["n"] for x in p.j.encima if x["id"] == "hist_scone")
    menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto.startswith("Cantidad:"))
    app.inyectar(pygame.K_RIGHT)
    if menu.cantidad != 2:
        raise RuntimeError("La cantidad nativa no cambió a dos")
    accion = next(o.accion for o in menu.opciones if o.texto.startswith("Pagar "))
    elegir(app, pygame, "Pagar ")
    lotes = [x for x in p.j.encima if x["id"] == "hist_scone"]
    comprobar(recibo, "heritage_takeaway_native_purchase",
              p.j.dinero == anterior[0] - 2 * oferta["precio"]
              and sum(x["n"] for x in lotes) == cantidad + 2
              and any(x == dict(id="hist_scone", n=2, cad=p.dia + p.producto("hist_scone")["caduca"])
                      for x in lotes)
              and _estado(p)[3:] == anterior[3:]
              and p.sis.comercio_local.caja(l)["saldo"] == caja["saldo"] + 2 * oferta["precio"]
              and _oferta(p, l, "hist_scone", "llevar")["disponibles"] == oferta["disponibles"] - 2
              and len(p.sis.comercio_local.datos.get("recibos", {}))
                  == len(anterior[2].get("recibos", {})) + 1)
    pagado = _estado(p)
    accion()
    comprobar(recibo, "heritage_takeaway_replay", _estado(p) == pagado)

    _al_juego(app, pygame)
    mapa, xy = p.mundo.id, p.pos()
    app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = app.partida
    comprobar(recibo, "heritage_floor_save_reload",
              app.pila[-1] is p and p.mundo.id == mapa and p.pos() == xy
              and (p.j.dinero, p.j.encima, p.sis.comercio_local.datos) == pagado[:3])
    _puerta(p, pygame, elegir, "lyons_escalera_baja")
    llegada = p.lugares["lyons_escalera_alta"]
    comprobar(recibo, "heritage_native_stairs",
              app.pila[-1] is p and p.mundo.id == llegada.mapa
              and p.pos() == (llegada.x, llegada.y))

    l, menu = _pedido(p, pygame, elegir, "lyons_comedor", "hist_sopa", "comer")
    oferta = _oferta(p, l, "hist_sopa", "comer")
    antes = _estado(p)
    caja = p.sis.comercio_local.caja(l)
    observados = []
    def observar(minutos, dt=0.0):
        observados.append((minutos, p.j.hambre, p.j.sed, p.j.salud, p.j.dinero,
                           copy.deepcopy(p.j.encima), copy.deepcopy(p.sis.comercio_local.datos)))
    oyentes = p.eventos.oyentes("tiempo")
    p.eventos.escuchar("tiempo", observar)
    accion = next(o.accion for o in menu.opciones if o.texto.startswith("Pedir "))
    try:
        elegir(app, pygame, "Pedir ")
    finally:
        p.eventos.dejar("tiempo", observar)
    ultimo = observados[-1] if observados else (0, -1, -1, -1, -1, [], {})
    # La comida nativa hidrata un 40 % de su efecto sobre el hambre, además de la bebida.
    esperados = max(0, ultimo[1] - 30), max(0, ultimo[2] - 30 * .4 - 10), min(p.j.salud_max, ultimo[3] + 8)
    criterios = {
        "minutos": bool(observados) and math.isclose(sum(x[0] for x in observados), 5, abs_tol=1e-7),
        "sin_pago_anticipado": all((x[4], x[5], x[6]) == antes[:3] for x in observados),
        "pago": p.j.dinero == antes[0] - oferta["precio"],
        "bolsa": p.j.encima == antes[1],
        "efectos": all(math.isclose(a, b, abs_tol=1e-7)
                       for a, b in zip((p.j.hambre, p.j.sed, p.j.salud), esperados)),
        "reloj": p.dia == antes[3] and math.isclose(p.reloj, antes[4] + 5, abs_tol=1e-7),
        "caja": p.sis.comercio_local.caja(l)["saldo"] == caja["saldo"] + oferta["precio"],
        "stock": _oferta(p, l, "hist_sopa", "comer")["disponibles"] == oferta["disponibles"] - 1,
        "recibo": len(p.sis.comercio_local.datos.get("recibos", {}))
                   == len(antes[2].get("recibos", {})) + 1,
        "oyentes": p.eventos.oyentes("tiempo") == oyentes,
    }
    comprobar(recibo, "heritage_table_service_native_purchase", all(criterios.values()),
              criteria=criterios, minutes=sum(x[0] for x in observados),
              needs=[p.j.hambre, p.j.sed, p.j.salud], expected_needs=list(esperados))
    servido = _estado(p)
    accion()
    comprobar(recibo, "heritage_table_service_replay", _estado(p) == servido)

    _al_juego(app, pygame)
    p.cfg["horarios"] = "todo"
    entrada = p.lugares["lyons_entrada"]
    p.reloj = encuentros.horario_local(p, entrada)[1] * 60 + 1
    cerrado = not encuentros.local_abierto(p, entrada)[0]
    _puerta(p, pygame, elegir, "lyons_ascensor_alta")
    _puerta(p, pygame, elegir, "lyons_vestibulo")
    comprobar(recibo, "heritage_closed_native_lift_exit",
              cerrado and app.pila[-1] is p and p.mundo.id == entrada.mapa
              and p.pos() == (entrada.x, entrada.y))

    from juego.entidades import Vehiculo
    from juego import trucos_mundo as TM

    p.cfg["horarios"] = "apagado"
    p.cfg["permitir_trucos"] = True
    for truco in ("edificios_desde_vehiculo", "volar_con_cualquiera"):
        if not p.truco(truco):
            p.truco_alternar(truco)
    v = Vehiculo(p.modelos["utilitario"], entrada.x, entrada.y)
    p.j.veh = v
    p.vehiculos.append(v)
    TM.volar_sincronizar(p)
    v.motor_apagado = True
    modelo = v.modelo
    tierra = v.fase, v.alt
    v.vel, v.vel_obj = 12.0, 15.0
    _puerta(p, pygame, elegir, "lyons_entrada")
    sin_despegar = (p.j.veh is v and v.motor_apagado and v.modelo is modelo
                   and (v.fase, v.alt) == tierra and tierra == ("tierra", 0)
                   and v.vel == v.vel_obj == 0 and p.tr_volador is v)
    v.alt, v.vz, v.fase, v.volando, v.rumbo = 30.0, 2.0, "vuelo", True, 37.5
    v.vel, v.vel_obj = 12.0, 15.0
    vuelo = v.alt, v.vz, v.fase, v.volando, v.rumbo
    _puerta(p, pygame, elegir, "lyons_vestibulo")
    comprobar(recibo, "heritage_vehicle_engine_off_flight_preserved",
              sin_despegar and app.pila[-1] is p and p.mundo.id == entrada.mapa
              and p.j.veh is v and v.motor_apagado and v.modelo is modelo
              and (v.alt, v.vz, v.fase, v.volando, v.rumbo) == vuelo
              and v.vel == v.vel_obj == 0 and p.tr_volador is v
              and sum(q is v for q in p.vehiculos) == 1)
