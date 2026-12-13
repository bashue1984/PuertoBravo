"""Consultas del núcleo leal, sin importar controladores ni crear identidades."""
import math

COMPARTIDOS = frozenset((
    "invencible", "inmortal", "inmunidad_enfermedades", "inmunidad_equipo_especial",
    "sin_necesidades", "sin_suciedad", "reservas_fisicas", "municion_infinita",
    "explosivos_infinitos", "espiritu_letal", "sin_estres_peligro", "sin_estres_salud",
    "sin_estres_delitos",
))
_ILIMITADOS = frozenset(("invencible", "sin_necesidades", "sin_suciedad", "reservas_fisicas"))


def local(p):
    return (getattr(p.app, "partida", None) is p and not getattr(p, "en_servidor", False)
            and getattr(p.app, "enlace", None) is None and not p.online_activo() and not p.es_anfitrion())


def miembros(p):
    d = getattr(getattr(p.j, "comunidad", None), "nucleo", None)
    return d.get("miembros", {}) if isinstance(d, dict) and isinstance(d.get("miembros"), dict) else {}


def identidad(p, q):
    if isinstance(q, str):
        return q
    if q is p.j:
        c = getattr(p.j, "ciclo_vida", {}).get("jugador", {})
    elif isinstance(q, dict):
        c = q.get("cuerpo", q)
    else:
        c = getattr(q, "ciclo_vida", {})
    return c.get("id") if isinstance(c, dict) and isinstance(c.get("id"), str) else None


def ficha(p, q):
    if not local(p):
        return None
    ident = identidad(p, q)
    r = miembros(p).get(ident) if ident else None
    return r if isinstance(r, dict) and r.get("id") == ident else None


def miembro(p, q):
    return ficha(p, q) is not None


def contacto(p, pid):
    if not local(p) or not isinstance(pid, str):
        return None
    return next((r for k, r in miembros(p).items() if isinstance(r, dict)
                 and r.get("id") == k and r.get("social") == pid), None)


def ilimitado(p, q):
    r = ficha(p, q)
    permiso = getattr(p, "trucos_permiso", None)
    return bool(r and r.get("ilimitado") is True and callable(permiso) and not permiso())


def compartido(p, q, ident):
    if ident not in COMPARTIDOS or not miembro(p, q):
        return False
    if ident in _ILIMITADOS and ilimitado(p, q):
        return True
    fuente = getattr(p, "truco_fuente", None)
    return bool(callable(fuente) and fuente(ident))


def unidos(p, a, b):
    """Ningún daño o despojo entre el jugador y el núcleo, ni entre sus miembros."""
    return bool(local(p) and (a is p.j or miembro(p, a)) and (b is p.j or miembro(p, b))
                and (miembro(p, a) or miembro(p, b)))


def limitar_dano(p, q, dano, autor=None):
    if unidos(p, autor, q) or compartido(p, q, "invencible"):
        return 0.0
    if compartido(p, q, "inmortal") and isinstance(dano, (int, float)) and dano > 0:
        salud = getattr(q, "salud", 0)
        salud = float(salud) if isinstance(salud, (int, float)) and math.isfinite(salud) else 0.0
        return min(dano, max(0.0, salud - 1.0))
    return dano


def inmune(p, q):
    return compartido(p, q, "inmortal") or compartido(p, q, "inmunidad_enfermedades")


def necesidades(p, q):
    """Solo los depósitos corporales existentes; no inventa dinero ni posesiones."""
    if compartido(p, q, "sin_necesidades"):
        q.hambre = q.sed = q.sueno = 0.0
    if compartido(p, q, "sin_suciedad"):
        q.suciedad = 0.0
    control = getattr(q, "control_actor", None)
    if isinstance(control, dict) and compartido(p, q, "reservas_fisicas"):
        control["aliento"] = 100.0
