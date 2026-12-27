"""Sedes locales en mapas existentes. No se inventa un mapa si falta su historia."""
import math


SECCIONES = ("comunidades", "sedes_comunitarias", "platos_comunitarios")
CULTOS = frozenset(("cristiana", "musulmana", "judia", "hindu", "budista"))


def fichas(d):
    vistos = set()
    for r in d.get("comunidades", ()):
        if (not isinstance(r, dict) or not all(isinstance(r.get(k), str) and r[k].strip()
                for k in ("id", "nombre", "actividad", "texto", "fiesta", "celebracion", "lectura", "presente", "pasado"))
                or r["id"] in vistos or not all(type(r.get(k)) is int and 1 <= r[k] <= 365
                for k in ("dia", "cada", "minutos", "minutos_fiesta", "animo"))
                or r["dia"] > r["cada"] or r["animo"] > 10):
            continue
        vistos.add(r["id"])
        yield r


def instalar(d):
    mapas = {m["id"]: m for m in d.get("mapas", ()) if isinstance(m, dict) and m.get("id")}
    usados = {l.get("id") for m in mapas.values() for l in m.get("lugares", ()) if isinstance(l, dict)}
    grupos = {r[k]: r["id"] for r in fichas(d) for k in ("presente", "pasado")}
    for f in d.get("sedes_comunitarias", ()):
        if not isinstance(f, dict) or not all(isinstance(f.get(k), str) and f[k].strip()
                                              for k in ("id", "nombre", "desc", "mapa")):
            continue
        m = mapas.get(f["mapa"])
        if m is None or f["id"] in usados or f["id"] not in grupos:
            continue
        xy = [f.get("x"), f.get("y")]
        if not all(type(n) in (int, float) and 0 <= n < 100000 and math.isfinite(n) for n in xy):
            continue
        usados.add(f["id"])
        m.setdefault("lugares", []).append({
            "id": f["id"], "nombre": f["nombre"], "desc": f["desc"], "tipo": "monumento",
            "xy": xy, "sin_conexion": True, "edificio": True, "sede_comunitaria": grupos[f["id"]]})


def platos(p):
    vistos = set()
    for c in p.datos.get("platos_comunitarios", ()):
        if (not isinstance(c, dict) or not all(isinstance(c.get(k), str) and c[k].strip()
                                               for k in ("id", "nombre", "desc"))
                or type(c.get("precio")) is not int or not 1 <= c["precio"] <= 10000
                or not all(type(c.get(k)) is int and 0 <= c[k] <= 100 for k in ("hambre", "sed", "salud"))
                or c["hambre"] == 0 or c["id"] in vistos):
            continue
        vistos.add(c["id"])
        yield c
