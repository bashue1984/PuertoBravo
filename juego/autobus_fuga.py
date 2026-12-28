"""Un viaje al Barrio Viejo por fuga, disponible también desde el móvil."""
from . import epocas, espiritu_estado, estado_infancia, movilidad_personal, pantallas, posesion_estado
from .i18n import tr
from .menus import Menu, Opcion


def _fuga(p):
    d = p.j.justicia
    if (isinstance(d, dict) and d.get("fugado") and not d.get("preso")
            and d.get("autobus_fuga") != "usado" and espiritu_estado.local(p)):
        return d["fugado"]


def _destino(p, fuga):
    bar = p.lugares.get("bar_gaviota")
    if (fuga and _fuga(p) is fuga and not estado_infancia.en_curso(p) and not p.transicion
            and not p.interior and not getattr(p, "_combate_interior", None)
            and p.j.salud > 0 and not p.j.veh and not p.caida and not p.nadando
            and not movilidad_personal.activo(p) and not espiritu_estado.en_espiritu(p)
            and not posesion_estado.activa(p) and p.mundo.tipo not in ("mar", "recinto", "interior")
            and epocas.de_aqui(p, bar) and not epocas.motivo_destino(p, bar)):
        return bar


def ofrecer(p):
    """La primera vez que la calle recupera el control, incluso con el reloj detenido."""
    d = p.j.justicia
    if not isinstance(d, dict) or d.get("autobus_fuga") != "ofrecer" or not p.app.pila or p.app.pila[-1] is not p:
        return False
    fuga = _fuga(p)
    if not _destino(p, fuga):
        return False
    _preguntar(p, fuga)
    return True


def opciones_movil(p, movil, cerrar):
    fuga = _fuga(p)
    if not fuga:
        return []

    def llamar():
        if p.app.pila and p.app.pila[-1] is movil() and _destino(p, fuga):
            _preguntar(p, fuga, cerrar)
        else:
            p.decir(tr("Para tomar el autobús, llama a pie desde la calle en el presente."), True)

    return [Opcion(tr("Autobús a La Gaviota"), llamar,
                   ayuda=tr("Llama desde la calle para usar el viaje pendiente de la fuga. Puedes hacerlo otro día."))]


def _preguntar(p, fuga, cerrar=None):
    app = p.app
    p.j.justicia["autobus_fuga"] = "disponible"

    def llegar():
        bar = _destino(p, fuga)
        if not bar or not app.pila or app.pila[-1] is not p:
            return
        x, y = bar.x - 25, bar.y
        if p.mundo.id == bar.mapa:
            p.teletransportar(x, y)
        else:
            # Cambiar de localidad termina algunas persecuciones. Este autobús no da una amnistía.
            busqueda = p.j.estrellas, p.j.puntos_busqueda
            p.cambiar_mapa(bar.mapa, x, y)
            p.j.estrellas, p.j.puntos_busqueda = busqueda
        if p.mundo.id == bar.mapa:
            p.j.justicia["autobus_fuga"] = "usado"
            p.decir(tr("El autobús te deja en el Barrio Viejo. La Gaviota queda al este."), True)

    def subir():
        if not app.pila or app.pila[-1] is not menu or not _destino(p, fuga):
            return p.decir(tr("Ese destino no está disponible."), True)
        if cerrar is None:
            app.cerrar(menu)
        elif not cerrar():
            return
        bar = _destino(p, fuga)
        if app.pila and app.pila[-1] is p and bar:
            p.son("lugar_estacion", cat="interfaz")
            pantallas.viajar(app, 50., llegar, autobus=True, destino=bar.nombre)

    menu = Menu(app, tr("Autobús a La Gaviota"), [
        Opcion(tr("Subir al autobús"), subir, ayuda=tr("Viajas gratis al Barrio Viejo. La fuga y la búsqueda siguen vigentes.")),
        Opcion(tr("Quedarme aquí"), lambda: app.cerrar(menu),
               ayuda=tr("Escape también aplaza el viaje. Puedes pedirlo más tarde desde el móvil."))],
        intro=tr("Puedes ir ahora o pedir el autobús más tarde con M."))
    app.abrir(menu)
