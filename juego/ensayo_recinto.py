"""Regreso a la entrada, transporte interior y vueltas libres con el reloj del recinto."""
import math

import pygame

from . import espiritu_estado, menus, movimiento_modos, edificios
from .i18n import tr


def pista(l):
    return edificios.es_pista(l)


def admite(p, l):
    return p.truco_en_vehiculo_al_sitio() or pista(l)


def visita(s):
    return (s is not None and getattr(s, "acceso_libre", False) and not s.terminada
            and getattr(s.p, "_combate_interior", None) is s and s.control.host is None
            and s.p.app.partida is s.p and not s.p.transicion and s.control_valido())


def desde_inventario(p):
    s = getattr(p, "_combate_interior", None)
    if (visita(s) and s._contexto is None and p.app.pila[-1] is s and p.mundo is s.mundo.origen
            and p.mundo.lugares.get(s.l.id) is s.l and admite(p, s.l)
            and not espiritu_estado.en_espiritu(p) and p.j.salud > 0):
        return s
    return None


def cambiar(s, v):
    s.vehiculo_visita = v
    s.cancelar_destino()
    s._pulso_interior = s._tope_interior = None
    movimiento_modos.limpiar(s.app)
    s.ensayo = Ensayo(s)
    if v and s.ensayo.puntos:
        s.p.decir(s.ensayo.guia())


def ayuda():
    return tr("Escape abre la pausa. Mayúsculas Escape vuelve al menú de la entrada. L enumera los puntos. "
              "Con I, Vehículos, puedes sacar un vehículo aquí si se permite conducir. F lo devuelve al inventario.")


def tecla(s, ev):
    if not visita(s):
        return False
    app, p, v = s.app, s.p, s.p.j.veh
    if ev.key == pygame.K_ESCAPE:
        if getattr(ev, "mod", 0) & pygame.KMOD_SHIFT:
            app.cerrar(s)
            return True
        from . import menus_juego
        menus_juego.pausa(p)
        pausa = app.pila[-1]

        def volver():
            if app.pila[-2:] == [s, pausa] and visita(s):
                app.cerrar(pausa)
                if app.pila and app.pila[-1] is s:
                    app.cerrar(s)

        menus.ampliar_menu(pausa, "entrada_recinto", lambda: [menus.Opcion(
            tr("Volver a la entrada de {lugar}").format(lugar=s.l.nombre), volver, ayuda=ayuda())])
        return True
    if ev.key == pygame.K_f and v is not None and getattr(v, "vehiculo_inventario", None):
        if (getattr(ev, "nueva_pulsacion", True) and not ev.mod and s._contexto is None
                and not p.vuelo_alt() and not getattr(v, "profundidad", 0)
                and not getattr(v, "pasajeros", None) and not p.trabajo):
            puerta = p.j.x, p.j.y, p.j.rumbo
            p.salir_vehiculo()
            p.j.x, p.j.y, p.j.rumbo = puerta
            cambiar(s, None)
            p.decir(tr("Vehículo guardado. Sigues a pie dentro del edificio."), True)
        else:
            p.decir(tr("Vuelve a la entrada con Mayúsculas Escape para bajar del vehículo."), True)
        return True
    return False


class Ensayo:
    """Las vueltas de exhibición nunca alteran el palmarés ni cobran una inscripción."""
    def __init__(self, s):
        self.s = s
        self.puntos = s.plano.datos.get("circuito", ()) if s.plano else ()
        self.indice = self.vueltas = 0
        self.tiempo = 0.
        self.piloto = None
        self.meta = 0
        self.exhibiciones = 0

    def guia(self):
        s = self.s
        if not self.puntos:
            return ""
        if not s.control.vehiculo():
            return tr("Pista de prácticas. Puedes ver a los pilotos o elegir un vehículo con I.")
        x, y = self.puntos[self.indice]
        rumbo = round(math.degrees(math.atan2(x - s.xy[0], y - s.xy[1]))) % 360
        nombre = tr(s.plano.puntos[self.indice + 1]["nombre"])
        return tr("Práctica libre. {punto}, {d} metros, rumbo {r}.").format(
            punto=nombre, d=round(math.dist(s.xy, (x, y)), 1), r=rumbo)

    def paso(self, dt):
        s = self.s
        if not self.puntos:
            return
        if s.control.vehiculo():
            self.tiempo += dt
            if math.dist(s.xy, self.puntos[self.indice]) <= 2:
                llegada = self.indice == 0
                self.indice = (self.indice + 1) % len(self.puntos)
                aviso = ""
                if llegada:
                    if getattr(self, "en_marcha", False):
                        self.vueltas += 1
                        aviso = tr("Vuelta {n} en {t} segundos. ").format(n=self.vueltas, t=round(self.tiempo, 2))
                    self.en_marcha = True
                    self.tiempo = 0.
                s.p.son("notificacion", cat="interfaz")
                s.p.decir(aviso + self.guia(), True)

    def exhibicion(self, dt):
        """El piloto sigue la pista solo mientras está presente y el mundo avanza."""
        if not self.puntos or dt <= 0:
            return
        s = self.s
        personal = s.p.sis.interiores_fisicos.personal
        q = self.piloto
        if q is None or q not in s.gente or q.muerto:
            q = next((a for a in s.gente if not a.muerto and personal.habitante(s.l, a)), None)
            self.piloto, self.meta = q, 0
        if (not q or q.tipo != "civil" or getattr(q, "de_banda", False) or q.hostil or q.estado in ("ataca", "huye", "sigue") or q.salud <= 0 or q is s.control.host
                or any(getattr(q, k, False) for k in ("rendido", "dormido", "ko", "inconsciente", "t_gas", "reducido"))):
            return
        x, y = self.puntos[self.meta]
        dist = math.hypot(x - q.x, y - q.y)
        if dist < .5:
            self.meta = (self.meta + 1) % len(self.puntos)
            if self.meta == 1 and getattr(self, "salida", False):
                self.exhibiciones += 1
                s.p.decir(tr("{nombre} completa otra vuelta de exhibición.").format(nombre=q.nombre),
                          prioridad="secundario")
            self.salida = True
            return
        paso = min(1., dt * 6. / dist)
        xy = q.x + (x - q.x) * paso, q.y + (y - q.y) * paso
        if s.mundo.transitable(*xy):
            q.x, q.y = xy
