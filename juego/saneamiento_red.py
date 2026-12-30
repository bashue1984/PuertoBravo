"""Las galerías de cada mapa. Las bocas se sitúan en el terreno, las cámaras en el subsuelo."""
import math

import pygame

from . import mundo
from .estado_redes import punto
from .i18n import tr
from .menus import Menu, Opcion

BOCAS = ("alcantarilla", "registro", "depuradora")
CAMARAS = ("rejilla", "bomba")
NOMBRES = {
    "alcantarilla": tr("Boca de alcantarilla"),
    "registro": tr("Pozo de registro"),
    "depuradora": tr("Depuradora"),
    "rejilla": tr("Cámara de desbaste"),
    "bomba": tr("Estación de bombeo"),
    "colector": tr("Colector central"),
}

# En ambas cámaras hay una escalera cerca. El colector enlaza los tres ramales.
TRAMOS = {
    "alcantarilla": ("rejilla",),
    "rejilla": ("colector", "alcantarilla"),
    "registro": ("bomba",),
    "bomba": ("colector", "registro"),
    "colector": ("rejilla", "bomba", "depuradora"),
    "depuradora": ("colector",),
}


def coordenadas(p):
    posiciones = {k: punto(p, k) for k in BOCAS}
    centro = tuple(sum(v) / len(BOCAS) for v in zip(*posiciones.values()))
    posiciones["colector"] = centro
    for puerta, sala in zip(BOCAS, CAMARAS):
        posiciones[sala] = tuple((a + b) / 2 for a, b in zip(posiciones[puerta], centro))
    return posiciones


class Galeria(Menu):
    """Un tramo por pulsación. Las salidas y los encargos se validan también al elegirlos."""

    def __init__(self, p, acceso, vigente, acciones, estado):
        self.p = p
        self.acceso = self.nodo = acceso
        self.vigente, self.acciones, self.estado = vigente, acciones, estado
        self.xy = coordenadas(p)
        self.metros = 0
        super().__init__(p.app, self.describir, self.ramales, escapable=False, intro=tr(
            "Flechas para explorar los ramales. Intro recorre un tramo o trabaja. Sube por una escalera o pulsa Escape para desandar el camino."))

    def describir(self):
        return tr("Alcantarillado de {mapa}. {nodo}. Recorrido, {m} metros. {estado}").format(
            mapa=self.p.mundo.nombre, nodo=NOMBRES[self.nodo], m=self.metros, estado=self.estado(self.nodo))

    def ramales(self):
        lista = self.acciones(self, self.nodo)
        x, y = self.xy[self.nodo]
        for destino in TRAMOS[self.nodo]:
            a, b = self.xy[destino]
            rumbo = mundo.cardinal(mundo.rumbo_a(a - x, b - y))
            metros = max(4, round(math.hypot(a - x, b - y)))
            lista.append(Opcion(tr("Caminar al {rumbo}, {m} metros hasta {lugar}").format(
                rumbo=rumbo, m=metros, lugar=NOMBRES[destino]),
                lambda n=destino, d=metros: self.avanzar(n, d), callado=True,
                ayuda=tr("Avanzas por la pasarela del túnel. Allí puedes seguir o volver por el mismo tramo.")))
        if self.nodo in BOCAS and (not self.p.j.veh or self.nodo == self.acceso):
            lista.append(Opcion(tr("Subir a la superficie por aquí"), lambda: self.subir(self.nodo), callado=True,
                                ayuda=tr("Sales al mapa por la escalera de este punto.")))
        lista.append(Opcion(tr("Regresar a la entrada"), lambda: self.subir(self.acceso),
                            ayuda=tr("Desandas el camino y sales por donde bajaste. También sirve Escape.")))
        return lista

    def avanzar(self, destino, metros):
        if not self.vigente() or destino not in TRAMOS[self.nodo]:
            return
        self.nodo = destino
        self.metros += metros
        self.p.son("basura_sacar" if destino in CAMARAS else "tunel_boca", cat="interfaz", vol=.6)
        self.p.pasar_horas(metros / 3600)
        if self.vigente():
            self.i = 0
            self.al_entrar()

    def subir(self, nodo):
        if not self.vigente() or nodo not in (self.acceso, self.nodo) or nodo not in BOCAS:
            return
        if self.nodo != nodo:
            self.p.pasar_horas(self.metros / 3600)
            if not self.vigente():
                return
        p = self.p
        if nodo != self.acceso and not p.j.veh:
            p.teletransportar(*self.xy[nodo])
        p.son("tunel_boca", cat="interfaz")
        p.app.cerrar(self)
        p.decir(tr("Sales por {lugar}. {donde}").format(lugar=NOMBRES[nodo], donde=p.mundo.describir(*p.pos())), True)

    def tecla(self, ev):
        if not self.vigente():
            self.app.cerrar(self)
            return
        if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self.subir(self.acceso)
        elif ev.key in (pygame.K_o, pygame.K_g):
            self.app.decir(self.describir(), True)
        else:
            super().tecla(ev)
