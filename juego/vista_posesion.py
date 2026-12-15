"""La vista de un cuerpo viajero no cambia el mapa ni el perfil de su alma."""
import copy
import math


def finito(n):
    return isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n)


def recibo(n):
    return isinstance(n, str) and len(n) == 32 and all(c in "0123456789abcdef" for c in n)


def cuerpo_jugador(p):
    d = getattr(p.j, "ciclo_vida", {})
    c = d.get("jugador", {}) if isinstance(d, dict) else {}
    return c.get("id") if isinstance(c, dict) else None


def ancla(p):
    return {"mapa": p.j.mapa, "x": p.j.x, "y": p.j.y, "rumbo": p.j.rumbo,
            "cuerpo": cuerpo_jugador(p),
            "guardaespaldas": sum(1 for q in p.personas if q.tipo == "aliado" and not q.muerto and not getattr(q, "de_banda", False))}


def valida(p, d):
    """Comprueba solo referencias; no crea personas ni materializa inventarios."""
    if not isinstance(d, dict) or d.get("v") != 1 or d.get("fase") != "activa" or d.get("modo") != "control":
        return False
    v = d.get("vista")
    if not isinstance(v, dict) or v.get("v") != 1 or not recibo(v.get("recibo")):
        return False
    a = v.get("fuente")
    fuente = p.mapas.get(a.get("mapa")) if isinstance(a, dict) else None
    destino = p.mapas.get(d.get("mapa"))
    if (fuente is None or destino is None or fuente.tipo in ("recinto", "interior")
            or destino.tipo in ("recinto", "interior")
            or getattr(fuente, "epoca", None) != getattr(destino, "epoca", None)
            or a.get("cuerpo") != cuerpo_jugador(p) or d.get("alma_cuerpo") != a.get("cuerpo")
            or a.get("mapa") != p.j.mapa
            or not all(finito(a.get(k)) for k in ("x", "y", "rumbo"))
            or not (0 <= a["x"] <= fuente.ancho and 0 <= a["y"] <= fuente.alto)
            or any(a[k] != getattr(p.j, k) for k in ("x", "y", "rumbo"))
            or not isinstance(d.get("cuerpo"), str) or not d["cuerpo"]
            or d["cuerpo"] == a["cuerpo"] or not isinstance(d.get("necesidades_id"), str)
            or not all(finito(d.get(k)) for k in ("x", "y"))
            or not (0 <= d["x"] <= destino.ancho and 0 <= d["y"] <= destino.alto)):
        return False
    return True


def _filas(guardado):
    necesidades = guardado.get("necesidades_npc", {})
    mapas = necesidades.get("mapas", {}) if isinstance(necesidades, dict) else {}
    if isinstance(mapas, dict):
        for mapa, filas in mapas.items():
            if isinstance(filas, list):
                for f in filas:
                    if isinstance(f, dict):
                        yield mapa, f, None
    mapas = guardado.get("realismo_vehiculos", {})
    if isinstance(mapas, dict):
        for mapa, estado in mapas.items():
            if not isinstance(estado, dict) or not isinstance(estado.get("vehiculos"), list):
                continue
            for v in estado["vehiculos"]:
                conductor = v.get("conductor_npc") if isinstance(v, dict) else None
                f = conductor.get("persona") if isinstance(conductor, dict) else None
                if isinstance(f, dict):
                    yield mapa, f, v


def mapa_carga(p, guardado):
    """Se llama antes de restaurar N/RV y antes de que App active la partida."""
    d = p.j.posesion.datos
    if not isinstance(d, dict) or "vista" not in d:
        return None
    if not valida(p, d) or guardado.get("veh"):
        p.j.posesion.datos = {}
        return None
    encontrados = []
    for mapa, fila, vehiculo in _filas(guardado):
        fisico = fila.get("cuerpo")
        vida = fisico.get("ciclo_vida") if isinstance(fisico, dict) else None
        if isinstance(vida, dict) and (vida.get("id") == d["cuerpo"]
                or fisico.get("necesidades_id") == d["necesidades_id"]):
            encontrados.append((mapa, fila, vehiculo))
    if len(encontrados) != 1:
        p.j.posesion.datos = {}
        return None
    mapa, fila, v = encontrados[0]
    fisico, vida = fila["cuerpo"], fila["cuerpo"]["ciclo_vida"]
    bien = (mapa == d["mapa"] and vida.get("id") == d["cuerpo"]
            and fisico.get("necesidades_id") == d["necesidades_id"]
            and not fila.get("muerto") and not vida.get("muerto") and not vida.get("desaparecido")
            and finito(fila.get("salud")) and fila["salud"] > 0
            and fila.get("tipo") in ("civil", "banda", "enemigo", "policia") and not fila.get("tag"))
    if v is not None:
        c = v["conductor_npc"]
        vinculo = c.get("vinculo", {})
        bien = (bien and isinstance(vinculo, dict)
                and c.get("v") == vinculo.get("v") == 1
                and c.get("vehiculo") == v.get("realismo_vehiculo", {}).get("_rv_id") == d.get("vehiculo")
                and vinculo.get("cuerpo") == d["cuerpo"]
                and vinculo.get("alma") == d["alma_cuerpo"]
                and vinculo.get("necesidades_id") == d["necesidades_id"]
                and recibo(vinculo.get("recibo")) and vinculo["recibo"] == d.get("viaje")
                and vinculo["recibo"] not in v.get("viajes_npc_cerrados", ())
                and v.get("realismo_vehiculo", {}).get("viaje_npc") is True)
    else:
        bien = bien and not d.get("vehiculo") and not d.get("viaje")
    if not bien:
        p.j.posesion.datos = {}
        return None
    return p.mapas[mapa]


def guardar(p, jugador):
    d = p.j.posesion.datos
    if valida(p, d) and d["mapa"] == p.mundo.id:
        jugador["mapa"] = p.j.mapa
        if p.mundo.id != p.j.mapa:
            filas = (getattr(p, "_necesidades_npc", {}) or {}).get("mapas", {}).get(p.j.mapa, [])
            jugador["guardaespaldas"] = sum(1 for f in filas if f.get("tipo") == "aliado" and not f.get("muerto")
                and finito(f.get("salud")) and f["salud"] > 0 and not f.get("de_banda") and not f.get("nucleo_rol_retirado"))
        jugador["x"], jugador["y"], jugador["rumbo"] = p.j.x, p.j.y, p.j.rumbo
        return True
    return False


def nueva(p, token):
    return {"v": 1, "recibo": token, "fuente": copy.deepcopy(ancla(p))}
