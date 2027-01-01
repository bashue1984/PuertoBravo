"""El rol de banda conserva el cuerpo y el bolsillo de su miembro real."""
import copy
import uuid
from functools import cache
from types import SimpleNamespace

from . import nucleo_estado as NE


@cache
def _dependencias():
    """El rol se importa desde sistemas antes de definir sus locales nativos."""
    from . import nucleo_espiritu as NS, necesidades_npc as N, ciclo_epocas as CE, ciclo_vida as C
    return SimpleNamespace(NS=NS, N=N, CE=CE, C=C)


def _fila(p, q):
    d = _dependencias()
    fila = {k: copy.deepcopy(getattr(q, k)) for k in d.N._BASE if hasattr(q, k)}
    x, y = d.N.posicion_guardada(p, q)
    fila.update(cuerpo=d.N.guardar_persona(q, actualizar_alias=False), salud=q.salud, arma=q.arma,
                muerto=q.muerto, mapa=getattr(p, "_necesidades_mapa_exterior", None) or p.mundo.id, x=x, y=y)
    return fila


def _quitar_filas(p, r):
    d = _dependencias()
    estado = d.N._estado(p)
    for grupo in estado.get("mapas", {}).values():
        for anterior in list(grupo):
            cuerpo = anterior.get("cuerpo", {}) if isinstance(anterior, dict) else {}
            if (cuerpo.get("necesidades_id") == r["necesidades_id"]
                    and isinstance(cuerpo.get("ciclo_vida"), dict)
                    and cuerpo["ciclo_vida"].get("id") == r["cuerpo"]):
                grupo.remove(anterior)


def guardar_actor(p, q):
    d = _dependencias()
    r = NE.ficha(p, q)
    f = next((f for f in p.j.banda_gente if isinstance(f, dict) and f.get("id") == getattr(q, "bid", None)), None) if getattr(q, "de_banda", False) else None
    if (r is None or NE.banda(p, f) is not r or not r.get("necesidades_id")
            or getattr(q, "necesidades_id", None) != r["necesidades_id"]):
        return False
    estado = d.N._estado(p)
    estado["miembros"][str(f["id"])] = _fila(p, q)
    _quitar_filas(p, r)
    q._necesidades_banda_cargada = f["id"]
    return True


def llamar(p, f):
    """Restaura una sola instancia autorizada; nunca rellena salud o equipo."""
    d = _dependencias()
    r = NE.banda(p, f)
    if (r is None or isinstance(f.get("det"), dict) or r["vida"].get("muerto") or r["vida"].get("desaparecido")
            or not d.CE.vigente(p, cuerpo=r["vida"])):
        return None
    presentes = d.NS._actores(p, r["cuerpo"])
    if presentes:
        if len(presentes) != 1:
            return None
        q = presentes[0]
        if (q.muerto or q not in p.personas or d.N.oculto(p, q)
                or getattr(q, "necesidades_id", None) != r.get("necesidades_id")
                or any(q in getattr(v, "pasajeros", ()) for v in p.vehiculos)):
            return None
        q.de_banda, q.bid = True, f["id"]
        q.puesto = q.espera = None
        return q
    fila = d.N._estado(p)["miembros"].get(str(f["id"]))
    fisico = fila.get("cuerpo") if isinstance(fila, dict) else None
    if (not isinstance(fisico, dict) or fisico.get("necesidades_id") != r.get("necesidades_id")
            or fila.get("muerto") or d.N._num(fila.get("salud")) <= 0 or not d.NS.instantanea(p, fila)
            or fisico.get("ciclo_vida", {}).get("id") != r["cuerpo"]):
        return None
    filas = d.NS._filas(p, r)
    if len(filas) != 1 or filas[0][1] is not fila:
        return None
    # crear_aliado proporciona solo el emplazamiento y los canales nativos.
    # La identidad y cada pertenencia proceden del registro ya comprobado.
    q = p.crear_aliado()
    for k in d.N._BASE:
        if k not in ("x", "y", "bloque", "u", "sentido") and k in fila:
            setattr(q, k, copy.deepcopy(fila[k]))
    d.N.cargar_persona(q, fisico)
    q.ciclo_vida = r["vida"]
    q.salud, q.arma = fila["salud"], fila.get("arma")
    q.muerto, q.de_banda, q.bid = False, True, f["id"]
    q._necesidades_banda_cargada = f["id"]
    q.puesto = q.espera = None
    return q


def _retiro(p, r):
    t = r.get("retiro_banda") if isinstance(r, dict) else None
    if (not isinstance(t, dict) or not isinstance(t.get("recibo"), str)
            or t.get("necesidades_id") != r.get("necesidades_id")
            or t.get("cuerpo") not in [r["cuerpo"], *r.get("cuerpos", ())]
            or any(isinstance(f, dict) and f.get("nucleo_persona") == r["id"] for f in p.j.banda_gente)):
        return None
    return t


def marcar_retirado(p, q, fila):
    r = NE.ficha(p, q)
    retiro = _retiro(p, r)
    if retiro is not None and getattr(q, "necesidades_id", None) == r.get("necesidades_id"):
        fila["nucleo_rol_retirado"] = retiro["recibo"]


def retirado(p, fila):
    """Una fila de aliado independiente necesita la prueba del empleo dejado."""
    if not isinstance(fila, dict) or not isinstance(fila.get("cuerpo"), dict):
        return False
    cuerpo = fila["cuerpo"]
    vida = cuerpo.get("ciclo_vida")
    # Restaurar ocurre antes de enlazar app.partida; esta consulta no da poderes.
    r = _dependencias().NS._por_cuerpo(p, vida.get("id")) if isinstance(vida, dict) else None
    retiro = _retiro(p, r)
    return bool(retiro and fila.get("nucleo_rol_retirado") == retiro["recibo"]
                and cuerpo.get("necesidades_id") == r.get("necesidades_id"))


def pendientes(p, mapa, filas):
    """Guardar antes de restaurar no descarta a una persona ausente del núcleo."""
    d = _dependencias()
    ids = {f.get("cuerpo", {}).get("necesidades_id") for f in filas}
    return [f for f in d.N._estado(p)["mapas"].get(mapa, ())
            if retirado(p, f) and f["cuerpo"].get("necesidades_id") not in ids
            and not d.NS._actores(p, f["cuerpo"]["ciclo_vida"]["id"])]


def _actores_preparar(p, ident, caidos=False):
    """Identidades ya enlazadas: validar no crea cuerpos ni fichas sociales."""
    d = _dependencias()
    gente = (list(p.personas) + [q for v in p.vehiculos if not v.muerto
             for q in getattr(v, "pasajeros", ())]) if caidos else list(d.N.actores(p))
    vistos = {id(q) for q in gente}
    contexto = getattr(getattr(p, "_combate_interior", None), "_contexto", None)
    if contexto:
        exterior = contexto[0]
        candidatos = list(exterior.get("personas", [])) + [
            q for v in exterior.get("vehiculos", []) if not v.muerto
            for q in getattr(v, "pasajeros", ())]
        for q in candidatos:
            if id(q) not in vistos and (isinstance(q, d.N.Persona) if caidos else d.N.humano(q)):
                gente.append(q)
                vistos.add(id(q))
    return list({id(q): q for q in gente if isinstance(q, d.N.Persona) and NE.identidad(p, q) == ident}.values())


def _preparar_salida(p, f, detencion=False, defuncion=False):
    """Solo lectura: ninguna persona, fila, empleo o caja cambia al comprobar."""
    d = _dependencias()
    r = NE.banda(p, f)
    if (r is None or not isinstance(r.get("vida"), dict) or r["vida"].get("muerto") or r["vida"].get("desaparecido")
            or not detencion and isinstance(f.get("det"), dict)):
        return None
    actores = _actores_preparar(p, r["cuerpo"], caidos=True) if defuncion else _actores_preparar(p, r["cuerpo"])
    if len(actores) > 1:
        return None
    actor = actores[0] if actores else None
    if actor is not None and (
            actor.muerto or getattr(actor, "bid", None) != f["id"] or not getattr(actor, "de_banda", False)
            or getattr(actor, "necesidades_id", None) != r.get("necesidades_id")
            or detencion and (actor not in p.personas or any(actor in getattr(v, "pasajeros", ()) for v in p.vehiculos))):
        return None
    estado = getattr(p, "_necesidades_npc", None)
    if not isinstance(estado, dict) or not isinstance(estado.get("miembros"), dict) or not isinstance(estado.get("mapas"), dict):
        return None
    original = estado["miembros"].get(str(f["id"]))
    fila = _fila(p, actor) if actor is not None else copy.deepcopy(original)
    fisico = fila.get("cuerpo") if isinstance(fila, dict) else None
    filas = d.NS._filas(p, r)
    if (not isinstance(fisico, dict) or fisico.get("necesidades_id") != r.get("necesidades_id")
            or fila.get("muerto") or (d.N._num(fila.get("salud")) < 0 if defuncion else d.N._num(fila.get("salud")) <= 0)
            or not d.NS.instantanea(p, fila)
            or fisico.get("ciclo_vida", {}).get("id") != r["cuerpo"]
            or len(filas) > 1 or actor is None and (len(filas) != 1 or filas[0][1] is not original)):
        return None
    mapa = fila.get("mapa")
    mundo = p.mapas.get(mapa)
    x, y = d.N._num(fila.get("x"), -1), d.N._num(fila.get("y"), -1)
    if mundo is None or not (0 <= x <= mundo.ancho and 0 <= y <= mundo.alto):
        return None
    return {"miembro": r, "ficha": f, "actor": actor, "fila": fila, "mapa": mapa}


def _retirar(p, plan):
    d = _dependencias()
    r, f, actor, fila = (plan[k] for k in ("miembro", "ficha", "actor", "fila"))
    token = uuid.uuid4().hex
    fila.update(de_banda=False, bid=None, nucleo_rol_retirado=token)
    r["retiro_banda"] = {"recibo": token, "cuerpo": r["cuerpo"], "necesidades_id": r["necesidades_id"]}
    _quitar_filas(p, r)
    estado = d.N._estado(p)
    if actor is not None:
        actor.de_banda, actor.bid = False, None
        actor.puesto = actor.espera = None
    else:
        estado["mapas"].setdefault(plan["mapa"], []).append(fila)
    estado["miembros"].pop(str(f["id"]), None)


def reclama(p, f):
    """Prueba pendiente de núcleo: bloquea pérdidas, nunca concede poderes."""
    if not isinstance(f, dict) or not any(x is f for x in p.j.banda_gente):
        return False
    if any(k in f for k in ("nucleo_persona", "nucleo_cuerpo_inicial")):
        return True
    detencion = f.get("det")
    if isinstance(detencion, dict) and "nucleo" in detencion:
        return True
    bid = str(f.get("id"))
    if any(isinstance(r, dict) and r.get("banda") == bid and not isinstance(r.get("retiro_banda"), dict)
           for r in NE.miembros(p).values()):
        return True
    estado = getattr(p, "_necesidades_npc", {}) or {}
    fila = estado.get("miembros", {}).get(bid)
    if isinstance(fila, dict):
        cuerpo = fila.get("cuerpo", {})
        if "nucleo_custodia" in fila or isinstance(cuerpo, dict) and NE.estate(p, cuerpo.get("ciclo_vida")):
            return True
    return any(getattr(q, "de_banda", False) and str(getattr(q, "bid", None)) == bid
               and NE.estate(p, q) for q in _dependencias().N.actores(p))


def pendiente(p, f):
    return reclama(p, f) and NE.banda(p, f) is None


def retirar_grupo(p, fichas):
    """Prepara el grupo entero antes de tocar personas, dinero o territorios."""
    planes = []
    ids = set()
    for f in fichas:
        r = NE.banda(p, f)
        if r is None:
            if reclama(p, f):
                return False
            continue
        plan = _preparar_salida(p, f)
        if plan is None or r["id"] in ids:
            return False
        ids.add(r["id"])
        planes.append(plan)
    for plan in planes:
        _retirar(p, plan)
    return True


def dejar_rol(p, f):
    return NE.banda(p, f) is not None and retirar_grupo(p, [f])


def custodiar(p, f, detencion):
    """La detención conserva la fila del mismo miembro sin darle inmunidad."""
    d = _dependencias()
    plan = _preparar_salida(p, f, detencion=True)
    if plan is None:
        return False
    r, actor, fila = plan["miembro"], plan["actor"], plan["fila"]
    token = uuid.uuid4().hex
    detencion["nucleo"] = {"miembro": r["id"], "cuerpo": r["cuerpo"],
                           "necesidades_id": r["necesidades_id"], "recibo": token}
    fila["nucleo_custodia"] = token
    _quitar_filas(p, r)
    d.N._estado(p)["miembros"][str(f["id"])] = fila
    if actor is not None:
        p.personas.remove(actor)
    return True


def custodia_valida(p, f):
    r = NE.banda(p, f)
    detencion = f.get("det") if isinstance(f, dict) else None
    prueba = detencion.get("nucleo") if isinstance(detencion, dict) else None
    estado = getattr(p, "_necesidades_npc", {}) or {}
    fila = estado.get("miembros", {}).get(str(f["id"])) if r is not None else None
    cuerpo = fila.get("cuerpo") if isinstance(fila, dict) else None
    return bool(r and isinstance(prueba, dict) and isinstance(cuerpo, dict)
                and prueba.get("miembro") == r["id"]
                and prueba.get("cuerpo") in [r["cuerpo"], *r.get("cuerpos", ())]
                and prueba.get("necesidades_id") == cuerpo.get("necesidades_id") == r.get("necesidades_id")
                and isinstance(prueba.get("recibo"), str) and prueba["recibo"]
                and prueba["recibo"] == fila.get("nucleo_custodia")
                and isinstance(cuerpo.get("ciclo_vida"), dict)
                and cuerpo["ciclo_vida"].get("id") == r["cuerpo"])


def liberar(p, f):
    if not custodia_valida(p, f):
        return False
    _dependencias().N._estado(p)["miembros"][str(f["id"])].pop("nucleo_custodia", None)
    return True
