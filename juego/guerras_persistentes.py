"""La misma guerra local y sus supervivientes; la derrota tiene una causa real."""
import copy
import math

from .entidades import Persona, Vehiculo
from .i18n import tr

_GUERRA = ("tipo", "barrio", "nombre", "banda", "oleada", "total", "t", "quedan", "limpia", "rec", "base", "bandas", "mapa", "_gp_id")
_PERSONA = ("tipo", "nombre", "x", "y", "salud", "arma", "hostil", "estado", "banda", "activo", "rendido",
            "inofensivo", "deportivo", "avisado", "deja_pasar", "t_disparo", "t_estado", "tono", "punteria",
            "frases", "clase", "ha_gritado", "_gp_id")


def local(p):
    from .defensa_propia import local as es_local
    return es_local(p)


def activo(p):
    return local(p) and p.truco("guerras_persistentes")


def aviso():
    return tr(" Los supervivientes se reagrupan y la guerra sigue contigo, conservando sus heridas y las oleadas pendientes.")


def _numero(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _simple(v):
    if v is None or isinstance(v, (str, bool)):
        return True
    if isinstance(v, (int, float)):
        return math.isfinite(v)
    if isinstance(v, (list, tuple)):
        return all(_simple(x) for x in v)
    if isinstance(v, dict):
        return all(isinstance(k, str) and _simple(x) for k, x in v.items())
    return False


def iniciar(p, g=None):
    g = g if g is not None else p.guerra
    if not activo(p) or not g:
        return
    g.setdefault("mapa", p.mundo.id)
    g.setdefault("_gp_mapa_actual", p.mundo.id)
    if not g.get("_gp_id"):
        anterior = p.tru().get("guerra_siguiente", 0)
        n = max(0, int(anterior)) + 1 if _numero(anterior) else 1
        p.tru()["guerra_siguiente"] = n
        g["_gp_id"] = str(n)
    for i, q in enumerate(g["vivos"]):
        q.__dict__.setdefault("_gp_id", f'{g["_gp_id"]}:{g["oleada"]}:{i}')


def conservar(p, q):
    return bool(activo(p) and p.guerra and q in p.guerra["vivos"] and not q.muerto)


def guardar(p):
    d = getattr(p.j, "trucos", None)
    if not isinstance(d, dict) or not local(p):
        return None
    if not activo(p):
        d.pop("guerra", None)
        return None
    g = p.guerra
    if not g:
        return d.get("guerra")
    iniciar(p, g)
    from . import necesidades_npc as N
    personas = []
    for q in g["vivos"]:
        if q.muerto or q.salud <= 0:
            continue
        fila = {k: copy.deepcopy(getattr(q, k)) for k in _PERSONA if hasattr(q, k)}
        fila["cuerpo"] = N.guardar_persona(q)
        personas.append(fila)
    out = {k: copy.deepcopy(g[k]) for k in _GUERRA if k in g}
    out.update(version=2, personas=personas, mapa_actual=g.get("_gp_mapa_actual", p.mundo.id))
    d["guerra"] = out
    return copy.deepcopy(out)


def _unir(p, q, recolocar):
    g = p.guerra
    for v in list(dict.fromkeys(list(p.vehiculos) + list(g.get("veh", ())))):
        if q in getattr(v, "pasajeros", ()):
            v.pasajeros = [e for e in v.pasajeros if e is not q]
            if not v.pasajeros and not v.muerto and v.ia == "enemigos" and v is not p.j.veh:
                p.bajar_enemigos(v)
    if recolocar:
        x, y = p.pos()
        q.x, q.y = p.mundo.punto_libre(x + 24, y + 12)
        q.t_disparo = max(.6, q.t_disparo)
    q.mapa = p.mundo.id
    q.tag, q.activo = "guerra", True
    if q not in p.personas:
        p.personas.append(q)


def cargar(p, reemplazar=True):
    """Tras cargar una partida; también migra una antigua etiqueta pendiente."""
    if not local(p):
        return False
    if reemplazar and p.guerra:
        viejo = p.guerra
        p.personas[:] = [q for q in p.personas if q not in viejo.get("vivos", ())]
        for v in viejo.get("veh", ()):
            v.pasajeros = [q for q in getattr(v, "pasajeros", ()) if q not in viejo.get("vivos", ())]
            if v is not p.j.veh and not v.muerto:
                p.quitar_vehiculo(v)
        p.guerra = None
    if not activo(p) or p.guerra or p.mision or p.trabajo:
        return False
    d = copy.deepcopy((getattr(p.j, "trucos", None) or {}).get("guerra"))
    if not isinstance(d, dict):
        return False
    if d.get("version") is None:
        # Ese formato nunca guardó cuerpos: solo puede iniciar su pendiente una vez.
        if p.transicion or p.mundo.id != d.get("mapa"):
            return False
        b = p.mundo.barrio(*p.pos())
        if b["id"] != d.get("barrio"):
            return False
        if not p.empezar_guerra(b, defensa=bool(d.get("defensa")), banda=d.get("banda") or None):
            return False
        guardar(p)
        return True
    if d.get("version") != 2 or not _simple(d):
        return False
    mundo = p.mapas.get(d.get("mapa"))
    filas = d.get("personas")
    if (mundo is None or d.get("tipo") not in ("conquista", "defensa", "pelea")
            or not any(b["id"] == d.get("barrio") for b in mundo.barrios)
            or not all(isinstance(d.get(k), str) for k in ("nombre", "banda", "_gp_id"))
            or not isinstance(filas, list) or not isinstance(d.get("bandas"), list)
            or not all(isinstance(b, str) for b in d["bandas"])
            or not d["bandas"] or not all(_numero(d.get(k)) for k in ("oleada", "total", "t", "base"))
            or not all(int(d[k]) == d[k] for k in ("oleada", "total", "base"))
            or not all(isinstance(d.get(k), bool) for k in ("limpia", "rec"))
            or not 0 <= d["oleada"] <= d["total"] or d["total"] < 1 or d["base"] < 0 or d["t"] < 0):
        return False
    ids, cuerpos = set(), []
    from . import necesidades_npc as N
    for f in filas:
        if (not isinstance(f, dict) or f.get("tipo") not in ("enemigo", "banda")
                or not isinstance(f.get("_gp_id"), str) or not f["_gp_id"] or f["_gp_id"] in ids
                or not all(_numero(f.get(k)) for k in ("x", "y", "salud", "t_disparo"))
                or f["salud"] <= 0 or not isinstance(f.get("nombre"), str)
                or not isinstance(f.get("cuerpo", {}), dict)):
            return False
        ids.add(f["_gp_id"])
        q = Persona(f["tipo"], f["x"], f["y"], f["nombre"])
        for k in _PERSONA:
            if k in f:
                setattr(q, k, copy.deepcopy(f[k]))
        N.cargar_persona(q, f.get("cuerpo", {}))
        cuerpos.append(q)
    g = {k: copy.deepcopy(d[k]) for k in _GUERRA if k in d}
    g.update(vivos=cuerpos, veh=[], fuera=0., avisado=False,
             _gp_mapa_actual=p.mundo.id, _gp_reagrupar=0.)
    p.guerra = g
    for q in cuerpos:
        _unir(p, q, d.get("mapa_actual") != p.mundo.id)
    return True


def paso(p, dt):
    if not activo(p) or not p.guerra or dt <= 0 or p.transicion or getattr(p, "_combate_interior", None):
        return
    g = p.guerra
    iniciar(p, g)
    cambio = g.get("_gp_mapa_actual") != p.mundo.id
    g["_gp_reagrupar"] = g.get("_gp_reagrupar", 0.) + dt
    revisar = cambio or g["_gp_reagrupar"] >= 2
    for q in g["vivos"]:
        if q.muerto or q.salud <= 0:
            continue
        a_bordo = any(not v.muerto and q in getattr(v, "pasajeros", ()) for v in p.vehiculos)
        if cambio or (q not in p.personas and not a_bordo) or (revisar and q.dist(*p.pos()) > 110):
            _unir(p, q, True)
    if cambio:
        g["veh"] = []
    if revisar:
        g["_gp_reagrupar"] = 0.
    g["_gp_mapa_actual"] = p.mundo.id
    g["fuera"], g["avisado"] = 0., False


def finalizar(p, g, ganada=False):
    if g.get("_gp_finalizada"):
        return False
    g["_gp_finalizada"] = True
    if isinstance(getattr(p.j, "trucos", None), dict):
        p.j.trucos.pop("guerra", None)
    if ganada and activo(p) and g.get("_gp_id") and g.get("tipo") != "pelea":
        a = p.j.reconquista.get("asalto")
        # El plazo puede vencer durante una guerra persistente. Ganar sus oleadas
        # recupera el barrio original, sin fabricar otra defensa ya liquidada.
        if g.get("rec") and (not a or a.get("barrio") != g["barrio"]):
            g["rec"] = False
        if g["barrio"] not in p.j.territorios:
            g["tipo"] = "conquista"
            g["rec"] = False
    return True


def causa(p, actor):
    """Afiliación capturada al producirse el daño, nunca el último atacante."""
    otro = {"tipo": "otro"}
    if not local(p):
        return otro
    if isinstance(actor, dict):
        a = actor.get("causa", actor)
        if isinstance(a, dict) and a.get("tipo") == "banda" and isinstance(a.get("banda"), str) and a["banda"].strip():
            return {"tipo": "banda", "banda": a["banda"], "actor": str(a.get("actor", ""))}
        return otro
    if isinstance(actor, Vehiculo):
        if actor is p.j.veh:
            return otro
        gente = [getattr(actor, "conductor", None)] + list(getattr(actor, "pasajeros", ()))
        for q in gente:
            if isinstance(q, Persona) and not q.muerto and not getattr(q, "rendido", False):
                c = causa(p, q)
                if c["tipo"] == "banda":
                    return c
        return otro
    if not isinstance(actor, Persona) or actor.tipo not in ("banda", "enemigo"):
        return otro
    banda = getattr(actor, "banda", None)
    if not banda and actor.tipo == "banda":
        from . import gente
        banda = gente.banda_en(actor.nombre)
    if not isinstance(banda, str) or not banda.strip():
        return otro
    return {"tipo": "banda", "banda": banda, "actor": str(getattr(actor, "_gp_id", actor.id))}


def muerte_jugador(p, dato):
    c = causa(p, dato)
    if c["tipo"] != "banda" or not local(p):
        return False
    g = p.guerra
    protegido = p.truco("territorios_protegidos")
    if not (protegido or activo(p)):
        return False
    asalto, amenaza = p.j.reconquista.get("asalto"), p.j.amenaza
    pelea = bool(g and g["tipo"] == "pelea")
    candidatos = [g.get("barrio") if g and not pelea else None]
    if protegido and not pelea:
        candidatos += [asalto.get("barrio") if asalto else None, amenaza.get("territorio") if amenaza else None,
                       p.mundo.barrio(*p.pos())["id"]]
    bid = next((b for b in candidatos if b in p.j.territorios), None)
    if g and activo(p):
        p.guerra_retirada(callar=True, definitiva=True)
    if bid is None:
        return True
    if asalto and asalto.get("barrio") == bid:
        p._rec_perdido(forzar=True, banda=c["banda"])
    else:
        p.j.territorios.remove(bid)
        p.j.barrios_banda[bid] = c["banda"]
        if amenaza and amenaza.get("territorio") == bid:
            p.j.amenaza = None
        p.j.stats["barrios_perdidos"] = p.j.stats.get("barrios_perdidos", 0) + 1
        p.cambiar_reputacion(-4)
        p.son("barrio_perdido", cat="interfaz")
        p.decir(tr("{banda} te ha abatido y toma {barrio}.").format(banda=c["banda"], barrio=bid))
    return True
