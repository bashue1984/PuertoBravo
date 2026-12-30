"""Acciones locales sobre existencias reales, sin duplicar la mochila ni el almacén forestal."""
from . import calidad_laboratorio as CL, ciclo_vida as C, espiritu_estado as E
from . import fuego_silvestre as FS, infancia_pertenencias as IP, posesion_estado as PE
from . import combustible, pacifismo, produccion_catalogo as PC, reservas_locales, silvicultura
from .i18n import tr
from .menus import Menu, Opcion


VIAJERAS = ("lagrima_oraculo", "eco_aurora")


def _permitido(p):
    return (E.local(p) and E.puede_actuar(p) and not E.en_espiritu(p) and not PE.activa(p)
            and not IP.menor(p) and C.adulto(p) and p.j.salud > 0 and not p.transicion)


def _vigencia(p):
    j, mundo, cuerpo, app = p.j, p.mundo, C.cuerpo(p), p.app

    def actual(menu):
        return (app.partida is p and p.j is j and p.mundo is mundo and app.pila and app.pila[-1] is menu
                and C.cuerpo(p) is cuerpo and _permitido(p))
    return actual


def _hay(bolsa, k):
    return type(bolsa.get(k)) is int and bolsa[k] > 0


def inventario(p, *, todas=False):
    articulos = {}
    if not _permitido(p):
        return articulos
    if _hay(p.j.objetos, "bidon"):
        articulos["bidon"] = (tr("Bidón de gasolina"), p.j.objetos)
    productos = p.sis.silvicultura.st().productos
    if _hay(productos, "aguarras"):
        articulos["aguarras"] = (tr("Aguarrás"), productos)
    if p.modo_adulto():
        for f in CL.existencias(p):
            k = f["id"]
            if k not in ("bidon", "aguarras") and (todas or f.get("inflamable") is True) and _hay(p.j.sustancias, k):
                articulos[k] = (f["nombre"], p.j.sustancias)
    return articulos


def _libre(p):
    return (not pacifismo.activo(p) and not p.j.veh and not p.transicion and not p.interior and not p.nadando and not p.caida
            and not p.vuelo_alt() and not p.jus_preso() and FS.suelo(p, *p.pos()))


def _usar(p, marcas, sitio, encender):
    if not marcas or tuple(p.pos()) != sitio or (encender and not _libre(p)):
        return False
    lista = inventario(p)
    if not marcas.issubset(lista) or IP.bloquear(p):
        return False
    if encender:
        k = next(iter(marcas))
        tipo = "material"
        if k not in ("bidon", "aguarras") and FS.campo(p, *sitio):
            tipo = "alcohol" if k == "alcohol" else "sustancia"
        if not FS.colilla(p, *sitio, p.j, "mixto" if len(marcas) > 1 else tipo):
            return False
    for k in marcas:
        lista[k][1][k] -= 1
    return True


def opciones(p):
    if not inventario(p):
        return []
    return [Opcion(tr("Materiales inflamables"), lambda: abrir(p),
                   ayuda=tr("Revisa los objetos que llevas y el aguarrás del almacén forestal. Esta acción nunca consume una bebida."))]


def abrir(p, inicial=None, *, resolver=None, permiso=None):
    articulos = inventario(p)
    if not articulos or inicial is not None and inicial not in articulos:
        return
    sitio, app, vigente = tuple(p.pos()), p.app, _vigencia(p)
    marcas = {inicial} if inicial is not None else set()

    def actual():
        return vigente(menu) and tuple(p.pos()) == sitio

    def marcar(k):
        if actual() and k in inventario(p):
            marcas.symmetric_difference_update({k})
            menu.refrescar()

    def permitido():
        return not pacifismo.activo(p) and (permiso() if permiso is not None else _libre(p))

    def confirmar():
        if not actual() or not permitido() or not marcas or not marcas.issubset(inventario(p)):
            return
        if (resolver(set(marcas)) if resolver is not None else _usar(p, marcas, sitio, True)):
            app.cerrar(menu)

    def filas():
        lista = []
        for k, (nombre, bolsa) in inventario(p).items():
            texto = tr("{nombre}, {n} unidades. {estado}").format(
                nombre=nombre, n=bolsa[k], estado=tr("Marcado") if k in marcas else tr("Sin marcar"))
            lista.append(Opcion(texto, lambda k=k: marcar(k),
                                ayuda=tr("Intro selecciona o desmarca un objeto. Escape cancela sin gastar nada.")))
        if not permitido():
            lista.append(Opcion(tr("Solo puedes usar estos materiales a pie en suelo seco al aire libre."),
                                ayuda=tr("Se necesita un lugar permitido y los incendios activados. Escape conserva todos los objetos.")))
        elif marcas:
            lista.append(Opcion(tr("Confirmar fuego intenso") if len(marcas) == 1 else tr("Confirmar fuego combinado"),
                                confirmar, ayuda=tr("Usa una unidad de cada tipo marcado. El efecto combinado es más fuerte.")))
        return lista

    menu = Menu(app, tr("Materiales inflamables"), filas)
    app.abrir(menu)


def _descartar(p, k, nombre, vigente, menu_de):
    texto = tr("Desechar una unidad de {nombre}").format(nombre=nombre)

    def decidir():
        if not vigente(menu_de()) or not p.modo_adulto() or k not in inventario(p):
            return
        sitio = tuple(p.pos())

        def terminar(encendido):
            if vigente(menu) and p.modo_adulto() and _usar(p, {k}, sitio, encendido):
                p.app.cerrar(menu)
                if not encendido:
                    p.decir(tr("Has recogido los restos apagados."), True)

        def combinar():
            if (vigente(menu) and p.modo_adulto() and k in inventario(p)
                    and tuple(p.pos()) == sitio and _libre(p)):
                p.app.cerrar(menu)
                abrir(p, inicial=k)

        filas = [Opcion(tr("Apagar y desechar los restos"), lambda: terminar(False),
                        ayuda=tr("Gasta una unidad y recoge los restos apagados. No se inicia ningún incendio."))]
        if _libre(p):
            filas.append(Opcion(tr("Tirar los restos ardiendo al suelo"), lambda: terminar(True),
                                ayuda=tr("Si los restos provocan un incendio serás responsable. Escape cancela sin gastar nada.")))
            if len(inventario(p)) > 1:
                filas.append(Opcion(tr("Combinar y prender fuego"), combinar,
                                    ayuda=tr("El primer objeto ya está marcado. Añade otro y confirma o pulsa Escape para cancelar.")))
        menu = Menu(p.app, texto, filas)
        p.app.abrir(menu)

    return Opcion(texto, decidir, ayuda=tr("Descarta una unidad sin tomarla. Elige qué hacer con los restos. Escape conserva la unidad."))


def _precios(p, k):
    return [p.precio_sustancia(k, l)[0] for l in p.lugares.values() if l.tipo == "proveedor"]


def _oferta(p, k):
    """Venta rápida por debajo de la tarifa habitual y de las gangas del día."""
    if k == "bidon":
        return 0 if reservas_locales.infinito(p) else combustible.PRECIO_BIDON // 2
    if k == "aguarras":
        receta = silvicultura.receta(k)
        return int(p.sis.silvicultura.precio(receta["precio"], k) / 2) if receta else 0
    s = p.sustancia(k)
    if k == "alcohol":
        return int(min(s["precio"], p.precio("copa_bar", 6))) // 2
    base = int(s["precio"]) // 2
    return CL.precio(p, s, min(base, min(_precios(p, k), default=base + 1) - 1))


def _comercio(p):
    return _permitido(p) and CL.permitido(p) and not p.jus_preso()


def _vender(p, k, nombre, bolsa, precio, vigente, menu_de):
    texto = tr("Vender {nombre}, {precio} euros por unidad. Llevas {n}").format(nombre=nombre, precio=precio, n=bolsa[k])

    def valida(menu):
        if not vigente(menu) or not _comercio(p):
            return False
        actual = inventario(p, todas=True).get(k)
        if not actual or actual[1] is not bolsa or precio != _oferta(p, k):
            return False
        return not (bolsa is p.j.sustancias and not p.sustancia(k).get("legal") and pacifismo.avisar(p))

    def ofrecer():
        if not valida(menu_de()):
            return

        def aceptar(n):
            if not valida(menu) or bolsa[k] < n or IP.bloquear(p):
                return
            cobro = precio * n
            bolsa[k] -= n
            p.j.stats["vendido"] = p.j.stats.get("vendido", 0) + cobro
            p.dar_dinero(cobro)
            if bolsa is p.j.sustancias and not p.sustancia(k).get("legal"):
                p.hon_negro(cobro)
            p.son("trato", cat="interfaz")
            p.app.cerrar(menu)
            p.decir(tr('Vendes {k} de {lower} por {cobro} euros. Te quedan {v}.').format(
                k=n, lower=nombre.lower(), cobro=cobro, v=bolsa[k]), True)

        ayuda = tr("La venta descuenta lo elegido y abona el importe indicado. Escape cancela sin vender.")
        filas = [Opcion(tr("Vender {n} por {precio} euros").format(n=n, precio=n * precio),
                        lambda n=n: aceptar(n), ayuda=ayuda) for n in dict.fromkeys((1, bolsa[k]))]
        menu = Menu(p.app, texto, filas)
        p.app.abrir(menu)

    return Opcion(texto, ofrecer, ayuda=tr("Venta rápida. Elige una unidad o todas. Los proveedores pueden pagar más."))


def opciones_sustancias(p, menu_de, solo_venta=False):
    filas = []
    vigente = _vigencia(p)
    inflamables = inventario(p)
    for k, (nombre, bolsa) in inventario(p, todas=True).items():
        if not solo_venta and k in inflamables:
            filas.append(_descartar(p, k, nombre, vigente, menu_de))
        if _comercio(p) and (precio := _oferta(p, k)) > 0:
            filas.append(_vender(p, k, nombre, bolsa, precio, vigente, menu_de))
    return filas


def opciones_mercader(p, menu_de, vigente=lambda: True):
    """Las rutas históricas sin tiendas también pueden comerciar con las dos caravanas."""
    if not _comercio(p) or pacifismo.activo(p):
        return []
    actual = _vigencia(p)

    def coste(s):
        return max(1, int(s["precio"]), max(_precios(p, s["id"]), default=0))

    def comprar(k, precio):
        if not actual(menu_de()) or not vigente() or not _comercio(p) or pacifismo.avisar(p) or IP.bloquear(p):
            return
        s = p.sustancia(k)
        if not s or not PC.disponible(p, s) or precio != coste(s):
            return
        if p.hueco_mercancia(1) < 1:
            p.decir(tr("No hay sitio para otra unidad en la mochila."), True)
            return
        if p.pagar(precio):
            p.j.sustancias[k] = p.j.sustancias.get(k, 0) + 1
            p.son("trato", cat="interfaz")
            menu_de().refrescar(False)
            p.decir(tr('Compras {n} de {lower} por {v} euros. Llevas {v2}.').format(
                n=1, lower=s["nombre"].lower(), v=precio, v2=p.j.sustancias[k]), True)

    filas = []
    for k in VIAJERAS:
        s = p.sustancia(k)
        if s and PC.disponible(p, s):
            precio = coste(s)
            texto = tr("Comprar {nombre} al mercader viajero por {precio} euros. Llevas {n}").format(
                nombre=s["nombre"], precio=precio, n=p.j.sustancias.get(k, 0))
            filas.append(Opcion(texto, lambda k=k, precio=precio: comprar(k, precio), ayuda=p.ficha_sustancia(s)))
    return filas
