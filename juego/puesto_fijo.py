"""Asiento fijo de la base. La sesión ocupa una plaza, sin fabricar un vehículo ni un objeto."""
from . import espiritu_estado, posesion_estado, movimiento_modos
from .i18n import tr
from .menus import Opcion


def _ubicacion(p):
    if (not getattr(p.j, "territorios", None) or p.j.veh or p.j.salud <= 0 or p.transicion or p.nadando
            or p.caida or getattr(p, "interior", None) or getattr(p, "forzando", None)
            or getattr(p, "pasajero", None) is not None or movimiento_modos.modo(p) != "pie"
            or not espiritu_estado.local(p) or espiritu_estado.en_espiritu(p) or posesion_estado.activa(p)):
        return None
    sedes = p.sis.sedes
    for x in sedes.lista():
        if not x.get("militar"):
            continue
        lugar = x.get("lugar") or "sede_banda_" + str(x["uid"])
        l = p.lugares.get(lugar)
        if (l is not None and sedes._aqui(l) and sedes.sede_de_lugar(l) is x
                and (not x.get("lugar") or lugar in p.j.propiedades)):
            return x, l
    return None


def _persona(p, q, l):
    return (q in p.personas and not q.muerto and q.salud > 0 and not getattr(q, "veh", None)
            and not getattr(q, "incapacitado", False) and q.dist(l.x, l.y) <= 3.5)


def _ocupacion(p):
    turno = getattr(p, "_puesto_fijo", None)
    if turno is None:
        return None
    jugador, mapa, sede, lugar, ocupante, origen, hasta = turno
    estado = _ubicacion(p)
    if (p.j is jugador and p.mundo is mapa and estado and estado[0] is sede and estado[1] is lugar
            and ((ocupante is jugador and p.pos() == origen)
                 or (ocupante is not jugador and p.t < hasta and _persona(p, ocupante, lugar)))):
        return ocupante
    p._puesto_fijo = None
    return None


def sentado(p):
    return getattr(p, "_puesto_fijo", None) is not None and _ocupacion(p) is p.j


def nombre(p, x):
    ficha = p.datos.get("coleccion_frente", {}).get(x.get("exposicion_frente"))
    return ficha[0] if ficha and ficha[1] == "fijo" else tr("Torreta de la base")


def salir(p):
    if not sentado(p):
        return False
    p._puesto_fijo = None
    p._paso_manual_credito = None
    p._turno_asiento = p.t + 1.0
    p.decir(tr("Te levantas. El asiento queda libre para cualquiera."), True)
    return True


def entrar(p):
    if movimiento_modos.controlador(p) is not p:
        return False
    estado = _ubicacion(p)
    if not estado:
        return False
    x, l = estado
    ocupante = _ocupacion(p)
    if ocupante is p.j:
        return salir(p)
    if ocupante is not None:
        p.decir(tr("{nombre} ocupa el asiento.").format(nombre=ocupante.nombre), True)
        return True
    p.parar_paseo()
    p._paso_manual_credito = None
    p._puesto_fijo = (p.j, p.mundo, x, l, p.j, p.pos(), None)
    p.decir(tr("{nombre}. Estás en el asiento fijo. F para levantarte.").format(nombre=nombre(p, x)), True)
    return True


def actualizar(p):
    """Los turnos son breves y se anulan si alguien se aleja. No hay reserva por la recogida automática."""
    if movimiento_modos.controlador(p) is not p or _ocupacion(p) is not None or p.t < getattr(p, "_turno_asiento", 0):
        return
    estado = _ubicacion(p)
    if not estado:
        return
    x, l = estado
    candidatos = [q for q in p.personas if _persona(p, q, l)]
    if candidatos:
        q = min(candidatos, key=lambda q: q.dist(l.x, l.y))
        p._puesto_fijo = (p.j, p.mundo, x, l, q, None, p.t + 8.)
        p._turno_asiento = p.t + 14.


def opcion(p, x, menu, vigente):
    def texto():
        q = _ocupacion(p)
        if q is p.j:
            return tr("Levantarte de la torreta")
        if q:
            return tr("{nombre} ocupa el asiento.").format(nombre=q.nombre)
        return tr("Tomar asiento. {nombre}").format(nombre=nombre(p, x))

    def elegir():
        m = menu()
        if not p.app.pila or p.app.pila[-1] is not m or not vigente():
            return
        ubicacion = _ubicacion(p)
        if not ubicacion or ubicacion[0] is not x:
            return
        p.app.cerrar(m)
        if vigente():
            entrar(p)

    return Opcion(texto, elegir, ayuda=tr("A pie, F toma el asiento libre si no hay un vehículo al lado. F otra vez para levantarte."))