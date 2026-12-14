"""Procedencia comercial por título canónico; las consultas no mueven bienes."""
from . import premisas_identidad as PI

TIPOS = ("exportacion", "contrabando", "taller_armas")


def modo_inicial(p, l):
    if l is None:
        return "legal"
    if l.tipo in TIPOS:
        return "criminal"
    especial = l.get("especial")
    tipo = next((t for t in p.datos.get("tipos_negocio_mas", [])
                 if isinstance(t, dict) and t.get("id") == especial), {})
    if tipo.get("ilegal"):
        return "criminal"
    return "mixto" if tipo.get("produccion") or l.get("discoteca") else "legal"


def firma(p, l):
    r = PI.origen(p, l)
    if r is None or p.lugares.get(r.id) is not r:
        return (None, "legal", -1)
    datos = p.j.comunidad.negocios_operacion
    f = datos.get("modos", {}).get(r.id, {})
    modo = f.get("modo")
    if modo not in ("legal", "criminal", "mixto"):
        modo = modo_inicial(p, r)
    return (r.id, modo, f.get("generacion", 0))


def criminal(p, l):
    return firma(p, l)[1] == "criminal"


def convertido(p, l):
    r = PI.origen(p, l)
    return bool(r is not None and r.id in p.j.comunidad.negocios_operacion.get("modos", {}))


def procedencia(p, l):
    ident, modo, generacion = firma(p, l)
    return {"negocio": ident, "modo": modo, "generacion": generacion}


def ingreso(p, l, cantidad):
    """Clasifica solo el abono que este negocio acaba de entregar al dueño."""
    if cantidad > 0 and criminal(p, l):
        p.hon_negro(cantidad)


def actividad(p, l, antes=False):
    """Un local sin conversión conserva sus actividades nativas mixtas."""
    return criminal(p, l) if convertido(p, l) else antes
