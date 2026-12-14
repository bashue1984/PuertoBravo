"""Pruebas de custodia y estado físico del vuelo, sin sustituir al Jugador."""
import math
import copy

from . import vista_posesion as VP

FASES = ("tierra", "despegue", "vuelo", "aterrizando", "sin_motor", "caida_libre")
BOOL = ("_vl_despegue_directo", "_vl_aterrizar_aqui", "bajar_al_tocar", "forzoso")


def finito(n):
    return isinstance(n, (float, int)) and not isinstance(n, bool) and math.isfinite(n)


def actor(p):
    sistema = getattr(getattr(p, "sis", None), "posesion", None)
    return sistema.actor() if sistema is not None else None


def vehiculo(p):
    q = actor(p)
    v = getattr(q, "veh", None)
    return v if q is not None and pertenece(p, v, q) else None


def pertenece(p, v, q=None):
    if q is None:
        return v is not None and v is p.j.veh and v in p.vehiculos and not v.muerto
    if (v is None or v not in p.vehiculos or v.muerto or getattr(q, "veh", None) is not v
            or getattr(v, "conductor", None) is not q or q not in getattr(v, "pasajeros", ())):
        return False
    d = getattr(v, "conductor_npc", None)
    if (actor(p) is q and isinstance(d, dict) and d.get("v") == 1
            and d.get("cuerpo") == getattr(q, "ciclo_vida", {}).get("id")
            and d.get("necesidades_id") == getattr(q, "necesidades_id", None)
            and d.get("recibo") == p.j.posesion.datos.get("viaje")):
        return True
    sistema = getattr(getattr(p, "sis", None), "vuelos_npc", None)
    return sistema is not None and sistema.controlado(v, q)


def guardar(v):
    if not v.modelo.get("vuela") or getattr(v, "fase", None) not in FASES:
        return None
    d = {"v": 1, "modelo": v.modelo["id"], "fase": v.fase,
         "alt": getattr(v, "alt", 0.), "caida": getattr(v, "_vl_vel_caida", 0.)}
    d.update({k: bool(getattr(v, k, False)) for k in BOOL})
    return d if valido(d, v.modelo["id"]) else None


def valido(d, modelo):
    return (isinstance(d, dict) and type(d.get("v")) is int and d["v"] == 1
            and d.get("modelo") == modelo and d.get("fase") in FASES
            and finito(d.get("alt")) and 0 <= d["alt"] <= 100000
            and finito(d.get("caida")) and 0 <= d["caida"] <= 10000
            and all(type(d.get(k)) is bool for k in BOOL)
            and (d["fase"] != "tierra" or d["alt"] == 0)
            and (d["alt"] > 0 or d["fase"] in ("tierra", "despegue"))
            and (not d["_vl_aterrizar_aqui"] or d["fase"] in ("tierra", "aterrizando")))


def cargar(v, d):
    if not v.modelo.get("vuela") or not valido(d, v.modelo["id"]):
        return False
    v.alt, v.fase = float(d["alt"]), d["fase"]
    v._vl_vel_caida, v._vl_tocados = float(d["caida"]), set()
    for k in BOOL:
        setattr(v, k, d[k])
    return True


def posado(p, v, q):
    if q is not None:
        p.sis.vuelos_npc.posado(v, q)


def metros(p, distancia, q):
    if q is None:
        p.j.stats["metros_coche"] += distancia

def anclar(p, q):
    if q is not None and actor(p) is q and "ancla_aerea" not in p.j.posesion.datos:
        p.j.posesion.datos["ancla_aerea"] = VP.ancla(p)


def ancla_valida(p, datos):
    a = datos.get("ancla_aerea") if isinstance(datos, dict) else None
    if not isinstance(a, dict) or a.get("cuerpo") != VP.cuerpo_jugador(p):
        return None
    m = p.mapas.get(a.get("mapa"))
    if (m is None or a["mapa"] != p.j.mapa
            or not all(finito(a.get(k)) and a[k] == getattr(p.j, k) for k in ("x", "y", "rumbo"))
            or not (0 <= a["x"] <= m.ancho and 0 <= a["y"] <= m.alto)):
        return None
    return copy.deepcopy(a)

def sincronizar(v, q):
    if q is not None and getattr(q, "veh", None) is v:
        q.x, q.y = v.x, v.y
        e = getattr(q, "control_actor", None)
        if isinstance(e, dict):
            e["rumbo"] = v.rumbo
