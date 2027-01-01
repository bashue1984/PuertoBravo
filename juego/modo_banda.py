"""Dirección de los territorios en partidas locales. Los vínculos personales no dependen del mando."""
from . import nucleo_estado as NE
from .i18n import tr
from .menus import Menu, Opcion


def nucleo(p):
    d = getattr(getattr(getattr(p, "j", None), "comunidad", None), "nucleo", None)
    return isinstance(d, dict) and d.get("modo_banda") == "nucleo" and NE.local(p)


def esencial(p, f):
    return bool(isinstance(f, dict) and f.get("nucleo_persona") and NE.banda(p, f))


def elegir(p, modo):
    if modo not in ("regular", "nucleo") or not NE.local(p) or p.transicion:
        return False
    p.sis.nucleo.estado()["modo_banda"] = modo
    return True


def motivo(p):
    if nucleo(p):
        return tr("Dirige el núcleo leal. Invita a esta persona al núcleo o cambia a la banda normal.")
    return ""


def resumen(p):
    return tr("Tu banda. Núcleo leal. {n} miembros, sin límite.").format(n=len(NE.miembros(p)))


def ayuda():
    return tr("El núcleo no cobra sueldo ni pierde lealtad. Las bases que ocupes serán del núcleo. Los edificios siguen necesitando mantenimiento.")


def selector(p, padre, reabrir=None):
    if not NE.local(p):
        return []
    app, j = p.app, p.j

    def activo():
        return j is p.j and NE.local(p) and not p.transicion and app.pila and app.pila[-1] is padre()

    def titulo():
        return tr("Quién dirige los barrios. {modo}").format(modo=tr("Núcleo leal") if nucleo(p) else tr("Banda normal"))

    def abrir():
        if not activo():
            return

        def poner(modo):
            if not app.pila or app.pila[-1] is not eleccion:
                return
            app.cerrar(eleccion)
            if not activo() or not elegir(p, modo):
                return
            if reabrir:
                app.cerrar(padre())
                reabrir()
            else:
                padre().refrescar(False)
            app.decir(titulo(), True)

        eleccion = Menu(app, titulo, [
            Opcion(tr("Banda normal"), lambda: poner("regular"), ayuda=tr("Se aplican los sueldos, los cupos y las reglas de lealtad de la banda normal.")),
            Opcion(tr("Núcleo leal"), lambda: poner("nucleo"), ayuda=ayuda()),
            Opcion(tr("Volver"), lambda: app.cerrar(eleccion))],
            intro=tr("Al cambiar de mando se conserva la plantilla. La banda normal queda en pausa mientras dirige el núcleo. Las bases conservan su dueño."))
        app.abrir(eleccion)

    return [Opcion(titulo, abrir, ayuda=ayuda())]


def gestion(p, reabrir, sedes, caja):
    app, j = p.app, p.j

    def permite():
        return bool(j is p.j and nucleo(p) and not p.transicion and app.pila and app.pila[-1] is menu)

    def opciones():
        if not nucleo(p) or p.j is not j:
            return [Opcion(tr("Volver"), lambda: app.cerrar(menu))]
        lista = selector(p, lambda: menu, reabrir)
        lista.append(Opcion(tr("Núcleo leal"), lambda: permite() and p.sis.nucleo.menu(incluir_mando=False), ayuda=ayuda()))
        if p.bp_activa():
            lista.append(Opcion(tr("La sede de la banda"), lambda: permite() and sedes(), ayuda=ayuda()))
            lista.append(Opcion(tr("La caja de la banda: {n} euros").format(n=p.bp()["caja"]),
                                lambda: permite() and caja(), ayuda=ayuda()))
        for sede in p.sis.sedes.lista():
            if not sede.get("nucleo_leal"):
                continue
            texto = p.sis.sedes.nombre_sede(sede)
            mapa = p.mapas.get(sede.get("mapa"))
            if mapa:
                texto += ". " + mapa.nombre
            barrio = p.sis.sedes.nombre_barrio(sede)
            if barrio:
                texto += ". " + barrio
            lista.append(Opcion(texto, ayuda=ayuda()))
        lista.append(Opcion(tr("Volver"), lambda: app.cerrar(menu)))
        return lista

    menu = Menu(app, lambda: resumen(p), opciones)
    menu._es_banda = True
    app.abrir(menu)
