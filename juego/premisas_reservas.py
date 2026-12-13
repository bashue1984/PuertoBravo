"""Reservas de fachada: nunca mueven puertas ni cambian la superficie urbana."""
import math

from . import mundo as M


def numero(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _rectangulo(d):
    return (isinstance(d, dict) and all(numero(d.get(k)) for k in ("x_min", "x_max", "y_min", "y_max"))
            and d["x_min"] < d["x_max"] and d["y_min"] < d["y_max"])


def _solapa(a, b):
    return not (a["x_max"] < b["x_min"] or b["x_max"] < a["x_min"]
                or a["y_max"] < b["y_min"] or b["y_max"] < a["y_min"])


def _distancia_rect(x, y, r):
    return math.hypot(max(r["x_min"] - x, 0, x - r["x_max"]),
                      max(r["y_min"] - y, 0, y - r["y_max"]))


def _segmento_libre(m, a, b):
    pasos = max(1, int(math.ceil(math.dist(a, b) * 2)))
    return all(m.transitable(a[0] + (b[0] - a[0]) * k / pasos,
                             a[1] + (b[1] - a[1]) * k / pasos)
               for k in range(pasos + 1))


def validar(m, lugar, reserva):
    """Comprueba la reserva exacta; no aplica la recolocación heurística."""
    bloque = reserva.get("bloque")
    lado, pos = reserva.get("lado"), reserva.get("pos")
    frente, separacion = reserva.get("frente"), reserva.get("separacion")
    if (getattr(m, "tipo", None) != "ciudad" or not isinstance(bloque, list) or len(bloque) != 2
            or any(not isinstance(n, int) or isinstance(n, bool) for n in bloque)
            or not 0 <= bloque[0] < m.NX - 1 or not 0 <= bloque[1] < m.NY - 1
            or lado not in ("N", "S", "E", "O") or not numero(pos)
            or not numero(frente) or not 10 <= frente <= 30
            or not numero(separacion) or not 10 <= separacion <= 30
            or not frente / 2 + 2 <= pos <= M.B - 2 * M.ACERA - frente / 2 - 2
            or not all(numero(v) for v in (lugar.x, lugar.y))):
        return False
    vertical = lado in ("E", "O")
    mitad = frente / 2
    huella = dict(x_min=lugar.x - (.75 if vertical else mitad),
                  x_max=lugar.x + (.75 if vertical else mitad),
                  y_min=lugar.y - (mitad if vertical else .75),
                  y_max=lugar.y + (mitad if vertical else .75))
    # La franja pública completa debe seguir siendo acera, no calle ni patio.
    for k in range(int(frente * 2) + 1):
        delta = -mitad + k / 2
        x, y = (lugar.x, lugar.y + delta) if vertical else (lugar.x + delta, lugar.y)
        if m.superficie(x, y) != "acera":
            return False
    for otro in m.lugares_todos.values():
        if otro.id == lugar.id:
            continue
        if _distancia_rect(otro.x, otro.y, huella) < separacion:
            return False
        # Un mod que declara un volumen/huella tiene prioridad. Si su formato
        # no se entiende, se deja pendiente esta fachada en esa manzana.
        for campo in ("huella", "rectangulo", "limites"):
            volumen = otro.get(campo)
            if not volumen:
                continue
            if _rectangulo(volumen):
                if _solapa(huella, volumen):
                    return False
            elif otro.get("bloque") == bloque:
                return False
    ancla, _ = m.ancla(lugar.x, lugar.y)
    if not _segmento_libre(m, ancla, (lugar.x, lugar.y)):
        return False
    entradas = [q for q in m.lugares.values() if q.id != lugar.id and m.transitable(q.x, q.y)]
    if not entradas:
        return False
    referencia = min(entradas, key=lambda q: math.hypot(q.x - lugar.x, q.y - lugar.y))
    ruta = m.ruta(referencia.x, referencia.y, lugar.x, lugar.y)
    anterior = referencia.x, referencia.y
    for punto in ruta:
        if not _segmento_libre(m, anterior, punto):
            return False
        anterior = punto
    return bool(ruta and math.dist(anterior, (lugar.x, lugar.y)) < 1)
