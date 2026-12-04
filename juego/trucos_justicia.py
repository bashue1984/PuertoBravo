"""Visitas a los recintos de justicia ya existentes, sin inventar una condena."""
from . import justicia, sistemas
from .i18n import tr
from .menus import Menu, Opcion


def es_suyo(l):
    return l.tipo == "comisaria" or l.id == justicia.PRISION or any(z["lugar"] == l.id for z in justicia.JUZGADOS)


def abrir(p, l):
    if (not es_suyo(l) or not p.truco("explorar_recintos_justicia")
            or getattr(p, "_tr_visita_servicios", False) or p.jus_preso()):
        return False
    if p.j.veh is not None and not p.truco_en_vehiculo_al_sitio():
        p.decir(tr("Bájate del vehículo con F para recorrer este recinto."), True)
        return True

    def recorrer():
        if not p.truco("explorar_recintos_justicia"):
            return
        p.entrar_bajo_techo(l)
        p.entrar_interior(l)
        pantalla = sistemas.Local(p, l)
        salas = list(sistemas.salas_de(l) or [sistemas._PUERTA])
        if l.id == justicia.PRISION:
            salas = [sistemas._PUERTA,
                     (tr("la galería de celdas"), tr("Puertas metálicas, una detrás de otra."), "mirar"),
                     (tr("la celda"), tr("Una celda de la galería. Estás de visita, no cumpliendo una condena."), "mirar"),
                     (tr("el patio"), justicia.AJ.frase("frases_patio"), "mirar"),
                     (tr("el comedor"), tr("El comedor de la prisión."), "mirar"),
                     (tr("el taller"), tr("El taller de la prisión."), "mirar"),
                     (tr("el locutorio"), tr("El locutorio de las visitas."), "mirar")]
        elif l.tipo == "comisaria":
            salas.append((tr("el calabozo"), tr("Un banco de cemento y una manta. La visita no crea una detención."), "mirar"))
        else:
            salas += [(tr("el pasillo de detenidos"), tr("El pasillo donde los detenidos esperan a que digan su nombre."), "mirar"),
                      (tr("la sala del juicio"), tr("La sala del juzgado. La visita no inicia ni resuelve un juicio."), "mirar")]
        pantalla.habitaciones = salas
        p.truco_hecho(tr("Recorres el recinto sin cambiar tu situación judicial."))
        p.app.abrir(pantalla)

    def servicios():
        from . import menus_juego
        p.app.cerrar(menu)
        p._tr_visita_servicios = True
        try:
            menus_juego.lugar(p, l)
        finally:
            p._tr_visita_servicios = False

    menu = Menu(p.app, l.nombre, [
        Opcion(tr("Recorrer el recinto de justicia"), recorrer,
               ayuda=tr("Las flechas recorren sus salas. Intro describe cada una y Escape vuelve. No hay detención, condena ni recompensa por la visita.")),
        Opcion(tr("Servicios habituales del lugar"), servicios,
               ayuda=tr("Abre las opciones normales, con sus condiciones y consecuencias habituales.")),
        Opcion(tr("Salir"), lambda: p.app.cerrar(menu))], al_cerrar=lambda: p.salir_interior(silencio=True))
    p.app.abrir(menu)
    return True
