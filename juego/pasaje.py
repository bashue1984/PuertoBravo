"""Elección explícita de plaza. Sólo F ofrece el menú, nunca una subida de misión."""
from . import sanitarios_vehiculos as SV, vehiculo_nucleo
from .i18n import tr
from .entidades import Persona, Vehiculo
from .menus import Menu, Opcion, ampliar_menu
from .partida_local import local


def habilitado(p):
    return (p is not None and local(p) and p.cfg.v.get("interiores_transporte", True)
            and not p.transicion and getattr(p, "_combate_interior", None) is None)


def ocupantes(v):
    return list(dict.fromkeys(q for q in [getattr(v, "conductor", None), *getattr(v, "pasajeros", ())]
                              if isinstance(q, Persona) and not getattr(q, "desaparecido", False)))


def perfil(p, v):
    m = getattr(v, "_truco_modelo", None) or v.modelo
    if isinstance(m, str):
        m = p.modelos.get(m, v.modelo)
    ident = m.get("familia_local") or m.get("id")
    if m.get("ferroviario") or m.get("tipo") in ("tren", "tranvia", "mercancias"):
        return "tranvia" if m.get("tipo") == "tranvia" else "tren"
    if ident in ("yate", "fl_ria", "crucero", "fl_titanic", "fl_olympic"):
        return "crucero"
    if ident in ("caravana", "autocaravana"):
        return "caravana"
    if ident in ("autobus", "autocar", "fl_noria") or m.get("trabajo") == "autobus":
        return "autobus"
    if m.get("vuelo_viajero") and SV.fijo(m):
        return "avion"
    if ident in ("fl_nacar", "avion_pasajeros", "lanzadera_horizonte", "fl_concorde", "fl_comet"):
        return "avion"
    if SV.fijo(m):
        return "carga" if m.get("vuela") else "barco"
    if (m.get("plazas") == 1 or m.get("tipo") in ("bicicleta", "monopatin")
            or ident in ("bicicleta", "patinete", "moto_agua_individual")):
        return None
    return "asiento"


def _menu(p, nombre, vigente, conducir, subir):
    app, mundo, j = p.app, p.mundo, p.j

    def hacer(accion):
        if not app.pila or app.pila[-1] is not m:
            return
        app.cerrar(m)
        if (app.partida is p and p.mundo is mundo and p.j is j and j.veh is None
                and habilitado(p) and vigente()):
            return accion()
        app.decir(tr("Esa plaza ya no está disponible."), True)

    filas = [
        Opcion(tr("Conducir"), lambda: hacer(conducir),
               ayuda=tr("Toma los mandos. Se mantienen las reglas de acceso al vehículo."))]
    if subir:
        filas.append(Opcion(tr("Subir como pasajero"), lambda: hacer(subir),
                     ayuda=tr("Ocupa una plaza sin quitarle el puesto al conductor. F para salir.")))
    m = Menu(app, nombre, filas)
    app.abrir(m)
    return True


def elegir(p, v, conducir, *, remoto=False):
    if p.j.veh is not None or not habilitado(p):
        return False
    tipo = perfil(p, v)
    conductor = vehiculo_nucleo.conductor(p, v)
    if not tipo and not conductor:
        return False

    def vigente():
        return (v in p.vehiculos and not v.muerto and v.salud > 0
                and (p.truco("entrar_en_cualquiera") if remoto else v.dist(*p.pos()) <= 5.5 and not getattr(v, "volando", False)))

    def subir():
        if v.ardiendo >= 0 or p.sis.rutinas_vehiculos.rechazar(v):
            return p.decir(tr("Esa plaza ya no está disponible."), True)
        if v.cerrado and not (p._vehiculo_autorizado(v) or p.truco("entrar_en_cualquiera")):
            return p.decir(tr("La puerta está cerrada."), True)
        if remoto:
            p.trucos_usar()
        p.pas_puertas(v, asientos=["delante_der"])
        abrir(p, tipo, v.nombre, vehiculo=v)

    def mandos():
        if vehiculo_nucleo.conductor(p, v) is not conductor:
            return p.decir(tr("Esa plaza ya no está disponible."), True)
        if not vehiculo_nucleo.solicitar(p, v, vigente, remoto):
            conducir()

    return _menu(p, v.nombre, vigente, mandos, subir if tipo else None)


def ferrocarril(p, tipo, t, conducir):
    if not habilitado(p):
        return False
    tren = tipo == "tren"

    def vigente():
        return (t is p.tren and t["parado"] if tren else
                any(t is otro for otro in p.tranvias) and not t.get("a_bordo") and t["espera"] > 0)

    nombre = tr("Tren") if tren else tr("Tranvía")
    return vigente() and _menu(p, nombre, vigente, conducir, lambda: abrir(p, tipo, nombre, tren=t))


def aviso():
    return tr("F para recorrer el interior durante el viaje.")


def viaje(p, pantalla, tipo):
    if habilitado(p) and p.app.pila[-1] is pantalla and pantalla.permite_paseo:
        abrir(p, tipo, tr("A bordo"), viaje=pantalla)


def terminal(p, l, menu, *, ferry=False):
    if not (ferry or l.tipo in ("aeropuerto", "muelle", "embarcadero", "puerto")) or not habilitado(p):
        return

    def entrar():
        if p.app.pila[-1] is menu and l.mapa == p.mundo.id and p.lugares.get(l.id) is l and habilitado(p):
            abrir(p, "aeropuerto" if l.tipo == "aeropuerto" else "puerto", l.nombre, lugar=l)

    def visita(ident):
        if (p.app.pila[-1] is not menu or l.mapa != p.mundo.id or not habilitado(p)
                or p.lugares.get(l.id) is not l or getattr(p.mundo, "epoca", None)):
            return
        visitas = p.__dict__.setdefault("_visitas_historicas", {})
        clave = (l.mapa, l.id, ident)
        if clave not in visitas:
            visitas[clave] = Vehiculo(p.modelos[ident], l.x, l.y)
        v = visitas[clave]
        abrir(p, perfil(p, v), v.nombre, vehiculo=v)

    def opciones():
        filas = [Opcion(tr("Recorrer la terminal"), entrar,
                        ayuda=tr("Entra en las salas y usa los servicios. F vuelve al menú de la terminal."))]
        if not getattr(p.mundo, "epoca", None):
            ids = ("fl_concorde", "fl_comet") if l.tipo == "aeropuerto" else ("fl_titanic", "fl_olympic")
            for ident in ids:
                m = p.modelos.get(ident)
                if m and m.get("familia_local") == ident:
                    filas.append(Opcion(tr("Visitar {nombre}").format(nombre=m["nombre"]),
                                        lambda k=ident: visita(k), ayuda=tr("Visita el interior sin comprar el vehículo.")))
        return filas

    ampliar_menu(menu, "terminal_transporte", opciones)


def opciones_mando(p, menu=None):
    v = p.j.veh
    if v is None or not habilitado(p):
        return []
    tipo = perfil(p, v)
    opciones = escenas().encuentros_viaje.opciones(p, ocupantes(v), v, conduciendo=not p.chofer_conduce())
    if tipo and menu:
        opciones += escenas().embarque_pasaje.opciones(p, v, menu)
    if tipo in (None, "asiento"):
        return opciones

    def entrar():
        if p.j.veh is v and not v.muerto and habilitado(p):
            abrir(p, tipo, v.nombre, vehiculo=v, mando=True)

    return opciones + [Opcion(tr("Recorrer el interior"), entrar,
                   ayuda=tr("Deja los mandos bajo vigilancia. F te devuelve a tu puesto."))]


def escenas():
    from . import cubiertas
    return cubiertas


def abrir(p, tipo, nombre, **kw):
    s = escenas().Cubierta(p, tipo, nombre, **kw)
    p._combate_interior = s
    p.app.abrir(s)
    return s
