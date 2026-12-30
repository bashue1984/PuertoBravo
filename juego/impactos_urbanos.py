"""Consecuencias físicas y comerciales de las averías del municipio."""
from . import conservacion_urbana as CU, premisas_identidad as PI, emergencias_edificios as EE
from . import siniestros_urbanos as SU
from .i18n import tr


def cierre(p, l, *, cliente=False):
    """Deja pasar por las salidas, las puertas de auxilio y los objetivos en curso."""
    if not CU.activo(p) or l is None or l.tipo == "salida" or l.get("puerta_interior"):
        return ""
    origen = PI.origen(p, l)
    if cliente and origen is not None and EE.peligro(p, l):
        return tr("{nombre}. Evacuación en curso. No entres.").format(nombre=l.nombre)
    if origen is None or CU.abierto(p, CU.edif(origen.id)) and (l is origen or CU.abierto(p, CU.edif(l.id))):
        return ""
    if not cliente:
        if l.tipo in ("hospital", "comisaria", "juzgado", "prision") or l.id == "mf_prision":
            return ""
        mision = getattr(p, "mision", None) or {}
        ficha = mision.get("def", {})
        if ficha.get("lugar") == l.id or any(s.get("lugar") == l.id for s in ficha.get("pasos", ())):
            return ""
        tarea = getattr(p, "trabajo", None) or {}
        if l.id in (tarea.get("lugar"), tarea.get("local"), tarea.get("origen"), tarea.get("destino")):
            return ""
    return tr("{nombre}. Edificio fuera de servicio. Abre los servicios urbanos para repararlo.").format(nombre=l.nombre)


def viales(p):
    """Se consulta una vez por ciclo de tráfico. Con la red sana se omiten los cálculos de calles."""
    if not CU.activo(p) or p.mundo.tipo in ("interior", "recinto"):
        return None
    estado = CU._leer(p).get("estado", {})
    if not estado or 0 not in estado.values() or CU.protegida(p):
        return None
    return estado


def velocidad(p, v, estado):
    if not estado or p.en_el_aire(v) or p.mundo.superficie(v.x, v.y) != "calzada":
        return 1.
    if estado.get("calzada", 100) and estado.get(CU.via(p, v.x, v.y), 100):
        return 1.
    return min(100, CU.regla(p, "paso_averia", 25)) / 100.


def choque(p, v, intensidad):
    if intensidad > 8 and not p.en_el_aire(v):
        CU.impacto(p, v.x, v.y, CU.regla(p, "dano_choque", 15), "vehiculo")


def explosion(p, x, y, vehiculo=False, *, radio=0, potencia=0):
    causa = "vehiculo" if vehiculo else "persona"
    dano = CU.regla(p, "dano_explosion", 35)
    if p.mundo.tipo == "interior":
        l = getattr(p.mundo, "lugar", None)
        if l is not None and not getattr(getattr(p, "_combate_interior", None), "a_bordo", False):
            CU.desgaste(p, CU.edif(l.id), dano, causa)
    elif CU.opcion(p, "desastres_urbanos") and potencia >= CU.regla(p, "potencia_siniestro", 300) and radio > 0:
        return SU.explosion(p, x, y)
    else:
        sitio = CU.objetivo(p, x, y)
        if (sitio and SU.industrial(sitio) and 0 < CU.salud(p, sitio) <= dano and not CU.protegido(p, sitio)
                and CU.opcion(p, "desastres_urbanos")):
            return SU.explosion(p, x, y, origen=sitio)
        CU.desgaste(p, sitio, dano, causa)


def suspendida(p, k, anio=None):
    if anio is None and not CU.abierto(p, k):
        return tr("Actividad suspendida. Repara el edificio en los servicios urbanos.")
    return ""
