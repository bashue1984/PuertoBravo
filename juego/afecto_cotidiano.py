"""Tiempo compartido. Solo cambia el afecto de las personas que participaron."""
import math

from . import contactos_vivos as CV, espiritu_estado as E, nevera_familiar, posesion_estado as PE


def _numero(n):
    return n if isinstance(n, (int, float)) and math.isfinite(n) else 0


def _vida(p):
    return getattr(p.j, "ciclo_vida", None) or {}


def _datos(p):
    return getattr(getattr(p.j, "infancia", None), "datos", None) or {}


def _actual(p):
    e = _vida(p)
    c = e.get("jugador", {})
    return (c.get("id") and not c.get("muerto") and not c.get("pendiente")
            and not c.get("desaparecido") and not e.get("muerte_pendiente")
            and p.j.salud > 0 and E.local(p) and E.puede_actuar(p) and not PE.activa(p))


def _amistad(p):
    """No crea la amistad al comer ni da de alta un contacto antes de la salida."""
    d = _datos(p)
    a = d.get("amistad_persona")
    if not isinstance(a, dict) or not isinstance(a.get("id"), str):
        return None
    e = _vida(p)
    ident = "social:" + a["id"]
    r = e.get("sociales", {}).get(ident)
    if (not isinstance(r, dict) or r.get("id") != ident or r.get("origen") != "amistad_infancia"
            or r.get("protagonista") != a.get("protagonista")
            or a.get("protagonista") != e.get("jugador", {}).get("id")):
        return None
    if not (r.get("amistad_conocida") or d.get("amistad_liberada") or _numero(d.get("amistad")) > 0):
        return None
    s = p.sis.amistad_infancia
    q = s.actor
    if q is not None and (s.registro is not r or q.muerto or q.salud <= 0
                          or q.ciclo_vida is not r.get("cuerpo")):
        return None
    return r


def _casa(p, lugar):
    if lugar is None:
        lugar = next((m._hogar_compartido for m in reversed(p.app.pila)
                      if getattr(m, "_hogar_compartido", None) is not None), None)
    if (lugar is not None and lugar.tipo in ("casa", "casa_pareja")
            and p.lugares.get(lugar.id) is lugar and p.mundo.id == lugar.mapa
            and (p.j.veh is None or p.truco_en_vehiculo_al_sitio())
            and math.dist(p.pos(), (lugar.x, lugar.y)) <= (16 if p.j.veh else 7)):
        return lugar


def _presentes(p, lugar=None):
    """Un paseo vigente o una visita real. Pasar frente a una casa no cuenta."""
    a = getattr(p, "acompanante", None)
    if a and a.get("amistad_recibo"):
        s, f = p.sis.amistad_infancia, _amistad(p)
        if (f and s.paseo.vigente(a) and s.actor is not None and s._actuales(f) == [s.actor]
                and s.actor.necesidades_id == f["paseo"].get("necesidades_id")):
            yield f
    lugar = _casa(p, lugar)
    if lugar is None:
        return
    for q, f in getattr(p, "_familia_actores", {}).items():
        if (q.ciclo_vida is f.get("cuerpo") and not q.muerto and q.salud > 0
                and f.get("lugar") == q.necesidades_lugar == lugar.id
                and f.get("mapa") == q.necesidades_mapa == lugar.mapa and not f.get("traslado")):
            yield f
    if p.j.convive and p.j.convive_casa == lugar.id and p.pareja_en_casa():
        yield _vida(p).get("sociales", {}).get("social:" + p.j.convive)


def premiar(p, personas=None, *, lugar=None, puntos=1):
    """Confirmar una convivencia ya realizada, una vez por cuerpo. Devuelve cuántos mejoran."""
    if not _actual(p) or puntos not in (1, 2):
        return 0
    e, d, amistad = _vida(p), _datos(p), _amistad(p)
    vistos = {e["jugador"]["id"]}
    cambios = 0
    participantes = _presentes(p, lugar) if personas is None else personas
    for f in participantes:
        if (not isinstance(f, dict) or f.get("jugador") or f.get("muerto") or not CV.disponible(p, f)
                or _numero(f.get("salud", 100)) <= 0 or f["cuerpo"]["id"] in vistos):
            continue
        ident = f.get("id")
        social = e.get("sociales", {}).get(ident) is f
        if social:
            if f.get("origen") == "amistad_infancia" and f is not amistad:
                continue
            if f is not amistad and not p.sis.herencias_hogares.familiar("sociales", ident, f):
                continue
        elif e.get("familia", {}).get(ident) is not f:
            continue
        vistos.add(f["cuerpo"]["id"])
        antes = max(0, _numero(f.get("afecto")))
        if f is amistad:
            antes = max(antes, _numero(d.get("amistad")))
        relacion = None
        if social:
            pid = ident.removeprefix("social:")
            r = p.j.relaciones.get(pid)
            if isinstance(r, dict) and (r.get("contacto") or {}).get("id") == pid:
                relacion = r
                antes = max(antes, _numero(r.get("amistad")))
        # Si ya había más de cien puntos, nunca reducirlos por compartir una comida.
        nuevo = max(antes, min(100, antes + puntos))
        f["afecto"] = nuevo
        cambios += int(nuevo > antes)
        if f is amistad:
            d["amistad"] = nuevo
        if relacion is not None:
            relacion["amistad"] = nuevo
    return cambios


def visita_infancia(p):
    """Si ya se han conocido, la amistad participa en las comidas igual que en los descansos."""
    f = _amistad(p)
    if f and CV.disponible(p, f) and not f.get("cuerpo", {}).get("agonia"):
        return f


def infancia(p, puntos=1):
    d = _datos(p)
    if not d.get("familia_ids") and not d.get("amistad_persona"):
        return 0
    familia = _vida(p).get("familia", {})
    hogar = p.lugares.get(d.get("hogar"))
    presentes = [f for k in d.get("familia_ids", ()) if (f := familia.get(k))
                 and hogar and f.get("lugar") == hogar.id and f.get("mapa") == hogar.mapa
                 and not f.get("traslado") and not f.get("cuidado")]
    presentes.append(visita_infancia(p))
    return premiar(p, presentes, puntos=puntos)


def comida(p, recibo, *, lugar=None):
    """El recibo también confirma el consumo con hambre o estrés a cero."""
    if (not recibo or not recibo.confirmado or recibo.persona is not None
            or getattr(recibo, "afecto_consumido", False)):
        return 0
    recibo.afecto_consumido = True
    if (recibo.partida is not p or recibo.jugador is not p.j
            or recibo.origen is not _vida(p).get("jugador")):
        return 0
    presentes = list(_presentes(p, lugar))
    casa = _casa(p, lugar)
    if casa and _actual(p):
        nevera_familiar.compartir(p, casa.id, presentes, comida=True)
    return premiar(p, presentes)


def dormir_medido(p, horas):
    """Conserva el resultado del motor y suma los tramos realmente dormidos."""
    dormido = 0.

    def tiempo(horas=0., dormir=False):
        nonlocal dormido
        if dormir:
            dormido += max(0., horas)

    eventos = p.eventos
    eventos.escuchar("pasar_horas", tiempo)
    try:
        resultado = p.pasar_horas(horas, dormir=True)
    finally:
        eventos.dejar("pasar_horas", tiempo)
    return resultado, dormido >= horas - 1e-7


def descansar(p, horas, *, lugar=None):
    """El reloj puede detenerse antes del final. Revalidar también a los acompañantes."""
    antes = list(_presentes(p, lugar)) if _actual(p) else []
    if not antes or horas <= 0:
        return p.pasar_horas(horas, dormir=True)
    j, cuerpo = p.j, _vida(p)["jugador"]
    resultado, completo = dormir_medido(p, horas)
    if completo and p.j is j and _vida(p).get("jugador") is cuerpo and _actual(p):
        premiar(p, [r for r in _presentes(p, lugar) if any(f is r for f in antes)])
    return resultado
