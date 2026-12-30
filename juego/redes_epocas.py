"""Obras locales de viajes por turnos. No mueven el reloj ni el GPS de la calle."""
from . import festival, menus_fauna, trabajo_campo, alumbrado, estado_redes as ER, espiritu_estado, ecologia_local, recursos_mineros, menus_industrias
from . import cartelera_artes
from . import carreras_epocas, infraestructura_epocas as IE, fenomenos_locales as FL, conservacion_urbana as CU, materiales_epocas
from .almacen_industrial import zona
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def recorrido(anio):
    if anio < -300000:
        return (tr("Arroyo"), tr("Cauce natural"), tr("Desagüe de la ribera"), tr("Llamada a la manada"))
    if anio < -5000:
        return (tr("Vado"), tr("Canal de piedras"), tr("Zanja de drenaje"), tr("Señales de humo"))
    if anio < 1840:
        return (tr("Río y azud"), tr("Canal de riego"), tr("Colector de aguas"), tr("Mensajeros"))
    if anio < 1990:
        return (tr("Embalse"), tr("Casa de máquinas"), tr("Alcantarilla de ladrillo"),
                tr("Telégrafo") if anio < 1890 else tr("Cabina y centralita manual"))
    if anio < 2100:
        return (tr("Embalse"), tr("Subestación eléctrica"), tr("Depuradora"), tr("Central de fibra óptica"))
    return (tr("Depósito de agua orbital"), tr("Reactor de fusión"), tr("Reciclaje de aguas"), tr("Enlace de datos óptico"))


def _planes(e, k, nombre, crear):
    if c := IE.contrato(e, k):
        yield Opcion(tr("Plan de {nombre}. Turnos restantes, {n}.").format(nombre=nombre, n=c["restan"]),
                     ayuda=tr("Caduca sin cobro automático. El contrato solo sirve en esta época."))
        if k != IE.NUBE and CU.mantenimiento(e.p) and not c["visita"] and CU.salud(e.p, k, e.anio) < 100:
            yield crear(tr("Solicitar visita para {nombre}").format(nombre=nombre),
                        lambda: IE.reparar(e, k, visita=True), tr("Incluye una reparación inmediata por contrato."))
    elif (importe := IE.precio(e, k)) is not None:
        ayuda = (tr("Guarda un informe de los cuatro puntos. Necesitas energía y conexión para escribir y leer.")
                 if k == IE.NUBE else tr("Durante treinta turnos locales tienes una reserva para cortes temporales y una reparación inmediata."))
        yield crear(tr("Contratar {nombre}, {importe}").format(nombre=nombre, importe=euros(importe)),
                    lambda: IE.contratar(e, k, importe), ayuda)


def _archivo(e, crear):
    if IE.tarifa(e, IE.NUBE) is None:
        return
    if not IE.conexion(e):
        yield Opcion(tr("Archivo sin conexión"), ayuda=tr("Restablece la energía y el enlace de datos de esta época."))
        return
    yield from _planes(e, IE.NUBE, tr("Nube de la expedición"), crear)
    ayuda = tr("Guarda el estado de los cuatro puntos en orden. Sustituye el informe anterior.")
    if IE.contrato(e, IE.NUBE):
        yield crear(tr("Archivar informe de la red"), lambda: IE.archivar(e), ayuda)
    if informe := IE._cuenta(e).get("informe"):
        estados = ", ".join(tr("{n} %").format(n=n) for n in informe["estado"])
        yield Opcion(tr("Informe del turno {n}. {estado}.").format(n=informe["turno"], estado=estados), ayuda=ayuda)


def _mantenimiento(e, crear, nombres):
    p = e.p
    for k, nombre in zip(IE.PUNTOS, nombres):
        salud = CU.salud(p, k, e.anio)
        estado = tr("En servicio") if IE.disponible(e, k) else tr("Fuera de servicio")
        yield Opcion(tr("{nombre}. Estado, {n} %. {estado}.").format(nombre=nombre, n=salud, estado=estado),
                     ayuda=tr("Una avería completa interrumpe el recorrido. Un plan cubre los cortes temporales."))
        if CU.mantenimiento(p) and salud < 100:
            def restaurar(k=k):
                if not CU.mantenimiento(p) or CU.salud(p, k, e.anio) == 100:
                    return ""
                mensaje = IE.reparar(e, k)
                return " ".join(filter(None, (mensaje, FL.paso(e, restaurado=k)))) if mensaje else ""
            yield crear(tr("Restaurar {nombre} a mano").format(nombre=nombre), restaurar,
                        tr("Dedica un turno de este capítulo a despejar o reparar el punto sin pagar."))
        yield from _planes(e, k, nombre, crear)
    yield from _archivo(e, crear)
    if not CU.mantenimiento(p):
        return
    d = CU._leer(p, e.anio)
    if not d.get("propiedad"):
        precio = CU.regla(p, "precio_mapa", 150000)
        yield crear(tr("Adquirir la infraestructura del capítulo, {precio}").format(precio=euros(precio)),
                    lambda: IE.comprar(e, precio), tr("Adquieres solo las instalaciones de esta época. Puedes activar la protección local en los trucos de este menú."))
    elif not p.trucos_motivo():
        texto = tr("Truco. Proteger este capítulo") if not d.get("blindaje") else tr("Truco. Quitar la protección del capítulo")
        yield crear(texto, lambda: IE.blindaje(e), tr("Repara las instalaciones de este capítulo e impide que se dañen. Las alertas continúan."))


def opciones(p, anio, vigente):
    if espiritu_estado.observador(p):
        return []
    campo = trabajo_campo.opciones(p, anio, vigente) + festival.opciones(p, anio, vigente)
    campo += cartelera_artes.opciones(p, anio, vigente)
    if not ER.disponible(p):
        return carreras_epocas.opciones(p, anio, vigente) + campo
    j, mundo = p.j, p.mundo
    titulo = tr("Servicios de la época, {anio}").format(anio=anio)
    ayuda = tr("Recorre los cuatro puntos con Intro. El último entrega el informe y recupera agua de riego una vez al día.")
    etapas = recorrido(anio)

    def abrir():
        if (not vigente() or p.j is not j or p.mundo is not mundo or not ER.disponible(p) or not ecologia_local._permiso(p)
                or p.app.partida is not p or not p.app.pila or entrada not in getattr(p.app.pila[-1], "opciones", ())):
            return
        origen = p.app.pila[-1]
        local = zona(p, anio)
        e = ecologia_local.Paraje(p, anio)

        def preparada():
            return (p.app.pila[-2:] == [origen, menu] and vigente() and IE._local(e) and zona(p, anio) is local)

        def crear(nombre, accion, ayuda_):
            def ejecutar():
                if not preparada() or opcion not in menu.opciones:
                    return
                texto = accion()
                if preparada():
                    menu.refrescar(False)
                    if texto:
                        p.decir(texto, True)
            opcion = Opcion(nombre, ejecutar, ayuda=ayuda_)
            return opcion

        def avanzar(i):
            if local.get("dia") == p.dia or local.get("paso", 0) != i:
                return ""
            if not IE.disponible(e, IE.PUNTOS[i]):
                return tr("Punto cerrado. Restablece el servicio o repara la instalación antes de avanzar.")
            if i == 3:
                local.update(dia=p.dia, paso=0)
                p.j.agua_campo.dotacion = p.sis.agua_campo.dotacion() + 50
                txt = tr("Informe entregado. Recuperas 50 metros cúbicos para el riego.")
            else:
                local["paso"] = i + 1
                txt = tr("Revisión completada. Ahora, {sitio}.").format(sitio=etapas[i + 1])
            return " ".join(filter(None, (txt, FL.paso(e))))

        def esperar():
            aviso = FL.paso(e)
            return " ".join(filter(None, (tr("Turno local {n}.").format(n=IE._cuenta(e)["turno"]), aviso or FL.aviso(e))))

        def filas():
            if local.get("dia") == p.dia:
                yield Opcion(tr("Servicio completado hoy"), ayuda=ayuda)
            else:
                i = local.get("paso", 0)
                yield crear(tr("Punto {n} de cuatro. {sitio}").format(n=i + 1, sitio=etapas[i]), lambda: avanzar(i), ayuda)
            yield crear(tr("Esperar un turno local"), esperar, tr("Avanza solo esta época. El día y la hora de la calle no cambian."))
            if FL._activo(e):
                yield FL.opcion(e, lambda: vigente() and menu in p.app.pila and origen in p.app.pila)
            yield from alumbrado.opcion(p, lambda: vigente() and menu in p.app.pila and origen in p.app.pila, e)
            yield from _mantenimiento(e, crear, etapas)

        menu = Menu(p.app, titulo, filas)
        p.app.abrir(menu)

    entrada = Opcion(titulo, abrir, ayuda=ayuda)
    return ([entrada]
            + ecologia_local.opciones_epoca(p, anio, vigente)
            + menus_fauna.opciones(p, anio, vigente)
            + recursos_mineros.opciones_epoca(p, anio, vigente)
            + menus_industrias.opciones_epoca(p, anio, vigente)
            + materiales_epocas.opciones(p, anio, vigente)
            + carreras_epocas.opciones(p, anio, vigente) + campo)
