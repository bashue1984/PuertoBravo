"""El género de la identidad se lee con su nombre, sin reproducir una señal de daño."""
from .i18n import tr


def genero(q):
    if isinstance(q, dict):
        return q.get("genero")
    f = getattr(q, "ficha", None) or {}
    return f.get("genero") or getattr(q, "genero", None)


def describir(nombre, g):
    if g == "m":
        return tr("{n}, mujer").format(n=nombre)
    if g == "h":
        return tr("{n}, hombre").format(n=nombre)
    return tr("{n}, género sin indicar").format(n=nombre)


def del_nucleo(p, r):
    # Partidas anteriores: solo identidades enlazadas. No se adivina por el nombre.
    if r.get("genero"):
        return r["genero"]
    vida = p.j.ciclo_vida or {}
    ident = r.get("familia")
    if ident:
        return vida.get("familia", {}).get(ident, {}).get("genero")
    if r.get("prision_id"):
        return vida.get("sociales", {}).get("prision:" + str(r["prision_id"]), {}).get("genero")
    if r.get("social"):
        return (p.persona_social(r["social"]) or {}).get("genero")
    if r.get("banda"):
        f = next((f for f in p.j.banda_gente if f.get("nucleo_persona") == r.get("id")), None)
        if f:
            return f.get("g")
    for q in p.personas:
        if (getattr(q, "ciclo_vida", None) or {}).get("id") == r.get("cuerpo"):
            return genero(q)
    return None


def presentacion(q, intro=None):
    g = genero(q)
    texto = (tr("Mujer.") if g == "m" else tr("Hombre.") if g == "h"
             else tr("Género sin indicar."))
    return texto + " " + intro if intro else texto
