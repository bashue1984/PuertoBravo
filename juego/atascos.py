"""La salida de los atascos (1.8.4, foro: «mi esposa pasó más de cinco horas seguidas en un atasco y el tráfico no
volvía a fluir», de pasajeros en su coche).

El tráfico del juego no tiene atascos de verdad, pero sí coches que se esperan entre sí para siempre: uno parado en
medio de un cruce que espera a que pases tú mientras quien conduce tu coche le cede el paso a él, o un vehículo quieto en
el carril que nadie quita. Aquí, con la opción Salir de los atascos (Opciones, Movimiento y conducción), quien se queda
parado demasiado tiempo sin un semáforo en rojo delante sale de ahí:

- El coche en el que vas, si conduce otro (tu pareja, tu chófer o el piloto del GPS): primero pita; si sigue igual, el
  coche del tráfico que estorba se aparta (se va de la calle), y si el que estorba no se puede quitar (uno tuyo, una
  patrulla, una ambulancia), lo rodea por el carril de al lado, si hay sitio antes del cruce; si ya está dentro del
  cruce y el que estorba está quieto, termina de cruzar cuando la salida está libre de coches y de gente (PR 111).
- Un coche del tráfico atascado: da media vuelta y se va por donde ha venido; si está lejos de ti, se va sin más.

Los segundos de cada grado y las frases están en data/datos/vehiculos_calle.json (atasco_...); la lógica, aquí.
"""
import math

from . import mundo as M
from .i18n import tr
from .vehiculos_calle import AJ, frase

GRADOS = {"normal": "atasco_normal", "rapido": "atasco_rapido", "paciente": "atasco_paciente"}


def umbral(cfg):
    """Los segundos parado antes de salir del atasco, o None con la opción apagada."""
    clave = GRADOS.get(cfg["atascos_salida"])
    return AJ(clave) if clave else None


def _delante(p, v, alcance=13.0, ancho=2.4):
    """El vehículo más cercano por delante de v en su carril, o None."""
    dx, dy = M.DIRS[v.dir]
    mejor = None
    for o in p.vehiculos:
        if o is v or o.muerto or getattr(o, "volando", False):
            continue
        if abs(o.x - v.x) > alcance + 3 or abs(o.y - v.y) > alcance + 3:
            continue
        a = (o.x - v.x) * dx + (o.y - v.y) * dy
        lat = abs((o.x - v.x) * dy - (o.y - v.y) * dx)
        if 0.5 < a < alcance and lat < ancho and (mejor is None or a < mejor[0]):
            mejor = (a, o)
    return mejor


def _en_el_cruce(p, v):
    """Un vehículo parado dentro del próximo cruce, cruzado respecto a v (al que el piloto le cede el paso), o None."""
    m = p.mundo
    dx, dy = M.DIRS[v.dir]
    a = v.y if dx == 0 else v.x
    s = dy if dx == 0 else dx
    idx = math.floor(a / M.B) + 1 if s > 0 else math.ceil(a / M.B) - 1
    if abs(idx * M.B - a) > 30.0:
        return None
    cx, cy = (m._idx(v.x, m.NX) * M.B, idx * M.B) if dx == 0 else (idx * M.B, m._idx(v.y, m.NY) * M.B)
    for o in p.vehiculos:
        if o is v or o.muerto or getattr(o, "volando", False) or o.dir % 2 == v.dir % 2 or abs(o.vel) >= 0.5:
            continue
        if abs(o.x - cx) < 9 and abs(o.y - cy) < 9:
            return o
    return None


def _espera_semaforo(p, o):
    """¿La fila en la que está o acaba en un coche que espera en rojo? Entonces no es un atasco: es el semáforo."""
    vistos = set()
    for _ in range(8):
        if id(o) in vistos:
            return False
        vistos.add(id(o))
        if o.ia == "trafico" and p._semaforo_rojo(o):
            return True
        sig = _delante(p, o)
        if sig is None:
            return False
        o = sig[1]
    return False


def se_puede_quitar(p, o):
    """¿Es un vehículo de la calle, sin dueño, que puede irse sin más? Los tuyos, los de una misión, los de otros
    jugadores, las patrullas y los servicios con la sirena puesta, no."""
    if o.tag or o.sirena or getattr(o, "id_red", None) is not None or o is getattr(p, "ultimo_veh", None):
        return False
    if any(getattr(o, k, False) for k in ("mio", "traido", "con_chofer", "propio", "no_embestir")):
        return False
    return o.ia in ("trafico", None, "aparcado")


def _nombre(o):
    return str(getattr(o, "nombre", "") or tr("un coche")).lower()


def _quien(p):
    if p.chofer_conduce():
        return p.chofer["nombre"].split(",")[0]
    return tr("El piloto")


def _hasta_el_cruce(v):
    """Metros hasta la línea de parada del próximo cruce, en la dirección de v."""
    dx, dy = M.DIRS[v.dir]
    a = v.y if dx == 0 else v.x
    s = dy if dx == 0 else dx
    idx = math.floor(a / M.B) + 1 if s > 0 else math.ceil(a / M.B) - 1
    return abs(idx * M.B - a) - 8.0


def _rodear(p, v, o, a):
    """Pone tu vehículo justo delante del que no se mueve, en tu carril, si hay sitio antes del cruce. Si ya estás
    dentro del cruce y el que estorba está quieto en él, termina de cruzar si la salida está libre."""
    dx, dy = M.DIRS[v.dir]
    avance = a + 7.0
    hasta = _hasta_el_cruce(v)
    despejar = avance > hasta - 1.0
    if despejar:
        # Ya dentro del cruce, un vehículo protegido atravesado no puede apartarse.
        # Despeja solo este cruce; antes de su línea de parada se sigue esperando.
        cx, cy = round(v.x / M.B) * M.B, round(v.y / M.B) * M.B
        if (abs(v.x - cx) >= 7.5 or abs(v.y - cy) >= 7.5
                or abs(o.x - cx) >= 9.0 or abs(o.y - cy) >= 9.0
                or abs(o.vel) >= 0.5 or avance > hasta + M.B - 1.0):
            return False
        def en_salida(q, ancho):                # en tu carril, desde ti hasta pasado el sitio al que vas
            rx, ry = q.x - v.x, q.y - v.y
            return -0.5 < rx * dx + ry * dy < avance + 5.0 and abs(rx * dy - ry * dx) < ancho
        if any(q is not v and q is not o and not q.muerto and en_salida(q, 2.4) for q in p.vehiculos):
            return False
        if any(not q.muerto and en_salida(q, 2.0) for q in p.personas):
            return False
    nx, ny = v.x + dx * avance, v.y + dy * avance
    if not p.mundo.transitable(nx, ny):
        return False
    def estorba(q):                     # solo lo que está en tu carril: los aparcados en el bordillo no impiden rodear
        rx, ry = q.x - nx, q.y - ny
        return abs(rx * dx + ry * dy) < 5.0 and abs(rx * dy - ry * dx) < 2.4
    if any(q is not v and q is not o and not q.muerto and estorba(q) for q in p.vehiculos):
        return False
    v.x, v.y = nx, ny
    return True


def _tu_coche(p, dt, limite):
    """El coche en el que vas, si lo lleva otro (tu pareja, tu chófer o el piloto del GPS)."""
    v = p.j.veh
    if v is None or not p.piloto_completo() or getattr(p, "_piloto_parado", False) or abs(v.vel) >= 0.5:
        p.t_atasco_piloto = 0.0
        p.atasco_pitado = False
        return
    if p._piloto_semaforo(v, max(1.0, v.modelo.get("freno", 8.0))) is not None:
        p.t_atasco_piloto = 0.0                                  # espera en rojo: no es un atasco
        return
    dl = _delante(p, v, 40.0, 2.3)
    o, a = (dl[1], dl[0]) if dl else (_en_el_cruce(p, v), None)
    if o is None or _espera_semaforo(p, o):
        p.t_atasco_piloto = 0.0
        return
    p.t_atasco_piloto = getattr(p, "t_atasco_piloto", 0.0) + dt
    if p.t_atasco_piloto >= limite * 0.5 and not getattr(p, "atasco_pitado", False):
        p.atasco_pitado = True                                   # primero, un toque de claxon
        p.son(v.modelo.get("claxon", "claxon"), xy=(v.x, v.y), ref=8)
    if p.t_atasco_piloto < limite:
        return
    p.t_atasco_piloto = 0.0
    p.atasco_pitado = False
    if se_puede_quitar(p, o):
        p.quitar_vehiculo(o)
        p.decir(frase("frases_atasco_aparta", quien=_quien(p), vehiculo=_nombre(o)))
    elif a is not None and _rodear(p, v, o, a):
        p.decir(frase("frases_atasco_rodea", quien=_quien(p), vehiculo=_nombre(o)))


def _media_vuelta(p, v):
    m = p.mundo
    nd = (v.dir + 2) % 4
    if nd in (0, 2):
        v.x = m.carril("V", m._idx(v.x, m.NX), nd)
    else:
        v.y = m.carril("H", m._idx(v.y, m.NY), nd)
    v.dir = nd
    v.rumbo = nd * 90.0
    v.vel = 0.0
    v.aviso_cruce = None


def _trafico(p, limite):
    """Los coches del tráfico que llevan demasiado parados sin un semáforo delante: media vuelta, o se van si están lejos."""
    px, py = p.pos()
    jv = p.j.veh
    for v in list(p.vehiculos):
        if v.ia != "trafico" or v.muerto or v is jv or v.t_parado < limite:
            continue
        if _espera_semaforo(p, v):
            continue
        if v.dist(px, py) > AJ("atasco_lejos") or p.t - getattr(v, "t_vuelta_atasco", -1e9) < limite * 3:
            if se_puede_quitar(p, v):                            # lejos, o ya dio media vuelta y sigue igual: se va
                p.quitar_vehiculo(v)
            continue
        v.t_vuelta_atasco = p.t
        _media_vuelta(p, v)
        v.t_parado = 0.0


def paso(p, dt):
    """Una vez por fotograma, tras mover los vehículos (conduccion.py)."""
    limite = umbral(p.cfg)
    if limite is None or p.mundo.tipo == "mar":
        return
    _tu_coche(p, dt, limite)
    _trafico(p, limite)
