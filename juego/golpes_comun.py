"""Lo común de los golpes, oficios y encargos de la 1.8.3 (golpes_oficios.py y sus módulos): el estado guardado de cada
uno, los objetos que suenan en el mapa y algunas utilidades de texto. Sin contenido: los números y las frases están en
data/datos/golpes_oficios.json, en la sección de cada módulo.
"""
import math
import random

from .i18n import tr
from .formato import euros  # noqa: F401  (la usan los demás módulos de golpes: C.euros)


def estado(p, clave, **defecto):
    """El diccionario guardado de una parte (j.golpes_oficios[clave]), con sus valores de serie puestos."""
    d = getattr(p.j, "golpes_oficios", None)
    if not isinstance(d, dict):
        d = p.j.golpes_oficios = {}
    e = d.get(clave)
    if not isinstance(e, dict):
        e = d[clave] = {}
    for k, v in defecto.items():
        if k not in e:
            e[k] = v() if callable(v) else v
    return e


def ahora(p):
    """El minuto absoluto de la partida."""
    return p.dia * 1440 + p.reloj


def hora(p):
    return (p.reloj // 60) % 24


def en_franja(p, desde, hasta):
    """¿La hora está entre desde y hasta (que puede pasar de medianoche)?"""
    h = hora(p)
    desde, hasta = int(desde) % 24, int(hasta) % 24
    return desde <= h < hasta if desde <= hasta else (h >= desde or h < hasta)


def lista_txt(cosas):
    cosas = [str(c) for c in cosas if str(c)]
    if not cosas:
        return ""
    return cosas[0] if len(cosas) == 1 else ", ".join(cosas[:-1]) + tr(" y ") + cosas[-1]


def pares(lineas):
    """«clave=número» de una lista de los datos: {clave: número}. Lo que viene mal no entra."""
    fuera = {}
    for x in lineas or []:
        k, _, v = str(x).partition("=")
        try:
            fuera[k.strip()] = float(v)
        except ValueError:
            continue
    return fuera


def por_id(lista, ident):
    return next((x for x in lista if x.get("id") == ident), None)


def textos(v):
    return [str(x) for x in v if str(x).strip()] if isinstance(v, list) else []


def num(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return serie


def dist_lugar(p, l):
    x, y = p.pos()
    return math.hypot(l.x - x, l.y - y)


def cerca_de(p, l, radio):
    return l is not None and l.mapa == p.mundo.id and dist_lugar(p, l) <= radio


def punto_cerca(p, x0, y0, rmin, rmax):
    """Un sitio libre a unos metros de (x0, y0)."""
    for _ in range(25):
        a = random.uniform(0, 2 * math.pi)
        r = random.uniform(rmin, max(rmin, rmax))
        x, y = x0 + r * math.cos(a), y0 + r * math.sin(a)
        try:
            return p.mundo.punto_libre(x, y)
        except Exception:
            continue
    return x0, y0


# ------------------------------------------------------------------ objetos que suenan en el mapa
TIPO = "golpes_oficios"


def objetos(p, que=None, **filtro):
    return [o for o in p.objetos if o.tipo == TIPO and (que is None or o.tag.get("que") == que)
            and all(o.tag.get(k) == v for k, v in filtro.items())]


def poner(p, que, nombre, x, y, sonido, **datos):
    """Un objeto del mapa que suena en bucle y se toca con Intro (partida.recoger lo manda a go_recoger)."""
    from .entidades import Objeto
    son = sonido if sonido in p.mez.sonidos else "loc_objeto"
    o = Objeto(TIPO, nombre, x, y, son)
    o.tag = dict(datos, que=que)
    o.no_auto = True
    p.objetos.append(o)
    return o


def quitar(p, que=None, **filtro):
    for o in objetos(p, que, **filtro):
        if o.canal:
            o.canal.parar()
            o.canal = None
        if o in p.objetos:
            p.objetos.remove(o)


def lugares_de(p, tipos=(), ids=(), mismo_mapa=True):
    """Los lugares de unos tipos o con unos identificadores, en la localidad en la que estás (o en todas)."""
    tipos, ids = set(tipos or ()), set(ids or ())
    return [l for l in p.lugares.values() if (l.tipo in tipos or l.id in ids) and (not mismo_mapa or l.mapa == p.mundo.id)]


def huecos(texto, quien=None, **kw):
    """Rellena los huecos de una frase de los datos: {n} y lo que cambia si quien es hombre o mujer ({o}, {el}, {lo}),
    y las marcas del protagonista ([o|a])."""
    from .familia import huecos as _huecos
    return _huecos(texto, quien, **kw)
