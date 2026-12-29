"""Una recompensa de tráfico local por rescate, independiente de las naves del protagonista."""
import math

from . import nave_alienigena as nave, nucleo_estado as NE, posesion_estado as PE
from .entidades import Persona


def _libre(p, q, x, y, propio=None):
    m = p.mundo
    return (0 <= x <= m.ancho and 0 <= y <= m.alto and m.transitable(x, y)
            and m.superficie(x, y) != "agua" and math.dist(p.pos(), (x, y)) > 2
            and not any(v is not propio and not v.muerto and v.dist(x, y) < 4 for v in p.vehiculos)
            and not any(a is not q and not a.muerto and a.dist(x, y) < 2 for a in p.personas))


def _ruta(p, q):
    # Dos metros de rodaje. El resto del trayecto se hace en vuelo, sin exigir una vía.
    for i, (dx, dy) in enumerate(((0, 1), (1, 0), (0, -1), (-1, 0))):
        x, y = q.x + 2 * dx, q.y + 2 * dy
        if not all(_libre(p, q, x + n * dx, y + n * dy) for n in range(3)):
            continue
        for largo in (24, 16, 8):
            if _libre(p, q, x + largo * dx, y + largo * dy):
                return i, x, y, dx, dy, largo


def entregar(p, q):
    """El socorrista real conduce. No sustituye su vehículo ni se usa la cuenta de regalos del jugador."""
    if (not NE.local(p) or p.transicion or p.interior or p.mundo.tipo in ("mar", "recinto")
            or not isinstance(q, Persona) or q not in p.personas or q.muerto or q.salud <= 0 or not q.activo
            or q.tag == "mision" or PE.controlado(p, q) or getattr(q, "veh", None)
            or getattr(q, "regalo_visitantes", False) or nave.INODORO not in p.modelos
            or any(getattr(v, "conductor", None) is q or q in getattr(v, "pasajeros", ()) for v in p.vehiculos)
            or sum(bool(getattr(v, "regalo_visitantes", False)) for v in p.vehiculos) >= 3):
        return None
    ruta = _ruta(p, q)
    if not ruta:
        return None
    i, x, y, dx, dy, largo = ruta
    v = p.crear_vehiculo(nave.INODORO, x, y, i, None, tag="vuelo_visitante")
    p.vuelo_prep(v)
    p.personas.remove(q)
    v.conductor, v.pasajeros, q.veh = q, [q], v
    v.ocupado, v.motor_apagado, v.en_marcha = True, False, True
    v.regalo_visitantes = q.regalo_visitantes = True
    q.x, q.y = x, y
    p.son_puerta(v, xy=(x, y))
    v.canal = p.son(v.modelo["motor"], xy=(x, y), bucle=True, ref=10, maxd=220, vol=.7)
    p.__dict__.setdefault("_vuelos_visitantes", {})[v] = (p.mundo, q, ruta, 0.)
    return v


def _terminar(p, v, q, mismo_mapa, propio):
    p._vuelos_visitantes.pop(v, None)
    if v.tag == "vuelo_visitante":
        v.tag = None
    if q in v.pasajeros:
        v.pasajeros.remove(q)
    if v.conductor is q:
        v.conductor = None
    if getattr(q, "veh", None) is v:
        q.veh = None
        if mismo_mapa and not q.muerto and q not in p.personas:
            q.x, q.y = p.mundo.punto_libre(v.x + 3, v.y)
            q.bloque = None
            p.personas.append(q)
    if propio:
        return
    if v.canal:
        v.canal.parar()
        v.canal = None
    if not mismo_mapa or v.muerto or v not in p.vehiculos or v.conductor is not None:
        return
    v.vel, v.alt, v.fase, v.ia = 0., 0., "tierra", "aparcado"
    v.ocupado, v.motor_apagado, v.en_marcha = bool(v.pasajeros), True, False
    p.son("aterrizaje", xy=(v.x, v.y), vol=.6)
    # Sin etiqueta, se retira con el resto del tráfico aparcado al alejarse el jugador.


def paso(p, dt):
    viajes = getattr(p, "_vuelos_visitantes", None)
    if not viajes or dt <= 0:
        return
    for v, (mapa, q, ruta, anterior) in list(viajes.items()):
        mismo = p.mundo is mapa
        propio = v is p.j.veh or getattr(v, "propio", False) or getattr(v, "mio", False)
        if (not mismo or propio or v not in p.vehiculos or v.muerto or q.muerto or v.ardiendo >= 0
                or v.conductor is not q or q not in v.pasajeros or getattr(q, "veh", None) is not v):
            _terminar(p, v, q, mismo, propio)
            continue
        _, x, y, dx, dy, largo = ruta
        t = anterior + dt
        # El tiempo del mundo gobierna rodaje, ascenso vertical, vuelo corto y descenso.
        if t < 1:
            avance, v.alt, v.fase, v.vel = 2 * t, 0., "tierra", 2.
        elif t < 3:
            avance, v.alt, v.fase, v.vel = 2., 12 * (t - 1), "despegue", 0.
        elif t < 7:
            u = (t - 3) / 4
            avance = 2 + (largo - 2) * u * u * (3 - 2 * u)
            v.alt, v.fase, v.vel = 24., "vuelo", (largo - 2) * 1.5 * u * (1 - u)
        else:
            avance, v.alt, v.fase, v.vel = largo, max(0., 12 * (9 - t)), "aterrizando", 0.
        v.x = q.x = x + avance * dx
        v.y = q.y = y + avance * dy
        if v.canal:
            v.canal.mover(v.x, v.y)
            v.canal.alto = v.alt
            v.canal.tono(v.modelo["tono"] * (.7 + v.vel / 20.))
        if t >= 9:
            if not _libre(p, q, v.x, v.y, v):
                for n in range(largo - 2, -1, -2):
                    if _libre(p, q, x + dx * n, y + dy * n, v):
                        v.x, v.y = x + dx * n, y + dy * n
                        break
            _terminar(p, v, q, True, False)
        else:
            viajes[v] = (mapa, q, ruta, t)
