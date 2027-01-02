"""Por dónde se va de una localidad a otra: cuántas se cruzan, a cuántos kilómetros están y por qué lugar se empieza el viaje.

Son cuentas sobre los mapas de la partida (p.mapas). Las salidas y los muelles que no valen (una localidad aún oculta, o una
conexión que el mod no deja) ya no están en sus lugares (localidades_mods.py); lo que no es un lugar, como qué estación lleva a
cuál, se pregunta a `permite`. Las usan las órdenes del mismo nombre de Partida.
"""
import heapq

from . import conexiones_localidades as C


def permite(p, a, b, medio):
    """¿Se puede ir de una localidad a otra (sus ids) por ese medio, según sus mods?"""
    loc = getattr(getattr(p, "sis", None), "localidades", None)
    return loc is None or loc.permite(a, b, medio)


def _vecinas(p, mid):
    """Las localidades a las que se llega por carretera desde una, sin cruzar otra."""
    m = p.mapas.get(mid)
    if m is None or m.tipo == "mar":
        return set()
    return {l.get("a_mapa") for l in m.lugares.values() if l.tipo == "salida" and not l.get("a_pie")
            and l.get("a_mapa") in p.mapas and p.mapas[l.get("a_mapa")].tipo != "mar"}


def saltos_por_tierra(p, origen, destino):
    """Cuántas localidades hay que cruzar por carretera para ir de una a otra: 1 si son vecinas. None si hay mar por medio."""
    if origen == destino:
        return None
    nivel, vistos, n = {origen}, {origen}, 0
    while nivel:
        n += 1
        nivel = {v for mid in nivel for v in _vecinas(p, mid)} - vistos
        if destino in nivel:
            return n
        vistos |= nivel
    return None


def saltos_en_tren(p, origen, destino):
    """Lo mismo en tren. La vía va por donde las carreteras, también por las que un mod no deja usar en coche, y llega a una
    localidad sin carretera si su mod dice que se llega en tren."""
    if not permite(p, origen, destino, "tren"):
        return None
    loc = getattr(getattr(p, "sis", None), "localidades", None)
    if loc is None or not loc.cambia_algo:
        return saltos_por_tierra(p, origen, destino)
    return C.saltos_por_via(loc.todos, origen, destino)


def km_por_tierra(p, origen):
    """Los kilómetros de carretera desde una localidad hasta cada una a la que se llega sin cruzar el mar, siguiendo las
    salidas como el viaje: {mapa: km}, con la de origen a 0. Una salida sin «km» cuenta 20, como en el viaje."""
    dist, cola = {origen: 0.0}, [(0.0, origen)]
    while cola:
        d, mid = heapq.heappop(cola)
        m = p.mapas.get(mid)
        if d > dist.get(mid, d) or m is None or m.tipo == "mar":
            continue
        for l in m.lugares.values():
            dest = l.get("a_mapa") if l.tipo == "salida" and not l.get("a_pie") else None
            if dest not in p.mapas or p.mapas[dest].tipo == "mar":
                continue
            try:
                km = max(0.1, float(l.get("km", 20)))
            except (TypeError, ValueError):
                km = 20.0
            if d + km < dist.get(dest, float("inf")):
                dist[dest] = d + km
                heapq.heappush(cola, (d + km, dest))
    return dist


def medio_por_rail(p, origen, destino):
    """Cómo se va por raíl de una localidad a otra: «tranvia» si son vecinas por carretera, «tren» si se llega por tierra
    aunque sea dando un rodeo, y None si hay mar por medio."""
    saltos = saltos_por_tierra(p, origen, destino)
    return None if saltos is None else "tranvia" if saltos == 1 else "tren"


# lo que lleva a otra localidad sin ser una salida ni un muelle: {tipo del lugar: (tipos a los que llega, medio)}
_LINEAS = {"estacion": (("estacion",), "autobus"), "tren": (("tren",), "tren"), "aeropuerto": (("aeropuerto",), "avion")}


def _aristas(p, mid, desde, volando, preferido, todo):
    """Los viajes que salen de una localidad, o del mar si se ha zarpado de `desde`: [(lugar, destino)]."""
    m = p.mapas[mid]
    out = []
    for l in (p.sis.localidades.muelles(m, desde) if m.tipo == "mar" and desde else m.lugares.values()):
        if l.get("a_mapa") in p.mapas:
            out.append((l, l.get("a_mapa")))
            continue
        if l.tipo == "helipuerto" and (volando or todo):
            tipos, medio = ("helipuerto",), "helicoptero"
        elif l.tipo == "estacion" or (todo and l.tipo in _LINEAS):
            tipos, medio = _LINEAS[l.tipo]
        else:
            continue
        for otro in p.mapas.values():
            if otro.id == mid or not any(x.tipo in tipos for x in otro.lugares.values()) or not permite(p, mid, otro.id, medio):
                continue
            if todo and (getattr(otro, "epoca", None) != getattr(m, "epoca", None) or (medio == "tren" and not saltos_en_tren(p, mid, otro.id))):
                continue
            out.append((l, otro.id))
    # al volante se prefieren las carreteras; a pie, el autobús; volando, los helipuertos
    out.sort(key=lambda e: (e[0].tipo != preferido, e[0].tipo == "embarcadero"))
    return out


def primer_paso(p, mapa_dest, sin_carretera=False):
    """Lugar del mapa actual por el que se empieza el viaje hacia otro mapa, con los menos transbordos: al volante se
    prefieren las carreteras; a pie, el autobús; volando, los helipuertos. Con sin_carretera, solo en transporte público.
    Cómo se va, a elección del jugador, lo decide viaje_gps.conexion."""
    origen = p.mundo.id
    if mapa_dest == origen:
        return None
    en_coche = p.j.veh is not None and p.mundo.tipo != "mar" and not sin_carretera
    volando = p.j.veh is not None and bool(p.j.veh.modelo.get("vuela"))
    preferido = "helipuerto" if volando else "salida" if en_coche else "estacion"

    def buscar(todo=False):
        visto = {(origen, None)}
        cola = [(origen, None, None)]                            # (localidad, de dónde se zarpó si es el mar, primer lugar)
        while cola:
            mid, desde, primero = cola.pop(0)
            for l, dest in _aristas(p, mid, desde, volando, preferido, todo):
                nodo = (dest, mid if p.mapas[dest].tipo == "mar" else None)
                if nodo in visto or dest == origen or (sin_carretera and l.tipo == "salida"):
                    continue
                if dest == mapa_dest:
                    return primero or l
                visto.add(nodo)
                cola.append((*nodo, primero or l))
        return None
    return buscar() or buscar(todo=True)                         # si solo se llega en tren, en avión o en helicóptero, por ahí
