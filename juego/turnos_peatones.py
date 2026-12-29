"""Refuerzos locales. La visita lleva el trayecto y el cuerpo conserva el jornal."""
import math

from . import ciclo_vida as C, estres_personas, justicia_npc, necesidades_npc as N
from . import servicios_calle, bano, trucos_robo, turnos_base


def _oficio(l):
    if l.tipo in turnos_base.AJ.lista("tipos_sala") or l.tipo in ("club", "hotel"):
        return "camarero"
    if l.id == "astillero":
        return "soldador"
    if l.id == "fabrica":
        return "peon"
    if l.tipo == "tienda":
        return "reponedor"
    if l.tipo == "taller":
        return "mecanico"
    if l.tipo in ("ropa", "concesionario", "armeria", "farmacia", "libreria"):
        return "dependiente"


def _descanso(p, q):
    return (max(q.hambre, q.sed, q.sueno) >= 60 or q.suciedad >= 70
            or getattr(q, "ganas_bano", 0) >= bano.AJ("aviso") and servicios_calle.activo_npc(p, q))


def _disponible(p, q, l):
    ficha = q.ficha if isinstance(getattr(q, "ficha", None), dict) else {}
    if (q.tipo != "civil" or ficha.get("empleo") or getattr(q, "_sucesion_empleado", None)
            or getattr(q, "_sucesion_jefe", None) or justicia_npc.nivel(p, q) or _descanso(p, q)
            or N._num(getattr(q, "edad", ficha.get("edad")), 30) < 18 or not C.adulto(p, q)):
        return False
    anterior = q.ciclo_vida.get("turno_peaton")
    if not isinstance(anterior, dict) or anterior.get("dia") != p.dia:
        return True
    return (not anterior.get("fin") and anterior.get("mapa") == l.mapa and anterior.get("lugar") == l.id
            and anterior.get("oficio") == _oficio(l)
            and all(isinstance(anterior.get(k), (int, float)) and math.isfinite(anterior[k])
                    for k in ("minutos", "duracion", "cobrado", "paga"))
            and 0 <= anterior["minutos"] < anterior["duracion"] and 0 <= anterior["cobrado"] <= anterior["paga"])


def asignar(visitas, escena=None):
    """Una persona libre por negocio. Se reserva espacio para la clientela."""
    p = visitas.p
    if not N.activo(p) or p.transicion:
        return False
    ocupados = {r["lugar"].id for r in visitas.rutas.values() if r.get("oficio")}
    if escena is None:
        if ocupados:
            return False
        xy = p.pos()
        lugares = sorted((l for l in p.mundo.lugares.values() if math.dist(xy, (l.x, l.y)) <= 48),
                         key=lambda l: math.dist(xy, (l.x, l.y)))
    else:
        lugares = [escena.l]
    for l in lugares:
        oficio = _oficio(l)
        if not oficio or l.id in ocupados or not visitas._abierto(l):
            continue
        paga = next((int(N._num(d.get("paga"))) for d in p.datos.get("jornadas", []) if d.get("id") == oficio), 0)
        if paga <= 0:
            continue
        cerca = sorted((q for q in p.personas if q.tipo == "civil" and q.dist(l.x, l.y) <= (100 if escena else 30)
                        and (escena is None or q not in escena.gente)), key=lambda q: q.dist(l.x, l.y))
        for q in cerca:
            if visitas._candidato(q) and _disponible(p, q, l):
                visitas._programar(l, q)
                visitas.rutas[q].update(oficio=oficio, paga=paga)
                return True
    return False


def tomar_turno(visitas, q, r):
    """La reserva del trayecto no da sueldo. Se ficha al cruzar una puerta abierta."""
    if not r.get("oficio"):
        return
    p, l = visitas.p, r["lugar"]
    r["espera"] = 0.
    if (not N.activo(p) or visitas.rutas.get(q) is not r or q not in p.personas or not visitas._libre(q)
            or getattr(q, "_visita_local", None) != "dentro" or not visitas._abierto(l) or not _disponible(p, q, l)):
        return
    ficha = q.ciclo_vida.get("turno_peaton")
    if not isinstance(ficha, dict) or ficha.get("dia") != p.dia:
        horas = turnos_base.AJ("horas") if r["oficio"] == "camarero" else 8
        ficha = q.ciclo_vida["turno_peaton"] = dict(dia=p.dia, mapa=l.mapa, lugar=l.id, oficio=r["oficio"],
                                                   duracion=max(1, horas * 60), paga=r["paga"], minutos=0., cobrado=0)
    r.update(jornada=ficha, ultima=p.reloj)


def puesto(s, r):
    """En una tienda el refuerzo recorre los estantes sin ocupar la caja ni la cola."""
    ficha = r.get("jornada")
    if not ficha or ficha.get("fin"):
        return None
    plano = s.mundo.plano
    estantes = [o for o in plano.puntos if o.get("tipo") == "estante"] if plano is not None else []
    if estantes:
        o = estantes[int(ficha["minutos"] // 60) % len(estantes)]
        return o["x"], o["y"]
    return s.mundo.punto_libre(46., 54.)


def trabajar(visitas, q, r, dt):
    """Se liquida por tiempo del mundo, también si pasan horas sin ver el interior."""
    f = r.get("jornada")
    if not f or f.get("fin"):
        return False
    p, l = visitas.p, r["lugar"]
    if (visitas.rutas.get(q) is not r or getattr(q, "_visita_local", None) != "dentro"
            or q not in p.personas or getattr(q, "ciclo_vida", {}).get("turno_peaton") is not f
            or not N.activo(p) or not N.humano(q) or q.hostil or r.get("regreso")):
        return False
    if dt <= 0:
        return True
    if f["dia"] != p.dia or p.reloj < r["ultima"] or not N._abierto(p, l) or _descanso(p, q):
        f["fin"] = True
        return False
    previo = f["minutos"]
    f["minutos"] = min(f["duracion"], previo + (p.reloj - r["ultima"]))
    r["ultima"] = p.reloj
    haber = int(f["minutos"] * f["paga"] / f["duracion"])
    if haber > f["cobrado"]:
        bolsillo = trucos_robo._bolsillo(p, q)
        q.dinero = bolsillo["dinero"] = int(N._num(bolsillo.get("dinero"))) + haber - f["cobrado"]
        f["cobrado"] = haber
    dentro = hasattr(q, "_interior_pos_original")
    if f["minutos"] >= f["duracion"]:
        f["fin"] = True
        estres_personas.aliviar_actividad(p, estres_personas.preparar_alivio(p, q))
        if dentro:
            p.son("jornada", xy=(q.x, q.y), vol=.45, maxd=20)
        return False
    if dentro and f["oficio"] == "reponedor" and previo // 60 != f["minutos"] // 60:
        p.son("cesta", xy=(q.x, q.y), vol=.4, maxd=18)
        s = p._combate_interior
        r["ruta"] = s.mundo.ruta(q.x, q.y, *puesto(s, r))
    return True
