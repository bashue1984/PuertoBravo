"""Bañistas y tripulaciones locales en las aguas navegables de cualquier época."""
import math
import random

from . import agua_libre, charla, flota_local, vigilancia_bugs
from .entidades import Persona, Vehiculo
from .i18n import tr


def _persona(x, y, puesto):
    q = Persona("civil", x, y)
    f = charla.ficha(q)
    q.nombre = puesto.format(n=f["nombre"])
    q.estado = "quieto"
    return q


def embarcar(v):
    capitan = _persona(v.x, v.y, tr("{n}, al timón"))
    v.conductor = capitan
    v.pasajeros = [capitan]
    if v.modelo.get("plazas", 2) > 1 and not v.modelo.get("moto"):
        v.pasajeros.append(_persona(v.x, v.y, tr("{n}, de paseo en barco")))
    for q in v.pasajeros:
        q.veh = v


def navegantes(p, v, velocidad):
    if not getattr(v, "paseo_agua", False):
        return velocidad
    if getattr(v, "conductor", None) is None or v.conductor.muerto:
        return 0.
    # El patrón reduce antes de cruzarse con un bañista o de conversar de barco a barco.
    if v.dist(*p.pos()) < 12 and (p.nadando or p.j.veh and abs(p.j.veh.vel) < 1.2):
        return 0. if v.dist(*p.pos()) < 4 else min(.7, velocidad)
    return velocidad


def nadar(p, q, dt):
    if not getattr(q, "paseo_agua", False) or q.hostil or q.estado != "quieto" or getattr(q, "veh", None):
        return False
    if not agua_libre.agua_real(p, q.x, q.y):
        q.nadando = q.paseo_agua = False
        return False
    if q.dist(*p.pos()) <= 3.5:
        return True
    a = q.u
    x, y = q.x + math.cos(a) * q.vel * dt, q.y + math.sin(a) * q.vel * dt
    if agua_libre.agua_real(p, x, y) and not any(not v.muerto and v.dist(x, y) < 3 for v in p.vehiculos):
        q.x, q.y = x, y
        q.u += dt * .12 * q.sentido
    else:
        q.u += math.pi / 2
    return True


def banistas(p, x, y):
    if sum(bool(getattr(q, "paseo_agua", False)) and not q.muerto for q in p.personas) >= 3:
        return
    for _ in range(8):
        a, d = random.uniform(0, math.tau), random.uniform(9, 30)
        bx, by = x + math.sin(a) * d, y + math.cos(a) * d
        if (agua_libre.agua_real(p, bx, by) and all(v.dist(bx, by) > 5 for v in p.vehiculos)
                and all(q.dist(bx, by) > 4 for q in p.personas)):
            q = _persona(bx, by, tr("{n}, nadando"))
            q.u, q.vel, q.sentido = a, .85, random.choice((-1, 1))
            q.nadando = q.paseo_agua = True
            p.personas.append(q)
            return


def poblar(p, x, y):
    m = p.mundo
    local = agua_libre.local(p)
    if local:
        banistas(p, x, y)
    for v in list(p.vehiculos):
        if v.ia == "barco" and v.dist(x, y) > 500 and not vigilancia_bugs.conservar(p, v):
            p.quitar_vehiculo(v)
    barcos = sum(1 for v in p.vehiculos if v.ia == "barco")
    if barcos >= m.trafico:
        return
    a = random.uniform(0, math.tau)
    paseo = local and not barcos
    d = random.uniform(22, 48) if paseo else random.uniform(180, 380)
    bx, by = x + math.sin(a) * d, y + math.cos(a) * d
    if not m.transitable(bx, by) or local and not agua_libre.agua_real(p, bx, by):
        return
    ids = [i for i in m.barrios[0]["vehiculos"] if i in p.modelos] or ["lancha"]
    ids = flota_local.trafico(p, ids, "agua")
    v = Vehiculo(p.modelos[random.choice(ids)], bx, by, 0, "barco")
    v.ocupado = True
    v.rumbo = random.uniform(0, 360)
    v.destino = m.punto_libre(random.uniform(0, m.ancho), random.uniform(0, m.alto))
    v.vel_obj = 1. if paseo else random.uniform(5, 10)
    if local:
        v.paseo_agua = True
        embarcar(v)
    p.vehiculos.append(v)
