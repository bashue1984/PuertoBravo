"""Sondas nativas de selección Q y ayuda inglesa para la distribución compilada."""
import copy
import os

COMPROBACIONES = (
    "q_conversion_selected_vehicle",
    "q_conversion_stale_selection",
    "q_conversion_occupied_fallback",
    "q_conversion_cruise_preserved",
    "q_conversion_gps_item",
    "english_options_native_f1",
)


def _preparar(app, pygame, nativas, modelo="sedan"):
    p = nativas["_adulto"](app, pygame)
    p.cfg["permitir_trucos"] = True
    p.cfg["detalle_voz"] = "normal"
    for clave in ("convertir_vehiculo", "categorias_objetivo"):
        p.truco_alternar(clave)
    v = p.crear_vehiculo(modelo, *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    p.objetivo = p.gps = None
    return p, v


def _elegir_vehiculo(app, pygame, p, propio):
    otro = p.crear_vehiculo("furgoneta", propio.x + 2, propio.y, 0, "aparcado")
    p.vehiculos[:] = [propio, otro]
    p.tru()["cat_objetivo"] = "vehiculos"
    app.inyectar(pygame.K_q)
    if p.objetivo is not otro:
        raise RuntimeError("La Q no eligió el vehículo externo")
    return otro


def _vender(app, pygame):
    app.inyectar(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT, unicode="¬")


def _camino(opciones, clave):
    for opcion in opciones:
        if getattr(opcion, "clave", None) == clave:
            return [opcion]
        hijas = getattr(opcion, "hijas", None)
        if hijas:
            resto = _camino(hijas, clave)
            if resto:
                return [opcion] + resto
    return None


def _seleccionar(app, pygame, menu, opcion):
    for _ in range(len(menu.opciones) + 1):
        if menu.opciones[menu.i] is opcion:
            return
        app.inyectar(pygame.K_DOWN)
    raise RuntimeError("No se puede alcanzar la opción de ayuda")


def _ingles(app, pygame, recibo, comprobar, nativas, previas):
    from juego import genero, i18n, menus_juego, palabras

    p = nativas["_adulto"](app, pygame)
    p.cfg["detalle_voz"] = "normal"
    anterior, variable = i18n.actual(), os.environ.get("PUERTOBRAVO_IDIOMA")
    try:
        os.environ["PUERTOBRAVO_IDIOMA"] = "en"
        cargado = i18n.cargar("en")
        traducciones = [en for es, en in i18n.catalogo("en").items()
                       if es.startswith("Con no, que es lo de serie, no hay trucos y el juego es como siempre.")]
        if len(traducciones) != 1:
            raise RuntimeError("No hay una única ayuda inglesa para permitir trucos")
        # Desde 1.8.10 F1 también anuncia el valor de serie y si la opción es nueva.
        catalogo = i18n.catalogo("en")
        esperado = traducciones[0] + " " + catalogo["Ahora la tienes como viene de serie."]
        if "permitir_trucos" in app.cfg["opciones_nuevas"]:
            esperado += " " + catalogo["Es nueva en esta versión del juego."]
        menu = menus_juego.opciones(app)
        camino = _camino(menu.opciones, "permitir_trucos")
        if not camino:
            raise RuntimeError("No existe la opción de permitir trucos")
        for opcion in camino[:-1]:
            _seleccionar(app, pygame, menu, opcion)
            app.inyectar(pygame.K_RETURN)
            menu = app.pila[-1]
        opcion = camino[-1]
        _seleccionar(app, pygame, menu, opcion)
        app.voz.registro.clear()
        app.inyectar(pygame.K_F1)
        hablado = list(app.voz.registro)
        comprobar(recibo, "english_options_native_f1",
                  cargado == "en" and "cheat" in esperado.lower() and "F1" in esperado
                  and opcion.ayuda == esperado
                  and hablado == [palabras.pulir(genero.resolver(esperado))]
                  and app.pila[-1] is menu and p.j.veh is None
                  and recibo["checks"][:len(previas)] == previas,
                  language=cargado, spoken=hablado)
    finally:
        for _ in range(20):
            if app.pila[-1] is p:
                break
            app.inyectar(pygame.K_ESCAPE)
        if variable is None:
            os.environ.pop("PUERTOBRAVO_IDIOMA", None)
        else:
            os.environ["PUERTOBRAVO_IDIOMA"] = variable
        i18n.cargar(anterior)


def ejecutar(app, pygame, recibo, comprobar, elegir, nativas):
    from juego import vehicle_conversion as V
    from juego.entidades import Objeto
    from juego.vuelo_pantalla import Crucero

    previas = copy.deepcopy(recibo["checks"])
    p, propio = _preparar(app, pygame, nativas)
    otro = _elegir_vehiculo(app, pygame, p, propio)
    saldo, precio, posicion = p.j.dinero, V.quote(p, otro), p.pos()
    _vender(app, pygame)
    comprobar(recibo, "q_conversion_selected_vehicle",
              otro.muerto and otro not in p.vehiculos and p.j.veh is propio
              and propio in p.vehiculos and not propio.muerto and p.pos() == posicion
              and p.j.dinero == saldo + precio and p.j.stats["vehiculos_convertidos"] == 1)

    p, propio = _preparar(app, pygame, nativas)
    otro = _elegir_vehiculo(app, pygame, p, propio)
    p.vehiculos.remove(otro)
    saldo = p.j.dinero
    _vender(app, pygame)
    comprobar(recibo, "q_conversion_stale_selection",
              p.j.veh is propio and propio in p.vehiculos and not propio.muerto
              and not otro.muerto and p.j.dinero == saldo
              and not p.j.stats.get("vehiculos_convertidos", 0))

    p, propio = _preparar(app, pygame, nativas)
    saldo, precio = p.j.dinero, V.quote(p, propio)
    _vender(app, pygame)
    comprobar(recibo, "q_conversion_occupied_fallback",
              p.j.veh is None and propio.muerto and propio not in p.vehiculos
              and p.j.dinero == saldo + precio)

    p, propio = _preparar(app, pygame, nativas, "helicoptero")
    p.cfg["vuelo_real"] = True
    app.vuelo_en_pruebas = True
    otro = _elegir_vehiculo(app, pygame, p, propio)
    destino = next(d for d in p.vuelo_destinos(propio) if d["mapa"].id != p.mundo.id)
    pantalla = Crucero(p, propio, destino)
    app.abrir(pantalla)
    saldo, travesias = p.j.dinero, p.j.stats.get("travesias", 0)
    _vender(app, pygame)
    comprobar(recibo, "q_conversion_cruise_preserved",
              not pantalla.hecho and app.pila[-1] is pantalla and p.j.veh is propio
              and propio in p.vehiculos and not propio.muerto
              and otro.muerto and p.j.dinero == saldo + V.quote(p, otro)
              and p.j.stats.get("travesias", 0) == travesias)

    p, propio = _preparar(app, pygame, nativas)
    objeto = Objeto("dinero", "Paquete", propio.x + 2, propio.y)
    objeto.valor = 17
    p.objetos[:] = [objeto]
    p.tru()["cat_objetivo"] = "objetos"
    app.inyectar(pygame.K_q)
    seleccionado = p.objetivo is None and p.gps["cosa"] is objeto
    saldo = p.j.dinero
    _vender(app, pygame)
    comprobar(recibo, "q_conversion_gps_item",
              seleccionado and p.j.veh is propio and not propio.muerto
              and objeto not in p.objetos and objeto.desaparecido
              and not getattr(objeto, "recogido", False) and p.j.dinero == saldo + 17)

    _ingles(app, pygame, recibo, comprobar, nativas, previas)
