"""Identidad del comercio por su sede. Consultarla no crea personas ni consume el azar del mundo."""
import random

from . import gente, nucleo_estado as NE, recambios_lozano as RL, titulos_comerciales as TC


_HISTORIA = {
    "bar_gaviota": ("Encarna", "m"),
    "tienda_paco": ("Paco", "h"),
    "almacen_rusa": ("Irina (La Rusa)", "m"),
    "trastienda": ("El Gordo", "h"),
    "cb_taberna": ("Capitán Mendoza", "h"),
    "casino": ("Octavio Belmonte", "h"),
    "sl_bingo": ("El Caimán", "h"),
}


def chispas(ficha):
    nombre = ficha["nombre"]
    apodo = ficha.get("apodo", "").strip()
    if not apodo or apodo.casefold() in nombre.casefold():
        return nombre
    return f"{nombre} ({apodo[0].upper()}{apodo[1:]})"


def _casino(p, lid):
    actual = getattr(getattr(p.j, "tratos_hampa", None), "casino", None)
    if isinstance(actual, dict) and actual.get("lugar") == lid and actual.get("n"):
        return actual["n"], actual.get("g")
    reglas = next((r for r in p.datos.get("tratos_hampa", ()) if isinstance(r, dict)), {})
    for linea in reglas.get("duenos_casino", ()):
        lugar, _, datos = str(linea).partition("=")
        nombre, _, g = datos.partition("|")
        if lugar.strip() == lid and nombre.strip():
            return nombre.strip(), "m" if g.strip() == "m" else "h"
    return None


def _generar(p, lid):
    # La misma clave produce la misma persona aunque cambie el orden de las visitas o de los mapas.
    azar = random.Random(f"{p.j.semilla}-titular-{lid}")
    g = azar.choice("hm")
    nombres = sorted(gente.nombres(g))
    nombre = azar.choice(nombres)
    apellidos = sorted(gente.lista("apellidos"))
    apellido = " ".join(azar.sample(apellidos, min(2, len(apellidos))))
    jugador = f"{p.j.nombre} {p.j.apellido}".strip()
    if f"{nombre} {apellido}".casefold() == jugador.casefold():
        nombre = next((n for n in nombres if n != nombre), nombre)
    return f"{nombre} {apellido}".strip(), g


def _persona(p, l):
    lid = l.id
    pid = TC.SOCIALES.get(lid)
    clave = TC.FIJOS.get(lid) or ("social:" + pid if pid else "titular:" + lid)
    miembros = NE.miembros(p)
    miembro = miembros.get(clave) or miembros.get("titular:" + lid)
    if miembro and miembro.get("nombre"):
        return miembro["nombre"], miembro.get("genero")
    if pid:
        ficha = p.persona_social(pid)
        if ficha and ficha.get("lugar") == lid:
            return ficha["nombre"], ficha.get("genero")
    if clave == "prision:chispas":
        ficha = next((x for x in p.datos.get("presos", ()) if x.get("id") == "chispas"), None)
        if ficha and ficha.get("nombre"):
            return chispas(ficha), ficha.get("genero")
    if clave == RL.VIDA:
        ficha = RL.ficha(p) or {}
        return ficha.get("nombre") or "Iván Lozano", ficha.get("genero", "h")
    if l.tipo == "casino":
        persona = _casino(p, lid)
        if persona:
            return persona
    return _HISTORIA.get(lid) or _generar(p, lid)


def nombre(p, l):
    return _persona(p, l)[0]


def genero(p, l):
    """No atribuir al titular antiguo los datos de una persona generada."""
    n, g = _persona(p, l)
    guardado = (p.j.locales.get(l.id) or {}).get("dueno")
    if guardado and guardado != n:
        return None
    return g if g in ("h", "m", "x") else None
