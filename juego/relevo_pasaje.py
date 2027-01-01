"""Personal a bordo y entrega de un servicio público al llegar a su destino."""
from types import SimpleNamespace

from . import nucleo_estado as NE, seleccion_robo, vehicle_conversion, vehiculo_nucleo
from .i18n import tr
from .menus import Menu, Opcion


def _presente(s, q):
    return (q is not None and q in s.gente and not q.muerto and q.salud > 0
            and not getattr(q, "desaparecido", False) and q is not s.control.host)


def _puesto(s, q):
    if q is not s.conductor:
        return q.nombre
    rol = (tr("Piloto") if s.tipo in ("avion", "carga") else
           tr("Capitán") if s.tipo in ("crucero", "barco", "ferry") else tr("Conductor"))
    return rol if rol == q.nombre else tr("{rol}, {nombre}").format(rol=rol, nombre=q.nombre)


def _personas(s, padre):
    app = s.app
    def acercarse(q):
        if not app.pila or app.pila[-1] is not lista or not _presente(s, q):
            return
        app.cerrar(lista)
        if app.pila[-1] is not padre:
            return
        app.cerrar(padre)
        if app.pila[-1] is not s or not s.control_valido() or not _presente(s, q):
            return
        s.elegir_punto(None)
        if s.tipo != "asiento":
            s.sentado = False
            s.xy = s.mundo.plano.punto_libre(*s.posiciones[q])
        with s.contexto():
            seleccion_robo.anotar(s.p, q, "tab")
        app.decir(_puesto(s, q) + ". " + tr("Pulsa J para conversar."), True)

    gente = sorted((q for q in s.gente if _presente(s, q)), key=lambda q: q is not s.conductor)
    if not gente:
        return app.decir(tr("No queda nadie de servicio."), True)
    lista = Menu(app, tr("Personas a bordo"), [
        Opcion(_puesto(s, q), lambda q=q: acercarse(q), ayuda=tr("Acércate a esta persona y pulsa J para hablar.")) for q in gente])
    app.abrir(lista)


def _modelo(s):
    if not hasattr(s.viaje, "salir_teletransporte"):
        return None
    ids = {"autobus": ("autobus",), "tranvia": ("ferro_tranvia",), "tren": ("ferro_regional",),
           "avion": ("avion_pasajeros", "fl_nacar")}
    return next((i for i in ids.get(s.tipo, ()) if i in s.p.modelos), None)


def _entregar(s, padre, modelo):
    p, app, viaje, q = s.p, s.app, s.viaje, s.conductor
    if not app.pila or app.pila[-1] is not padre:
        return
    app.cerrar(padre)
    def vigente():
        return (app.partida is p and app.pila[-2:] == [viaje, s] and not viaje.hecho and not s.terminada
                and s.control_valido() and s.control.host is None and NE.local(p) and not p.transicion
                and not p.j.veh and not p.jus_preso() and not q.hostil and _presente(s, q)
                and q is s.conductor and modelo == _modelo(s))

    if not vigente():
        return app.decir(tr("Esa plaza ya no está disponible."), True)
    j, nombre = p.j, p.modelos[modelo]["nombre"]
    ficha = NE.ficha(p, q)

    def recibir(regalo, coste=0):
        if not vigente() or j is not p.j or NE.ficha(p, q) is not ficha:
            return
        if coste and j.dinero < coste:
            return app.decir(tr("No llevas suficiente dinero encima."), True)
        # Dejar que el billete resuelva el destino y los efectos de la misión
        # antes de crear una sola unidad real en el mapa de llegada.
        app.cerrar(s)
        if app.pila[-1] is not viaje or viaje.hecho:
            return
        if hasattr(viaje, "paradas"):
            viaje.pasadas += 1
            viaje._fin(viaje.paradas[viaje.i])
        else:
            viaje._fin()
        if (app.partida is not p or not app.pila or app.pila[-1] is not p or p.j is not j
                or p.transicion or j.veh or p.jus_preso() or not NE.local(p) or j.dinero < coste):
            return app.decir(tr("Esa plaza ya no está disponible."), True)
        v = p.crear_vehiculo(modelo, *p.pos(), 0, None)
        v.cerrado = False
        v.propio = regalo
        if regalo or vehiculo_nucleo.prestar(p, v, ficha):
            p._subir(v, False)
        if j.veh is not v:
            p.quitar_vehiculo(v)
            return app.decir(tr("Esa plaza ya no está disponible."), True)
        if regalo:
            p.hacer_mio(v, callar=True)
        if coste:
            j.dinero -= coste
            p.son("caja", cat="interfaz")

    if ficha:
        return vehiculo_nucleo.acordar(p, q, nombre, vigente, recibir)
    precio = vehicle_conversion.quote(p, SimpleNamespace(modelo=p.modelos[modelo]))
    def comprar():
        if app.pila and app.pila[-1] is menu:
            app.cerrar(menu)
            recibir(True, precio)
    menu = Menu(app, nombre, [
        Opcion(tr("Comprar al llegar por {euros} euros").format(euros=precio), comprar,
               ayuda=tr("Termina el viaje y recibes el vehículo en propiedad en la parada de destino.")),
        Opcion(tr("Volver"), lambda: app.cerrar(menu))])
    app.abrir(menu)


def opciones(s, obtener_menu):
    filas = []
    if any(_presente(s, q) for q in s.gente):
        filas.append(Opcion(tr("Personas a bordo"), lambda: _personas(s, obtener_menu()),
                            ayuda=tr("El personal de conducción aparece primero. Elige una persona y pulsa J.")))
    modelo = _modelo(s)
    if (modelo and _presente(s, s.conductor) and not s.conductor.hostil and NE.local(s.p)
            and s.control.host is None):
        filas.append(Opcion(tr("Conducir al llegar"), lambda: _entregar(s, obtener_menu(), modelo),
                            ayuda=tr("Compra el vehículo al llegar. Un conductor del núcleo puede prestártelo o regalártelo.")))
    return filas
