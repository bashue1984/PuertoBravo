"""Planos compartidos por las dos épocas; solo los resultados reales los descubren."""
import math
import uuid
from dataclasses import dataclass

CATEGORIAS = frozenset(("sustancia", "vehiculo", "arma", "objeto", "producto"))
EPOCAS = ("1929", "presente")


def epoca(p):
    from . import epocas
    return "1929" if epocas.actual(p) == 1929 else "presente"


def consultar(p):
    d = getattr(p.j.comunidad, "empresa_temporal", None)
    return d if isinstance(d, dict) and d.get("v") == 1 else {}


def estado(p):
    d = getattr(p.j.comunidad, "empresa_temporal", None)
    if not isinstance(d, dict):
        d = p.j.comunidad.empresa_temporal = {}
    d.setdefault("v", 1)
    d.setdefault("planos", {})
    return d


def conocido(p, categoria, ident, epoca=None):
    """Consulta pura: nunca crea un cuerpo, un plano ni una empresa."""
    era = globals()["epoca"](p) if epoca is None else str(epoca)
    if categoria not in CATEGORIAS or not isinstance(ident, str) or era not in EPOCAS:
        return False
    grupos = consultar(p).get("planos", {})
    grupo = grupos.get(categoria, {}) if isinstance(grupos, dict) else {}
    plano = grupo.get(ident, {}) if isinstance(grupo, dict) else {}
    return isinstance(plano, dict) and era in plano.get("epocas", [])


def definicion(p, categoria, ident):
    """Los catálogos sin filtrar conservan los objetos que ya existen."""
    if categoria not in CATEGORIAS or not isinstance(ident, str) or not ident:
        return None
    if categoria == "arma":
        return p.armas_d.get(ident)
    if categoria == "vehiculo":
        return p.modelos.get(ident)
    if categoria == "sustancia":
        producto = next((d for d in p.datos.get("adultos", {}).get("sustancias", []) if d.get("id") == ident), None)
        return p.sustancia(ident) if producto is None and ident.startswith("ultra:") else producto
    if categoria == "objeto":
        from .mochila import CATALOGO
        return next((d for d in p.datos.get("objetos", []) if d.get("id") == ident), None) or CATALOGO.get(ident)
    return p.producto(ident)


def _contexto(p, actor=None):
    from . import ciclo_vida as C, espiritu_estado as E
    if not E.local(p):
        return None
    origen = C.cuerpo(p)
    if actor is None or actor is p.j:
        if not E.puede_actuar(p) or p.j.salud <= 0 or C.estado(p).get("muerte_pendiente"):
            return None
        objetivo = origen
    elif isinstance(actor, dict):
        if (not any(actor is f for f in p.j.banda_gente) or not actor.get("id")
                or any(actor.get(k) for k in ("muerto", "desaparecido", "pendiente"))
                or not isinstance(actor.get("baja", 0), (int, float))
                or not math.isfinite(actor.get("baja", 0)) or actor.get("baja", 0) > p.dia):
            return None
        objetivo = C.cuerpo(p, actor)
    else:
        from . import necesidades_npc as N, realismo_npc as R
        if not N.humano(actor) or not R._valido(p, actor) or actor.salud <= 0:
            return None
        objetivo = C.cuerpo(p, actor)
    if not objetivo.get("id") or any(objetivo.get(k) for k in ("muerto", "desaparecido", "pendiente")):
        return None
    return origen, objetivo


def _lugar(p, lugar):
    ident = lugar if isinstance(lugar, str) else getattr(lugar, "id", None)
    if not ident:
        return None
    real = p.lugares.get(ident)
    return real if real is not None and (isinstance(lugar, str) or real is lugar) else False


@dataclass(eq=False)
class ReciboProduccion:
    partida: object
    jugador: object
    origen: object
    objetivo: object
    actor: object
    origen_id: str
    actor_id: str
    era: str
    mapa: object
    lugar: object
    categoria: str
    ident: str
    evento: str
    motivo: str
    usado: bool = False


def preparar(p, categoria, ident, *, actor=None, lugar=None, evento=None, motivo="produccion"):
    """Captura el contexto justo antes de consumir existencias y crear un resultado."""
    if definicion(p, categoria, ident) is None:
        return None
    contexto = _contexto(p, actor)
    local = _lugar(p, lugar)
    if contexto is None or local is False:
        return None
    if local is not None:
        from . import epocas
        if not epocas.de_aqui(p, local):
            return None
    origen, objetivo = contexto
    return ReciboProduccion(p, p.j, origen, objetivo, actor, str(origen["id"]),
        str(objetivo["id"]), epoca(p), p.mundo, local, categoria, ident,
        str(evento) if evento is not None else uuid.uuid4().hex, str(motivo))


def vigente(p, recibo):
    """Comprueba el recibo sin usarlo ni cambiar el catálogo."""
    if (not isinstance(recibo, ReciboProduccion) or recibo.usado
            or recibo.partida is not p):
        return False
    contexto = _contexto(p, recibo.actor)
    if (contexto is None or p.j is not recibo.jugador or contexto[0] is not recibo.origen
            or contexto[1] is not recibo.objetivo
            or str(contexto[0].get("id")) != recibo.origen_id
            or str(contexto[1].get("id")) != recibo.actor_id
            or epoca(p) != recibo.era or p.mundo is not recibo.mapa
            or definicion(p, recibo.categoria, recibo.ident) is None):
        return False
    return recibo.lugar is None or _lugar(p, recibo.lugar) is recibo.lugar


def confirmar(p, recibo, cantidad=1):
    """Confirma una salida real una vez; abrir un menú nunca llama a esta función."""
    valido = vigente(p, recibo)
    if isinstance(recibo, ReciboProduccion) and recibo.partida is p:
        recibo.usado = True
    if (not valido or isinstance(cantidad, bool) or not isinstance(cantidad, (int, float))
            or not math.isfinite(cantidad) or cantidad <= 0):
        return False
    if all(conocido(p, recibo.categoria, recibo.ident, e) for e in EPOCAS):
        return False
    planos = estado(p)["planos"].setdefault(recibo.categoria, {})
    previo = planos.get(recibo.ident, {})
    if isinstance(previo, dict) and previo.get("evento") == recibo.evento:
        return False
    planos[recibo.ident] = {"epocas": list(EPOCAS), "origen": recibo.era,
        "actor": recibo.actor_id, "lugar": getattr(recibo.lugar, "id", ""),
        "dia": p.dia, "cantidad": cantidad, "evento": recibo.evento,
        "motivo": recibo.motivo}
    return True
