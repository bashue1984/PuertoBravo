"""Estado persistente de las calles e instalaciones, separado por mapa y año."""
import math

from . import estado_redes as ER, edificios, estado_infancia


OCIO = ("museo_historia", "museo_tecnologia", "museo_vehiculos", "museo_extincion",
        "parque_marino", "zoo_safari", "zoo_montana", "parque_tematico", "atracciones",
        "recinto_ferial", "circo", "feria_itinerante", "circo_itinerante", "caravanas")
RED = {"calzada": -1000000, "presa": -1000000, "correo": -1000000, "linea": 1880, "nudo": 1880,
       "centralita": 1840, "cobre": 1875, "cabina": 1890, "fibra": 1990, "repetidor": 1990,
       "carbon": 1880, "hidraulica": 1880, "diesel": 1895, "geotermica": 1910, "gas": 1940,
       "nuclear": 1955, "mareas": 1965, "biomasa": 1970, "eolica": 1980, "solar": 1980}


def opcion(p, clave):
    cfg = getattr(p, "cfg", {})
    return getattr(cfg, "v", cfg).get(clave, True)


def activo(p):
    return opcion(p, "conservacion_urbana") and ER.disponible(p) and getattr(p.mundo, "tipo", None) != "mar"


def regla(p, clave, defecto):
    for f in getattr(p, "datos", {}).get("conservacion_urbana", ()):
        v = f.get(clave)
        if type(v) is int and 0 < v <= 1000000000:
            return v
    return defecto


def datos(p):
    return ER.zona(p).setdefault("conservacion", {})


def _leer(p):
    clave = str(ER.era(p)) + ":" + str(p.mundo.id).split("::interior::", 1)[0]
    return ER.cuenta(p).get("zonas", {}).get(clave, {}).get("conservacion", {})


def _truco(p, k):
    if not activo(p):
        return False
    d = _leer(p)
    return bool(d.get("propiedad") and d.get(k) and not p.trucos_permiso())


def protegida(p):
    return _truco(p, "blindaje")


def renovable(p):
    return _truco(p, "renovable")


def salud(p, k):
    return _leer(p).get("estado", {}).get(k, 100)


def edif(k):
    """Un edificio histórico y un servicio municipal pueden tener el mismo nombre corto."""
    return "edificio:" + k if k in ER.SITIOS or k.startswith("via_") else k


def abierto(p, k):
    if not opcion(p, "conservacion_urbana") or not ER.disponible(p):
        return True
    l = None if k in ER.SITIOS else getattr(p, "lugares", {}).get(k.removeprefix("edificio:"))
    if l is not None and l.mapa != str(p.mundo.id).split("::interior::", 1)[0]:
        mapas = getattr(p, "mapas", {})
        mapa = mapas.get(l.mapa)
        padre = mapas.get(getattr(mapa, "localidad", None))
        anio = getattr(mapa, "epoca", None) or getattr(padre, "epoca", None) or 2026
        clave = f"{anio}:{l.mapa}"
        d = ER.cuenta(p).get("zonas", {}).get(clave, {}).get("conservacion", {})
        return (d.get("estado", {}).get(k, 100) > 0 or
                bool(d.get("propiedad") and d.get("blindaje") and not p.trucos_permiso()))
    return p.mundo.tipo == "mar" or salud(p, k) > 0 or protegida(p)


def reparar(p, k):
    if not activo(p):
        return 0
    d = datos(p)
    d.get("causas", {}).pop(k, None)
    return 100 - d.get("estado", {}).pop(k, 100)


def desgaste(p, k, n, causa):
    if (not activo(p) or not k or n <= 0 or protegida(p)
            or (causa != "uso" and not opcion(p, "danos_urbanos"))):
        return 0
    d = datos(p)
    antes = salud(p, k)
    if not antes:
        return 0
    dano = min(antes, max(1, int(n)))
    d.setdefault("estado", {})[k] = antes - dano
    d.setdefault("causas", {})[k] = causa
    return dano


def via(p, x, y):
    if not hasattr(p.mundo, "via_cercana"):
        return "calzada"
    eje, i, _ = p.mundo.via_cercana(x, y)
    return f"via_{eje}_{i}"


def viales(p):
    m = _exterior(p)
    if not hasattr(m, "via_cercana"):
        return
    for eje, nombres, medida in (("H", m.calles, m.alto), ("V", m.avenidas, m.ancho)):
        for i, nombre in enumerate(nombres):
            punto = medida * i / max(1, len(nombres) - 1)
            xy = (m.ancho / 2, punto) if eje == "H" else (punto, m.alto / 2)
            yield f"via_{eje}_{i}", nombre, xy


def redes(p):
    anio = ER.era(p)
    return [k for k, inicio in RED.items() if anio >= inicio]


def _exterior(p):
    return p.mundo.origen if p.mundo.tipo == "interior" else p.mundo


def inmuebles(p):
    return [l for l in getattr(_exterior(p), "lugares", {}).values() if edificios.es_edificio(l)]


def impacto(p, x, y, n, causa):
    if (not activo(p) or p.mundo.tipo == "recinto" or n <= 0 or protegida(p) or not opcion(p, "danos_urbanos")
            or not all(isinstance(v, (float, int)) and math.isfinite(v) for v in (x, y))):
        return ""
    candidatos = [(math.hypot(x - l.x, y - l.y), edif(l.id)) for l in inmuebles(p)]
    candidatos.extend((math.dist((x, y), ER.punto(p, k)), k) for k in redes(p) + list(atracciones(p)) + plantas(p))
    distancia, k = min(candidatos)
    if distancia > regla(p, "radio", 12):
        k = via(p, x, y)
    return k if desgaste(p, k, n, causa) else ""


def atracciones(p):
    return ((OCIO[:7] if opcion(p, "colecciones_vivas") else ())
            + (OCIO[7:] if opcion(p, "ferias_vivas") else ()))


def plantas(p):
    mapa = {f["id"] for f in p.datos.get("fabricas_alimentos", ()) if f.get("id") in ER.SITIOS}
    anio = ER.era(p)
    adultos = p.modo_adulto() and not estado_infancia.activa(p)
    mapa.update(f["planta"] for f in p.datos.get("industrias", ()) if f.get("planta") in ER.SITIOS
                and type(f.get("desde")) is int and f["desde"] <= anio and (f.get("grupo") != "intimos" or adultos))
    if adultos:
        mapa.update(("salon", "burdel"))
    return sorted(mapa | {"bazar"})


def activos(p):
    return list(dict.fromkeys([*redes(p), *atracciones(p), *plantas(p), *(k for k, _, _ in viales(p)),
                               *(edif(l.id) for l in inmuebles(p))]))


def dia(p):
    """El turno se cierra una vez por fecha. Los saltos se procesan sin recorrer año a año."""
    if not ER.disponible(p) or p.mundo.tipo in ("mar", "recinto"):
        return
    d = datos(p)
    hoy = p.dia
    anterior = d.get("fecha", hoy - 1)
    if hoy <= anterior:
        return
    d["fecha"] = hoy
    if not activo(p) or protegida(p):
        return
    dias = hoy - anterior
    sitios = activos(p)
    estado = d.setdefault("estado", {})
    causas = d.setdefault("causas", {})
    puntos = regla(p, "deterioro", 1) * dias
    for k in sitios:
        nueva = max(0, estado.get(k, 100) - puntos)
        if nueva == 0 and estado.get(k, 100):
            causas[k] = "uso"
        estado[k] = nueva
    d["brigada"] = []
    if not opcion(p, "cuadrilla_urbana"):
        return
    puestos = math.ceil(len(sitios) / regla(p, "cupo", 40)) * dias
    por_revisar = (k for k in sitios if estado[k] <= regla(p, "umbral", 70))
    for k in sorted(por_revisar, key=estado.get)[:puestos]:
        reparar(p, k)
        d["intervenciones"] = d.get("intervenciones", 0) + 1
        d["brigada"].append(k)


def estampida(p):
    if not activo(p) or p.mundo.tipo in ("recinto", "interior") or protegida(p):
        return
    d = datos(p)
    if d.get("estampida") == p.dia or not opcion(p, "danos_urbanos"):
        return
    d["estampida"] = p.dia
    # El paso por el núcleo urbano puede alcanzar líneas, edificios o calles.
    x, y = ER.punto(p, "poblado")
    lugares = [(math.hypot(x - l.x, y - l.y), edif(l.id)) for l in inmuebles(p)]
    lugares.extend((math.dist((x, y), ER.punto(p, k)), k) for k in redes(p) + list(atracciones(p)) + plantas(p))
    lugares.sort()
    cercanos = [k for distancia, k in lugares[:5] if distancia <= 100 and salud(p, k)]
    cercanos.append(via(p, x, y))
    k = cercanos[p.dia % len(cercanos)]
    desgaste(p, k, regla(p, "dano_fauna", 12), "fauna")
