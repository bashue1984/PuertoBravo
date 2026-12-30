"""Inspecciones, encargos y titularidad de la infraestructura de la localidad."""
import math

from . import conservacion_urbana as CU, estado_redes as ER, redes_urbanas as R, saneamiento
from . import hacienda_local as HL, industrias, produccion_alimentos, equipos_mineros
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def disponible(p):
    return (CU.activo(p) and p.mundo.tipo != "recinto" and p.app.partida is p and not p.transicion
            and not p.jus_preso() and not getattr(p, "_combate_interior", None))


def _red(p):
    nombres = R.sitios(p)
    nombres["calzada"] = tr("Red general de carreteras")
    nombres["depuradora"] = saneamiento.LUGARES["depuradora"]
    return {k: nombres[k] for k in CU.redes(p) if k in nombres}


def _parques(p):
    visitas = {f["id"]: tr(f["nombre"]) for seccion in ("colecciones_vivas", "ferias_vivas")
               for f in p.datos.get(seccion, ()) if f.get("id") in CU.atracciones(p) and f.get("nombre")}
    if p.cfg["ferias_vivas"]:
        visitas.update(feria_itinerante=tr("Explanada del puente"),
                       circo_itinerante=tr("Campo del molino"),
                       caravanas=tr("Prado de la ribera"))
    return visitas


def _plantas(p):
    nombres = {f["planta"]: industrias.PLANTAS[f["planta"]] for f in industrias.catalogo(p).values()}
    nombres.update({f["id"]: tr(f["nombre"]) for f in produccion_alimentos.catalogo(p)})
    nombres["bazar"] = tr("Galería comercial del barrio")
    if industrias.adultos(p):
        nombres.update(burdel=tr("Burdel"), salon=tr("Salón de masajes"))
    return nombres


def catalogo(p):
    for k, (nombre, sitio) in equipos_mineros.instalaciones(p).items():
        yield k, (nombre, "mineria", ER.punto(p, sitio))
    for categoria, sitios in (("red", _red(p)), ("ocio", _parques(p)), ("fabrica", _plantas(p))):
        for k, nombre in sitios.items():
            yield k, (nombre, categoria, ER.punto(p, k))
    for k, nombre, xy in CU.viales(p):
        yield k, (nombre, "via", xy)
    for l in CU.inmuebles(p):
        tipo = "casa" if l.tipo == "casa" else "edificio"
        yield CU.edif(l.id), (l.nombre, tipo, (l.x, l.y))


def comprar(p):
    mid = HL.mandato(p)
    if not mid or not disponible(p) or CU.datos(p).get("propiedad") or not HL._puede(p, mid):
        return ""
    importe = CU.regla(p, "precio_mapa", 150000)
    if p.j.dinero < importe:
        return tr("Necesitas el importe completo en efectivo.")
    p.j.dinero -= importe
    CU.datos(p)["propiedad"] = True
    p.son("caja", cat="interfaz")
    return tr("Has comprado la infraestructura de este mapa. Conservas la titularidad al dejar el cargo.")


def alternar(p, clave):
    if (not disponible(p) or clave not in ("blindaje", "renovable") or not CU.datos(p).get("propiedad")
            or p.trucos_motivo()):
        return ""
    d = CU.datos(p)
    d[clave] = not d.get(clave)
    if not d[clave]:
        p.son("truco_desactivar", cat="interfaz")
        return tr("Protección desactivada.")
    p.trucos_usar()
    p.son("truco_activar", cat="interfaz")
    if clave == "blindaje":
        focos = {k for k, causa in d.get("causas", {}).items() if causa == "incendio"}
        for k in focos.union(d.get("emergencias", {}), d.get("focos", {})):
            CU.reparar(p, k)
        d.update(estado={}, causas={}, emergencias={}, focos={})
        d.pop("caidas", None)
        R.red(p)["averias"] = []
        return tr("Instalaciones restauradas y protegidas en este mapa.")
    return tr("Las centrales renovables disponibles cubren la demanda día y noche.")


def _motivo(p, k):
    causa = CU.datos(p).get("causas", {}).get(k)
    return {"incendio": tr("Incendio"), "vehiculo": tr("Daño de vehículo"), "persona": tr("Daño por acción humana"),
            "industrial": tr("Accidente industrial"), "explosion": tr("Explosión en el barrio"),
            "fauna": tr("Estampida"), "desastre": tr("Catástrofe natural")}.get(
                causa, tr("Desgaste"))


def _precio(p, k):
    return (100 - CU.salud(p, k)) * CU.regla(p, "tarifa", 2)


def _cerca(p, k, xy):
    if k.startswith("via_") and CU.via(p, *p.pos()) == k and p.mundo.via_cercana(*p.pos())[2] <= 8:
        return True
    return math.dist(p.pos(), xy) <= R.regla(p, "radio", 8)


def contratar(p, claves, presupuesto, *, municipal=False):
    # Se vuelve a calcular el importe al confirmar. Ninguna tarifa cambia en silencio.
    if not disponible(p) or not claves:
        return ""
    importe = sum(_precio(p, k) for k in claves)
    if not importe or importe != presupuesto:
        return tr("Ha cambiado el estado de las obras. Revisa el presupuesto.")
    mid = HL.mandato(p)
    if municipal:
        if not mid or not HL._puede(p, mid):
            return ""
        motivo = HL.pagar_obra(p, mid, importe, False, tr("La obra cuesta {c}. Hay {a} en las arcas."))
        if motivo:
            return motivo
    elif mid:
        if not HL.aportar(p, mid, importe):
            return ""
    elif not p.pagar_sin_fiar(importe):
        return ""
    for k in claves:
        CU.reparar(p, k)
    p.son("menu_ok", cat="interfaz")
    return tr("Obras terminadas en {n} instalaciones por {precio}.").format(
        n=len(claves), precio=euros(importe))


def opcion(p):
    titulo = tr("Conservación y obras de la ciudad")
    return Opcion(titulo, lambda: abrir(p, titulo),
                  ayuda=tr("Inspecciona edificios y vías. Trabaja en el lugar o encarga reparaciones. La alcaldía permite comprar el mapa."))


def abrir(p, titulo):
    if not disponible(p):
        return
    app, j, mundo = p.app, p.j, p.mundo
    sitios = dict(catalogo(p))
    d = CU.datos(p)

    def vigente(menu):
        return (p.j is j and p.mundo is mundo and disponible(p) and app.pila and app.pila[-1] is menu)

    def fila(menu, nombre, hacer, ayuda):
        def accion():
            if not vigente(menu):
                return
            texto = hacer()
            if texto and vigente(menu):
                menu.refrescar(False)
                p.decir(texto, True)
        return Opcion(nombre, accion, ayuda=ayuda)

    def cita(menu, claves):
        coste = sum(_precio(p, k) for k in claves)
        if not coste:
            return
        dinero = euros(coste)
        ayuda = tr("La cuadrilla restaura de inmediato los puntos indicados. Los cortes temporales por una alerta se resuelven aparte.")
        yield fila(menu, tr("Pagar de mi bolsillo, {precio}").format(precio=dinero),
                   lambda: contratar(p, claves, coste), ayuda)
        if HL.mandato(p):
            yield fila(menu, tr("Pagar con fondos municipales, {precio}").format(precio=dinero),
                       lambda: contratar(p, claves, coste, municipal=True), ayuda)

    def etiqueta(k):
        salud = CU.salud(p, k)
        texto = tr("{nombre}, estado {n} %").format(nombre=sitios[k][0], n=salud)
        if not salud:
            return tr("Fuera de servicio. {nombre}").format(nombre=texto)
        return texto

    def detalle(k):
        nombre, _, xy = sitios[k]

        def gps():
            if saneamiento._calle(p):
                p.fijar_gps(*mundo.punto_libre(*xy), nombre, radio=R.regla(p, "radio", 8))
                p.repetir_gps_suave()

        def trabajar():
            if not _cerca(p, k, xy) or not CU.reparar(p, k):
                return ""
            p.son("menu_ok", cat="interfaz")
            p.pasar_horas(.5)
            return tr("Reparación terminada. {nombre}.").format(nombre=nombre)

        def opciones():
            motivo = _motivo(p, k) if _precio(p, k) else tr("En buen estado.")
            yield Opcion(etiqueta(k), ayuda=motivo)
            yield fila(menu, p.situar(*xy, nombre), gps, tr("Intro fija el destino para trabajar allí."))
            if _precio(p, k):
                yield Opcion(motivo, ayuda=motivo)
                if _cerca(p, k, xy):
                    yield fila(menu, tr("Reparar en persona"), trabajar,
                               tr("Necesitas media hora. No pagas nada."))
                yield from cita(menu, [k])

        menu = Menu(app, nombre, [])
        menu._fuente = opciones
        app.abrir(menu)

    def lista(nombre, seccion):
        def opciones():
            ids = [k for k, (_, tipo, _) in sitios.items() if tipo == seccion or
                   seccion == "urgente" and CU.salud(p, k) < 100]
            ids.sort(key=lambda k: (CU.salud(p, k), math.dist(p.pos(), sitios[k][2])))
            if not ids:
                yield Opcion(tr("No hay obras pendientes."))
                return
            for k in ids:
                yield fila(menu, etiqueta(k), lambda k=k: detalle(k),
                           tr("Intro indica la causa y las opciones de reparación."))
        menu = Menu(app, nombre, [])
        menu._fuente = opciones
        app.abrir(menu)

    def titulo_propiedad():
        def aceptar():
            texto = comprar(p)
            if texto:
                app.cerrar(m)
                if vigente(guia):
                    p.decir(texto, True)
        def opciones():
            precio = euros(CU.regla(p, "precio_mapa", 150000))
            yield fila(m, tr("Volver sin comprar"), lambda: app.cerrar(m), ayuda_compra)
            yield fila(m, tr("Confirmar compra por {precio}").format(precio=precio), aceptar, ayuda_compra)
        m = Menu(app, ayuda_compra, [])
        m._fuente = opciones
        app.abrir(m)

    ayuda_compra = tr("Compras la infraestructura con tu dinero. Los vecinos conservan sus casas y negocios. La compra desbloquea dos trucos locales.")
    secciones = (("urgente", tr("Reparaciones pendientes")), ("red", tr("Redes y centrales")),
                 ("via", tr("Calles y avenidas")), ("casa", tr("Viviendas")),
                 ("edificio", tr("Negocios y otros edificios")),
                 ("mineria", tr("Equipos de extracción y refino")),
                 ("fabrica", tr("Fábricas y galería comercial")),
                 ("ocio", tr("Museos, parques y espectáculos")))

    def filas():
        ids = [k for k in sitios if _precio(p, k)]
        resumen = tr("Daños en {n} instalaciones. Fuera de servicio, {m}. Último turno, {r} reparaciones.").format(
            n=len(ids), m=sum(CU.salud(p, k) == 0 for k in ids), r=len(d.get("brigada", ())))
        yield Opcion(resumen, ayuda=tr("Las cuadrillas empiezan por los mayores daños. Al llegar a cero, el servicio se detiene."))
        if d.get("propiedad"):
            yield Opcion(tr("Mapa en propiedad"), ayuda=ayuda_compra)
            if not p.trucos_motivo():
                for clave, nombre, ayuda in (
                        ("blindaje", tr("Evitar todo deterioro"),
                         tr("Repara las instalaciones y evita daños y desgaste en este mapa.")),
                        ("renovable", tr("Energía renovable ilimitada"),
                         tr("Mantiene la producción sin sol ni viento si funciona una central renovable. Las líneas deben estar en servicio."))):
                    texto = "{n}. {v}".format(n=nombre, v=tr("sí") if d.get(clave) else tr("no"))
                    yield fila(guia, texto, lambda clave=clave: alternar(p, clave), ayuda)
            else:
                yield Opcion(tr("Activa los trucos para usar las protecciones."), ayuda=ayuda_compra)
        elif HL.mandato(p):
            precio = euros(CU.regla(p, "precio_mapa", 150000))
            yield fila(guia, tr("Comprar este mapa, {precio}").format(precio=precio), titulo_propiedad, ayuda_compra)
        for clave, nombre in secciones:
            if clave == "urgente" or any(tipo == clave for _, tipo, _ in sitios.values()):
                yield fila(guia, nombre, lambda n=nombre, k=clave: lista(n, k),
                           tr("Primero las mayores averías. Intro para inspeccionar."))
        if ids:
            yield Opcion(tr("Presupuesto de todas las reparaciones"))
            yield from cita(guia, ids)

    guia = Menu(app, titulo, [])
    guia._fuente = filas
    app.abrir(guia)
