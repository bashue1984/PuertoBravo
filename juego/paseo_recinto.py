"""El plano local dirige los pasos sin sustituir el GPS del exterior."""
import math

import pygame

from . import movimiento_modos as MM, radar_recinto as RR, vehicle_conversion
from .i18n import tr


def ayuda():
    return tr("U inicia o detiene el paseo hasta el punto elegido. Con el truco de teletransporte, pulsa acento grave o Mayúsculas U. Intro usa el punto al llegar.")


def llegada(s, z):
    s.p.decir(tr("Has llegado. {nombre}. Pulsa Intro.").format(nombre=tr(z["nombre"])), True)


def vigente(s):
    return (s.mundo.plano is not None and not getattr(s, "a_bordo", False)
            and MM.controlador(s.p) is s and s.control_valido() and s.control.host is None
            and s.p.j.salud > 0 and not s.p.transicion and vehicle_conversion.local(s.p))


def _saltar_placa(s, o):
    p = s.p
    if not s.mundo.transitable(o.x, o.y) or not s.paso_permitido(o.y):
        return False
    s.poner_pose_control(o.x, o.y, s.rumbo)
    if p.j.veh is not None:
        p.j.veh.x, p.j.veh.y = o.x, o.y
    s.cancelar_destino()
    p.app.mez.situar_oyente(o.x, o.y, s.rumbo)
    p.trucos_usar()
    p.son("teletransporte", cat="interfaz")
    return True


def recoger_placa(s, puerta=False):
    """Intro da preferencia a la placa elegida. En una cancela permite recogerla antes de salir."""
    o = RR.placa(s._eleccion)
    if o is None and puerta and not s._eleccion:
        o = min((a for a in s.objetos if a.tipo == "placa_policia" and not getattr(a, "recogido", False)
                 and a.dist(*s.xy) < 3), key=lambda a: a.dist(*s.xy), default=None)
    if o is None or not vigente(s):
        return False
    p = s.p
    with s.contexto():
        if s._eleccion and not RR.comprobar_placa(s, o):
            p.decir(tr("No hay objetos a tu alcance."), True)
        elif o.dist(*p.pos()) < 3:
            if s.paso_permitido(o.y):
                p.recoger(o)
        elif not p.truco("teletransporte_u"):
            p.decir(tr("No hay objetos a tu alcance.") + " " + p.situar(o.x, o.y, o.nombre), True)
        elif _saltar_placa(s, o):
            p.recoger(o)
    return True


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
        o = (s.destino or {}).get("placa")
        if o is not None and (RR.placa(s._eleccion) is not o or o not in s.objetos or getattr(o, "recogido", False)):
            s.cancelar_destino()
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
    caminar = k == pygame.K_u and not mod & pygame.KMOD_SHIFT
    o = RR.placa(s._eleccion)
    if o is not None:
        with s.contexto():
            if not RR.comprobar_placa(s, o):
                s.p.decir(tr("No hay objetos a tu alcance."), True)
                return True
            if not caminar:
                if s.p.truco("teletransporte_u") and _saltar_placa(s, o):
                    s.p.decir(tr("Apareces en {nombre}.").format(nombre=o.nombre), True)
                return True
            if not s.paseo.activo:
                s.destino = dict(id=None, nombre=o.nombre, x=o.x, y=o.y, placa=o)
    if caminar:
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
