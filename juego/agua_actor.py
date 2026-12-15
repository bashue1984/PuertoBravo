"""Agua para la Persona controlada: aire, aliento y daño pertenecen al NPC."""
import math

import pygame

from . import control_actor as A, movimiento_modos as MM, mundo as M, posesion_estado as PE
from . import agua_libre
from .i18n import tr
from .ajustes import Ajustes

AJ = Ajustes("posesion", {
    "nado_velocidad": 1.7, "buceo_velocidad": 1.1, "nado_gasto": 1.1, "nado_reposo": .35,
    "aire_segundos": 30., "aire_recuperar": 12., "aire_dano": 15., "ahogo_dano": 15.,
    "ahogo_intervalo": 1., "muelle_distancia": 30.,
})


def en_agua(p, q):
    return p.mundo.tipo == "mar" and p.mundo.superficie(q.x, q.y) == "agua"


def estado(q):
    e = A.estado(q)
    if not isinstance(e.get("agua"), dict):
        e["agua"] = {"aire": 100., "buceando": False, "brazada": 0., "ahogo": 0.}
    return e["agua"]


def entrar(p, q):
    if not en_agua(p, q):
        return False
    e = estado(q)
    e.setdefault("entrada", [q.x, q.y])
    p.son("salpicadura", xy=(q.x, q.y), vol=.6)
    return True


def bucear(p, q):
    if not PE.dirigido(p, q) or not en_agua(p, q) or A.inmovil(p, q) or p.truco_tiempo(1.) <= 0:
        return False
    e = estado(q)
    e["buceando"] = not e.get("buceando", False)
    p.son("salpicadura", xy=(q.x, q.y), vol=.5)
    p.decir(tr("El cuerpo se sumerge con su aire limitado.") if e["buceando"] else tr("El cuerpo vuelve a la superficie."), True)
    return True


def mover(p, q, dt):
    superficie_actual = p.mundo.superficie(q.x, q.y)
    if p.mundo.tipo != "mar" or superficie_actual not in ("agua", "arena"):
        return False
    agua = superficie_actual == "agua"
    dt = max(0., min(.05, A.numero(dt)))
    if dt <= 0:
        return True
    e, fisico = estado(q), A.estado(q)
    t = MM.entrada(p, p.app.teclas)
    dx = dy = 0.
    if not A.inmovil(p, q):
        if MM.preferencia(p, "agua") == "brujula":
            k = MM.direccion(p, t)
            if k is not None:
                fisico["rumbo"] = MM.RUMBOS[k]
                rad = math.radians(fisico["rumbo"])
                dx, dy = math.sin(rad), math.cos(rad)
        else:
            rad = math.radians(A.numero(fisico.get("rumbo")))
            av = int(pygame.K_UP in t) - .6 * int(pygame.K_DOWN in t)
            dx, dy = math.sin(rad) * av, math.cos(rad) * av
    if not agua:
        e["buceando"] = False
    velocidad = (AJ("buceo_velocidad") if e.get("buceando") else AJ("nado_velocidad")) if agua else max(.1, A.numero(q.vel, 1.3))
    nx, ny = q.x + dx * velocidad * dt, q.y + dy * velocidad * dt
    superficie = p.mundo.superficie(nx, ny)
    se_mueve = bool(dx or dy)
    if superficie == "agua" or superficie == "arena" and not e.get("buceando"):
        q.x, q.y = nx, ny
    e["brazada"] = max(0., A.numero(e.get("brazada")) - dt)
    if agua and se_mueve and e["brazada"] <= 0:
        e["brazada"] = .85
        p.son("brazada", xy=(q.x, q.y), vol=.3 if e.get("buceando") else .7)
    if agua:
        fisico["aliento"] = max(0., A.numero(fisico.get("aliento")) - (AJ("nado_gasto") if se_mueve else AJ("nado_reposo")) * dt)
    else:
        fisico["aliento"] = min(100., A.numero(fisico.get("aliento")) + A.AJ("recuperar_aliento") * dt)
    aire = max(0., min(100., A.numero(e.get("aire"), 100.)))
    if e.get("buceando"):
        aire = max(0., aire - dt * 100. / max(.01, AJ("aire_segundos")))
        if aire <= 0:
            e["buceando"] = False
            p.herir_por_otro(q, AJ("aire_dano"), None)
            p.decir(tr("El cuerpo sube a la superficie tragando agua."), True)
    else:
        aire = min(100., aire + AJ("aire_recuperar") * dt)
    e["aire"] = aire
    if agua and fisico["aliento"] <= 0:
        e["ahogo"] = A.numero(e.get("ahogo")) + dt
        if e["ahogo"] >= max(.01, AJ("ahogo_intervalo")):
            e["ahogo"] -= max(.01, AJ("ahogo_intervalo"))
            p.herir_por_otro(q, AJ("ahogo_dano"), None)
    fisico["ataque"] = max(0., A.numero(fisico.get("ataque")) - dt)
    if pygame.K_SPACE in t and not q.muerto:
        A.atacar(p, q, automatico=True)
    return True


def muelle(p, q):
    sitios = [l for l in p.mundo.lugares.values() if l.get("a_lugar") and l.get("a_mapa") in p.mapas
              and math.dist((q.x, q.y), (l.x, l.y)) <= AJ("muelle_distancia")]
    return min(sitios, key=lambda l: q.dist(l.x, l.y)) if sitios else None


def viajar(p, q, v=None, lugar=None):
    l = lugar or muelle(p, q)
    if (not PE.dirigido(p, q) or p.truco_tiempo(1.) <= 0 or A.inmovil(p, q)
            or l is None or p.lugares.get(l.id) is not l or p.mundo.lugares.get(l.id) is not l
            or l.mapa != p.mundo.id or q.dist(l.x, l.y) > AJ("muelle_distancia")
            or v is not None and (getattr(v, "conductor", None) is not q or v not in p.vehiculos
                or not v.modelo.get("barco") or abs(v.vel) > 3 or A.numero(getattr(v, "alt", 0)) != 0)):
        return False
    mar = p.mundo.tipo != "mar"
    destino = agua_libre._destino(p, l, mar)
    if destino is None or destino.get("a_lugar") != l.id or destino.get("a_mapa") != p.mundo.id:
        return False
    mapa = p.mapas[destino.mapa]
    if mar:
        x, y, _ = mapa.plaza_junto_a(destino)
        if mapa.superficie(x, y) != "agua":
            return False
    else:
        if v is None and estado(q).get("buceando"):
            return False
        x, y = mapa.punto_libre(destino.x, destino.y)
    if not p.sis.viaje_poseido.cambiar(q, mapa, x, y, v):
        return False
    if v is not None:
        v._agua_libre = mar
        v.alt, v.fase = 0., "tierra"
        if mar:
            v.rumbo = M.rumbo_a(mapa.ancho / 2 - x, mapa.alto / 2 - y)
            v.dir = M.dir_de_rumbo(v.rumbo)
        A.estado(q)["rumbo"] = v.rumbo
    elif mar:
        entrar(p, q)
    else:
        A.estado(q).pop("agua", None)
    p.sis.posesion.antes_guardar()
    p.son("salpicadura" if mar else "lugar_embarcadero", cat="interfaz")
    p.decir(tr("{nombre} llega a {lugar} con sus pertenencias y sus límites físicos.").format(nombre=q.nombre, lugar=destino.nombre), True)
    return True
