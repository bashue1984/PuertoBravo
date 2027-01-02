"""Iván tiene una sola identidad, en el tablón y en la oficina de recambios."""
from . import ciclo_vida as C

LUGAR = "pb_recambios_lozano"
BUSCADO = "el_chispas"
VIDA = "buscado:" + BUSCADO


def ficha(p):
    return next((r for r in p.datos.get("buscados", ()) if r.get("id") == BUSCADO), None)


def consultar(p):
    """Leer el tablón no crea el cuerpo del comerciante."""
    return (getattr(p.j, "ciclo_vida", None) or {}).get("titulares", {}).get(VIDA)


def registro(p):
    titulares = C.estado(p).setdefault("titulares", {})
    if VIDA not in titulares:
        f = ficha(p) or {}
        sede = p.lugares.get(LUGAR)
        titulares[VIDA] = dict(id=VIDA, nombre=f.get("nombre") or "Iván Lozano",
                               genero=f.get("genero", "h"), lugar=LUGAR, mapa=sede.mapa if sede else p.mundo.id,
                               cuerpo=C.nuevo_cuerpo(p, 20, VIDA), muerto=False)
    return titulares[VIDA]
