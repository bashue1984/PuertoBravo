"""Nombre del servicio disponible sin abandonar el vehículo."""
from .datos_equipo_fs import VEHICULOS
from .i18n import tr


# Familias de la flota local y modelos con espacio para un baño fijo.
_A_BORDO = {
    "caravana", "autocaravana", "autobus", "autocar", "fl_noria",
    "velero", "yate", "catamaran", "pesquero", "remolcador", "fl_junco", "fl_ria",
    "fl_titanic", "fl_olympic", "fl_concorde", "fl_comet",
    "lanzadera_empresa", "dirigible", "aerobus", "zepelin",
    "fl_nacar", "fl_azahar", "avion_pasajeros", "avion_carga", "lanzadera_horizonte", "inodoro_orbital",
    "fs_bombardero", "fs_b25_mitchell", "fs_dakota", "fs_he111", "fs_ju88",
    "fs_pzl_37_los", "fs_sm79", "fs_g3m", "fs_martin_139", "fs_do17",
}


def nombre(p, veh):
    """Usa el modelo de origen. Volar o navegar con un coche no cambia su equipamiento."""
    modelo = getattr(veh, "_truco_modelo", None) or getattr(veh, "modelo", None) or getattr(veh, "mod", veh)
    if isinstance(modelo, str):
        modelo = p.modelos.get(modelo, {})
    if not isinstance(modelo, dict):
        modelo = {}
    if fijo(modelo):
        return tr("Usar el baño de a bordo")
    return tr("Usar el kit de baño portátil")


def fijo(modelo):
    ficha = VEHICULOS.get(modelo.get("origen_fs"))
    return (modelo.get("id") in _A_BORDO or modelo.get("familia_local") in _A_BORDO
            or modelo.get("ferroviario") or modelo.get("tipo") in ("tren", "tranvia", "mercancias")
            or modelo.get("trabajo") == "autobus" or (ficha and ficha[2] in ("agua_profunda", "submarino")))
