"""Cruces autónomos a pie por las puertas y carreteras públicas de la misma época."""
from . import epocas, mundo, navegacion_interiores, necesidades_npc as N, policia_mapa
from . import posesion_estado, seleccion_robo, vigilancia_bugs


def acera(mapa, l):
    """Manzana y avance por su perímetro en la acera más cercana a la puerta."""
    i, j = mapa.bloque(l.x, l.y)
    lado = mundo.B - 15
    x = max(0, min(lado, l.x - i * mundo.B - 7.5))
    y = max(0, min(lado, l.y - j * mundo.B - 7.5))
    _, u = min((y, x), (lado-x, lado+y), (lado-y, 3*lado-x), (x, 4*lado-y))
    return (i, j), u


def enlace(p, l):
    """Solo enlaces recíprocos vigentes. Al cerrar un edificio siempre se puede salir."""
    origen = p.mundo
    if (l is None or l.tipo != "salida" or not N.local(p) or p.mapas.get(origen.id) is not origen
            or l.mapa != origen.id or origen.lugares.get(l.id) is not l or p.lugares.get(l.id) is not l):
        return None
    d = p.lugares.get(l.get("a_lugar"))
    m = p.mapas.get(d.mapa) if d else None
    if (m is None or m is origen or d.tipo != "salida" or d.get("a_lugar") != l.id
            or m.lugares.get(d.id) is not d or epocas.epoca_mapa(p, m) != epocas.actual(p)
            or not p.mapa_jugable(m.id) or p.sis.mundo_abierto.cerrada(m.id)
            or not m.transitable(d.x, d.y) or not origen.transitable(l.x, l.y)):
        return None
    if l.get("puerta_interior"):
        if navegacion_interiores.destino(p, l) is None:
            return None
        if origen.tipo == "interior" and m.tipo != "interior":
            return d
        if not N._abierto(p, navegacion_interiores.edificio(p, l)):
            return None
    elif (l.get("a_pie") or d.get("a_pie") or d.get("puerta_interior")
          or l.get("a_mapa") != m.id or d.get("a_mapa") != origen.id
          or origen.tipo not in ("ciudad", "pueblo") or m.tipo not in ("ciudad", "pueblo")):
        return None
    return d if all(not a.get("privado") and N._abierto(p, a) for a in (l, d)) else None


def _cupo(p, d):
    """El mapa descargado no genera gente ni acumula más llegadas que plazas de peatón."""
    mapas = (getattr(p, "_necesidades_npc", None) or {}).get("mapas", {})
    return sum(1 for r in mapas.get(d.mapa, ()) if not isinstance(r, dict)
               or not (r.get("vecino_ausente") or r.get("muerto"))) < p.mapas[d.mapa].peatones


def _disponible(p, q, d):
    turno = (getattr(q, "ciclo_vida", None) or {}).get("turno_peaton")
    if (q.tipo not in ("civil", "banda", "policia", "enemigo") or q.tag is not None
            or getattr(q, "conocido", None) or getattr(q, "veh", None) or getattr(q, "_tr_rebelde_id", None)
            or getattr(q, "_sucesion_jefe", None) or getattr(q, "_sucesion_empleado", None)
            or isinstance(turno, dict) and turno.get("dia") == p.dia and not turno.get("fin")
            or p.sis.rutinas_vehiculos.conserva(q) or p.sis.interiores_fisicos.caja.esperando(q)):
        return False
    return q.tipo != "policia" or policia_mapa.actua_en(p.mapas[d.mapa])


def _cerca(q, l):
    # Al cargar la localidad, dejar que se aleje antes de ofrecerle la misma puerta de vuelta.
    cerca = q.dist(l.x, l.y) <= 18
    estado = getattr(q, "necesidades_npc", None)
    if isinstance(estado, dict) and estado.get("puerta_llegada") == l.id:
        if not cerca:
            estado.pop("puerta_llegada")
        return False
    return cerca


def proponer(visitas):
    """Como máximo una marcha simultánea, elegida por la distancia del peatón a su salida."""
    p = visitas.p
    if (not N.local(p) or p.transicion or posesion_estado.activa(p)
            or any(r.get("viaje") for r in visitas.rutas.values())):
        return False
    for l in p.mundo.lugares.values():
        if l.tipo != "salida":
            continue
        d = enlace(p, l)
        if d is None or not _cupo(p, d):
            continue
        candidatos = (q for q in p.personas if _cerca(q, l) and visitas._candidato(q)
                      and _disponible(p, q, d))
        q = min(candidatos, key=lambda a: a.dist(l.x, l.y), default=None)
        if q is not None:
            visitas._programar(l, q)
            visitas.rutas[q]["viaje"] = d
            return True
    return False


def cruzar(visitas, q, r):
    """Al pisar la salida, enviar el cuerpo una vez sin cargar el mapa ni avanzar el reloj."""
    p, l, d = visitas.p, r["lugar"], r.get("viaje")
    if visitas.rutas.get(q) is not r or getattr(q, "_visita_local", None) != "camino":
        return False
    if (q not in p.personas or d is None or p.transicion or posesion_estado.activa(p) or q.dist(l.x, l.y) > 1.5
            or getattr(q, "mapa", None) not in (None, p.mundo.id) or enlace(p, l) is not d
            or not _cupo(p, d) or not visitas._libre(q) or not _disponible(p, q, d)
            or vigilancia_bugs.conservar(p, q)):
        visitas._volver(q, r)
        return False
    N._preparar(p, q)
    mapas = N._estado(p)["mapas"]

    def misma(fila):
        cuerpo = fila.get("cuerpo") if isinstance(fila, dict) else None
        return isinstance(cuerpo, dict) and cuerpo.get("necesidades_id") == q.necesidades_id

    if any(misma(fila) for fila in mapas.get(d.mapa, ())):
        visitas._volver(q, r)
        return False
    fila = N.fila_peaton(p, q)
    fila["cuerpo"]["necesidades_npc"]["puerta_llegada"] = d.id
    bloque, u = acera(p.mapas[d.mapa], d)
    fila.update(x=d.x, y=d.y, bloque=bloque, u=u, estado="pasea")
    # Al guardar a mitad del trayecto queda una copia en la localidad de origen.
    if l.mapa in mapas:
        mapas[l.mapa] = [otra for otra in mapas[l.mapa] if not misma(otra)]
    mapas.setdefault(d.mapa, []).append(fila)
    visitas._soltar(q)
    p.personas.remove(q)
    if p.objetivo is q:
        p.objetivo = None
    if (getattr(p, "_seleccion_explicita", None) or {}).get("objetivo") is q:
        seleccion_robo.invalidar(p)
    p.son(l.get("sonido_paso") or "lugar_salida", xy=(l.x, l.y), vol=.4, maxd=22)
    return True
