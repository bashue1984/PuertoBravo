"""Pedales, movimiento libre y colisiones nativos con un conductor explícito."""
import math

import pygame

from . import impactos_urbanos as IU, nucleo_combate as NC
from .i18n import tr
from . import mundo as M, agua_libre, conduccion_cardinal, trucos_contacto
from . import vehiculos_delincuentes as VD, realismo_npc, policia_personal
from .trucos_armas import posicion


def ajustes_motor(datos):
    """Lo de arrancar y apagar el motor, de vehiculos_propios en vida.json, con una copia de serie por si falta el dato:
    por debajo de qué velocidad cuenta como parado (m/s) y, por debajo de qué estado (por ciento), puede no arrancar y
    con qué probabilidad."""
    c = next((x for x in (datos or {}).get("vehiculos_propios", []) if isinstance(x, dict)), {})
    try:
        return {"parado": float(c.get("motor_parado", 1.0)), "danado": float(c.get("motor_danado_pct", 15)),
                "fallo_pct": float(c.get("motor_fallo_pct", 50)), "puente": max(0.0, float(c.get("motor_puente_segundos", 3.0)))}
    except (TypeError, ValueError):
        return {"parado": 1.0, "danado": 15.0, "fallo_pct": 50.0, "puente": 3.0}


def acelerar(v, dt, factor=1.0):
    v.vel += v.modelo["acel"] * factor * dt * (2.5 if v.vel < 0 else 1.0)


def frenar(v, dt, fuerza, cardinal=False):
    if v.vel > .3 or cardinal:
        v.vel = max(0., v.vel - fuerza * dt)
    else:
        v.vel = max(-6., v.vel - 4 * dt)


def soltar(v, dt, fuerza=1.8):
    v.vel -= math.copysign(min(abs(v.vel), fuerza * dt), v.vel)


def danar(p, v, dano, actor):
    if actor is None:
        p.danar_vehiculo(v, dano)
    else:
        p.danar_vehiculo(v, dano, responsable=False, autor=None)


def herir(p, actor, dano):
    if actor is None:
        p.danar_jugador(dano, None)
    else:
        p.herir_por_otro(actor, dano, None)


def golpe_otro(p, v, otro, dano, patrulla, actor):
    if actor is None:
        return VD.dano_del_chofer(p, v, otro, dano, patrulla)
    antes = otro.salud
    p.danar_vehiculo(otro, dano, responsable=False, autor=actor)
    if patrulla:
        VD.impacto(p, v, otro, antes, actor, tipo="choque")
    return True


def mover(self, v, dt, t, actor=None, caida=None):
    giro = (1 if pygame.K_RIGHT in t else 0) - (1 if pygame.K_LEFT in t else 0)
    mar = self.mundo.tipo == "mar"
    if giro:
        antes = M.cardinal(v.rumbo)
        pivota = (v.modelo.get("giro_cero") and not mar and not getattr(v, "motor_apagado", False)
                  and not getattr(v, "seco", False) and not getattr(v, "rv_averiado", False))
        factor = 1. if pivota else min(1.0, abs(v.vel) / 5.0 + (0.35 if mar else 0))
        v.rumbo = (v.rumbo + giro * (55 if mar else 80) * dt * factor * (1 if v.vel >= 0 else -1)) % 360
        if M.cardinal(v.rumbo) != antes:
            self.decir(M.cardinal(v.rumbo).capitalize(), True)
    rad = math.radians(v.rumbo)
    sx, sy = math.sin(rad), math.cos(rad)
    nx, ny = v.x + sx * v.vel * dt, v.y + sy * v.vel * dt
    s = self.mundo.superficie(nx, ny)
    if v.modelo.get("vuela") and float(getattr(v, "alt", 0.0)) > 0 and not agua_libre.en_agua(self, v):
        # La acera exterior sigue siendo transitable a pie, pero no amplía el espacio aéreo.
        if s == "fuera" or not (0 <= nx <= self.mundo.ancho and 0 <= ny <= self.mundo.alto):
            v.x = max(0., min(v.x, self.mundo.ancho))
            v.y = max(0., min(v.y, self.mundo.alto))
            if self.vuelo_real():                            # el borde de la localidad: de aquí sale la travesía a otra
                self.vuelo_borde(v, actor=actor)
                return
            v.vel = 0.0
            self.decir(tr("Fin del mapa. Da la vuelta, o usa un helipuerto para volar a otra localidad."))
            return
        v.x, v.y = nx, ny
        v.dir = M.dir_de_rumbo(v.rumbo)
        return
    if mar:
        if s != "agua":
            if actor is None and self.sis.mar_abierto.borde(v, nx, ny, s):
                return
            imp = abs(v.vel)
            if imp > 2:
                self.son("choque" if imp > 8 else "choque_leve")
                danar(self, v, imp * 1.2 * self._golpe(v), actor)
                self.decir(tr("¡Encallas en la arena de una isla!") if s == "arena" else tr("Fin del mapa: aquí empieza el océano abierto. Da la vuelta."))
            v.vel = -v.vel * 0.2
            return
        v.x, v.y = nx, ny
        v.dir = M.dir_de_rumbo(v.rumbo)
        return
    if s in ("pared", "fuera"):
        imp = abs(v.vel)
        if imp > 2:
            fg = self._golpe(v)                              # con la suspensión reforzada el golpe hace menos daño, y suena más seco y más bajo
            self.son("choque" if imp > 8 else "choque_leve", vol=0.5 + 0.5 * fg, tono=0.8 + 0.2 * fg)
            if s == "pared":
                IU.choque(self, v, imp)
            danar(self, v, imp * 1.3 * fg, actor)
            if (self.mt_caida(v, imp) if actor is None else caida is not None and caida(v, imp)):
                return
            if imp > 12:
                herir(self, actor, imp * 0.6 * fg)
            self.app.vibrar(min(1.0, imp / 12.0), 0.6, 350)
            self.decir(tr("¡Te estrellas contra una pared!") if s == "pared" else tr("Fin de la ciudad."), prioridad="urgente")
        v.vel = -v.vel * 0.25
        return
    v.x, v.y = nx, ny
    if s in ("hierba", "arena") and v.modelo["id"] != "todoterreno" and not v.modelo.get("campo"):      # los de campo, como la trail, no se frenan
        v.vel *= max(0.0, 1.0 - 0.8 * dt)
    v.dir = M.dir_de_rumbo(v.rumbo)
    # aviso de bordillo: suena por el lado en el que se acaba la calzada
    avisos = self if actor is None else v
    avisos.t_bordillo = getattr(avisos, 't_bordillo', 0.) - dt
    if avisos.t_bordillo <= 0 and abs(v.vel) > 2:
        avisos.t_bordillo = 0.3
        for lado in (-1, 1):
            lx = v.x + sx * 4 + sy * 3.5 * lado
            ly = v.y + sy * 4 - sx * 3.5 * lado
            if self.mundo.superficie(lx, ly) != "calzada":
                self.son("bordillo", pan=0.85 * lado, vol=0.6, cat="interfaz")
                self.app.vibrar(0.5 if lado < 0 else 0.0, 0.0 if lado < 0 else 0.5, 120)
    if actor is None and self.libre_temp and s == "calzada" and self.cfg["conduccion"] == "asistida" and not conduccion_cardinal.libre(self):
        t_, idx, dist = self.mundo.via_cercana(v.x, v.y)
        eje = 90 if t_ == "H" else 0
        desv = abs(M.norm180(v.rumbo - eje))
        if min(desv, 180 - desv) < 35 and dist < M.CALZADA:
            self.libre_temp = False
            self._alinear(v)
            v.aviso_cruce = None
            self.decir(tr('De nuevo en {nombre_via}. Conducción asistida.').format(nombre_via=(self.mundo.nombre_via(t_, idx))))


def choques(self, v, actor=None, caida=None):
    if actor is None and trucos_contacto.choque(self, v):
        return
    if v.t_choque > self.t or self.en_el_aire(v):
        return
    for o in self.vehiculos:
        if o is v or o.muerto or getattr(o, "volando", False) or getattr(o, "remolcado_por", None) is v:
            continue
        if abs(posicion(self, v)[2] - posicion(self, o)[2]) > 2.5:
            continue
        if abs(o.x - v.x) < 4 and abs(o.y - v.y) < 4 and o.dist(v.x, v.y) < 3.4:
            rad = math.radians(v.rumbo)
            rel = v.vel - (o.vel * math.cos(math.radians(o.rumbo - v.rumbo)) if o.ia not in ("aparcado", None) else 0.0)
            imp = abs(rel)
            if imp < 1.5:
                continue
            delante = (o.x - v.x) * math.sin(rad) + (o.y - v.y) * math.cos(rad)
            if (delante > 0.3 and rel < 0) or (delante < -0.3 and rel > 0):
                continue                                     # se están separando: el de delante va más rápido, o tú dejas atrás al de detrás
            if not VD.chofer_npc(self, v) and NC.blanco_protegido(self, o):
                continue
            v.t_choque = self.t + 0.6
            IU.choque(self, v, imp)
            fg = self._golpe(v)
            self.son("choque" if imp > 8 else "choque_leve", xy=(o.x, o.y), ref=10, vol=0.5 + 0.5 * fg, tono=0.8 + 0.2 * fg)
            self.app.vibrar(min(1.0, imp / 14.0), 0.5, 300)
            pv, po, pj = self.mt_choque(v, o)
            if actor is None and not VD.chofer_npc(self, v):
                self.mt_tirar(v, o, imp)
            danar(self, v, imp * pv * (0.4 if o.tag == "objetivo" else 0.6) * (1 - 0.03 * self.nivel("conduccion") if actor is None else 1) * (1 - self.sis.habilidades.extra("choques") if actor is None else 1) * fg, actor)
            # La patrulla frenará al 60 % tras el golpe; se conserva el mismo criterio de culpa.
            culpa_patrulla = o.ia == "policia" and (delante > 0.3 or o.vel * 0.6 < 0.5)
            pasajero = golpe_otro(self, v, o, imp * po * (2.2 if o.tag == "objetivo" and not getattr(o, "no_embestir", False) else 1.4), culpa_patrulla, actor)
            if not (pasajero and culpa_patrulla):
                self.sis.socorro.golpe(v, o, imp, actor)
            if (self.mt_caida(v, imp, vehiculo=True) if actor is None else caida is not None and caida(v, imp)):
                pass
            elif imp * pj > 14:
                herir(self, actor, imp * 0.4 * fg * pj)
            atras = -1 if v.vel > 0 else 1
            v.x += math.sin(rad) * 1.5 * atras
            v.y += math.cos(rad) * 1.5 * atras
            v.vel *= 0.35
            if o.ia in ("trafico", "huida", "policia"):
                o.vel = max(o.vel, min(o.vel + imp * 0.4, 30)) if o.ia == "huida" else o.vel * 0.6
            if o.ia == "trafico":
                self.son(o.modelo.get("claxon", "claxon"), xy=(o.x, o.y))
            if o.ia == "policia" and (delante > 0.3 or o.vel < 0.5) and not pasajero and not self.sis.policia_servicio.choque_perdonado(imp):  # quien conduce responde del golpe
                if policia_personal.pacifico(self, o):
                    policia_personal.provocar(self, o)
                self.delito(1, tr("chocar contra un coche patrulla"), siempre=True)
            return
    if abs(v.vel) > 3:
        for p in self.personas:
            if (not p.muerto and p.tipo not in ("aliado", "perro") and abs(p.x - v.x) < 3 and abs(p.y - v.y) < 3
                    and not getattr(p, "_aliado_alienigena", None)
                    and p.dist(v.x, v.y) < 2.3 and abs(posicion(self, v)[2] - posicion(self, p)[2]) <= 2.5):
                pasajero = actor is not None or VD.chofer_npc(self, v)
                if (actor is not None or not pasajero) and NC.blanco_protegido(self, p):
                    continue
                if not pasajero and self.cfg["atropello_escena"]:
                    # Una sola fuente de daño. La escena añade el desplazamiento y el botín.
                    impacto = realismo_npc.impacto if self.cfg["atropellos_realistas"] else None
                    self.vc_atropellar(v, p, impacto=impacto)
                    continue
                self.son("golpe", xy=(p.x, p.y))
                if not realismo_npc.impacto(self, p, v, responsable=not pasajero):
                    if pasajero:
                        self.herir_por_otro(p, abs(v.vel) * 8, actor if actor is not None else VD.conductor(self, v))
                    else:
                        self.danar_persona(p, abs(v.vel) * 8, atropello=True)
                v.vel *= 0.8
