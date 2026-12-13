"""Dominio de los relojes vitales y pertenencia real de las personas a una época."""
from .reloj_epocas import activo, epoca


def vigente(p, registro=None, cuerpo=None, mapa=None):
    if not activo(p):
        return True
    r = registro if isinstance(registro, dict) else {}
    c = cuerpo if isinstance(cuerpo, dict) else {}
    lugar = p.lugares.get(r.get("lugar")) if isinstance(r.get("lugar"), str) else None
    mid = mapa or r.get("mapa") or (lugar.mapa if lugar is not None else None)
    if isinstance(mid, str) and mid.split("::interior::", 1)[0] in p.mapas:
        return epoca(p, mid) == epoca(p)
    era = c.get("epoca_vida")
    return era not in ("1929", "presente") or era == epoca(p)


def vincular(p, c, e):
    c.setdefault("epoca_vida", epoca(p))
    c.setdefault("reloj_id", e["reloj_id"])
    return c


def cambiar_dominio(p, c, e, dias, velocidad):
    vincular(p, c, e)
    if c["reloj_id"] == e["reloj_id"]:
        return
    # El cuerpo conserva lo vivido; solo cuenta el día que realmente acaba de pasar.
    c.update(reloj_id=e["reloj_id"], marca=e["tiempo_edad"] - dias * velocidad,
             marca_salud=e["tiempo_salud"] - dias)
