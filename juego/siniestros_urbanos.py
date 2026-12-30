"""Daños por barrio. Cada instalación solo recibe un impacto por siniestro."""
import math
import random

from . import conservacion_urbana as CU, equipos_mineros as EM, estado_redes as ER
from . import incendios_persistentes as F, riesgo_exterior
from .i18n import tr


def _activo(p):
    return (CU.mantenimiento(p) and p.mundo.tipo != "recinto" and CU.opcion(p, "danos_urbanos")
            and CU.opcion(p, "desastres_urbanos") and not CU.protegida(p))


def _aplicar(p, evento, danos):
    afectados = {}
    for k, puntos in danos.items():
        if n := CU.desgaste(p, k, puntos, evento):
            afectados[k] = n
    return afectados


def _avisar(p, evento, afectados, *, anunciar=True):
    if not afectados:
        return
    if anunciar:
        nombres = {"industrial": tr("Accidente industrial"), "explosion": tr("Explosión en el barrio"),
                   "incendio": tr("Incendio extendido")}
        texto = tr("{causa}. Instalaciones dañadas, {n}. Fuera de servicio, {m}.").format(
            causa=nombres[evento], n=len(afectados), m=sum(CU.salud(p, k) == 0 for k in afectados))
        p.po_noticia(texto)
        p.pe_apuntar("asunto_municipal", texto=texto, que=evento)
        p.decir(texto)
    riesgo_exterior.aviso(p, evento, afectados)


def _distancia_via(k, xy, centro):
    # La distancia al eje es la misma en toda la calle, también lejos del punto de GPS.
    eje = 1 if k.startswith("via_H_") else 0
    return abs(xy[eje] - centro[eje])


def desastre(p, evento, intensidad):
    """Recibe la pérdida del fenómeno tras aplicar las medidas de protección civil."""
    if (not _activo(p) or evento in ("calor", "sequia", "hambruna")
            or type(intensidad) is not int or intensidad <= 0):
        return {}
    fuerte = intensidad >= 8
    extremo = intensidad >= 13
    equipos = EM.instalaciones(p)
    # Un temporal ordinario puede romper una acometida desgastada. Una red sana
    # vuelve a funcionar al levantar la alerta, salvo en las grandes catástrofes.
    danos = {k: intensidad * 2 for k in equipos if k in ("plataforma", "refineria", "equipo:gas",
                                                         "equipo:crudo", "equipo:carbon")}
    if extremo:
        for k in ("plataforma", "refineria"):
            if k in danos:
                danos[k] = 100
    if p.mundo.tipo == "mar":
        return _aplicar(p, "desastre", danos)
    for k in CU.redes(p):
        danos[k] = 100 if extremo and k in ("linea", "presa", "centralita") else intensidad * 2
    m = CU._exterior(p)
    azar = random.Random(f"siniestro:{m.id}:{ER.era(p)}:{p.dia}:{evento}")
    centro = azar.uniform(.1, .9) * m.ancho, azar.uniform(.1, .9) * m.alto
    edificios = sorted(CU.inmuebles(p), key=lambda l: math.dist(centro, (l.x, l.y)))
    cantidad = min(12, intensidad)
    for casas in (True, False):
        grupo = [l for l in edificios if (l.tipo == "casa") == casas and CU.salud(p, CU.edif(l.id))]
        derrumbes = min(max(1, len(grupo) // 4), (2 if casas else 1) + int(extremo)) if fuerte else 0
        for i, l in enumerate(grupo[:cantidad]):
            danos[CU.edif(l.id)] = 100 if i < derrumbes else min(75, intensidad * 4)
    vias = sorted(CU.viales(p), key=lambda v: _distancia_via(v[0], v[2], centro))
    for i, (k, _, _) in enumerate(vias[:cantidad]):
        danos[k] = 100 if fuerte and i < 2 else min(80, intensidad * 5)
    otros = CU.plantas(p) + list(CU.atracciones(p)) + [k for k in equipos if k not in danos]
    azar.shuffle(otros)
    for i, k in enumerate(otros[:cantidad]):
        danos[k] = 100 if extremo and not i else min(75, intensidad * 3)
    return _aplicar(p, "desastre", danos)


def industrial(k):
    """Una avería corriente no basta. Hace falta la destrucción de una instalación de riesgo."""
    return k in ("gas", "diesel", "carbon", "nuclear", "refineria", "plataforma", "equipo:gas", "equipo:crudo")


def _puntos(p):
    for k, (_, sitio) in EM.instalaciones(p).items():
        yield k, ER.punto(p, sitio)
    if p.mundo.tipo != "mar":
        for k in CU.redes(p) + CU.plantas(p) + list(CU.atracciones(p)):
            yield k, ER.punto(p, k)
        for l in CU.inmuebles(p):
            yield CU.edif(l.id), (l.x, l.y)


def explosion(p, x, y, *, origen=None):
    """Onda local de una gran explosión o de una rotura industrial secundaria."""
    if (not _activo(p) or p.mundo.tipo == "interior" or not all(math.isfinite(v) for v in (x, y))
            or p.mundo.superficie(x, y) == "fuera"):
        return {}
    evento = "industrial" if origen else "explosion"
    radio = CU.regla(p, "radio_siniestro", 120)
    danos = {origen: 100} if origen else {}
    for k, xy in _puntos(p):
        d = math.dist((x, y), xy)
        if d < radio and k != origen:
            danos[k] = max(1, round(150 * (1 - d / radio)))
    if p.mundo.tipo != "mar":
        for k, _, xy in CU.viales(p):
            d = _distancia_via(k, xy, (x, y))
            if d < radio:
                danos[k] = max(1, round(150 * (1 - d / radio)))
    afectados = _aplicar(p, evento, danos)
    _avisar(p, evento, afectados)
    return afectados


def propagar(p):
    """La llama tiene que alcanzar el punto real. Una oleada no se repite al cargar."""
    estado = getattr(p, "_world_fires", {}).get(p.mundo.id)
    if (not estado or not _activo(p) or p.mundo.tipo == "interior" or not p.truco(F.OPTION)
            or len(estado["cells"]) < CU.regla(p, "celdas_siniestro", 25)):
        return {}
    d = CU.datos(p)
    frente = d.get("frente")
    if not frente or frente["incidente"] != estado["incident"]:
        frente = d["frente"] = dict(incidente=estado["incident"], vistos=[], reloj=-F.SPREAD_SECONDS)
    if estado["clock"] < frente["reloj"] + F.SPREAD_SECONDS:
        return {}
    frente["reloj"] = estado["clock"]
    vistos = set(frente["vistos"])
    danos = {}
    for k, xy in _puntos(p):
        if k in vistos or not F._row(p, estado, *xy):
            continue
        danos[k] = 100
        if p.mundo.tipo != "mar":
            via = CU.via(p, *xy)
            if via not in vistos:
                danos[via] = 100
    afectados = _aplicar(p, "incendio", danos)
    _avisar(p, "incendio", afectados, anunciar=not vistos)
    frente["vistos"].extend(afectados)
    return afectados
