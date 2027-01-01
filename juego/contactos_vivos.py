"""Consultas sin crear otra persona ni borrar el historial de un número."""
from . import nucleo_estado as NE, identidad_prision as IP


def _ausente(r):
    return r.get("desaparecido") or r.get("pendiente")


def disponible(p, f):
    """Un contacto familiar o social exige un cuerpo vigente verificable."""
    if not isinstance(f, dict) or _ausente(f):
        return False
    c = f.get("cuerpo")
    if not isinstance(c, dict) or not c.get("id") or _ausente(c) or c.get("muerto"):
        return False
    if NE.miembros(p):
        if NE.historica(p, c) is not None:
            return False
        r = NE.ficha(p, c)
        if r is not None:
            vida = r.get("vida")
            if (not isinstance(vida, dict) or vida.get("id") != c["id"]
                    or _ausente(vida) or vida.get("muerto")):
                return False
            if NE.espiritual(p, c):
                return True
    return not f.get("muerto") and not any(
        registro is f and (q.muerto or getattr(q, "desaparecido", False))
        for q, registro in getattr(p, "_familia_actores", {}).items())


def social(p, pid):
    """Consultar una invitación no debe dar de alta el cuerpo de la persona."""
    e = getattr(p.j, "ciclo_vida", None) or {}
    f = e.get("sociales", {}).get("social:" + str(pid))
    return f is None or disponible(p, f)


def conocido(p, k):
    if not isinstance(k, dict) or k.get("muerto") or _ausente(k):
        return False
    if k.get("familia_id"):
        e = getattr(p.j, "ciclo_vida", None) or {}
        f = e.get("familia", {}).get(k["familia_id"])
        return disponible(p, f) and f.get("origen") == "infancia"
    if k.get("doble_id"):
        return p.sis.doble_jugador.contacto_vivo(k)
    pid = k.get("social_id")
    if pid:
        muertos = getattr(getattr(p.j, "agresion_social", None), "muertos", {})
        if pid in muertos or pid in ((getattr(p.j, "mente", None) or {}).get("relevados") or ()) or not social(p, pid):
            return False
    return "cuerpo" not in k or disponible(p, k)


def conocidos(p):
    return [k for k in (getattr(p.j, "conocidos", None) or ()) if conocido(p, k)]


def miembro_nucleo(p, pid):
    """Las fichas de banda y de prisión pueden existir antes que el contacto social."""
    if not pid or not isinstance(pid, str) or not NE.miembros(p) or not NE.local(p):
        return None
    miembro = NE.contacto(p, pid)
    if miembro:
        return miembro
    if pid.startswith("prision:"):
        return NE.ficha(p, IP.expediente(p, pid.removeprefix("prision:")))
    if pid.startswith("banda_"):
        return next((NE.banda(p, f) for f in p.j.banda_gente if "banda_" + str(f.get("id")) == pid), None)
    return None


def disponible_nucleo(p, m):
    """Un registro de banda no basta. Exige el mismo cuerpo actual y una vida vigente."""
    if not isinstance(m, dict) or not isinstance(m.get("vida"), dict):
        return False
    c = m["vida"]
    return bool(m.get("id") and m.get("nombre") and m.get("cuerpo") and m["cuerpo"] == c.get("id")
                and NE.miembros(p).get(m["id"]) is m and NE.local(p)
                and not c.get("muerto") and not _ausente(c) and not _ausente(m))


def del_nucleo(p, k):
    """Conserva un solo número aunque se haya unido sin pasar por Vida social."""
    if not NE.miembros(p) or not isinstance(k, dict) or not NE.local(p):
        return None
    c = k.get("cuerpo")
    ident = k.get("vida_id") or (c.get("id") if isinstance(c, dict) else None)
    if ident:
        m = NE.por_cuerpo(p, ident)
    elif k.get("familia_id"):
        m = next((r for r in NE.vivos(p) if r.get("familia") == k["familia_id"]), None)
    else:
        m = miembro_nucleo(p, k.get("social_id"))
    return m if disponible_nucleo(p, m) else None


def agenda(p):
    """No inserta fichas sintéticas en la lista limitada de conocidos de la calle."""
    contactos = list(reversed(conocidos(p)))
    miembros = {m["id"]: (m, None) for m in NE.vivos(p) if disponible_nucleo(p, m)}
    normales = []
    for k in contactos:
        m = del_nucleo(p, k)
        if m:
            if NE.anonimo(m.get("nombre")) and not NE.anonimo(k.get("nombre")):
                m["nombre"] = k["nombre"]
            if miembros[m["id"]][1] is None:
                miembros[m["id"]] = (m, k)
        else:
            normales.append((None, k))
    return list(miembros.values()) + normales


def de_persona(p, q):
    """Busca el número vigente por identidad. Las agendas antiguas no siempre tenían identificadores."""
    f = getattr(q, "ficha", None) or {}
    social = getattr(q, "_vida_social_id", None) or f.get("contacto_id")
    datos = (getattr(q, "conocido", None) or {}).get("datos")
    vida = (getattr(q, "ciclo_vida", None) or {}).get("id")
    for k in conocidos(p):
        if k is datos:
            return k
        if k.get("doble_id") or getattr(q, "_doble_id", None):
            coincide = p.sis.doble_jugador.mismo_contacto(q, k)
        elif k.get("apuro_id") or f.get("apuro_id"):
            coincide = k.get("apuro_id") == f.get("apuro_id")
        elif k.get("vida_id"):
            coincide = k["vida_id"] == vida
        elif k.get("social_id"):
            coincide = k["social_id"] == social
        else:
            coincide = not k.get("familia_id") and p.sis.doble_jugador.mismo_contacto(q, k)
        if coincide:
            return k


def vigente(p, k):
    return any(x is k for x in p.j.conocidos) and conocido(p, k)


def baja(p, c):
    """El nombre nunca identifica un contacto de la calle, ni siquiera al morir."""
    if c.get("id"):
        for k in getattr(p.j, "conocidos", None) or ():
            if isinstance(k, dict) and k.get("vida_id") == c["id"]:
                k["muerto"] = True


def invitado(p, cand):
    if cand["tipo"] == "amigo":
        return vigente(p, cand.get("ficha"))
    if cand["tipo"] == "acompanante":
        a = p.acompanante
        return bool(a and not a.get("muerto") and not _ausente(a)
                    and cand.get("pid") == a.get("pid") and cand["nombre"] == a.get("nombre")
                    and social(p, a.get("pid")))
    return social(p, cand.get("pid"))
