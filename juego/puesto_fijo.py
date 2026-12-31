"""Puestos compartidos en la calle. Cada ocupación pertenece al lugar, nunca al inventario."""
from . import traje_sigilo_estado as TS
from . import equipo_frente, espiritu_estado, posesion_estado, movimiento_modos, ediciones_frente, infancia_pertenencias
from .i18n import tr
from .menus import Opcion


PUBLICOS = {
    "puerto_campanas": "pdc_jardin",
    "villaseca": "vs_fuente",
    "san_lucero": "sl_fuente",
    "new_calder": "nc_parque",
}


def _a_pie(p):
    return (not p.j.veh and p.j.salud > 0 and not p.transicion and not p.nadando
            and not p.caida and not getattr(p, "interior", None) and not getattr(p, "forzando", None)
            and getattr(p, "pasajero", None) is None and movimiento_modos.modo(p) == "pie"
            and espiritu_estado.local(p) and not espiritu_estado.en_espiritu(p) and not posesion_estado.activa(p))


def _ubicacion(p):
    """Solo lugares visibles de este mapa. La puerta exterior sigue siendo un lugar, sin cambiar de dueño."""
    mundo = p.mundo
    publico = PUBLICOS.get(mundo.id)
    propias = getattr(p.j, "territorios", None) or getattr(getattr(p.j, "sedes", None), "lista", None)
    if not (publico or propias) or not _a_pie(p):
        return None
    px, py = p.pos()
    opciones = []

    def cerca(l, ficha):
        distancia = (px - l.x) ** 2 + (py - l.y) ** 2
        if distancia <= 49:
            opciones.append((distancia, ficha, l))

    if publico:
        l = mundo.lugares.get(publico)
        if (l is not None and l.mapa == mundo.id and p.lugares.get(publico) is l and l.tipo == "monumento"
                and (mundo.epoca == 1929 if mundo.id == "new_calder" else not mundo.epoca)):
            cerca(l, l.d)
    sedes = p.sis.sedes
    if propias and sedes.activo():
        for x in sedes.lista():
            lugar = x.get("lugar") or "sede_banda_" + str(x["uid"])
            l = mundo.lugares.get(lugar)
            if (l is not None and sedes._aqui(l) and sedes.sede_de_lugar(l) is x
                    and (not x.get("lugar") or lugar in p.j.propiedades)):
                cerca(l, x)
        for l in mundo.lugares.values():
            if l.tipo == "base_rival" and sedes._aqui(l):
                cerca(l, l.d)
    if opciones:
        return min(opciones, key=lambda item: item[0])[1:]
    return None


def aviso(p, l):
    if l.tipo not in ("sede_banda", "base_rival") and l.id != PUBLICOS.get(p.mundo.id) and not getattr(p.j, "territorios", None):
        return ""
    sitio = _ubicacion(p)
    if sitio and sitio[1] is l:
        return tr(" Hay un puesto fijo al aire libre. F para sentarte o levantarte.")
    return ""


def quieto(p):
    if sentado(p):
        return True
    return (ediciones_frente.portatil(p) and movimiento_modos.controlador(p) is p and _a_pie(p))


def conductor(p):
    j = p.j
    return (j.veh is not None and not j.veh.muerto and j.salud > 0 and not p.transicion
            and getattr(p, "pasajero", None) is None and movimiento_modos.controlador(p) is p
            and espiritu_estado.local(p) and not espiritu_estado.en_espiritu(p)
            and not posesion_estado.activa(p) and not infancia_pertenencias.menor(p))


def techo(p):
    turno = getattr(p, "_puesto_techo", None)
    if turno is None:
        return False
    if (turno[0] is p.j and turno[1] is p.j.veh and not turno[1].muerto and p.j.salud > 0
            and espiritu_estado.local(p) and not espiritu_estado.en_espiritu(p) and not posesion_estado.activa(p)):
        return True
    p._puesto_techo = None
    return False


def limpiar(p):
    p._puesto_techo = None
    p._puesto_fijo = None


def alternar_techo(p):
    if not conductor(p):
        return False
    if techo(p):
        p._puesto_techo = None
        p.decir(tr("Puesto del techo retirado. El vehículo vuelve a la normalidad."), True)
    else:
        p._puesto_techo = (p.j, p.j.veh)
        p.decir(estado(p), True)
    return True


def estado(p):
    if techo(p):
        return tr("Puesto temporal en el techo. Control para usarlo. {tecla} para retirarlo.").format(tecla=p.tecla_enfundar_txt())
    if sentado(p):
        if ediciones_frente.portatil(p):
            return tr("Puesto fijo y portátil juntos. Efecto doble.")
        return tr("Puesto fijo. Efecto normal.")
    return ""


def perfil(p):
    """Una acción de juego, sin dar objetos, duplicar recompensas ni tocar el catálogo."""
    if not (techo(p) or quieto(p)) or movimiento_modos.controlador(p) is not p:
        return None
    if (infancia_pertenencias.menor(p) or (p.mision and p.mision["def"].get("solo_punos"))
            or (p.j.veh is not None and not conductor(p))):
        return None
    modelo = (equipo_frente.perfil(p) if sentado(p) else None) or next((a for a in p.datos["armas"] if a.get("tipo") == "fuego" and a.get("automatica")
                   and not (a.get("truco") or a.get("especial") or a.get("opcion")) and a["id"] in p.orden_armas), None)
    if modelo is None:
        return None
    doble = sentado(p) and ediciones_frente.portatil(p)
    return dict(modelo, dano=modelo["dano"] * (2 if doble else 1))


def _persona(p, q, l):
    return (q in p.personas and not q.muerto and q.salud > 0 and not getattr(q, "veh", None)
            and not getattr(q, "incapacitado", False) and q.dist(l.x, l.y) <= 3.5)


def _ocupacion(p):
    turno = getattr(p, "_puesto_fijo", None)
    if turno is None:
        return None
    jugador, mapa, sede, lugar, ocupante, origen, hasta, militar = turno
    sitio = _ubicacion(p)
    if (p.j is jugador and p.mundo is mapa and sitio and sitio[0] is sede and sitio[1] is lugar
            and bool(sede.get("militar")) == militar
            and ((ocupante is jugador and p.pos() == origen)
                 or (ocupante is not jugador and p.t < hasta and _persona(p, ocupante, lugar)))):
        return ocupante
    p._puesto_fijo = None
    return None


def sentado(p):
    return getattr(p, "_puesto_fijo", None) is not None and _ocupacion(p) is p.j


def nombre(p, x):
    if equipo_frente.puesto(p):
        return equipo_frente.nombre(equipo_frente.FS.VEHICULOS[equipo_frente.puesto(p)][0])
    if x.get("tipo") == "monumento":
        return tr("Puesto público")
    if not x.get("militar"):
        return tr("Puesto exterior de la banda")
    ficha = p.datos.get("coleccion_frente", {}).get(x.get("exposicion_frente"))
    return ficha[0] if ficha and ficha[1] == "fijo" else tr("Torreta de la base")


def salir(p):
    if not sentado(p):
        return False
    p._puesto_fijo = None
    p._paso_manual_credito = None
    p._turno_asiento = p.t + 1.0
    t = tr("Te levantas. El asiento queda libre para cualquiera.")
    if ediciones_frente.portatil(p):
        t += " " + ediciones_frente.aviso(p)
    p.decir(t, True)
    return True


def _ocupado(p, q):
    return tr("{nombre} ocupa el asiento.").format(nombre=tr("Alguien") if TS.activo(p, q) else q.nombre)


def entrar(p):
    if movimiento_modos.controlador(p) is not p:
        return False
    sitio = _ubicacion(p)
    if not sitio:
        return False
    x, l = sitio
    ocupante = _ocupacion(p)
    if ocupante is p.j:
        return salir(p)
    if ocupante is not None:
        p.decir(_ocupado(p, ocupante), True)
        return True
    p.parar_paseo()
    p._paso_manual_credito = None
    p._puesto_fijo = (p.j, p.mundo, x, l, p.j, p.pos(), None, bool(x.get("militar")))
    if equipo_frente.puesto(p) == "portaaviones":
        equipo_frente.abastecer(p)
    t = tr("{nombre}. Estás en el asiento fijo. F para levantarte.").format(nombre=nombre(p, x))
    p.decir(t + " " + estado(p) if ediciones_frente.portatil(p) else t, True)
    return True


def actualizar(p):
    """Los turnos son breves y se anulan si alguien se aleja. No hay reserva por la recogida automática."""
    if movimiento_modos.controlador(p) is not p or _ocupacion(p) is not None or p.t < getattr(p, "_turno_asiento", 0):
        return
    sitio = _ubicacion(p)
    if not sitio:
        return
    x, l = sitio
    candidatos = [q for q in p.personas if _persona(p, q, l)]
    if candidatos:
        q = min(candidatos, key=lambda q: q.dist(l.x, l.y))
        p._puesto_fijo = (p.j, p.mundo, x, l, q, None, p.t + 8., bool(x.get("militar")))
        p._turno_asiento = p.t + 14.


def opcion(p, x, menu, vigente):
    def texto():
        q = _ocupacion(p)
        if q is p.j:
            return tr("Levantarte de la torreta")
        if q:
            return _ocupado(p, q)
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
