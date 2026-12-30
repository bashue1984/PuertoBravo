"""Obras locales de viajes por turnos. No mueven el reloj ni el GPS de la calle."""
from . import estado_redes as ER, espiritu_estado, ecologia_local, recursos_mineros, menus_industrias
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
    return (tr("Depósito orbital"), tr("Reactor de fusión"), tr("Reciclaje de aguas"), tr("Enlace de datos óptico"))


def opciones(p, anio, vigente):
    if not ER.disponible(p) or espiritu_estado.observador(p):
        return []
    j = p.j
    titulo = tr("Servicios de la época, {anio}").format(anio=anio)
    ayuda = tr("Recorre los cuatro puntos con Intro. El último entrega el informe y recupera agua de riego una vez al día.")
    etapas = recorrido(anio)

    def abrir():
        if not vigente() or p.j is not j or not ER.disponible(p) or espiritu_estado.observador(p):
            return
        origen = p.app.pila[-1]
        zona = ER.cuenta(p).setdefault("historicas", {}).setdefault(str(anio), {})

        def preparada():
            return (p.app.partida is p and p.j is j and origen in p.app.pila and not p.transicion
                    and p.app.pila[-1] is menu and j.salud > 0 and ER.disponible(p) and not espiritu_estado.observador(p))

        def avanzar(i):
            if not preparada() or zona.get("dia") == p.dia or zona.get("paso", 0) != i:
                return
            if i == 3:
                zona.update(dia=p.dia, paso=0)
                p.j.agua_campo.dotacion = p.sis.agua_campo.dotacion() + 50
                txt = tr("Informe entregado. Recuperas 50 metros cúbicos para el riego.")
            else:
                zona["paso"] = i + 1
                txt = tr("Revisión completada. Ahora, {sitio}.").format(sitio=etapas[i + 1])
            menu.refrescar(False)
            p.decir(txt, True)

        def filas():
            if zona.get("dia") == p.dia:
                return [Opcion(tr("Servicio completado hoy"), ayuda=ayuda)]
            i = zona.get("paso", 0)
            return [Opcion(tr("Punto {n} de cuatro. {sitio}").format(n=i + 1, sitio=etapas[i]),
                           lambda: avanzar(i), ayuda=ayuda)]

        menu = Menu(p.app, titulo, filas)
        p.app.abrir(menu)

    return ([Opcion(titulo, abrir, ayuda=ayuda)]
            + ecologia_local.opciones_epoca(p, anio, vigente)
            + recursos_mineros.opciones_epoca(p, anio, vigente)
            + menus_industrias.opciones_epoca(p, anio, vigente))
