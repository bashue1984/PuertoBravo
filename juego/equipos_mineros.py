"""Equipos de extracción independientes de los depósitos y de las centrales térmicas."""
from . import estado_redes as ER
from .i18n import tr


def catalogo(p, anio=None):
    if not ER.disponible(p):
        return {}
    fecha = ER.era(p) if anio is None else anio
    return {d["id"]: d for d in getattr(p, "datos", {}).get("recursos_mineros", ())
            if d.get("id") and d.get("nombre") and d.get("sitio") in ("cantera", "pozo_mina", "plataforma")
            and type(d.get("desde")) is int and fecha >= d["desde"]
            and all(type(d.get(k)) is int and 1 <= d[k] <= 1000000 for k in ("reserva", "precio", "tanda"))
            and type(d.get("demanda")) is int and 0 <= d["demanda"] <= 1000000}


def claves(d):
    if d["sitio"] == "refineria":
        return ("refineria",)
    equipo = "equipo:" + d["id"]
    return ("plataforma", equipo) if d["sitio"] == "plataforma" else (equipo,)


def instalaciones(p, anio=None):
    """El compresor y la torre son distintos aunque compartan la plataforma."""
    cat = catalogo(p, anio)
    equipos = {}
    for k, d in cat.items():
        if d["sitio"] == "plataforma":
            equipos["plataforma"] = (tr("Plataforma de petróleo y gas"), "plataforma")
        if k == "crudo":
            nombre = tr("Torre de perforación de petróleo")
        elif k == "gas":
            nombre = tr("Compresor de gas natural")
        else:
            nombre = tr("Equipo de extracción de {nombre}").format(nombre=d["nombre"])
        equipos["equipo:" + k] = (nombre, d["sitio"])
    if "crudo" in cat:
        equipos["refineria"] = (tr("Refinería de combustible"), "refineria")
    return equipos
