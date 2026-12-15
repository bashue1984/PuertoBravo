"""Carga física de vehículos de una vista NPC; nunca contiene otro conductor."""
import copy
import math

_SONIDOS = frozenset(("canal", "sirena", "alarma", "fuego", "radio_canal", "nitro_canal"))
_REFERENCIAS = frozenset(("id", "modelo", "conductor", "pasajeros", "conductor_npc", "vuelo_npc", "_vl_tocados"))
_IDENTIDAD = frozenset(("muerto", "_rv_id", "viajes_npc_cerrados", "vista_npc"))
_OMITIR = _SONIDOS | _REFERENCIAS | _IDENTIDAD | frozenset(("arranque_hasta", "t_choque", "t_claxon",
    "t_giro", "t_parado", "t_arrancado", "t_forzoso"))
_NATIVOS = frozenset(("x", "y", "salud", "rumbo", "dir", "ia", "tag", "nombre", "vel", "vel_obj",
                     "ocupado", "litros", "queroseno", "km", "km_revision", "rv_asistencia",
                     "bateria", "bateria_credito", "pinchada", "pinchos", "reventada",
                     "revision_debida", "rv_averiado", "motor_roto", "motor_aviso",
                     "alt", "fase", "_rv_retomar_alt", "mejoras", "equipo_especial",
                     "_agua_libre", "profundidad", "viaje_npc", "_rv_prestamo_ocupado",
                     "agresor", "provocado", "_vl_vel_caida", "_vl_despegue_directo", "_vl_aterrizar_aqui", "bajar_al_tocar", "forzoso"))


def _simple(v):
    if v is None or isinstance(v, (str, bool, int)):
        return True
    if isinstance(v, float):
        return math.isfinite(v)
    if isinstance(v, (list, tuple)):
        return all(_simple(x) for x in v)
    if isinstance(v, dict):
        return all(isinstance(k, str) and _simple(x) for k, x in v.items())
    return False


def preparar(v, conductor=None):
    """Preflight: no se descarta un pasajero ni una referencia de otro sistema."""
    if (v.muerto or v.tag or v.ia not in (None, "aparcado", "trafico", "barco")
            or any(getattr(v, k, None) for k in ("po_id", "sv_id", "id_red", "red_dueno", "remolcado_por", "remolque"))
            or any(q is not conductor for q in getattr(v, "pasajeros", ()))
            or getattr(v, "conductor", None) not in (None, conductor)):
        return None
    datos = {k: copy.deepcopy(x) for k, x in v.__dict__.items() if k not in _OMITIR and _simple(x)}
    if any(k not in _OMITIR and not _simple(x) for k, x in v.__dict__.items()):
        return None
    return {"v": 1, "datos": datos}


def valido(d):
    e = d.get("vista_estado") if isinstance(d, dict) else None
    return (isinstance(e, dict) and e.get("v") == 1 and isinstance(e.get("datos"), dict)
            and not any(k in _OMITIR for k in e["datos"]) and _simple(e["datos"])
            and d.get("realismo_vehiculo", {}).get("vista_npc") is True
            and e["datos"].get("ia") in (None, "aparcado", "trafico", "barco")
            and not e["datos"].get("tag") and not e["datos"].get("muerto"))


def guardar(v, d):
    if getattr(v, "vista_npc", False):
        e = preparar(v, getattr(v, "conductor", None))
        if e is not None:
            d["vista_estado"] = e
            for k in ("x", "y", "salud", "rumbo", "dir", "ia", "tag"):
                d.setdefault(k, getattr(v, k))


def cargar(v, d):
    if not valido(d):
        return False
    datos = {k: copy.deepcopy(x) for k, x in d["vista_estado"]["datos"].items() if k not in _NATIVOS}
    if isinstance(datos.get("plaza"), list):
        datos["plaza"] = tuple(datos["plaza"])
    v.__dict__.update(datos)
    v.vista_npc = True
    return True
