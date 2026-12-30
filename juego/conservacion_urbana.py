"""Estado persistente de las calles e instalaciones, separado por mapa y año."""
import math
import random

from . import estado_redes as ER, edificios, estado_infancia, equipos_mineros as EM
from . import redes_urbanas as R, emergencias_edificios as EE, reciclaje_local
from .almacen_industrial import zona
from .i18n import tr


OCIO = ("museo_historia", "museo_tecnologia", "museo_vehiculos", "museo_extincion",
        "parque_marino", "zoo_safari", "zoo_montana", "parque_tematico", "atracciones",
        "recinto_ferial", "circo", "feria_itinerante", "circo_itinerante", "caravanas")
RED = {"calzada": -1000000, "presa": -1000000, "correo": -1000000, "linea": 1880, "nudo": 1880,
       "depuradora": 1880,
       "centralita": 1840, "cobre": 1875, "cabina": 1890, "fibra": 1990, "repetidor": 1990,
       "carbon": 1880, "hidraulica": 1880, "diesel": 1895, "geotermica": 1910, "gas": 1940,
       "nuclear": 1955, "mareas": 1965, "biomasa": 1970, "eolica": 1980, "solar": 1980}


def opcion(p, clave):
    cfg = getattr(p, "cfg", {})
    return getattr(cfg, "v", cfg).get(clave, True)


def activo(p):
    return mantenimiento(p) and getattr(p.mundo, "tipo", None) != "mar"


def regla(p, clave, defecto):
    for f in getattr(p, "datos", {}).get("conservacion_urbana", ()):
        v = f.get(clave)
        if type(v) is int and 0 < v <= 1000000000:
            return v
    return defecto


def datos(p, anio=None):
    return zona(p, anio).setdefault("conservacion", {})


def _leer(p, anio=None):
    if anio is not None:
        return ER.cuenta(p).get("historicas", {}).get(str(anio), {}).get("conservacion", {})
    return ER.zona(p, crear=False).get("conservacion", {})


def _truco(p, k):
    if not activo(p):
        return False
    d = _leer(p)
    return bool(d.get("propiedad") and d.get(k) and not p.trucos_permiso())


def protegida(p):
    return _truco(p, "blindaje")


def renovable(p):
    return _truco(p, "renovable")


def salud(p, k, anio=None):
    return _leer(p, anio).get("estado", {}).get(k, 100)


def mantenimiento(p):
    """Las instalaciones mineras funcionan también en alta mar y en los viajes por turnos."""
    return opcion(p, "conservacion_urbana") and ER.disponible(p)


def _equipo(k):
    return k in ("plataforma", "refineria") or k.startswith("equipo:")


def protegido(p, k, anio=None):
    if anio is None and protegida(p):
        return True
    if anio is not None and mantenimiento(p):
        local = _leer(p, anio)
        if local.get("propiedad") and local.get("blindaje") and not p.trucos_permiso():
            return True
    if not _equipo(k) or not mantenimiento(p):
        return False
    propios = _leer(p, anio).get("equipos_propios", {})
    return bool(propios.get(k) and not p.trucos_permiso())


def edif(k):
    """Un edificio histórico y un servicio municipal pueden tener el mismo nombre corto."""
    return "edificio:" + k if k in ER.SITIOS or k.startswith(("via_", "equipo:")) else k


def abierto(p, k, anio=None):
    if not mantenimiento(p):
        return True
    if _equipo(k):
        return salud(p, k, anio) > 0 or protegido(p, k, anio)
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


def reparar(p, k, anio=None):
    if not mantenimiento(p) or (anio is None and p.mundo.tipo == "mar" and not _equipo(k)):
        return 0
    d = datos(p, anio)
    d.get("causas", {}).pop(k, None)
    if anio is None and not _equipo(k):
        EE.reparado(p, k)
    reparado = 100 - d.get("estado", {}).pop(k, 100)
    if reparado == 100 and anio is None and opcion(p, "recogida_selectiva"):
        inmueble = getattr(p, "lugares", {}).get(k.removeprefix("edificio:"))
        if k == "calzada" or k.startswith("via_") or (inmueble and edif(inmueble.id) == k and edificios.es_edificio(inmueble)):
            reciclaje_local.entregar(p, escombros=1)
    return reparado


def desgaste(p, k, n, causa, anio=None):
    if (not mantenimiento(p) or not k or n <= 0 or (anio is None and p.mundo.tipo == "mar" and not _equipo(k)) or protegido(p, k, anio)
            or (causa == "uso" and _equipo(k) and not opcion(p, "averias_mineras"))
            or (causa != "uso" and not opcion(p, "danos_urbanos"))):
        return 0
    d = datos(p, anio)
    antes = salud(p, k, anio)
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


def objetivo(p, x, y):
    if (not activo(p) or p.mundo.tipo == "recinto" or protegida(p) or not opcion(p, "danos_urbanos")
            or not all(isinstance(v, (float, int)) and math.isfinite(v) for v in (x, y))):
        return ""
    candidatos = [(math.hypot(x - l.x, y - l.y), edif(l.id)) for l in inmuebles(p)]
    candidatos.extend((math.dist((x, y), ER.punto(p, k)), k) for k in redes(p) + list(atracciones(p)) + plantas(p))
    candidatos.extend((math.dist((x, y), ER.punto(p, sitio)), k) for k, (_, sitio) in EM.instalaciones(p).items())
    distancia, k = min(candidatos)
    return via(p, x, y) if distancia > regla(p, "radio", 12) else k


def impacto(p, x, y, n, causa):
    k = objetivo(p, x, y)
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
    equipos = EM.instalaciones(p)
    if p.mundo.tipo == "mar":
        return list(equipos)
    return list(dict.fromkeys([*redes(p), *equipos, *atracciones(p), *plantas(p), *(k for k, _, _ in viales(p)),
                               *(edif(l.id) for l in inmuebles(p))]))


def _incendio(p, estado, causas):
    """Un solo foco por jornada. El sorteo no consume el azar de la partida."""
    if p.mundo.tipo == "mar" or not opcion(p, "emergencias_edificios") or not opcion(p, "averias_red"):
        return
    umbral = min(99, regla(p, "umbral_incendio", 60))
    red = R.sitios(p)
    riesgo = regla(p, "riesgo_incendio", 2)
    candidatos = [k for k in red if (k in R.CENTRALES or k in ("linea", "nudo", "centralita", "cobre", "fibra", "repetidor"))
                  and estado.get(k, 100) <= umbral and causas.get(k) != "incendio"]
    if not candidatos:
        return
    azar = random.Random(f"averia:{_exterior(p).id}:{ER.era(p)}:{p.dia}")
    azar.shuffle(candidatos)
    for k in candidatos:
        if azar.randrange(100) >= riesgo:
            continue
        xy = ER.punto(p, k, exterior=True)
        if EE.incendio(p, k, *xy, nombre=red[k]):
            estado[k], causas[k] = 0, "incendio"
            aviso = tr("Incendio por avería. {nombre} fuera de servicio.").format(nombre=red[k])
            p.po_noticia(aviso)
            p.pe_apuntar("asunto_municipal", texto=aviso, que="incendio")
            p.decir(aviso)
            return k


def dia(p):
    """El turno se cierra una vez por fecha. Los saltos se procesan sin recorrer año a año."""
    if not ER.disponible(p) or p.mundo.tipo == "recinto":
        return
    d = datos(p)
    hoy = p.dia
    anterior = d.get("fecha", hoy - 1)
    if hoy <= anterior:
        return
    d["fecha"] = hoy
    if not mantenimiento(p) or protegida(p):
        return
    dias = hoy - anterior
    sitios = [k for k in activos(p) if not _equipo(k) or not protegido(p, k)]
    estado = d.setdefault("estado", {})
    causas = d.setdefault("causas", {})
    puntos = regla(p, "deterioro", 1) * dias
    for k in sitios:
        if _equipo(k) and not opcion(p, "averias_mineras"):
            continue
        nueva = max(0, estado.get(k, 100) - puntos)
        if nueva == 0 and estado.get(k, 100):
            causas[k] = "uso"
        estado[k] = nueva
    incendiada = _incendio(p, estado, causas)
    d["brigada"] = []
    if not opcion(p, "cuadrilla_urbana"):
        return
    puestos = math.ceil(len(sitios) / regla(p, "cupo", 40)) * dias
    umbral = min(99, regla(p, "umbral", 70))
    por_revisar = (k for k in sitios if k != incendiada and estado.get(k, 100) <= umbral)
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
