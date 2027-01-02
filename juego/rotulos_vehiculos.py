"""Identifica el modelo del vehículo sin modificar el nombre individual ni registrar ejemplares."""
from .i18n import tr


def en_inventario(p, modelo):
    """Una plaza por modelo, también mientras lo conduces o lo tienes prestado."""
    unidades = getattr(getattr(getattr(p, "j", None), "flota_portatil", None), "unidades", None)
    return isinstance(unidades, dict) and modelo in unidades


def rotular(p, modelo, texto):
    if en_inventario(p, modelo):
        return tr("En inventario, {vehiculo}").format(vehiculo=texto)
    return texto


def rotular_vehiculo(p, v, texto):
    mo = getattr(v, "_truco_modelo", None) or getattr(v, "modelo", None)
    modelo = mo.get("id") if isinstance(mo, dict) else mo
    return rotular(p, modelo, texto) if isinstance(modelo, str) else texto
