"""Visitas sin desmontar. Se conserva el vehículo real, no una copia del conductor."""
import math

import pygame

from . import movimiento_modos as MM
from .i18n import tr

ALCANCE_GPS = 45.


def puerta_gps(p):
    """Solo el destino actual, no cualquier establecimiento en un radio de 45 m."""
    g, v = getattr(p, "gps", None), p.j.veh
    if (not g or v is None or g.get("sigue") is not None or g.get("cosa") is not None
            or g.get("mapa", p.mundo.id) != p.mundo.id or not p.truco_en_vehiculo_al_sitio()
            or p.transicion or v.muerto or v.salud <= 0 or abs(v.vel) > 3
            or abs(getattr(v, "vz", 0.) or 0.) > 3):
        return None
    from . import combate_interiores as CI
    if not CI.local(p):
        return None
    cerca = p._lugar_del_gps()
    if (cerca is not None and (CI.es_edificio(cerca) or cerca.get("puerta_interior"))
            and math.dist(p.pos(), (cerca.x, cerca.y)) <= ALCANCE_GPS):
        return cerca
    return None


def radio(p, l, normal):
    return ALCANCE_GPS if l is not None and puerta_gps(p) is l else normal


def llegar(p, x, y):
    """El final de un trayecto local no es una orden de bajar del vehículo."""
    v = p.j.veh
    if v is None or not p.truco_en_vehiculo_al_sitio():
        return p.teletransportar(x, y)
    v.x, v.y = p.mundo.punto_libre(x, y)
    v.vel = v.vel_obj = 0.
    p.cruce_act = p.mundo.cruce(v.x, v.y)
    p.lugar_act = p.lugar_cercano(16)
    p.preparar_conduccion()


def relevar(p):
    """Solo cuando se confirma un salto o se pasa a otro vehículo, tras los cobros."""
    v = p.j.veh
    if v is None:
        return
    p.salir_vehiculo(forzado=True)
    if getattr(p, "tr_volador", None) is v:
        from . import trucos_mundo
        trucos_mundo.volar_sincronizar(p)
    v.vel_obj, v.vz, v.volando = 0., 0., False


def ayuda(s):
    s.p.decir(tr("Sigues a bordo. Las flechas te mueven dentro sin mover el vehículo fuera. "
                 "L enumera los puntos. Intro usa el cercano. Escape vuelve al menú del edificio."), True)


def mover(s, dt, tecla=None, hacia=None):
    """Desplazamiento lento en coordenadas del recinto, nunca en la calle."""
    p = s.p
    if (MM.controlador(p) is not s or not s.control_valido() or p.transicion
            or p.j.salud <= 0 or p.j.veh is None or p.j.veh.muerto):
        return
    from . import equipo_especial
    if equipo_especial.incapacitado(p, p.j):
        return
    if hacia is not None:
        dx, dy = hacia[0] - s.xy[0], hacia[1] - s.xy[1]
        distancia = math.hypot(dx, dy)
        if distancia > 0 and dt > 0:
            s.rumbo = math.degrees(math.atan2(dx, dy)) % 360
            fraccion = min(1., 4 * dt / distancia)
            punto = s.xy[0] + dx * fraccion, s.xy[1] + dy * fraccion
            if s.mundo.transitable(*punto):
                s.xy = punto
        return
    if tecla is None:
        tecla = MM.direccion(p, p.app.teclas)
        if tecla is None:
            s._pulso_interior = None
            return
        pulso = getattr(s, "_pulso_interior", None)
        if pulso and pulso[0] == tecla:
            dt, restante = max(0., dt - pulso[1]), pulso[1] - dt
            s._pulso_interior = (tecla, restante) if restante > 0 else None
    else:
        s._pulso_interior = (tecla, dt)
    if dt <= 0:
        return
    if MM.cardinal(p):
        s.rumbo = MM.RUMBOS[tecla]
    elif tecla in (pygame.K_LEFT, pygame.K_RIGHT):
        s.rumbo = (s.rumbo + (180 if tecla == pygame.K_RIGHT else -180) * dt) % 360
        return
    elif tecla == pygame.K_DOWN:
        dt = -dt
    x, y = s.xy
    rad = math.radians(s.rumbo)
    destino = x + math.sin(rad) * 4 * dt, y + math.cos(rad) * 4 * dt
    if s.mundo.transitable(*destino):
        s.xy = destino
        s._tope_interior = None
    elif getattr(s, "_tope_interior", None) != tecla:
        s._tope_interior = tecla
        p.app.son("menu_borde")
        p.decir(tr("Paso bloqueado. Prueba otra dirección."), True)
