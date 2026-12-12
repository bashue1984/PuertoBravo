"""Sondas de carretera sobre el App real, sin importar pruebas ni fuentes del juego.

El lanzador carga este módulo antes de aislar sys.path. Las importaciones del
juego se resuelven únicamente al ejecutar las sondas en la distribución.
"""
import copy
import math

COMPROBACIONES = (
    "roadside_native_arrival",
    "roadside_breakfast_native_table",
    "roadside_takeaway_nonfood_lot",
    "roadside_same_vehicle_route",
    "roadside_pump_engine_off",
    "roadside_pump_native_payment",
    "roadside_rest_native_effects",
    "roadside_services_separate_till",
)


def _al_juego(app, pygame):
    for _ in range(20):
        if app.pila and app.pila[-1] is app.partida:
            app.partida.salir_interior(silencio=True)
            return
        app.inyectar(pygame.K_ESCAPE)
    raise RuntimeError("No se pudo salir del servicio de carretera")


def _adulto(app, pygame):
    from juego.menus import Dialogo, Menu
    from juego import ciclo_vida as C

    app.cfg["permitir_trucos"] = False
    app.empezar_partida(None)
    p = app.partida
    for _ in range(40):
        cima = app.pila[-1]
        if isinstance(cima, Dialogo):
            app.inyectar(pygame.K_ESCAPE)
        elif isinstance(cima, Menu) and not cima.escapable and cima is not app.pila[0]:
            cima.i = len(cima.opciones) - 1
            app.inyectar(pygame.K_RETURN)
        else:
            break
    if app.pila[-1] is not p or p.sis.infancia.activa() or p.j.veh is not None:
        raise RuntimeError("No empezó una partida adulta a pie")
    for clave, valor in dict(horarios="apagado", vida_realista=True, combustible=True,
                             permitir_trucos=False, viajes_trayecto=False, sin_policia=True,
                             sucesos=False, patrullas_calle=False, ambulancias=False,
                             charla_peatones="nada", piloto_gps=False, movimiento="giro").items():
        p.cfg[clave] = valor
    C.cuerpo(p).update(edad_dias=25 * C.ANIO, limite_dias=150 * C.ANIO)
    p.j.dinero = 10000
    p.j.hambre = p.j.sed = 80
    p.j.salud = 50
    p.dia, p.reloj = 1, 600
    p.mision = p.trabajo = None
    p.t_evento = p.t_poblar = 1e9
    p.personas = []
    return p


def _situar(p, ident):
    l = p.lugares[ident]
    if p.mundo.id != l.mapa:
        raise RuntimeError("La ruta no llegó al mapa de " + ident)
    p.j.x, p.j.y = l.x, l.y
    if p.j.veh is not None:
        p.j.veh.x, p.j.veh.y, p.j.veh.vel = l.x, l.y, 0
    return l


def _estado(p):
    return copy.deepcopy((p.j.dinero, p.j.encima, p.sis.comercio_local.datos,
                          p.dia, p.reloj, p.j.hambre, p.j.sed, p.j.salud, p.j.suciedad))


def _ruta(p, pygame, elegir, ident):
    from juego import menus_lugares

    l = _situar(p, ident)
    menus_lugares.salida(p, l)
    elegir(p.app, pygame, "Tomar la carretera" if p.j.veh is not None else "Ir a ")
    return l


def _pedido(p, pygame, elegir, ident, producto, modo):
    from juego import menus_lugar, menus_comercio_local as M

    l = _situar(p, ident)
    menus_lugar.lugar(p, l)
    if not isinstance(p.app.pila[-1], M.MenuComercio):
        raise RuntimeError("No se abrió el comercio de carretera: " + ident)
    elegir(p.app, pygame, "Comprar para llevar" if modo == "llevar" else "Sentarme y consultar")
    elegir(p.app, pygame, p.producto(producto)["nombre"])
    menu = p.app.pila[-1]
    if not isinstance(menu, M.MenuPedido):
        raise RuntimeError("No se abrió el pedido de carretera")
    oferta = next(o for o in p.sis.comercio_local.ofertas(l, ident, modo) if o["id"] == producto)
    return l, menu, oferta


def ejecutar(app, pygame, recibo, comprobar, elegir):
    from juego import combustible, menus_lugar

    previas = copy.deepcopy(recibo["checks"])
    p = _adulto(app, pygame)
    inicio = p.dia * 1440 + p.reloj
    salida = _ruta(p, pygame, elegir, "salida_norte")
    llegada = p.lugares["vs_salida_sur"]
    negocio = p.lugares["vs_little_chef"]
    criterios = {
        "menu": app.pila[-1] is p,
        "mapa": p.mundo.id == negocio.mapa,
        "llegada": p.pos() == (llegada.x, llegada.y),
        "reloj": math.isclose(p.dia * 1440 + p.reloj, inicio + salida.get("horas") * 60),
    }
    llegada_xy = p.pos()
    p.personas = []
    p.t_poblar = 1e9
    distancia = math.hypot(p.j.x - negocio.x, p.j.y - negocio.y)
    p.j.rumbo = 270.0
    app.inyectar(pygame.K_UP, soltar=False)
    try:
        for _ in range(400):
            if math.hypot(p.j.x - negocio.x, p.j.y - negocio.y) <= 5:
                break
            app.paso(.05)
    finally:
        app.teclas.discard(pygame.K_UP)
    criterios.update(a_pie=p.j.veh is None, transitable=p.mundo.transitable(*p.pos()),
                     andando=math.hypot(p.j.x - negocio.x, p.j.y - negocio.y) <= 5 < distancia,
                     recibos_previos=recibo["checks"] == previas)
    comprobar(recibo, "roadside_native_arrival", all(criterios.values()), criteria=criterios,
              arrival=list(llegada_xy), position=list(p.pos()), target=[negocio.x, negocio.y],
              movement=p.cfg["movimiento"])

    l, menu, oferta = _pedido(p, pygame, elegir, "vs_little_chef", "carretera_desayuno", "comer")
    antes = _estado(p)
    caja = p.sis.comercio_local.caja(l)
    observados = []
    def observar(minutos, dt=0.0):
        observados.append((minutos, p.j.hambre, p.j.sed, p.j.salud,
                           p.j.dinero, copy.deepcopy(p.j.encima),
                           copy.deepcopy(p.sis.comercio_local.datos)))
    oyentes = p.eventos.oyentes("tiempo")
    p.eventos.escuchar("tiempo", observar)
    accion = next(o.accion for o in menu.opciones if o.texto.startswith("Pedir "))
    try:
        elegir(app, pygame, "Pedir ")
    finally:
        p.eventos.dejar("tiempo", observar)
    ultimo = observados[-1] if observados else (0, -1, -1, -1, -1, [], {})
    esperado = max(0, ultimo[1] - 55), max(0, ultimo[2] - 55 * .4), min(p.j.salud_max, ultimo[3] + 20)
    servido = _estado(p)
    accion()
    criterios = {
        "minutos": bool(observados) and math.isclose(sum(x[0] for x in observados), 5, abs_tol=1e-7),
        "reloj": math.isclose(p.dia * 1440 + p.reloj, antes[3] * 1440 + antes[4] + 5, abs_tol=1e-7),
        "sin_pago_anticipado": all((x[4], x[5], x[6]) == antes[:3] for x in observados),
        "pago": p.j.dinero == antes[0] - oferta["precio"],
        "bolsa": p.j.encima == antes[1],
        "efectos": all(math.isclose(a, b, abs_tol=1e-7)
                       for a, b in zip((p.j.hambre, p.j.sed, p.j.salud), esperado)),
        "caja": p.sis.comercio_local.caja(l)["saldo"] == caja["saldo"] + oferta["precio"],
        "stock": next(o for o in p.sis.comercio_local.ofertas(l, l.id, "comer")
                      if o["id"] == "carretera_desayuno")["disponibles"] == oferta["disponibles"] - 1,
        "recibo": len(p.sis.comercio_local.datos.get("recibos", {})) == len(antes[2].get("recibos", {})) + 1,
        "repeticion": _estado(p) == servido,
        "oyentes": p.eventos.oyentes("tiempo") == oyentes,
    }
    comprobar(recibo, "roadside_breakfast_native_table", all(criterios.values()), criteria=criterios)

    _al_juego(app, pygame)
    _ruta(p, pygame, elegir, "vs_salida_este")
    p.personas = []
    p.t_poblar = 1e9
    l, menu, oferta = _pedido(p, pygame, elegir, "sl_welcome_break", "toallitas", "llevar")
    antes = _estado(p)
    n = sum(x["n"] for x in p.j.encima if x["id"] == "toallitas")
    caja = p.sis.comercio_local.caja(l)
    no_comida = not any(o["id"] in ("toallitas", "desodorante")
                       for o in p.sis.comercio_local.ofertas(l, l.id, "comer"))
    accion = next(o.accion for o in menu.opciones if o.texto.startswith("Pagar "))
    elegir(app, pygame, "Pagar ")
    comprado = _estado(p)
    accion()
    comprobar(recibo, "roadside_takeaway_nonfood_lot",
              no_comida and p.j.dinero == antes[0] - oferta["precio"]
              and sum(x["n"] for x in p.j.encima if x["id"] == "toallitas") == n + 1
              and any(x == dict(id="toallitas", n=1, cad=0) for x in p.j.encima)
              and _estado(p)[3:] == antes[3:] and _estado(p) == comprado
              and p.sis.comercio_local.caja(l)["saldo"] == caja["saldo"] + oferta["precio"]
              and next(o for o in p.sis.comercio_local.ofertas(l, l.id, "llevar")
                       if o["id"] == "toallitas")["disponibles"] == oferta["disponibles"] - 1)

    _al_juego(app, pygame)
    salida = _situar(p, "sl_salida_sur")
    v = p.crear_vehiculo("utilitario", salida.x, salida.y, 0, None)
    p._subir(v, False, callar=True)
    v.vel, v.motor_apagado, v.arranque_hasta, v.salud = 0, False, None, 73
    modelo, dinero = v.modelo, p.j.dinero
    destinos = []
    for ident in ("sl_salida_sur", "vs_salida_este"):
        antes = p.dia * 1440 + p.reloj
        l = _ruta(p, pygame, elegir, ident)
        d = p.lugares[l.get("a_lugar")]
        destinos.append(app.pila[-1] is p and p.mundo.id == d.mapa
                        and math.isclose(p.dia * 1440 + p.reloj, antes + l.get("horas") * 60)
                        and p.mundo.transitable(*p.pos()) and p.j.veh is v and v.modelo is modelo
                        and not v.motor_apagado and v.salud == 73
                        and sum(q is v for q in p.vehiculos) == 1)
    comprobar(recibo, "roadside_same_vehicle_route", all(destinos) and p.j.dinero == dinero)

    p.personas = []
    p.t_poblar = 1e9
    l = _situar(p, "sl_welcome_break_surtidor")
    v.litros, v.vel, v.motor_apagado = 0, 0, True
    dinero, momento = p.j.dinero, p.dia * 1440 + p.reloj
    cajas = copy.deepcopy(p.sis.comercio_local.datos)
    caja_area = p.sis.comercio_local.caja(p.lugares["sl_welcome_break"])
    gasto_surtidor = max(1, int(round(10 * combustible.precio_litro(l))))
    menus_lugar.lugar(p, l)
    menu = app.pila[-1]
    accion = next(o.accion for o in menu.opciones if o.texto.startswith("Echar diez litros"))
    elegir(app, pygame, "Echar diez litros")
    comprobar(recibo, "roadside_pump_engine_off",
              p.j.veh is v and v in p.vehiculos and v.modelo is modelo and v.motor_apagado
              and not p.truco_en_vehiculo_al_sitio() and v.salud == 73
              and math.isclose(p.litros(v), 10, abs_tol=1e-7)
              and sum(q is v for q in p.vehiculos) == 1)
    _al_juego(app, pygame)
    pagado = _estado(p), p.litros(v)
    accion()
    comprobar(recibo, "roadside_pump_native_payment",
              p.j.dinero == dinero - max(1, int(round(10 * combustible.precio_litro(l))))
              and p.dia * 1440 + p.reloj == momento
              and (_estado(p), p.litros(v)) == pagado)

    p.salir_vehiculo(forzado=True)
    l = _situar(p, "sl_welcome_break_descanso")
    # Estado de partida controlado; la noche mantiene las necesidades y el daño nativos.
    p.j.salud, p.j.hambre, p.j.sed, p.j.suciedad = 60, 20, 20, 80
    p.personas = []
    p.t_poblar = 1e9
    dinero, momento = p.j.dinero, p.dia * 1440 + p.reloj
    menus_lugar.lugar(p, l)
    menu = app.pila[-1]
    accion = next(o.accion for o in menu.opciones if o.texto.startswith("Pasar la noche"))
    observados = []
    def observar_descanso(minutos, dt=0.0):
        observados.append(minutos)
    oyentes = p.eventos.oyentes("tiempo")
    p.eventos.escuchar("tiempo", observar_descanso)
    try:
        elegir(app, pygame, "Pasar la noche")
    finally:
        p.eventos.dejar("tiempo", observar_descanso)
    _al_juego(app, pygame)
    descansado = _estado(p)
    accion()
    criterios = {
        "minutos": bool(observados) and math.isclose(sum(observados), 480, abs_tol=1e-7),
        "reloj": math.isclose(p.dia * 1440 + p.reloj, momento + 480, abs_tol=1e-7),
        "pago": p.j.dinero == dinero - l.get("precio_noche"),
        "recuperacion": p.j.salud == p.j.salud_max and p.j.sed == 0 and p.j.suciedad == 0,
        "repeticion": _estado(p) == descansado,
        "identidad": p.j.veh is None and v in p.vehiculos and v.motor_apagado,
        "oyentes": p.eventos.oyentes("tiempo") == oyentes,
    }
    comprobar(recibo, "roadside_rest_native_effects", all(criterios.values()), criteria=criterios)
    esperadas = copy.deepcopy(cajas)
    total = gasto_surtidor + l.get("precio_noche")
    esperadas.setdefault("cajas", {})["sl_welcome_break"] = dict(
        saldo=caja_area["saldo"] + total, ventas=caja_area["ventas"] + total,
        cobrado=caja_area["cobrado"])
    comprobar(recibo, "roadside_services_separate_till",
              p.sis.comercio_local.datos == esperadas
              and not any(ident in p.j.propiedades for ident in
                          ("sl_welcome_break_surtidor", "sl_welcome_break_descanso", "mf_venta_surtidor"))
              and recibo["checks"][:len(previas)] == previas)
