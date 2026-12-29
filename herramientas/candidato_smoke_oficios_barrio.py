"""Sondas nativas del reparto y la trapería, reutilizables desde el juego compilado.

El lanzador carga este archivo antes de aislar sys.path; solo entonces se importan
los módulos del juego. No requiere pruebas, sustitutos ni fuentes de ejecución.
"""
import copy
import json
import math

COMPROBACIONES = (
    "milk_native_cargo_purchase",
    "milk_native_vehicle_cargo",
    "milk_native_household_transfers",
    "milk_reserved_wage_once",
    "collector_native_exact_sale",
    "collector_native_buyback_provenance",
    "collector_native_component_repair",
    "neighbourhood_saved_ledgers_receipts",
)


def _accion(menu, prefijo):
    opciones = [o for o in menu.opciones if o.texto.startswith(prefijo)]
    if len(opciones) != 1 or not callable(opciones[0].accion):
        raise RuntimeError("No hay una única acción de barrio: " + prefijo)
    return opciones[0].accion


def _foto(p):
    return copy.deepcopy((p.j.dinero, p.j.encima, p.j.mochila, p.j.objetos,
                          p.j.reparto_leche.datos, p.j.trapero.datos, p.j.stats,
                          p.j.honra, p.j.mercado_vivo.ventas))


def _abrir(p, pygame, elegir, nativas, ident, reparto=False):
    from juego import menus_lugar, menus_reparto_leche, menus_trapero

    nativas["_al_juego"](p.app, pygame)
    l = nativas["_situar"](p, ident)
    menus_lugar.lugar(p, l)
    if reparto:
        elegir(p.app, pygame, "Reparto de leche")
    clase = menus_reparto_leche.MenuReparto if reparto else menus_trapero.MenuTrapero
    if not isinstance(p.app.pila[-1], clase):
        raise RuntimeError("No se abrió el servicio nativo de " + ident)
    return l, p.app.pila[-1]


def _comprobar(recibo, comprobar, nombre, criterios, **datos):
    comprobar(recibo, nombre, all(criterios.values()), criteria=criterios, **datos)


def _leche(app, pygame, recibo, comprobar, elegir, nativas):
    from juego import menus_lugar
    from juego.recursos_oficios import AJ as RECURSOS

    p = nativas["_adulto"](app, pygame)
    p.cfg["mercado_vivo"] = True
    p.cfg["motor_al_subir"] = True
    p.j.estrellas = p.j.puntos_busqueda = 0
    p.j.encima = []
    p.personas = []
    p.t_poblar = p.t_evento = p.t_policia = 1e9
    c = p.sis.reparto_leche.configuracion()
    if c is None or len(c["clientes"]) != 4:
        raise RuntimeError("No existe la ronda nativa de cuatro hogares")
    l, menu = _abrir(p, pygame, elegir, nativas, c["deposito"], True)
    precio = p.precio_producto(l, p.producto(c["producto"]))
    cantidad = sum(x["cantidad"] for x in c["clientes"])
    lote = p._lote_de(p.producto(c["producto"]), cantidad)
    dinero = p.j.dinero
    antes = copy.deepcopy(p.sis.reparto_leche.resumen())
    repetir = _accion(menu, "Aceptar cuatro")
    elegir(app, pygame, "Aceptar cuatro")
    libro = p.j.reparto_leche.datos[c["id"]]
    reserva = libro["contrato"]["reserva"]
    confirmado = _foto(p)
    repetir()
    _comprobar(recibo, comprobar, "milk_native_cargo_purchase", {
        "mercancia_real": p.j.encima == [lote] and lote["n"] == cantidad,
        "caducidad": lote["cad"] > p.dia,
        "pago": p.j.dinero == dinero - cantidad * precio,
        "existencias": libro["stock"] == antes["stock"] - cantidad,
        "caja_y_reserva": libro["caja"] == antes["caja"] + cantidad * precio - reserva
                          and reserva == int(c["salario"] * p.mult_trabajo("leche")),
        "contrato": libro["contrato"]["estado"] == "activo"
                    and libro["contrato"]["entregados"] == [],
        "repeticion_rechazada": _foto(p) == confirmado,
    }, units=cantidad, expiry=lote["cad"], debit=cantidad * precio, reserved_wage=reserva)

    # El vehículo pertenece al mundo: no es una carga virtual del contrato.
    nativas["_al_juego"](app, pygame)
    x, y = p.mundo.punto_libre(p.j.x, p.j.y)
    p.j.x, p.j.y = x, y
    v = p.crear_vehiculo("furgoneta", x, y, 0, None)
    if not p.hacer_mio(v, callar=True):
        raise RuntimeError("No se pudo registrar el vehículo del reparto")
    v.ocupado = False
    v.en_marcha, v.motor_apagado, v.arranque_hasta = True, False, None
    v.ia, v.vel = None, 0.0
    carga = copy.deepcopy(p.j.encima)
    app.inyectar(pygame.K_f)
    if p.cfg["interiores_transporte"]:
        elegir(app, pygame, "Conducir")
    subio = p.j.veh is v
    inicio = v.x, v.y
    app.inyectar(pygame.K_UP, soltar=False)
    try:
        for _ in range(40):
            app.paso(.05)
    finally:
        app.teclas.discard(pygame.K_UP)
    movio = math.hypot(v.x - inicio[0], v.y - inicio[1]) > .1
    app.inyectar(pygame.K_DOWN, soltar=False)
    try:
        for _ in range(160):
            if abs(v.vel) <= 3:
                break
            app.paso(.05)
    finally:
        app.teclas.discard(pygame.K_DOWN)
    parado = abs(v.vel) <= 3
    hogar = nativas["_situar"](p, c["clientes"][0]["lugar"])
    cuentas = copy.deepcopy((p.j.dinero, p.j.encima, p.j.reparto_leche.datos))
    menus_lugar.lugar(p, hogar)
    no_entrega = not any(o.texto.startswith(("Reparto de leche", "Entregar la leche"))
                        for o in getattr(app.pila[-1], "opciones", []))
    sin_transferir = (p.j.dinero, p.j.encima, p.j.reparto_leche.datos) == cuentas
    nativas["_al_juego"](app, pygame)
    app.inyectar(pygame.K_f)
    if p.cfg["menu_bajar_vehiculo"]:
        # La furgoneta debe quedar en la calle con el reparto todavía activo.
        elegir(app, pygame, "No")
    _comprobar(recibo, comprobar, "milk_native_vehicle_cargo", {
        "subida_con_f": subio,
        "movimiento_nativo": movio,
        "frenado_nativo": parado,
        "sin_menu_entrega_a_bordo": no_entrega,
        "sin_transferencia_a_bordo": sin_transferir,
        "bajada_con_f": p.j.veh is None and v in p.vehiculos and not v.muerto,
        "carga_conservada": p.j.encima == carga,
        "contrato_independiente": libro["contrato"]["estado"] == "activo",
    }, vehicle=v.modelo["id"], moved=movio)

    entregas = []
    for cliente in c["clientes"]:
        ident, n = cliente["lugar"], cliente["cantidad"]
        l, menu = _abrir(p, pygame, elegir, nativas, ident, True)
        saldo, cobrado = libro["clientes"][ident], p.j.dinero
        unidades = sum(x["n"] for x in p.j.encima if x["id"] == c["producto"])
        repetir = _accion(menu, "Entregar la leche")
        elegir(app, pygame, "Entregar la leche")
        confirmado = _foto(p)
        repetir()
        entregas.append({
            "lugar": ident,
            "cantidad": n,
            "saldo": libro["clientes"][ident] == saldo - (precio + int(RECURSOS("fianza_envase"))) * n,
            "pago": p.j.dinero == cobrado + precio * n,
            "lote": libro["despensas"][ident] == [dict(lote, n=n)],
            "salida": sum(x["n"] for x in p.j.encima if x["id"] == c["producto"]) == unidades - n,
            "recibo": libro["contrato"]["entregados"].count(ident) == 1,
            "repeticion": _foto(p) == confirmado,
        })
    _comprobar(recibo, comprobar, "milk_native_household_transfers", {
        "cuatro_hogares": len(entregas) == 4 and all(all(x[k] for k in
            ("saldo", "pago", "lote", "salida", "recibo", "repeticion")) for x in entregas),
        "carga_entregada": not p.j.encima,
        "capital_recuperado": p.j.dinero == dinero,
        "reserva_intacta": libro["contrato"]["reserva"] == reserva,
        "fianzas_respaldadas": libro["envases"]["caja"] == cantidad * int(RECURSOS("fianza_envase")),
    }, households=entregas)

    l, menu = _abrir(p, pygame, elegir, nativas, c["deposito"], True)
    repetir = _accion(menu, "Cobrar salario")
    caja = libro["caja"]
    servicios = p.j.stats.get("servicios", 0), p.j.stats.get("serv_leche", 0)
    turnos = p.j.honra.get("carreras_pension", {}).get("leche", {}).get("turnos", 0)
    elegir(app, pygame, "Cobrar salario")
    confirmado = _foto(p)
    repetir()
    _comprobar(recibo, comprobar, "milk_reserved_wage_once", {
        "salario": p.j.dinero == dinero + reserva,
        "reserva_liberada": libro["contrato"]["reserva"] == 0 and libro["contrato"]["estado"] == "cobrado",
        "caja_no_repetida": libro["caja"] == caja,
        "profesion": p.j.stats.get("servicios", 0) == servicios[0] + 1
                     and p.j.stats.get("serv_leche", 0) == servicios[1] + 1
                     and p.j.honra["carreras_pension"]["leche"]["turnos"] == turnos + 1,
        "repeticion_rechazada": _foto(p) == confirmado,
    }, wage=reserva)
    return p, v


def ejecutar(app, pygame, recibo, comprobar, elegir, nativas):
    from juego import realismo_vehiculos as RV, trapero

    previas = copy.deepcopy(recibo["checks"])
    p, vehiculo = _leche(app, pygame, recibo, comprobar, elegir, nativas)
    l, menu = _abrir(p, pygame, elegir, nativas, "trapero_hierro")
    c = p.sis.trapero
    a = dict(id="reloj", robado=True, inscripcion={"texto": "Recuerdo", "fecha": [1, 2]})
    igual = copy.deepcopy(a)
    p.j.mochila = [igual, a]
    p.hon()
    oferta = c.ofertas(l, "vender")[1]
    efectivo = c.cuentas(l)["efectivo"]
    dinero = p.j.dinero
    negro, ventas = p.j.honra["negro"], p.j.mercado_vivo.ventas.get("robado", 0)
    elegir(app, pygame, "Vender lo que llevo")
    lista = app.pila[-1]
    indices = [i for i, o in enumerate(lista.opciones) if o.texto.startswith(oferta["nombre"] + ":")]
    if len(indices) != 2:
        raise RuntimeError("No aparecen los dos objetos portátiles iguales")
    lista.i = indices[1]
    app.inyectar(pygame.K_RETURN)
    p.j.mochila.reverse()
    menu = app.pila[-1]
    repetir = _accion(menu, "Vender 1 de ")
    elegir(app, pygame, "Vender 1 de ")
    confirmado = _foto(p)
    repetir()
    vendidos = [x for x in c.datos.get("puestos", {}).get(l.id, {}).get("valores", [])
                if x["objeto"] == a]
    _comprobar(recibo, comprobar, "collector_native_exact_sale", {
        "instancia_elegida": len(p.j.mochila) == 1 and p.j.mochila[0] is igual,
        "payload_completo": len(vendidos) == 1 and vendidos[0]["objeto"] == a
                            and vendidos[0]["objeto"] is not a,
        "dinero": p.j.dinero == dinero + oferta["precio"]
                  and c.cuentas(l)["efectivo"] == efectivo - oferta["precio"],
        "contabilidad_robo": p.j.honra["negro"] == negro + oferta["precio"]
                            and p.j.mercado_vivo.ventas.get("robado", 0) == ventas + 1,
        "recibo_unico": len(c.datos.get("recibos", {})) == 1,
        "repeticion_rechazada": _foto(p) == confirmado,
    }, price=oferta["precio"])
    vendido = vendidos[0]
    l, menu = _abrir(p, pygame, elegir, nativas, l.id)
    compra = next(o for o in c.ofertas(l, "comprar") if o["clave"] == vendido["uid"])
    dinero, efectivo = p.j.dinero, c.cuentas(l)["efectivo"]
    elegir(app, pygame, "Comprar y recuperar objetos")
    elegir(app, pygame, compra["nombre"] + ":")
    repetir = _accion(app.pila[-1], "Comprar 1 de ")
    elegir(app, pygame, "Comprar 1 de ")
    confirmado = _foto(p)
    repetir()
    _comprobar(recibo, comprobar, "collector_native_buyback_provenance", {
        "objeto_recuperado": p.j.mochila == [igual, a] and p.j.mochila[0] is igual
                            and p.j.mochila[1] is not igual and p.j.mochila[1] is not a,
        "procedencia": all(x["robado"] is True for x in p.j.mochila),
        "sin_duplicar_stock": not any(x["uid"] == vendido["uid"] for x in c.datos["puestos"][l.id]["valores"]),
        "precio_con_margen": compra["precio"] > oferta["precio"]
                            and p.j.dinero == dinero - compra["precio"]
                            and c.cuentas(l)["efectivo"] == efectivo + compra["precio"],
        "recibos": len(c.datos["recibos"]) == 2,
        "repeticion_rechazada": _foto(p) == confirmado,
    }, price=compra["precio"])

    l, menu = _abrir(p, pygame, elegir, nativas, l.id)
    vehiculo.x, vehiculo.y, vehiculo.vel = p.j.x, p.j.y, 0
    vehiculo.salud = vehiculo.salud_max / 2
    n = RV.componentes_necesarios(p, vehiculo)
    oferta = next(o for o in c.ofertas(l, "comprar") if o["tipo"] == "componentes")
    if not 1 < n <= min(20, oferta["disponibles"]):
        raise RuntimeError("La reparación no ejercita una cantidad válida de componentes")
    unidades = p.j.objetos.get(trapero.COMPONENTES, 0)
    stock, efectivo, dinero = c.cuentas(l)["unidades"], c.cuentas(l)["efectivo"], p.j.dinero
    elegir(app, pygame, "Comprar y recuperar objetos")
    elegir(app, pygame, oferta["nombre"] + ":")
    menu = app.pila[-1]
    for _ in range(n - 1):
        menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto.startswith("Cantidad:"))
        app.inyectar(pygame.K_RIGHT)
    sin_cobro = p.j.dinero == dinero and p.j.objetos.get(trapero.COMPONENTES, 0) == unidades
    repetir = _accion(menu, "Comprar " + str(n) + " de ")
    elegir(app, pygame, "Comprar " + str(n) + " de ")
    comprado = p.j.objetos.get(trapero.COMPONENTES, 0) == unidades + n
    confirmado = _foto(p)
    repetir()
    no_repetido = _foto(p) == confirmado
    nativas["_al_juego"](app, pygame)
    reparacion = RV.reparar_con_componentes(p, vehiculo, n)
    _comprobar(recibo, comprobar, "collector_native_component_repair", {
        "cantidad_por_teclado": menu.cantidad == n and sin_cobro,
        "componentes_reales": comprado,
        "pago_y_caja": p.j.dinero == dinero - oferta["precio"] * n
                       and c.cuentas(l)["efectivo"] == efectivo + oferta["precio"] * n,
        "stock_finito": c.cuentas(l)["unidades"] == stock - n,
        "reparacion": reparacion["ok"] and reparacion["usados"] == n
                     and vehiculo.salud == vehiculo.salud_max,
        "consumo": p.j.objetos.get(trapero.COMPONENTES, 0) == unidades,
        "repeticion_rechazada": no_repetido,
    }, components=n, price=oferta["precio"] * n)

    guardado = copy.deepcopy((p.j.dinero, p.j.encima, p.j.mochila, p.j.objetos,
                              p.j.reparto_leche.datos, p.j.trapero.datos,
                              p.j.honra["carreras_pension"]["leche"]))
    app.empezar_partida(json.loads(json.dumps(p.a_dict(), ensure_ascii=False)))
    q = app.partida
    nativas["_al_juego"](app, pygame)
    restaurado = (q.j.dinero, q.j.encima, q.j.mochila, q.j.objetos,
                  q.j.reparto_leche.datos, q.j.trapero.datos,
                  q.j.honra["carreras_pension"]["leche"])
    _comprobar(recibo, comprobar, "neighbourhood_saved_ledgers_receipts", {
        "partida_nueva": q is not p and q.j is not p.j,
        "estado_persistente": restaurado == guardado,
        "recibos_finitos": len(q.j.trapero.datos["recibos"]) == 3,
        "payload_y_procedencia": q.j.mochila == [igual, a]
                                and q.j.mochila[0] is not igual and q.j.mochila[1] is not a,
        "prefijo_conservado": recibo["checks"][:len(previas)] == previas,
        "orden": tuple(x["name"] for x in recibo["checks"][len(previas):]) == COMPROBACIONES[:-1],
    }, prior_checks=len(previas), collector_receipts=len(q.j.trapero.datos["recibos"]))
