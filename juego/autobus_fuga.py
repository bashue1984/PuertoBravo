"""Un viaje al Barrio Viejo por fuga, disponible también desde el móvil."""
from . import vehiculos_inventario, epocas, espiritu_estado, estado_infancia, movilidad_personal, pantallas, posesion_estado
from .i18n import tr
from .menus import Menu, Opcion


def _fuga(p):
    d = p.j.justicia
    if (not isinstance(d, dict) or d.get("preso") or d.get("autobus_fuga") == "usado"
            or not espiritu_estado.local(p)):
        return None
    # El expediente puede quedar cerrado antes de cobrar el viaje que ya se ofreció.
    if d.get("fugado"):
        return d["fugado"]
    if d.get("autobus_fuga") in ("disponible", "ofrecer"):
        return d


def viaje_conocido(p):
    d = p.j.justicia
    return bool(isinstance(d, dict) and espiritu_estado.local(p) and (d.get("fugado")
                or d.get("autobus_fuga") in ("ofrecer", "disponible", "usado")))


def _embarque(p):
    v = p.j.veh
    if v:
        return (getattr(v, "vehiculo_inventario", None) and p.es_mio(v) and vehiculos_inventario._puede(p, v)
                and getattr(v, "fase", "tierra") not in ("caida_libre", "sin_motor")
                and not (p.mision or p.trabajo or p.vuelo_trabajo or p.secuestro or p.guerra))
    if movilidad_personal.activo(p):
        return p._movilidad_personal["fase"] == "vuelo"
    return True


def _pase(p):
    d = p.j.justicia
    if isinstance(d, dict) and d.get("autobus_fuga") == "usado" and not d.get("preso") and espiritu_estado.local(p):
        return d


def _destino(p, fuga):
    bar = p.lugares.get("bar_gaviota")
    if (fuga and (_fuga(p) is fuga or _pase(p) is fuga) and not estado_infancia.en_curso(p) and not p.transicion
            and not p.interior and not getattr(p, "_combate_interior", None)
            and p.j.salud > 0 and _embarque(p) and not p.caida and not p.nadando
            and not espiritu_estado.en_espiritu(p)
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


def opciones_movil(p, movil, cerrar, *, invitaciones=False):
    fuga = _fuga(p) or (_pase(p) if invitaciones else None)
    if not fuga:
        return []

    def llamar():
        if p.app.pila and p.app.pila[-1] is movil() and _destino(p, fuga):
            _preguntar(p, fuga, cerrar)
        else:
            p.decir(tr("El autobús no puede recogerte ahora. Llama al aire libre en el presente, a pie, en vuelo personal estable o desde un vehículo de inventario que puedas guardar."), True)

    return [Opcion(tr("Autobús a La Gaviota"), llamar,
                   ayuda=tr("Puedes pedir este viaje gratis después de la fuga, incluso otro día. Al subir, terminas el vuelo personal o guardas tu vehículo de inventario. Si no puedes guardarlo, baja antes de llamar."))]


def _preguntar(p, fuga, cerrar=None):
    app = p.app
    if _pase(p) is not fuga:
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

    jugador, mundo, vehiculo = p.j, p.mundo, p.j.veh
    vuelo = p._movilidad_personal if movilidad_personal.activo(p) else None

    def subir():
        if (not app.pila or app.pila[-1] is not menu or not _destino(p, fuga)
                or p.j is not jugador or p.mundo is not mundo or p.j.veh is not vehiculo
                or vuelo is not (p._movilidad_personal if movilidad_personal.activo(p) else None)):
            return p.decir(tr("Ese destino no está disponible."), True)
        if cerrar is None:
            app.cerrar(menu)
        elif not cerrar():
            return
        bar = _destino(p, fuga)
        if app.pila and app.pila[-1] is p and bar:
            if vehiculo and not vehiculos_inventario._recoger(p, vehiculo):
                return p.decir(tr("Ese destino no está disponible."), True)
            if vuelo is not None:
                movilidad_personal._terminar(p)
            p.son("lugar_estacion", cat="interfaz")
            pantallas.viajar(app, 50., llegar, autobus=True, destino=bar.nombre)

    menu = Menu(app, tr("Autobús a La Gaviota"), [
        Opcion(tr("Subir al autobús"), subir, ayuda=tr("Viajas gratis al Barrio Viejo. La fuga y la búsqueda siguen vigentes.")),
        Opcion(tr("Quedarme aquí"), lambda: app.cerrar(menu),
               ayuda=tr("Escape también aplaza el viaje. Puedes pedirlo más tarde desde el móvil."))],
        intro=(tr("Al subir al autobús, tu vehículo vuelve al inventario.") if vehiculo else
               tr("Puedes ir ahora o pedir el autobús más tarde con M.")))
    app.abrir(menu)
