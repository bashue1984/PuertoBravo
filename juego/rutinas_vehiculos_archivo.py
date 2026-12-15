"""Custodia única del cuerpo y del coche; los controladores externos no se copian."""
import copy
import math

from . import necesidades_npc as N, ciclo_vida as C, nucleo_espiritu as NS
from . import vehiculo_actor as VA, realismo_vehiculos as RV, sistemas, ajustes_vehiculo
from . import posesion_estado as PE, vista_posesion as VP, nucleo_estado as NE
from .entidades import Persona

FASES = ("reposo", "al_coche", "conducir", "compra", "reclamar", "volver_coche",
         "sin_coche", "interrumpida", "muerto")


def _xy(x):
    return (isinstance(x, (list, tuple)) and len(x) == 2
            and all(isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n) for n in x))


def _plaza(d):
    return (isinstance(d, dict) and type(d.get("id")) is int and d["id"] >= 0
            and _xy((d.get("x"), d.get("y"))) and type(d.get("dir")) is int and 0 <= d["dir"] < 4)


def valido(r):
    return (isinstance(r, dict) and r.get("fase") in FASES
            and all(isinstance(r.get(k), str) and r[k] for k in
                    ("id", "recibo", "mapa", "cuerpo", "cuerpo_inicial", "necesidades_id", "vehiculo"))
            and _xy(r.get("casa")) and _plaza(r.get("plaza")) and _plaza(r.get("plaza_casa"))
            and isinstance(r.get("espera"), (int, float)) and math.isfinite(r["espera"]) and r["espera"] >= 0
            and type(r.get("vueltas")) is int and r["vueltas"] >= 0
            and (r["fase"] not in ("al_coche", "reclamar") or isinstance(r.get("ruta"), list) and all(_xy(x) for x in r["ruta"]))
            and (r["fase"] not in ("al_coche", "conducir") or isinstance(r.get("encargo"), dict)
                 and isinstance(r["encargo"].get("retorno"), dict) and "xy" in r["encargo"]["retorno"]))


def prueba(r):
    return {k: r[k] for k in ("id", "recibo", "cuerpo_inicial", "necesidades_id", "vehiculo")}


def propia(r, fila):
    return isinstance(fila, dict) and fila.get("rutina_propietario") == prueba(r)


def titulo(r):
    f = r.get("persona")
    if not propia(r, f):
        return False
    if f.get("externo"):
        return f.get("cuerpo_id") == r["cuerpo"]
    d = f.get("cuerpo", {})
    return (isinstance(d, dict) and isinstance(d.get("ciclo_vida"), dict)
            and d["ciclo_vida"].get("id") == r["cuerpo"] and d.get("necesidades_id") == r["necesidades_id"])


def mapa(p):
    return getattr(p, "_necesidades_mapa_exterior", None) or p.mundo.id


def vehiculos(p):
    contexto = getattr(getattr(p, "_combate_interior", None), "_contexto", None)
    return contexto[0]["vehiculos"] if contexto is not None else p.vehiculos


def actores(p):
    exterior = getattr(getattr(p, "_combate_interior", None), "_contexto", None)
    gente = list(p.personas) + [a for v in p.vehiculos for a in getattr(v, "pasajeros", ())]
    if isinstance(exterior, tuple) and exterior and isinstance(exterior[0], dict):
        gente += list(exterior[0].get("personas", ()))
        gente += [a for v in exterior[0].get("vehiculos", ()) for a in getattr(v, "pasajeros", ())]
    vistos = set()
    for q in gente:
        if id(q) not in vistos:
            vistos.add(id(q))
            yield q


def coche_externo(p, v):
    return v is p.j.veh or VA.controlado(p, v) or p.es_mio(v) or v is p.tu_vehiculo()


def guardar(s, r):
    p = s.p
    q, v = s.actores.get(r["id"]), s.coches.get(r["id"])
    if q is not None:
        cuerpo = getattr(q, "ciclo_vida", {})
        if (isinstance(cuerpo, dict) and cuerpo.get("id") == r["cuerpo"]
                and getattr(q, "necesidades_id", None) == r["necesidades_id"]):
            actuales = list(actores(p))
            externo = (q.tipo != "civil" or VA.vehiculo(p, q) is not None or getattr(q, "de_banda", False) or q.tag is not None
                       or PE.dirigido(p, q) and VP.valida(p, p.j.posesion.datos))
            if externo:
                r["persona"] = {"mapa": mapa(p), "externo": True, "cuerpo_id": r["cuerpo"], "rutina_propietario": prueba(r)}
            elif any(a is q for a in actuales):
                xy = N.posicion_guardada(p, q)
                f = {k: copy.deepcopy(getattr(q, k)) for k in N._BASE if hasattr(q, k)}
                f.update(x=xy[0], y=xy[1], mapa=mapa(p), muerto=q.muerto,
                         cuerpo=N.guardar_persona(q), rutina_propietario=prueba(r))
                anterior = r.get("persona", {})
                if isinstance(anterior.get("nucleo_transicion"), dict):
                    f["nucleo_transicion"] = copy.deepcopy(anterior["nucleo_transicion"])
                r["persona"] = f
                if q.muerto or cuerpo.get("muerto") or getattr(q, "desaparecido", False):
                    r["fase"] = "muerto"
            elif isinstance(r.get("persona"), dict):
                r["persona"]["ausente"] = True
    if v is not None and getattr(v, "_rv_id", None) == r["vehiculo"]:
        if v.muerto:
            r["coche"] = {"mapa": mapa(p), "muerto": True, "rutina_propietario": prueba(r)}
        elif coche_externo(p, v):
            r["coche"] = {"mapa": mapa(p), "externo": True, "rutina_propietario": prueba(r)}
        elif v in vehiculos(p):
            f = p._veh_fuera_dict(v)
            f.update(RV._fila(p, v))
            f.update(mapa=mapa(p), rutina_propietario=prueba(r), plaza=getattr(v, "plaza", None),
                     motor_apagado=getattr(v, "motor_apagado", False), ardiendo=v.ardiendo)
            for k in ("propio", "robado", "cerrado", "puente", "en_marcha"):
                if hasattr(v, k):
                    f[k] = bool(getattr(v, k))
            r["coche"] = f
        elif isinstance(r.get("coche"), dict):
            r["coche"]["ausente"] = True


def _persona(s, r):
    p, f = s.p, r.get("persona")
    if not propia(r, f) or f.get("mapa") != p.mundo.id:
        return None
    grupo = [q for q in actores(p) if getattr(q, "necesidades_id", None) == r["necesidades_id"]
             or (getattr(q, "ciclo_vida", {}) or {}).get("id") == r["cuerpo"]]
    if grupo:
        return grupo[0] if (len(grupo) == 1 and getattr(grupo[0], "necesidades_id", None) == r["necesidades_id"]
                           and (getattr(grupo[0], "ciclo_vida", {}) or {}).get("id") == r["cuerpo"]) else None
    if f.get("externo") or f.get("ausente") or f.get("muerto") or r["fase"] == "muerto":
        return None
    fila = copy.deepcopy(f)
    if not NS.instantanea(p, fila):
        return None
    cuerpo = fila.get("cuerpo", {})
    c = cuerpo.get("ciclo_vida", {})
    if (not isinstance(c, dict) or c.get("muerto") or c.get("desaparecido")
            or c.get("id") != r["cuerpo"] or cuerpo.get("necesidades_id") != r["necesidades_id"]
            or cuerpo.get("desaparecido") or fila.get("tipo") != "civil"
            or fila.get("tag") is not None
            or not all(isinstance(fila.get(k), (int, float)) and math.isfinite(fila[k]) for k in ("x", "y", "salud"))
            or fila["salud"] <= 0 or not 0 <= fila["x"] <= p.mundo.ancho or not 0 <= fila["y"] <= p.mundo.alto):
        return None
    q = Persona(fila["tipo"], fila["x"], fila["y"], fila.get("nombre"))
    for k in N._BASE:
        if k in fila:
            setattr(q, k, copy.deepcopy(fila[k]))
    N.cargar_persona(q, cuerpo)
    q.ciclo_vida = C.canonico(p, q.ciclo_vida)
    p.personas.append(q)
    return q


def _coche(s, r):
    p, f = s.p, r.get("coche")
    if not propia(r, f) or f.get("mapa") != p.mundo.id or f.get("muerto"):
        return None
    grupo = [v for v in p.vehiculos if getattr(v, "_rv_id", None) == r["vehiculo"]]
    if grupo:
        return grupo[0] if len(grupo) == 1 and not grupo[0].muerto else None
    if f.get("externo") or f.get("ausente"):
        return None
    d = f.get("realismo_vehiculo", {})
    if (not isinstance(d, dict) or d.get("_rv_id") != r["vehiculo"]
            or f.get("modelo") not in p.modelos or type(f.get("dir")) is not int or not 0 <= f["dir"] < 4
            or f.get("ia") not in ("rutina", "aparcado", None)
            or f.get("tag") is not None
            or not all(isinstance(f.get(k), (int, float)) and math.isfinite(f[k]) for k in ("x", "y", "salud", "vel", "vel_obj", "rumbo"))
            or f["salud"] <= 0 or not 0 <= f["x"] <= p.mundo.ancho or not 0 <= f["y"] <= p.mundo.alto):
        return None
    plaza = f.get("plaza")
    if plaza is not None:
        if not any(s.get("id") == plaza for s in p.mundo.aparcados):
            return None
        # Una plaza ocupada no autoriza borrar el vehículo que ya existe allí.
        if plaza in p.plazas_activas or any(not v.muerto and v.dist(f["x"], f["y"]) < 5 for v in p.vehiculos):
            return None
    v = p.crear_vehiculo(f["modelo"], f["x"], f["y"], f["dir"], "aparcado")
    sistemas.poner(v, f.get("mejoras"))
    ajustes_vehiculo.cargar(v, f)
    p.averias_de_dict(v, f)
    v.nombre = f.get("nombre", v.nombre)
    v.salud, v.rumbo, v.vel, v.vel_obj = f["salud"], f["rumbo"], f["vel"], f["vel_obj"]
    RV.cargar_vehiculo(v, f, movimiento=True)
    for k in ("propio", "robado", "cerrado", "puente", "en_marcha"):
        if k in f:
            setattr(v, k, f[k] is True)
    v.ocupado, v.motor_apagado, v.plaza = False, f.get("motor_apagado", True), plaza
    v.ardiendo = f.get("ardiendo", -1.)
    if v.ardiendo >= 0:
        v.fuego = p.son("fuego", bucle=True, xy=(v.x, v.y), ref=8, maxd=90)
    if plaza is not None:
        p.plazas_activas[plaza] = v
    return v


def restaurar(s):
    p = s.p
    for k, r in list(s.datos.items()):
        if not valido(r) or r["id"] != k:
            continue
        q, v = s.actores.get(k), s.coches.get(k)
        nuevo = q is None
        if q is None:
            q = _persona(s, r)
            if q is not None:
                s.actores[k] = q
        if v is None:
            v = _coche(s, r)
            if v is not None:
                s.coches[k] = v
        if (nuevo and q is not None and v is not None and r["fase"] in ("conducir", "volver_coche")
                and propia(r, r.get("persona")) and not r["persona"].get("externo")
                and propia(r, r.get("coche")) and not r["coche"].get("externo")
                and q in p.personas and not getattr(v, "pasajeros", ()) and v is not p.j.veh):
            p.personas.remove(q)
            v.conductor, v.pasajeros, q.veh = q, [q], v
            v.ocupado, v.ia = True, "rutina"
            q.x, q.y = v.x, v.y
            plaza = r.get("plaza", {})
            if isinstance(plaza, dict) and plaza.get("id") not in p.plazas_activas:
                p.plazas_activas[plaza["id"]] = v


def cambio_externo(s, r, miembro, cuerpo, recibo, forma):
    """Migra solo la referencia de título; la otra custodia conserva su cuerpo."""
    if not valido(r) or not propia(r, r.get("persona")):
        return False
    f = r["persona"]
    n = NE.miembros(s.p).get(miembro)
    if (not NE.local(s.p) or not f.get("externo") or f.get("cuerpo_id") != r["cuerpo"]
            or not isinstance(n, dict) or n.get("id") != miembro
            or n.get("cuerpo") != cuerpo or n.get("necesidades_id") != r["necesidades_id"]
            or not isinstance(n.get("vida"), dict) or n["vida"].get("id") != cuerpo
            or n["vida"].get("muerto") or n["vida"].get("desaparecido") or forma != "fisica"):
        return False
    enlaces = n.get("vinculos", [])
    enlace = enlaces[-1] if isinstance(enlaces, list) and enlaces else {}
    esperado = {"anterior": r["cuerpo"], "nuevo": cuerpo, "recibo": recibo}
    fase = n.get("espiritual", {})
    if (not isinstance(enlace, dict) or enlace != esperado or not isinstance(fase, dict)
            or not recibo or fase.get("forma") != forma or fase.get("cuerpo") != cuerpo
            or fase.get("recibo") != recibo or r["cuerpo_inicial"] not in n.get("cuerpos", ())):
        return False
    gente = [q for q in actores(s.p) if getattr(q, "necesidades_id", None) == r["necesidades_id"]
             or (getattr(q, "ciclo_vida", {}) or {}).get("id") in (r["cuerpo"], cuerpo)]
    if gente:
        if (len(gente) != 1 or gente[0].ciclo_vida is not n["vida"]
                or getattr(gente[0], "necesidades_id", None) != r["necesidades_id"]):
            return False
    else:
        filas = NS._filas(s.p, n)
        prueba_fila = dict(miembro=miembro, necesidades_id=r["necesidades_id"], **esperado)
        if (len(filas) != 1 or filas[0][1].get("nucleo_transicion") != prueba_fila
                or filas[0][1].get("cuerpo", {}).get("ciclo_vida", {}).get("id") != cuerpo
                or filas[0][1].get("cuerpo", {}).get("necesidades_id") != r["necesidades_id"]):
            return False
    r["cuerpo"] = f["cuerpo_id"] = cuerpo
    return True


def filas_nucleo(s, miembro):
    filas = []
    for r in s.datos.values():
        f = r.get("persona", {}) if isinstance(r, dict) else {}
        d = f.get("cuerpo", {}) if isinstance(f, dict) else {}
        c = d.get("ciclo_vida", {}) if isinstance(d, dict) else {}
        if (valido(r) and propia(r, f) and f.get("mapa") in s.p.mapas and not f.get("externo")
                and isinstance(c, dict) and c.get("id") == miembro.get("cuerpo") == r["cuerpo"]
                and d.get("necesidades_id") == miembro.get("necesidades_id") == r["necesidades_id"]):
            filas.append((f["mapa"], f))
    return filas
