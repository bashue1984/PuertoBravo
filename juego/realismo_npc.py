"""Las reglas físicas de la calle también afectan a sus habitantes locales.

Usa las clases de masa, lesiones y fuego normales, sin prestar al NPC ningún
truco del jugador. Una causa ambiental nunca pasa por el daño del jugador.
"""
import math
import random

from . import estres_personas as EP, nucleo_estado as NE, incendios_persistentes as F
from .entidades import Persona
from . import vehiculos_calle as VC


def local(p):
    return (not getattr(p, "en_servidor", False)
            and getattr(p.app, "enlace", None) is None
            and not p.online_activo() and not p.es_anfitrion())


def actores(p):
    """Identidades presentes: también tripulantes reales, nunca copias guardadas."""
    vistos = set()
    for q in list(p.personas) + [q for v in p.vehiculos if not v.muerto
                                 for q in getattr(v, "pasajeros", [])]:
        if (isinstance(q, Persona) and q not in vistos and not q.muerto
                and all(getattr(q, k, None) is None for k in ("po_id", "pe_id", "id_red"))
                and getattr(q, "mapa", p.mundo.id) == p.mundo.id):
            vistos.add(q)
            yield q


def _valido(p, q):
    return local(p) and any(o is q for o in actores(p))


def _numero(n, defecto=0.0):
    try:
        v = float(n)
        return v if math.isfinite(v) else defecto
    except (TypeError, ValueError, OverflowError):
        return defecto


def _ahora(p):
    return p.dia * 1440 + p.reloj


def _lesion(p, q):
    d = getattr(q, "lesion_npc", None)
    if not isinstance(d, dict):
        return None
    x = VC.lesion(d.get("id"))
    if x is None or _numero(d.get("hasta")) <= _ahora(p):
        return None
    return x


def factor_paso(p, q):
    if not p.cfg["atropellos_realistas"] or not _valido(p, q):
        return 1.0
    x = _lesion(p, q)
    return max(0.0, x["velocidad"]) if x else 1.0


def factor_punteria(p, q):
    estres = EP.factor_punteria(p, q)
    if not p.cfg["atropellos_realistas"] or not _valido(p, q):
        return estres
    x = _lesion(p, q)
    return estres * max(0.0, 1.0 + x["punteria"]) if x else estres


def herir(p, q, dano, responsable=False, autor=None, atropello=False):
    if not _valido(p, q) or _numero(dano) <= 0:
        return
    if responsable:
        p.danar_persona(q, dano, atropello=atropello)
    else:
        p.herir_por_otro(q, dano, autor if isinstance(autor, Persona) else None)


def lesionar(p, q, ident, responsable=False, autor=None):
    x, anterior = VC.lesion(ident), _lesion(p, q)
    if not x or (anterior and anterior["horas"] > x["horas"]):
        return
    q.lesion_npc = dict(id=ident, hasta=_ahora(p) + x["horas"] * 60,
                        responsable=bool(responsable))
    q._rn_lesion_autor = autor if isinstance(autor, Persona) else None
    p.son(x.get("sonido") or "dolor", xy=(q.x, q.y), ref=6, tono=q.tono)


def impacto(p, q, v, vel=None, responsable=False):
    """True sustituye el daño de atropello antiguo; False conserva ese camino."""
    from . import vehiculos_delincuentes as VD
    if not local(p) or not p.cfg["atropellos_realistas"] and not VD.activo(p) and not VD.chofer_npc(p, v):
        return False
    if not _valido(p, q) or v.muerto:
        return True
    if VD.protegido(p, v, q):
        return True
    from .trucos_armas import posicion
    if abs(posicion(p, q)[2] - posicion(p, v)[2]) > 2.5:
        return True
    if any(q in getattr(o, "pasajeros", []) for o in p.vehiculos if not o.muerto):
        return True
    velocidad = abs(_numero(v.vel if vel is None else vel))
    minima = VC.AJ("vel_minima") if p.cfg["atropellos_realistas"] or VD.activo(p) else 3.
    if velocidad < minima:
        return True
    c = VC.clase_de(v.modelo)
    autor = VD.conductor(p, v)
    dano = max(VC.AJ("dano_min"), velocidad * c["dano_ms"]) if p.cfg["atropellos_realistas"] else velocidad * 8
    if p.cfg["atropellos_realistas"] and c["vel_mortal"] > 0 and velocidad >= c["vel_mortal"] and random.random() * 100 < c["mortal_pct"]:
        dano = max(dano, q.salud)
    antes = q.salud
    from . import justicia_npc as JN
    evento = VD.evento(p, v) if not responsable else None
    visto = JN.observado(p, autor if isinstance(autor, Persona) else v, q) if not responsable else None
    with JN.con_evento(p, evento, testigo=visto):
        herir(p, q, dano, responsable, autor, atropello=True)
        if not responsable:
            VD.impacto(p, v, q, antes, autor)
    if q.muerto or q.salud >= antes or not p.cfg["atropellos_realistas"]:
        return True
    if c["fractura_pct"] > 0 and velocidad >= c["fractura_vel"] and random.random() * 100 < c["fractura_pct"]:
        ops = [x for x in VC.LESIONES if x["fractura"] and x["peso"] > 0]
        if ops:
            anterior = getattr(q, "lesion_npc", None)
            lesionar(p, q, random.choices(ops, weights=[x["peso"] for x in ops])[0]["id"], responsable, autor)
            if q.lesion_npc is not anterior:
                q.lesion_npc["evento"] = evento
                q.lesion_npc["testigo"] = visto
            return True
    if random.random() * 100 < c["herida_pct"]:
        anterior = getattr(q, "lesion_npc", None)
        lesionar(p, q, "herida", responsable, autor)
        if q.lesion_npc is not anterior:
            q.lesion_npc["evento"] = evento
            q.lesion_npc["testigo"] = visto
    return True


def trayecto(p, v, x0, y0, dt):
    """Barrido del trayecto real de un coche/barco; no saltos, tráfico remoto ni tripulantes."""
    from . import vehiculos_delincuentes as VD
    if (dt <= 0 or not local(p) or not (p.cfg["atropellos_realistas"] or VD.activo(p)) or v.muerto
            or v is p.j.veh or any(getattr(v, k, None) is not None for k in ("po_id", "sv_id", "id_red"))):
        return
    dx, dy = v.x - x0, v.y - y0
    largo = math.hypot(dx, dy)
    velocidad = abs(_numero(v.vel))
    if largo <= 1e-8 or largo > max(5.0, (velocidad + 10) * dt * 2):
        return
    from .trucos_armas import posicion
    if posicion(p, v)[2] > 2.5:
        return
    reloj = getattr(v, "_rn_reloj_impacto", 0.0) + dt
    v._rn_reloj_impacto = reloj
    ultimo = getattr(v, "_rn_impactos", {})
    presentes = list(actores(p))
    from . import necesidades_npc
    v._rn_impactos = {q: t for q, t in ultimo.items() if q in presentes and reloj - t < 1.0}
    radio = max(0.6, VC.clase_de(v.modelo)["ancho"] / 2 + 0.35)
    for q in presentes:
        if q in v._rn_impactos or necesidades_npc.oculto(p, q):
            continue
        a = max(0.0, min(1.0, ((q.x - x0) * dx + (q.y - y0) * dy) / (largo * largo)))
        if math.hypot(q.x - (x0 + a * dx), q.y - (y0 + a * dy)) > radio:
            continue
        antes = q.salud
        impacto(p, q, v, max(velocidad, largo / dt))
        if q.salud < antes:
            v._rn_impactos[q] = reloj
            v.vel *= 0.8


def paso(p, dt, personas=None):
    if dt <= 0 or not local(p) or not p.cfg["atropellos_realistas"]:
        return
    for q in list(actores(p)) if personas is None else list(personas):
        if not _valido(p, q):
            continue
        x = _lesion(p, q)
        if not x:
            if getattr(q, "lesion_npc", None):
                q.lesion_npc = {}
            continue
        if x["sangra"] > 0:
            anterior = getattr(p, "_rn_lesion_en_curso", None)
            p._rn_lesion_en_curso = q
            try:
                from . import justicia_npc as JN
                with JN.con_evento(p, q.lesion_npc.get("evento"), testigo=q.lesion_npc.get("testigo")):
                    herir(p, q, x["sangra"] * dt / 60.0,
                          q.lesion_npc.get("responsable") is True, getattr(q, "_rn_lesion_autor", None))
            finally:
                p._rn_lesion_en_curso = anterior


def fuego(p, f, dt):
    """Un solo reloj por incendio normal; la propagación no repite este daño."""
    if dt <= 0 or not local(p) or not (p.cfg["bomberos_acuden"] or f.get("averia_urbana")):
        return
    # Los dos actualizadores pueden llegar aquí en el mismo paso del mundo.
    # La marca es efímera: el guardado solo conserva el tiempo de la quemadura.
    if f.get("_rn_tick_quema") == p.t:
        return
    f["_rn_tick_quema"] = p.t
    f["rn_quema"] = _numero(f.get("rn_quema")) - dt
    if f["rn_quema"] > 0:
        return
    f["rn_quema"] = 1.0
    from .trucos_armas import posicion
    from . import trucos_obstaculos, necesidades_npc
    for q in list(actores(p)):
        if necesidades_npc.oculto(p, q):
            continue
        if f.get("averia_urbana") and NE.miembro(p, q):
            continue
        if any(q in getattr(v, "pasajeros", []) for v in p.vehiculos if not v.muerto):
            continue  # igual que el jugador dentro del vehículo, la cabina lo resguarda
        if math.dist(posicion(p, q), (f["x"], f["y"], 0.0)) >= VC.AJ("restos_radio"):
            continue
        if (getattr(q, "prision_id", None) and not getattr(q, "prision_guardia", True)
                and (NE.protegido_en_prision(p, q) or NE.compartido(p, q, "invencible"))):
            continue
        if q.tipo == "civil":
            p.asustar(q, 12)
        if "silvestre" in f:
            F._person_damage(p, q, VC.AJ("restos_dano") * f.get("intensidad", 1), f["fuente"], f["testigo"])
            continue
        trucos_obstaculos.con_proteccion(p, f.get("tr_contacto_proteccion"), herir,
                                       p, q, VC.AJ("restos_dano"), f.get("rn_jugador") is True,
                                       f.get("rn_autor"))
