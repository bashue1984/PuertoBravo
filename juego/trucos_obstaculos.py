"""Obstáculos locales del jugador y detonación voluntaria de controles policiales.

Cada mapa conserva una lista limitada de posiciones. Los cruces se comprueban
contra el segmento recorrido, no solo contra la posición final del personaje.
No se modifica el mapa ni se crean vehículos ficticios para representar barreras.
"""
import math
import random

from .i18n import tr
from .trucos_ajustes import AJ


def local(p):
    return (not getattr(p, "en_servidor", False) and not p.online_activo()
            and not p.es_anfitrion() and getattr(p.app, "enlace", None) is None)


def activo(p):
    return local(p) and p.truco("obstaculos_jugador")


def _estado(p):
    return p.tru().setdefault("obstaculos", {"siguiente": 0, "mapas": {}})


def _lista(p):
    return _estado(p)["mapas"].setdefault(p.mundo.id, [])


def desplegar(p, clase):
    if not activo(p):
        return tr("Primero pon el truco de obstáculos del jugador en una partida local.")
    if clase not in ("pinchos", "barrera"):
        return ""
    from .trucos_contacto import altura
    v = p.j.veh
    if p.mundo.tipo in ("mar", "recinto") or altura(p, v) > 2.5 or getattr(p, "interior", None):
        return tr("Coloca los obstáculos en el suelo, fuera de los interiores y del agua.")
    x, y = p.pos()
    rumbo = v.rumbo if v is not None else p.j.rumbo
    r = math.radians(rumbo)
    x += math.sin(r) * AJ("obstaculos_delante")
    y += math.cos(r) * AJ("obstaculos_delante")
    if not p.mundo.transitable(x, y) or p.mundo.superficie(x, y) in ("agua", "mar", "fuera", "pared"):
        return tr("No hay suelo libre delante para colocar el obstáculo.")
    filas = _lista(p)
    limite = max(1, min(100, AJ.entero("obstaculos_max")))
    if len(filas) >= limite:
        return tr("Ya hay {n} obstáculos tuyos en este mapa. Retíralos antes de colocar más.").format(n=limite)
    d = _estado(p)
    d["siguiente"] += 1
    filas.append({"id": d["siguiente"], "tipo": clase, "x": x, "y": y,
                  "radio": max(.5, min(12., AJ("obstaculos_radio")))})
    sincronizar(p)
    p.son("pinchos" if clase == "pinchos" else "choque_leve", xy=(x, y), vol=.5)
    return tr("Colocas pinchos delante de ti.") if clase == "pinchos" else tr("Colocas una barrera delante de ti.")


def quitar(p):
    if not local(p):
        return tr("Los obstáculos del jugador solo se cambian en una partida local.")
    n = len(_lista(p))
    _lista(p).clear()
    sincronizar(p)
    return tr("Retiras {n} obstáculos tuyos de este mapa.").format(n=n)


def sincronizar(p):
    """Representaciones normales del radar; nunca son botín ni modifican la calzada."""
    from .entidades import Objeto
    filas = _lista(p) if activo(p) else []
    actuales = {o["id"]: o for o in filas}
    vistos = set()
    for o in list(p.objetos):
        token = getattr(o, "tr_obstaculo", None)
        if token is None:
            continue
        if getattr(o, "tr_obstaculo_mapa", None) != p.mundo.id or token not in actuales or token in vistos:
            if o.canal:
                o.canal.parar()
            p.objetos.remove(o)
        else:
            vistos.add(token)
    for d in filas:
        if d["id"] not in vistos:
            nombre = tr("Tus pinchos") if d["tipo"] == "pinchos" else tr("Tu barrera")
            o = Objeto("obstaculo", nombre, d["x"], d["y"])
            o.tr_obstaculo, o.tr_obstaculo_mapa, o.no_auto = d["id"], p.mundo.id, True
            p.objetos.append(o)


def _distancia(a, b, x, y):
    dx, dy = b[0] - a[0], b[1] - a[1]
    den = dx * dx + dy * dy
    t = max(0., min(1., ((x - a[0]) * dx + (y - a[1]) * dy) / den)) if den else 0.
    return math.hypot(a[0] + dx * t - x, a[1] + dy * t - y)


def _cruzados(p, antes, despues):
    for o in _lista(p):
        # Quien ya estaba dentro puede salir; nunca se encierra a un NPC al desplegar encima.
        inicio = math.hypot(antes[0] - o["x"], antes[1] - o["y"])
        fin = math.hypot(despues[0] - o["x"], despues[1] - o["y"])
        if inicio <= o["radio"] and fin >= inicio:
            continue
        if _distancia(antes, despues, o["x"], o["y"]) <= o["radio"]:
            yield o


def persona(p, q, antes):
    if not activo(p) or q.muerto or q not in p.personas or q.tipo in ("aliado", "perro") or p._va_contigo(q):
        return False
    if p.j.veh and q in getattr(p.j.veh, "pasajeros", ()):
        return False
    if any(_cruzados(p, antes, (q.x, q.y))):
        q.x, q.y = antes
        return True
    return False


def vehiculo(p, v, antes):
    if not activo(p) or v is p.j.veh or v.muerto:
        return False
    from .trucos_contacto import altura
    if altura(p, v) > 2.5 or v.modelo.get("barco"):
        return False
    from . import persecucion, sistemas
    bloqueado = False
    for o in _cruzados(p, antes, (v.x, v.y)):
        if o["tipo"] == "barrera":
            v.x, v.y = antes
            v.vel = 0.
            bloqueado = True
            break
        if not getattr(v, "pinchada", False):
            prob = max(0., persecucion.AJ("pinchos_prob") / 100.) * sistemas.factor_pinchazo(v)
            if random.random() < prob:
                v.pinchada = v.pinchos = True
                v.vel *= persecucion.factor_pinchos_velocidad(v)
                p.son("pinchazo", xy=(v.x, v.y))
    return bloqueado


def con_proteccion(p, causa, funcion, *args):
    """Solo el daño de esta causa; no altera las opciones ni las defensas de nadie."""
    anterior = getattr(p, "_tr_contacto_explosion", None)
    if causa and local(p):
        p._tr_contacto_explosion = dict(causa, vehiculo=causa.get("vehiculo") if causa.get("vehiculo") is p.j.veh else None)
    try:
        return funcion(*args)
    finally:
        p._tr_contacto_explosion = anterior


def explosion_secundaria(p, v):
    causa = v.__dict__.pop("_tr_obstaculo_proteccion", None)
    if not causa or not local(p):
        return False
    from .trucos_contacto import altura
    causa = dict(causa, origen=(v.x, v.y, altura(p, v)), radio=8.)
    con_proteccion(p, causa, p.explotar, v)          # consumida antes de entrar: una sola explosión normal
    return True


def _controles(p):
    vistos = set()
    for c in [getattr(p, "pol_control", None), *getattr(p, "pol_salidas", {}).values()]:
        if isinstance(c, dict) and id(c) not in vistos and not c.get("roto"):
            vistos.add(id(c))
            yield c


def _detonar(p, c):
    if c.get("roto"):
        return False
    from . import trucos_contacto
    c["roto"], c["t_fin"] = True, p.t + 8
    p._pol_callar(c)
    p.j.stats["controles_rotos"] = p.j.stats.get("controles_rotos", 0) + 1
    anterior = getattr(p, "_tr_contacto_explosion", None)
    tripulacion = trucos_contacto._tripulacion(p, p.j.veh) + tuple(q for q in p.personas if q.tipo in ("aliado", "perro"))
    p._tr_contacto_explosion = {"vehiculo": p.j.veh, "tripulacion": tripulacion,
                               "origen": (c["x"], c["y"], 0.), "proteger_jugador": True,
                               "radio": AJ("obstaculos_explosion")}
    try:
        from .trucos_armas import altura_libre
        p._estallar({"x": c["x"], "y": c["y"], "radio": AJ("obstaculos_explosion"),
                     "dano": AJ("obstaculos_dano"), "arma": None,
                     "jugador": True, "tr_alcance": altura_libre(p, jugador=True)})
    finally:
        p._tr_contacto_explosion = anterior
    p.truco_hecho(tr("El control policial tocado explota."))
    return True


def espacio(p):
    if not local(p) or p.j.veh is not None or not p.truco("detonar_vehiculo_al_tocar"):
        return False
    from .trucos_contacto import altura
    xyz = (*p.pos(), altura(p))
    candidatos = [c for c in _controles(p) if math.dist(xyz, (c["x"], c["y"], 0.)) < 2.3]
    return _detonar(p, min(candidatos, key=lambda c: math.dist(xyz, (c["x"], c["y"], 0.)))) if candidatos else False


def choque(p, v, control=None):
    if not local(p) or v is not p.j.veh or v.muerto or not p.truco("choque_explosivo"):
        return False
    from . import persecucion
    from .trucos_contacto import altura
    # Usa el radio físico del control normal: no espera a atravesar su colisión de 6,5 m.
    radio = persecucion.AJ("control_radio")
    if v.t_choque > p.t or abs(v.vel) < 1.5:
        return False
    r = math.radians(v.rumbo)
    for c in [control] if control is not None else _controles(p):
        if c.get("roto") or math.dist((v.x, v.y, altura(p, v)), (c["x"], c["y"], 0.)) >= radio:
            continue
        delante = (c["x"] - v.x) * math.sin(r) + (c["y"] - v.y) * math.cos(r)
        if (delante > .3 and v.vel < 0) or (delante < -.3 and v.vel > 0):
            continue
        v.t_choque = p.t + .6
        return _detonar(p, c)
    return False
