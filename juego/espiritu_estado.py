"""Consultas puras del alma y sus mínimos finitos, sin crear identidades."""
import math


def local(p):
    return (getattr(p.app, "partida", None) is p and not getattr(p, "en_servidor", False)
            and not p.online_activo() and not p.es_anfitrion() and getattr(p.app, "enlace", None) is None)


def datos(p):
    a = getattr(getattr(p.j, "comunidad", None), "alma", None)
    return a if isinstance(a, dict) and a.get("v") == 1 else {}


def forma(p):
    a = datos(p)
    if not a:
        return {}
    cuerpo = p.j.comunidad.ciclo_vida.get("jugador", {})
    ident = cuerpo.get("id")
    if not ident or a.get("cuerpo") != ident:
        return {}
    formas = a.get("formas", {})
    actual = formas.get(ident) if isinstance(formas, dict) else None
    return actual if isinstance(actual, dict) else {}


def en_espiritu(p):
    return local(p) and forma(p).get("modo") == "espiritu"


def retorno(p):
    """Recuerdo del protagonista actual, no de otra vida paralela de su alma."""
    f = forma(p)
    # El teléfono reconstruye los contactos antes de activar la partida recién cargada.
    return f.get("retorno") is True or f.get("modo") == "espiritu"


def poderes(p):
    """El primer desbloqueo exige permiso. La reencarnación conserva lo aprendido."""
    f = forma(p)
    if not f or not local(p):
        return False
    if f.get("retorno") is True and f.get("poderes") is True:
        return True
    return f.get("modo") == "espiritu" and p.truco_fuente("espiritu_poderes")


def observador(p):
    return en_espiritu(p) and not poderes(p)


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
