"""El plano local dirige los pasos sin sustituir el GPS del exterior."""
import math

import pygame

from . import movimiento_modos as MM, vehicle_conversion
from .i18n import tr


def ayuda():
    return tr("U inicia o detiene el paseo hasta el punto elegido. Con el truco de teletransporte, pulsa acento grave o Mayúsculas U. Intro usa el punto al llegar.")


def llegada(s, z):
    s.p.decir(tr("Has llegado. {nombre}. Pulsa Intro.").format(nombre=tr(z["nombre"])), True)


def vigente(s):
    return (s.mundo.plano is not None and not getattr(s, "a_bordo", False)
            and MM.controlador(s.p) is s and s.control_valido() and s.control.host is None
            and s.p.j.salud > 0 and not s.p.transicion and vehicle_conversion.local(s.p))


class Paseo:
    """Cada tramo pertenece a una sola elección y solo se recorre con la escena en primer plano."""
    def __init__(self, s):
        self.s = s
        self.detener()

    def detener(self, avisar=False):
        if avisar and self.activo:
            self.s.app.son("menu_atras")
            self.s.p.decir(tr("Dejas de caminar solo."), True)
        self.activo = False
        self.meta = None
        self.ruta = []
        self.atasco = 0.

    def alternar(self):
        s = self.s
        if self.activo:
            return self.detener(True)
        if not s.destino:
            return s.guia()
        if not self.trazar():
            return
        self.activo = True
        s.app.son("menu_ok")
        texto = (tr("Caminas solo hacia {nombre}. Pulsa Mayúsculas para correr. Cualquier flecha te detiene.")
                 if s.p.cfg["correr_alternar"] else
                 tr("Caminas solo hacia {nombre}. Mantén Mayúsculas para correr. Cualquier flecha te detiene."))
        s.p.decir(texto.format(nombre=tr(s.destino["nombre"])), True)

    def obstaculo(self):
        self.detener()
        self.s.p.decir(tr("Hay un obstáculo y no puedo seguir solo. Sigue tú con las flechas."), True)

    def trazar(self):
        s, z = self.s, self.s.destino
        if not s.paso_permitido(z["y"]):
            self.detener()
            return False
        fin = z["x"], z["y"]
        ruta = s.mundo.ruta(*s.xy, *fin)
        if not ruta or not s.mundo.transitable(*fin):
            self.obstaculo()
            return False
        if ruta[-1] != fin:
            ruta.append(fin)
        self.meta, self.ruta = z, ruta
        self.atasco = 0.
        return True

    def siguiente(self):
        s = self.s
        if not self.activo or not vigente(s):
            return None
        if not s.destino or MM.entrada(s.p, s.app.teclas) & MM.FLECHAS:
            self.detener(bool(s.destino))
            return None
        if s.destino is not self.meta and not self.trazar():
            return None
        while self.ruta and math.dist(s.xy, self.ruta[0]) < .005:
            self.ruta.pop(0)
        if not self.ruta:
            self.llegar()
            return None
        self.distancia = math.dist(s.xy, self.ruta[0])
        return self.ruta[0]

    def llegar(self):
        self.s.llegar()
        if self.s.destino is None:
            self.detener()

    def comprobar(self, dt):
        s = self.s
        if not self.activo or not vigente(s):
            return
        if not s.destino:
            self.detener()
        elif math.dist(s.xy, (s.destino["x"], s.destino["y"])) < .005:
            self.llegar()
        elif self.ruta:
            self.atasco = self.atasco + dt if math.dist(s.xy, self.ruta[0]) >= self.distancia - 1e-6 else 0.
            if self.atasco > 2.5:
                self.obstaculo()


def tecla(s, ev):
    k, mod = ev.key, getattr(ev, "mod", 0)
    if k in MM.FLECHAS:
        if s.paseo.activo:
            s.paseo.detener(True)
        return False
    if k not in (pygame.K_BACKQUOTE, pygame.K_u) or k == pygame.K_BACKQUOTE and mod & pygame.KMOD_SHIFT:
        return False
    if not vigente(s) or mod & (pygame.KMOD_CTRL | pygame.KMOD_ALT) or not getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False)):
        return True
    if k == pygame.K_u and not mod & pygame.KMOD_SHIFT:
        s.paseo.alternar()
    elif s.p.truco("teletransporte_u"):
        if s.destino:
            z = s.destino
            if s.mundo.transitable(z["x"], z["y"]) and s.paso_permitido(z["y"]):
                s.paseo.detener()
                s.xy = z["x"], z["y"]
                s.app.mez.situar_oyente(*s.xy, s.rumbo)
                s.p.trucos_usar()
                s.p.son("teletransporte", cat="interfaz")
                s.llegar(salto=True)
        else:
            s.atajo_objetivo(ev)
    return True
