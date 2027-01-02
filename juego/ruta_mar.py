"""Rutas por el mar, para el piloto del GPS de los barcos (piloto_vehiculos.py y trucos_mundo._ruta_agua).

En un mar los obstáculos son pocos y de forma conocida: islas redondas y, en alta mar, el rectángulo del mar de la costa. Así
que no hace falta tantear el agua de seis en seis metros, que en un mar grande daba tirones y a veces ni llegaba: si en línea
recta no hay nada, se va recto; si lo hay, se rodea por unos pocos puntos alrededor de cada obstáculo.
"""

import heapq
import math

LADOS = 12            # puntos alrededor de cada isla
HOLGURA = 3.0         # metros de más en esos puntos, para que la recta entre dos no roce la isla
TIERRA = 10.0         # un destino metido en tierra a menos de estos metros del agua vale: un muelle en la orilla


def _a_recta(px, py, ax, ay, bx, by):
    """Los metros de un punto a un tramo."""
    dx, dy = bx - ax, by - ay
    largo = dx * dx + dy * dy
    k = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / largo)) if largo else 0.0
    return math.hypot(px - ax - dx * k, py - ay - dy * k)


def _corta_caja(caja, ax, ay, bx, by):
    """¿Pasa el tramo por dentro del rectángulo? (Liang y Barsky)"""
    x0, y0, x1, y1 = caja
    dx, dy, k0, k1 = bx - ax, by - ay, 0.0, 1.0
    for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)):
        if p == 0:
            if q <= 0:
                return False
            continue
        k = q / p
        if p < 0:
            k0 = max(k0, k)
        else:
            k1 = min(k1, k)
        if k0 >= k1:
            return False
    return True


def _caja(mundo):
    """El rectángulo del mar de la costa, que en alta mar es otro mapa, o None."""
    return mundo.costa_caja if getattr(mundo, "costero", None) else None


def _a_flote(mundo, x, y):
    """El agua más cercana a un punto de tierra que está en la orilla de una isla, o None si está tierra adentro."""
    for i in mundo.islas:
        d = math.hypot(x - i["x"], y - i["y"])
        if i["r"] - TIERRA <= d <= i["r"] and d > 0:
            k = (i["r"] + 1.0) / d
            q = (i["x"] + (x - i["x"]) * k, i["y"] + (y - i["y"]) * k)
            return q if mundo.transitable(*q) else None
    return None


def _libre(mundo, a, b, margen):
    for i in mundo.islas:
        # quien sale de al lado de una isla, o va a ella, no puede dejar más agua que la que tiene allí
        r = min(i["r"] + margen, *(max(i["r"], math.hypot(q[0] - i["x"], q[1] - i["y"]) - 0.01) for q in (a, b)))
        if _a_recta(i["x"], i["y"], *a, *b) < r:
            return False
    caja = _caja(mundo)
    return caja is None or not _corta_caja(caja, *a, *b)


def _vertices(mundo, margen):
    """Los puntos por donde se rodean los obstáculos, sin los que caen en tierra o fuera del mar."""
    sitios = []
    for i in mundo.islas:
        r = (i["r"] + margen + HOLGURA) / math.cos(math.pi / LADOS)
        sitios += [(i["x"] + r * math.sin(2 * math.pi * k / LADOS), i["y"] + r * math.cos(2 * math.pi * k / LADOS)) for k in range(LADOS)]
    if _caja(mundo):
        x0, y0, x1, y1 = _caja(mundo)
        m = margen + HOLGURA
        sitios += [(x0 - m, y0 - m), (x1 + m, y0 - m), (x0 - m, y1 + m), (x1 + m, y1 + m)]
    return [q for q in sitios if mundo.transitable(*q) and all(math.hypot(q[0] - i["x"], q[1] - i["y"]) > i["r"] + margen for i in mundo.islas)]


def buscar(mundo, desde, hasta, margen=0.0):
    """Los puntos de la ruta más corta de desde a hasta, sin el de salida. [] si no hay por dónde."""
    desde, hasta = (float(desde[0]), float(desde[1])), (float(hasta[0]), float(hasta[1]))
    meta = hasta
    if not mundo.transitable(*hasta):
        meta = _a_flote(mundo, *hasta)
        if meta is None:
            return []
    final = [meta] if meta == hasta else [meta, hasta]
    if _libre(mundo, desde, meta, margen):
        return final
    puntos = [desde, meta] + _vertices(mundo, margen)
    coste, de, hechos = {0: 0.0}, {}, set()
    cola = [(0.0, 0)]
    while cola:
        _, a = heapq.heappop(cola)
        if a in hechos:
            continue
        if a == 1:
            camino = []
            while a in de:
                camino.append(puntos[a])
                a = de[a]
            return camino[::-1][:-1] + final
        hechos.add(a)
        for b in range(1, len(puntos)):
            if b in hechos:
                continue
            c = coste[a] + math.hypot(puntos[a][0] - puntos[b][0], puntos[a][1] - puntos[b][1])
            if c < coste.get(b, 1e12) and _libre(mundo, puntos[a], puntos[b], margen):
                coste[b], de[b] = c, a
                heapq.heappush(cola, (c + math.hypot(puntos[b][0] - meta[0], puntos[b][1] - meta[1]), b))
    return []
