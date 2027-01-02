"""Entregas de los vendedores. Una compra nunca liquida una segunda unidad por sorpresa."""
from copy import deepcopy
import math
from types import SimpleNamespace

from . import ajustes_vehiculo, sistemas, vehiculo_ajustado, vehiculos_inventario as VI
from .i18n import tr


def desde_ficha(p, d, *, barco=False):
    """Convierte un registro de garaje, hangar o amarre sin sacar el vehículo a la calle."""
    if not isinstance(d, dict) or not isinstance(d.get("modelo"), str):
        return None
    modelo = d["modelo"]
    mo = p.modelos.get(modelo)
    if not mo or any(d.get(k) for k in ("prestamo", "prestado_de", "alquilado", "de_trabajo", "muerto", "ardiendo")):
        return None
    try:
        base = float(mo["salud"])
        v = SimpleNamespace(modelo=mo, salud=base, salud_max=base, mejoras={})
        vehiculo_ajustado.de_dict(v, d)
        sistemas.poner(v, d.get("mejoras"))
        ajustes_vehiculo.cargar(v, d)
        if barco and d.get("astillero"):
            v.mejoras_barco = dict(d["astillero"])
            v.salud_max = float(v.modelo["salud"]) * sistemas.factor_blindaje(v)
        salud = float(d.get("salud", v.salud_max))
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(salud) or salud <= 0:
        return None
    datos = deepcopy(d)
    if barco:
        datos.pop("en", None)
        datos["barco"] = dict(datos, en="")
    return {"modelo": modelo, "nombre": d.get("nombre") or mo["nombre"],
            "salud": salud, "salud_max": v.salud_max, "datos": datos}


def rotular(p, mo, texto):
    return VI.rotular(p, mo["id"], texto)


def disponible(p, modelo):
    return VI.compras_activas(p) and not VI.en_inventario(p, modelo)


def guardar(p, v=None, *, barco=None):
    """Solo para la unidad recién pagada. Si se devuelve texto vacío, sigue la entrega normal."""
    modelo = barco["modelo"] if barco is not None else v.modelo["id"]
    if not disponible(p, modelo):
        return ""
    if barco is not None:
        ficha = desde_ficha(p, barco, barco=True)
        if not ficha:
            return ""
    else:
        if v is p.j.veh or v.muerto or v.salud <= 0 or v not in p.vehiculos:
            return ""
        ficha = VI.ficha(p, v)
        p.quitar_vehiculo(v)
    VI.registros(p)[modelo] = ficha
    return tr("{nombre} se guarda en el inventario.").format(nombre=ficha["nombre"])
