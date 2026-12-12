"""Consultas puras del alma y sus mínimos finitos, sin crear identidades."""
import math


def local(p):
    return (getattr(p.app, "partida", None) is p and not getattr(p, "en_servidor", False)
            and not p.online_activo() and not p.es_anfitrion() and getattr(p.app, "enlace", None) is None)


def datos(p):
    a = p.j.comunidad.alma
    return a if isinstance(a, dict) and a.get("v") == 1 else {}


def forma(p):
    a = datos(p)
    cuerpo = p.j.comunidad.ciclo_vida.get("jugador", {})
    ident = cuerpo.get("id")
    if not ident or a.get("cuerpo") != ident:
        return {}
    formas = a.get("formas", {})
    return formas.get(ident, {}) if isinstance(formas, dict) else {}


def en_espiritu(p):
    return local(p) and forma(p).get("modo") == "espiritu"


def observador(p):
    return en_espiritu(p) and not p.truco("espiritu_poderes")


def puede_actuar(p):
    return getattr(p.app, "partida", None) is p and not observador(p)


def finito(n):
    return isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n)


def minimos(p):
    f = forma(p)
    valores = f.get("minimos")
    if not local(p) or f.get("ilimitados") is not True or not isinstance(valores, dict):
        return None
    return valores
