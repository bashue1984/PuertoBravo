"""Denuncias y respuesta física a vehículos; un coche nunca es un detenido."""
import math
import random
import uuid

from . import equipo_especial as E, trucos_armas as A, realismo_vehiculos as RV
from .entidades import Persona, Vehiculo
from .i18n import tr
from . import vehiculos_delincuentes as V
from . import justicia_npc as J
from . import trucos_policia as TP, necesidades_npc as N
from . import gente as G


def _numero(n, limite=1e9):
    if isinstance(n, bool) or not isinstance(n, (int, float)) or not math.isfinite(n):
        return 0.
    return max(0., min(limite, float(n)))


def _id(n):
    try:
        return uuid.UUID(n).hex if isinstance(n, str) else None
    except (ValueError, AttributeError):
        return None


def limpiar(d):
    if not isinstance(d, dict) or not _id(d.get("id")):
        return None
    r = {"id": _id(d["id"]), "mapa": str(d.get("mapa", ""))[:128]}
    for k in ("delitos", "impactos", "muertes"):
        r[k] = int(_numero(d.get(k, 0)))
    from .justicia_npc import limite_puntos
    r["puntos"] = _numero(d.get("puntos", 0), limite_puntos())
    for k in ("denunciado", "activo", "neutralizado", "sin_conductor"):
        r[k] = d.get(k) is True
    token = d.get("conductor_id")
    r["conductor_id"] = str(uuid.UUID(token)) if _id(token) else None
    r["conductor_nombre"] = str(d.get("conductor_nombre", ""))[:120]
    r["eventos"] = [s for s in d.get("eventos", []) if isinstance(s, str) and len(s) <= 160][-32:] if isinstance(d.get("eventos"), list) else []
    ultimo_evento = d.get("evento_impacto")
    if isinstance(ultimo_evento, dict) and isinstance(ultimo_evento.get("token"), str) and len(ultimo_evento["token"]) <= 160:
        r["evento_impacto"] = {"indice": int(_numero(ultimo_evento.get("indice"))), "token": ultimo_evento["token"]}
    u = d.get("ultimo")
    if isinstance(u, dict):
        r["ultimo"] = {k: str(u.get(k, ""))[:128] for k in ("victima_id", "tipo", "mapa")}
        r["ultimo"].update({k: _numero(u.get(k)) for k in ("x", "y", "z", "tiempo")})
    o = d.get("original")
    if isinstance(o, dict):
        ia = o.get("ia")
        r["original"] = {"ia": ia if isinstance(ia, str) and len(ia) <= 64 else None,
                         "vel_obj": _numero(o.get("vel_obj"), 500),
                         "ocupado": o.get("ocupado") is True, "hostil": o.get("hostil") is True}
    return r


def guardar_vehiculo(v, d):
    source = v.get("delitos_vehiculo") if isinstance(v, dict) else getattr(v, "delitos_vehiculo", None)
    row = limpiar(source)
    if row is not None:
        d["delitos_vehiculo"] = row
    else:
        d.pop("delitos_vehiculo", None)
    return d


def cargar_vehiculo(v, d):
    for k in ("delitos_vehiculo", "_vd_objetivo", "_vd_pol_objetivo", "_vd_reloj", "_vd_conductor"):
        v.__dict__.pop(k, None)
    row = limpiar(d.get("delitos_vehiculo"))
    if row is None:
        return
    original = row.get("original", {})
    if row["activo"] or v.ia == "delincuente":
        v.ia = original.get("ia", "aparcado")
        v.vel_obj = original.get("vel_obj", 0.)
        v.ocupado, v.hostil = original.get("ocupado", False), original.get("hostil", False)
    row["activo"] = False
    if row["neutralizado"]:
        v.ia, v.vel, v.vel_obj = "aparcado", 0., 0.
    v.delitos_vehiculo = row


def nivel(p, v):
    from .justicia_npc import nivel_por_puntos
    if not A.local(p):
        return 0
    return nivel_por_puntos((getattr(v, "delitos_vehiculo", {}) or {}).get("puntos", 0))


def registrar(p, v, victima, autor=None, *, tipo="atropello"):
    if not A.local(p) or (v is p.j.veh and not V.chofer_npc(p, v)) or not isinstance(v, Vehiculo):
        return False
    d = V.identidad(p, v)
    indice = int(_numero(d.get("impactos", 0)))
    ultimo_evento = d.get("evento_impacto", {})
    if indice <= 0 or isinstance(ultimo_evento, dict) and ultimo_evento.get("indice") == indice:
        return False
    evento = str(J.evento_actual(p) or "%s:impacto:%s" % (d["id"], indice))
    if len(evento) > 160:
        return False
    # Even an unreported collision is consumed: seeing the wreck later does
    # not retroactively witness its cause, nor does a repeat callback charge it.
    d["evento_impacto"] = {"indice": indice, "token": evento}
    fuente = autor if isinstance(autor, Persona) else v
    if J.legal(p, fuente, victima):
        return False
    testigo = J.testigo_actual(p)
    if not (J.observado(p, fuente, victima) if testigo is None else testigo is True):
        return False
    eventos = d.setdefault("eventos", [])
    if evento in eventos:
        return False
    eventos.append(evento)
    del eventos[:-32]
    antes = nivel(p, v)
    puntos = 3 if getattr(victima, "muerto", False) or victima.salud <= 0 else 1
    d["puntos"] = min(J.limite_puntos(), _numero(d.get("puntos", 0)) + puntos)
    d["delitos"] = min(1000000000, int(_numero(d.get("delitos", 0))) + 1)
    d["denunciado"] = True
    if isinstance(autor, Persona):
        J.registrar(p, autor, victima, puntos=puntos, tipo=tipo, testigo=True, evento=evento)
    if nivel(p, v) > antes:
        if tipo == "atropello":
            p.decir(tr("{vehiculo}: nivel de búsqueda {nivel} por un atropello denunciado.").format(vehiculo=v.nombre, nivel=nivel(p, v)))
        else:
            p.decir(v.nombre + ":" + J.descripcion(p, v))
    return True


def infraccion_chofer(p, v, puntos, tipo, evento):
    """Un control observado se imputa al conductor, sin inventar una colisión."""
    if (not isinstance(v, Vehiculo) or not RV.actor(p, v) or not V.chofer_npc(p, v)
            or not isinstance(evento, str) or not evento or len(evento) > 160):
        return False
    puntos = _numero(puntos, J.limite_puntos())
    if puntos <= 0:
        return False
    d = V.identidad(p, v)
    eventos = d.setdefault("eventos", [])
    if evento in eventos:
        return False
    autor = V.conductor(p, v)
    d["conductor_id"] = E.fuente_id(autor) if isinstance(autor, Persona) else None
    d["conductor_nombre"] = autor.nombre if isinstance(autor, Persona) else str(p.chofer.get("nombre", ""))
    d["sin_conductor"] = False
    eventos.append(evento)
    del eventos[:-32]
    antes = nivel(p, v)
    d["puntos"] = min(J.limite_puntos(), _numero(d.get("puntos", 0)) + puntos)
    d["delitos"] = min(1000000000, int(_numero(d.get("delitos", 0))) + 1)
    d["denunciado"] = True
    d["ultimo"] = {"victima_id": "", "tipo": tipo, "mapa": p.mundo.id,
                   "x": v.x, "y": v.y, "z": A.posicion(p, v)[2], "tiempo": p.t}
    if isinstance(autor, Persona):
        J.infraccion(p, autor, puntos, tipo, evento)
    if nivel(p, v) > antes:
        p.decir(v.nombre + ":" + J.descripcion(p, v))
    return True


def _valido(p, v):
    d = getattr(v, "delitos_vehiculo", {}) or {}
    return (A.local(p) and isinstance(v, Vehiculo) and v in p.vehiculos and not v.muerto
            and v is not p.j.veh and not d.get("neutralizado") and d.get("denunciado") is True
            and nivel(p, v) > 0 and not any(getattr(v, k, None) is not None for k in ("po_id", "sv_id", "id_red"))
            and not (p.es_mio(v) and V.conductor(p, v) is None))


def paso(p, dt):
    if dt <= 0 or not A.local(p):
        return
    total = len(p.vehiculos)
    inicio = getattr(p, "_vd_policia_cursor", 0) % max(1, total)
    muestra = [p.vehiculos[(inicio+i) % total] for i in range(min(64, total))]
    p._vd_denunciados = [v for v in muestra if _valido(p, v)]
    p._vd_policia_cursor = (inicio+64) % max(1, total)


def _cerca(p, q, radio):
    candidatos = list(getattr(p, "_vd_denunciados", ()))
    previo = getattr(q, "_vd_pol_objetivo", None)
    if previo is not None and previo not in candidatos:
        candidatos.append(previo)
    # Un aviso contra el coche patrulla corresponde a otra dotación.
    return [v for v in candidatos if v is not q and v is not getattr(q, "coche", None) and _valido(p, v)
            and A.distancia_area(p, A.posicion(p, q), A.posicion(p, v)) < radio
            and E.vision(p, q, v) and J.linea_visible(p, q, v)]


def _neutralizar(p, v):
    V.detener(p, v)
    p.decir(tr("La policía inmoviliza {vehiculo}. Un vehículo no puede ser arrestado.").format(vehiculo=v.nombre))


def agente(p, q, dt):
    if dt <= 0 or not A.local(p) or q.muerto or TP.rebelde(p, q) or E.incapacitado(p, q):
        return False
    # Tras inmovilizarlo a distancia, acércate a la puerta para identificar al conductor.
    v = getattr(q, "_vd_pol_objetivo", None)
    if (v and not p.cfg["sin_policia"] and not p.j.estrellas and v is not p.j.veh
            and not v.muerto and v.ardiendo < 0 and abs(v.vel) < .1 and v in p.vehiculos
            and (getattr(v, "delitos_vehiculo", None) or {}).get("neutralizado")
            and 3. <= q.dist(v.x, v.y) < 8. and J.denunciado(p, v) and J.linea_visible(p, q, v)
            and not p._agresores(q.x, q.y, 8)):
        p._andar_hacia(q, v.x, v.y, 3.7, dt)
        return True
    candidatos = _cerca(p, q, 45)
    if not candidatos:
        return False
    v = min(candidatos, key=lambda v: A.distancia_area(p, A.posicion(p, q), A.posicion(p, v)))
    q._vd_pol_objetivo = v
    distancia = A.distancia_area(p, A.posicion(p, q), A.posicion(p, v))
    if p.j.estrellas > 0 and A.distancia_area(p, A.posicion(p, q), A.posicion(p)) < distancia:
        return False
    if any(e.dist(q.x, q.y) < distancia for e in p._agresores(q.x, q.y, 45)):
        return False
    if distancia < 8 and (abs(v.vel) < .5 or v.salud <= v.salud_max*.25 or v.ardiendo >= 0):
        _neutralizar(p, v)
        return True
    if E.turno_npc(p, q, dt, v):
        return True
    a = p.armas_d.get(q.arma or "pistola", p.armas_d["punos"])
    cuerpo = a["tipo"] == "cuerpo"
    alcance = 1.8 if cuerpo else min(a["alcance"], 28.)
    if distancia > alcance*.6:
        p._andar_hacia(q, v.x, v.y, 3.7, dt)
    q.t_disparo -= dt
    if distancia > alcance or q.t_disparo > 0:
        return True
    q.t_disparo = max(.9, a.get("cadencia", 1.))
    desgaste = p.sis.desgaste.disparo(a.get("id"), q)
    p.son(a["sonido"], xy=(q.x, q.y), ref=4 if cuerpo else 12, maxd=200, vol=.8)
    if random.random() < getattr(q, "punteria", G.PUNTERIA)*(1.-.5*distancia/alcance)*N.punteria_total(p, q) + desgaste:
        p.danar_vehiculo(v, a["dano"]*.6, responsable=False, autor=q)
    if v.salud <= v.salud_max*.25 or v.ardiendo >= 0:
        _neutralizar(p, v)
    return True


def patrulla(p, v, dt):
    if dt <= 0 or not A.local(p) or v is p.j.veh or E.electronica(p, v):
        return None
    candidatos = _cerca(p, v, 90)
    if not candidatos:
        return None
    objetivo = min(candidatos, key=lambda e: e.dist(v.x, v.y))
    v._vd_pol_objetivo = objetivo
    mando = V.seguir(p, v, objetivo, dt, distancia_parar=18.)
    if mando is None:
        return None
    v.auxilio, v.t_calma = p.t + 20., 0.
    if objetivo.dist(v.x, v.y) <= 20 and abs(v.vel) < 1 and not v.desplegado:
        p._desplegar_auxilio(v, vehiculo_denunciado=True)
    if v.desplegado:
        return 0., mando[1]
    if p._obstaculo(v, 9):
        return 0., mando[1]
    return mando
