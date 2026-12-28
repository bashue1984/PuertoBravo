"""Monteferro. Pasos de la galería al patio y al recinto de las dos cancelas."""
import math

from . import mundo
from .i18n import tr
from .plano_interior import Plano


def _zona(ident, accion, nombre, x, y):
    return dict(id=ident, accion=accion, nombre=nombre, x=x, y=y)


def puntos():
    return [
        _zona("taquilla", "taquilla", tr("Taquilla de herramientas"), 66, 46),
        _zona("principal", "puerta", tr("Puerta principal, al sur de las celdas"), 50, 36),
        _zona("oeste", "cancela", tr("Cancela exterior oeste"), 40, 32),
        _zona("este", "cancela", tr("Cancela exterior este"), 60, 32),
        _zona("entrada_patio", "puerta", tr("Puerta del patio"), 50, 56),
        _zona("valla_oeste", "valla", tr("Valla oeste del patio"), 32, 60),
        _zona("valla_este", "valla", tr("Valla este del patio"), 68, 60),
        _zona("valla_norte", "valla", tr("Valla norte del patio"), 50, 68),
    ]


class Monteferro(Plano):
    """Usa el trazado a pie de los interiores, sin caja, estantes ni clientes."""
    def __init__(self, servicios):
        self.datos = dict(x_min=32, x_max=68, y_min=32, y_max=68)
        self.obstaculos = [dict(x_min=a, x_max=b, y_min=y-1, y_max=y+1)
                           for y in (36, 56) for a, b in ((32, 47), (53, 68))]
        self.puntos = servicios + puntos()
        self.por_id = {z["id"]: z for z in self.puntos}
        self.entrada, self.celda = (50, 36), 1
        self.nodos = {(x, y): (x, y) for x in range(32, 69) for y in range(32, 69) if self.transitable(x, y)}
        self.caminos = {}

    def _nodo(self, x, y):
        par = round(x), round(y)
        return par if par in self.nodos else super()._nodo(x, y)

    def destino(self, xy, z):
        """Primer tramo recto. Cada giro se calcula sobre el mismo plano que los pasos."""
        x, y = xy
        objetivo = z["x"], z["y"]
        clave = self._nodo(x, y), objetivo
        if clave not in self.caminos:
            ruta = self.ruta(x, y, *objetivo)
            fin = objetivo
            for i in range(1, len(ruta)-1):
                a, b, c = ruta[i-1:i+2]
                if a[0] != c[0] and a[1] != c[1]:
                    fin = b
                    break
            self.caminos[clave] = fin
        return self.caminos[clave]

    def indicacion(self, xy, z):
        nombre = tr(z["nombre"])
        if math.dist(xy, (z["x"], z["y"])) <= 1.5:
            return tr("Has llegado. {nombre}. Pulsa Intro.").format(nombre=nombre)
        x, y = self.destino(xy, z)
        rumbo = mundo.cardinal(mundo.rumbo_a(x-xy[0], y-xy[1]))
        return tr("Hacia {nombre}. Sigue al {rumbo} durante {metros} metros.").format(
            nombre=nombre, rumbo=rumbo, metros=max(1, round(math.dist(xy, (x, y)))))

    def rondas(self, guardia):
        orden = (("principal", "oeste", "este", "principal", "oficina", "entrada_patio",
                  "valla_este", "valla_norte", "valla_oeste", "entrada_patio", "celda")
                 if guardia else ("celda", "comedor", "taller", "entrada_patio", "patio", "visitas", "patio", "entrada_patio"))
        return [self.por_id[k] for k in orden if k in self.por_id]
