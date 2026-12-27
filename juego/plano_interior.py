"""Plano físico acotado: colisiones y rutas alrededor de mobiliario real."""
import copy
import heapq
import math

from .i18n import tr
from . import premisas_identidad as PI, sanatorios_datos


def _numero(n):
    return isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n)


def _rectangulo(d):
    return (isinstance(d, dict) and all(_numero(d.get(k)) for k in ("x_min", "x_max", "y_min", "y_max"))
            and 0 <= d["x_min"] < d["x_max"] <= 100 and 0 <= d["y_min"] < d["y_max"] <= 100)


def cargar(p, l):
    filas = p.datos.get("interiores_fisicos", [])
    if not isinstance(filas, list) or p.lugares.get(l.id) is not l:
        return None
    origen = PI.origen(p, l)
    if origen is None:
        return None
    filas = [d for d in filas if isinstance(d, dict) and d.get("lugar") == origen.id and d.get("mapa") == origen.mapa]
    if not filas and origen is l and sanatorios_datos.es_centro(l):
        filas = [sanatorios_datos.plano(l)]
    if len(filas) != 1:
        return None
    try:
        d = copy.deepcopy(filas[0])
        if origen is not l:
            ficha = p.sis.premisas_epocas.definicion(l)
            if ficha is None:
                return None
            d.update(lugar=l.id, mapa=l.mapa, nombre=l.nombre, personal=ficha["personal"])
        return Plano(d)
    except (ValueError, TypeError):
        return None


class Plano:
    def __init__(self, datos):
        d = copy.deepcopy(datos)
        if (not _rectangulo(d) or not _numero(d.get("celda")) or not .5 <= d["celda"] <= 2
                or d["x_max"] - d["x_min"] > 40 or d["y_max"] - d["y_min"] > 40
                or not isinstance(d.get("obstaculos"), list) or not isinstance(d.get("puntos"), list)
                or not all(_rectangulo(o) for o in d["obstaculos"])):
            raise ValueError("invalid interior layout")
        self.datos = d
        self.celda = d["celda"]
        self.obstaculos = d["obstaculos"]
        self.puntos = d["puntos"]
        if (not self.puntos or len({o.get("id") for o in self.puntos if isinstance(o, dict)}) != len(self.puntos)
                or any(not isinstance(o, dict) or not isinstance(o.get("id"), str) or not isinstance(o.get("nombre"), str)
                       or o.get("tipo") not in ("salida", "mostrador", "estante")
                       or not _numero(o.get("x")) or not _numero(o.get("y"))
                       or not self.transitable(o["x"], o["y"]) for o in self.puntos)):
            raise ValueError("invalid interior landmark")
        salidas = [o for o in self.puntos if o["tipo"] == "salida"]
        mostradores = [o for o in self.puntos if o["tipo"] == "mostrador"]
        if len(salidas) != 1 or len(mostradores) != 1:
            raise ValueError("interior needs one door and counter")
        if (not _numero(d.get("radio_interaccion")) or not .5 <= d["radio_interaccion"] <= 3
                or not isinstance(d.get("personal"), str)
                or not self.transitable(d.get("personal_x"), d.get("personal_y"))):
            raise ValueError("invalid interior counter service")
        if (not isinstance(d.get("clientes"), list) or not d["clientes"]
                or any(not isinstance(o, dict) or not self.transitable(o.get("x"), o.get("y")) for o in d["clientes"])
                or not isinstance(d.get("aproximaciones_max"), int) or not 1 <= d["aproximaciones_max"] <= 32):
            raise ValueError("invalid interior queue")
        self.entrada = salidas[0]["x"], salidas[0]["y"]
        self.mostrador = mostradores[0]
        self.nodos = {}
        for ix in range(int((d["x_max"] - d["x_min"]) / self.celda) + 1):
            for iy in range(int((d["y_max"] - d["y_min"]) / self.celda) + 1):
                x, y = d["x_min"] + ix * self.celda, d["y_min"] + iy * self.celda
                if self.transitable(x, y):
                    self.nodos[ix, iy] = (x, y)
        if not self.nodos or any(not self.ruta(*self.entrada, o["x"], o["y"]) for o in self.puntos + d["clientes"]):
            raise ValueError("interior landmark is unreachable")

    def transitable(self, x, y):
        d = self.datos
        return (_numero(x) and _numero(y) and d["x_min"] <= x <= d["x_max"] and d["y_min"] <= y <= d["y_max"]
                and not any(o["x_min"] <= x <= o["x_max"] and o["y_min"] <= y <= o["y_max"] for o in self.obstaculos))

    def _nodo(self, x, y):
        return min(self.nodos, key=lambda k: (self.nodos[k][0] - x) ** 2 + (self.nodos[k][1] - y) ** 2)

    def punto_libre(self, x, y):
        if self.transitable(x, y):
            return x, y
        return self.nodos[self._nodo(x, y)]

    def ruta(self, x0, y0, x1, y1):
        inicio, fin = self._nodo(x0, y0), self._nodo(x1, y1)
        pendientes = [(0, inicio)]
        coste, anterior = {inicio: 0}, {}
        while pendientes:
            _, actual = heapq.heappop(pendientes)
            if actual == fin:
                camino = [actual]
                while actual in anterior:
                    actual = anterior[actual]
                    camino.append(actual)
                return [self.nodos[k] for k in reversed(camino)]
            for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                otro = actual[0] + dx, actual[1] + dy
                nuevo = coste[actual] + 1
                if otro in self.nodos and nuevo < coste.get(otro, math.inf):
                    coste[otro], anterior[otro] = nuevo, actual
                    prioridad = nuevo + abs(fin[0] - otro[0]) + abs(fin[1] - otro[1])
                    heapq.heappush(pendientes, (prioridad, otro))
        return []

    def cerca(self, x, y, radio):
        puntos = [o for o in self.puntos if math.hypot(o["x"] - x, o["y"] - y) <= radio]
        return min(puntos, key=lambda o: math.hypot(o["x"] - x, o["y"] - y)) if puntos else None

    def describir(self, x, y):
        punto = min(self.puntos, key=lambda o: math.hypot(o["x"] - x, o["y"] - y))
        return tr("Interior: {punto}, a {distancia} metros.").format(
            punto=tr(punto["nombre"]), distancia=round(math.hypot(punto["x"] - x, punto["y"] - y)))
