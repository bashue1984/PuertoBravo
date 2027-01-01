"""El plano local dirige los pasos sin sustituir el GPS del exterior."""
import math

import pygame

from . import movimiento_modos as MM, radar_recinto as RR, seleccion_robo, vehicle_conversion
from .i18n import tr


def ayuda():
    return tr("B marca el destino elegido en el radar de este recinto.") + " " + tr("U inicia o detiene el paseo hasta el punto elegido. Con el truco de teletransporte, pulsa acento grave o Mayúsculas U. Intro usa el punto al llegar.")


def llegada(s, z):
    s.p.decir(tr("Has llegado. {nombre}. Pulsa Intro.").format(nombre=tr(z["nombre"])), True)


def vigente(s):
    return (not getattr(s, "sentado", False)
            and MM.controlador(s.p) is s and s.control_valido() and s.control.host is None
            and s.p.j.salud > 0 and not s.p.transicion and vehicle_conversion.local(s.p))


def _saltar_objeto(s, o):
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
        elif _saltar_objeto(s, o):
            p.recoger(o)
    return True


class Paseo:
    """Cada tramo pertenece a una sola elección y solo se recorre con la escena en primer plano."""
    def __init__(self, s):
        self.s = s
        self.baliza = None
        self.detener()

    def sonar(self, dt):
        if self.baliza is None or not self.s.p.cfg["baliza"] or not vigente(self.s):
            return
        self.intervalo -= dt
        if self.intervalo > 0:
            return
        xy = RR.posicion(self.s, self.baliza)
        if xy is None or math.dist(self.s.p.pos(), xy) < .3:
            self.baliza = None
            return
        self.s.p.son("baliza_destino", xy=xy, ref=8, maxd=70, vol=.8, cat="interfaz")
        self.intervalo = .5

    def detener(self, avisar=False):
        if avisar and self.activo:
            self.s.app.son("menu_atras")
            self.s.p.decir(tr("Dejas de caminar solo."), True)
        self.activo = False
        self.seguir = self.meta = None
        self.ruta = []
        self.atasco = 0.

    def alternar(self, seguir=None):
        s = self.s
        self.seguir = seguir
        if not s.destino and seguir is None:
            return s.guia()
        if not self.trazar():
            return
        self.activo = True
        s.app.son("menu_ok")
        texto = (tr("Caminas solo hacia {nombre}. Pulsa Mayúsculas para correr. Cualquier flecha te detiene.")
                 if s.p.cfg["correr_alternar"] else
                 tr("Caminas solo hacia {nombre}. Mantén Mayúsculas para correr. Cualquier flecha te detiene."))
        s.p.decir(texto.format(nombre=tr(self.meta["nombre"])), True)

    def obstaculo(self):
        self.detener()
        self.s.p.decir(tr("Hay un obstáculo y no puedo seguir solo. Sigue tú con las flechas."), True)

    def trazar(self):
        s, z = self.s, self.s.destino
        if self.seguir is not None:
            xy = RR.posicion(s, self.seguir)
            if xy is None:
                self.detener()
                return False
            z = dict(nombre=self.seguir.nombre, x=xy[0], y=xy[1])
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
        if MM.entrada(s.p, s.app.teclas) & MM.FLECHAS:
            self.detener(True)
            return None
        if self.seguir is not None:
            xy = RR.posicion(s, self.seguir)
            if xy is None or (s._eleccion or {}).get("objetivo") is not self.seguir:
                s.cancelar_destino()
                return None
            if math.dist(s.xy, xy) < .3:
                self.llegar()
                return None
            if math.dist(xy, (self.meta["x"], self.meta["y"])) > .2 and not self.trazar():
                return None
        elif not s.destino:
            self.detener()
            return None
        elif s.destino is not self.meta and not self.trazar():
            return None
        while self.ruta and math.dist(s.xy, self.ruta[0]) < .005:
            self.ruta.pop(0)
        if not self.ruta:
            self.llegar()
            return None
        self.distancia = math.dist(s.xy, self.ruta[0])
        return self.ruta[0]

    def llegar(self):
        if self.seguir is not None:
            self.s.p.decir(tr("Has llegado.") + " " + self.meta["nombre"], True)
            return self.s.cancelar_destino()
        self.s.llegar()
        if self.s.destino is None:
            self.detener()

    def comprobar(self, dt):
        s = self.s
        if not self.activo or not vigente(s):
            return
        if self.seguir is None and not s.destino:
            self.detener()
        elif self.seguir is None and math.dist(s.xy, (s.destino["x"], s.destino["y"])) < .005:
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
    if k not in (pygame.K_BACKQUOTE, pygame.K_u, pygame.K_b) or k != pygame.K_u and mod & pygame.KMOD_SHIFT:
        return False
    if not vigente(s) or mod & (pygame.KMOD_CTRL | pygame.KMOD_ALT) or not getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False)):
        return True
    if k == pygame.K_b:
        RR.marcar(s)
        return True
    caminar = k == pygame.K_u and not mod & pygame.KMOD_SHIFT
    if caminar and s.paseo.activo:
        s.paseo.detener(True)
        return True
    if not caminar and not s.p.truco("teletransporte_u"):
        s.p.decir(tr("Necesitas el truco de teletransporte. Pulsa U para caminar."), True)
        return True
    seguir = None
    o = RR.placa(s._eleccion)
    if o is not None:
        with s.contexto():
            if not RR.comprobar_placa(s, o):
                s.p.decir(tr("No hay objetos a tu alcance."), True)
                return True
            if not caminar:
                if _saltar_objeto(s, o):
                    s.p.decir(tr("Apareces en {nombre}.").format(nombre=o.nombre), True)
                return True
            s.destino = dict(id=None, nombre=o.nombre, x=o.x, y=o.y, placa=o)
    elif not s.destino and s._eleccion:
        with s.contexto():
            elegido = seleccion_robo.obtener_seleccion(s.p)
            if RR.posicion(s, elegido) is None:
                s.cancelar_destino()
                s.p.decir(tr("No tienes un objetivo real disponible fijado con la Q."), True)
                return True
            if isinstance(elegido, dict):
                s.destino = elegido
            elif caminar:
                seguir = elegido
            elif elegido in s.objetos:
                if _saltar_objeto(s, elegido):
                    s.p.decir(tr("Apareces en {nombre}.").format(nombre=elegido.nombre), True)
                return True
    if caminar:
        s.paseo.alternar(seguir)
    elif s.destino:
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
