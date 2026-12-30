"""Registro de matrimonios del núcleo. La pareja habitual conserva su ficha y su hogar."""
import math
import random

from . import ciclo_vida as C, espiritu_estado, familia_cuidados, identidad_prision as IP
from . import necesidades_npc, noches, nucleo_estado as NE, posesion_estado
from .i18n import tr
from .menus import Menu, Opcion


def _activo(p):
    return (NE.local(p) and p.vida_sentimental() and p.j.salud > 0 and not p.transicion
            and not posesion_estado.activa(p) and not espiritu_estado.en_espiritu(p) and C.adulto(p))


def conyuge(p, pid):
    if not isinstance(pid, str) or not pid:
        return False
    r = p.j.relaciones.get(pid) or {}
    return bool(r.get("compromiso") == "casados" and not r.get("sep")
                and (p.j.pareja == pid or r.get("boda_nucleo") and NE.contacto(p, pid)))


def permite(p, pid, q=None):
    """La primera boda normal no pide entrar. Cada nuevo cónyuge sí debe haberse unido."""
    relacion = p.j.relaciones.get(pid) or {}
    fuentes = (relacion, relacion.get("contacto") or {}, getattr(q, "ficha", None) or {})
    if any(not f.get("quiere_casarse", True) or not f.get("interes", True) for f in fuentes):
        return False
    if p.j.pareja and p.j.pareja != pid and not conyuge(p, p.j.pareja):
        return False
    otros = [k for k, r in p.j.relaciones.items() if isinstance(r, dict) and r.get("compromiso") == "casados"]
    if pid in otros:
        return False
    if not otros:
        return True
    if any(not f.get("acepta_otras_bodas", True) for f in fuentes):
        return False
    if not (NE.contacto(p, pid) or q is not None and NE.miembro(p, q)):
        return False
    return all(conyuge(p, k) and p.j.relaciones[k].get("acepta_otras_bodas", True)
               and (p.persona_social(k) or {}).get("acepta_otras_bodas", True) for k in otros)


def celebrar(p, pers, frase):
    pid = pers["id"]
    r = p.j.relaciones[pid]
    if p.j.pareja and p.j.pareja != pid:
        r["boda_nucleo"] = True
    else:
        p.j.pareja = pid
    r["estado"] = "pareja"
    r.setdefault("pareja_dia", p.dia)
    p.hon_boda_celebrar(pers, frase=frase, horas=0)


def _actor(p, miembro):
    return next((q for q in necesidades_npc.actores(p) if NE.identidad(p, q) == miembro.get("cuerpo")), None)


def _perfil(p, miembro):
    """No se deducen ni la edad ni los gustos del nombre, del trabajo o de la lealtad."""
    cuerpo = miembro.get("vida") or {}
    ident = miembro.get("id", "")
    if (not ident or miembro.get("familia") or miembro.get("parentesco")
            or ident.startswith(("hogar:hijo:", "locutorio:", "familia:", "visita:"))
            or cuerpo.get("id") != miembro.get("cuerpo") or not C.adulto(p, cuerpo)
            or miembro.get("espiritual", {}).get("forma") == "espiritu"
            or cuerpo.get("id") == C.cuerpo(p)["id"]):
        return None
    for f in C.estado(p)["familia"].values():
        if f.get("cuerpo", {}).get("id") in (ident, cuerpo["id"]):
            return None
    pid = miembro.get("social")
    if pid:
        perfil = p.persona_social(pid)
        if not perfil or p.fp_retenido("pareja", pid) or p.sis.agresion_social.le_teme(pid):
            return None
        perfil = dict(perfil)
    else:
        perfil = dict(miembro.get("perfil_boda", {}))
    if miembro.get("prision_id") and not IP.escolta_voluntaria(p, cuerpo):
        from . import romance_penal
        clave = miembro["prision_id"]
        if (not IP.disponible(p, clave) or romance_penal.en_servicio(p, clave)
                or IP.expediente(p, clave).get("fuga_ayudada")):
            return None
    actor = _actor(p, miembro)
    if actor is not None:
        if (not familia_cuidados.romance_permitido(p, actor) or actor.hostil or actor.salud <= 0
                or any(getattr(actor, k, False) for k in ("ko", "reducido", "rehen", "inconsciente", "dormido", "t_gas"))):
            return None
        actual = getattr(actor, "ficha", None) or {}
        if any(not perfil.get(k, True) for k in ("disponible", "quiere_casarse")):
            return None
        if "le_atraen" in perfil and "le_atraen" in actual:
            gustos = "".join(g for g in "hmx" if g in (perfil["le_atraen"] or ()) and g in (actual["le_atraen"] or ()))
            perfil.update(actual, le_atraen=gustos)
        else:
            perfil.update(actual)
    edad = perfil.get("edad", int(C.edad(p, cuerpo)))
    if (not perfil or not isinstance(edad, (int, float)) or not math.isfinite(edad) or edad < 18
            or not perfil.get("disponible", True) or perfil.get("ofendido") or perfil.get("calabazas")
            or perfil.get("parentesco") or perfil.get("solo_amigos") or not perfil.get("quiere_casarse", True)):
        return None
    perfil.setdefault("genero", miembro.get("genero"))
    perfil.setdefault("le_atraen", "hm")
    perfil.setdefault("edad", edad)
    if (perfil["genero"] not in ("h", "m", "x") or not isinstance(perfil["le_atraen"], (str, tuple, list))
            or not perfil["le_atraen"]):
        return None
    return perfil


def _pretendiente(p, miembro):
    """Las parejas de prisión se casan en persona, en su módulo o junto a la escolta."""
    if miembro.get("prision_id"):
        return False
    perfil = _perfil(p, miembro)
    if not perfil or not p.me_atrae(perfil["genero"]):
        return False
    pid = miembro.get("social")
    if not pid:
        q = _actor(p, miembro)
        return bool(q and perfil.get("confianza", 0) >= 85 and perfil.get("disponible")
                    and p._interes_mutuo(perfil) and permite(p, perfil.get("contacto_id"), q))
    r = p.j.relaciones.get(pid) or {}
    return (r.get("estado") != "ex" and not r.get("sep") and not r.get("parentesco")
            and not r.get("solo_amigos") and r.get("afinidad", 0) >= 85 and perfil.get("interes", True)
            and noches.atraccion_contacto(p, perfil) and permite(p, pid, _actor(p, miembro)))


def _uniones(p):
    return p.sis.nucleo.estado().get("matrimonios", [])


def _pareja(p, origen):
    """Cada miembro elige entre quienes le corresponden, sin aplicar los gustos del jugador."""
    a = _perfil(p, origen)
    if not a:
        return None
    posibles = []
    for otro in NE.miembros(p).values():
        if otro is origen or any({m["a"], m["b"]} == {origen["id"], otro["id"]} for m in _uniones(p)):
            continue
        b = _perfil(p, otro)
        if (b and b["genero"] in a["le_atraen"] and a["genero"] in b["le_atraen"]
                and b.get("acepta_otras_bodas", True) and a.get("acepta_otras_bodas", True)):
            posibles.append(otro)
    if posibles:
        return random.Random(f"boda:{p.j.semilla}:{origen['id']}:{p.dia}").choice(posibles)
    return None


def menu(p):
    j = p.j

    def vigente():
        return p.app.pila and p.app.pila[-1] is registro and p.j is j and _activo(p)

    def sigue(m):
        return vigente() and NE.miembros(p).get(m["id"]) is m

    def proponer(m):
        if not sigue(m) or not _pretendiente(p, m) or p.sin_consentimiento(m["nombre"]):
            return
        pid = m.get("social")
        anterior = j.pareja
        def confirmar():
            if not p.app.pila or p.app.pila[-1] is not pregunta:
                return
            p.app.cerrar(pregunta)
            if (not sigue(m) or anterior != j.pareja or m.get("social") != pid or not _pretendiente(p, m)
                    or p.sin_consentimiento(m["nombre"])):
                return
            pareja = pid
            if not pareja:
                actor = _actor(p, m)
                if not actor or not p.intercambiar_numero(actor):
                    return
                pareja = actor.ficha["contacto_id"]
                if not p.persona_social(pareja):
                    return
                m["social"] = pareja
            motivo = p.sep_motivo_boda(pareja)
            if motivo:
                return p.decir(motivo, True)
            celebrar(p, p.persona_social(pareja), tr("{nombre} y tú aceptáis los votos del núcleo.").format(nombre=m["nombre"]))
            registro.refrescar(False)
        pregunta = Menu(p.app, tr("{nombre} acepta la propuesta. ¿Quieres celebrar la boda?").format(nombre=m["nombre"]), [
            Opcion(tr("No, volver"), lambda: p.app.cerrar(pregunta), ayuda=tr("Conserva la relación.")),
            Opcion(tr("Sí, acepto"), confirmar, ayuda=tr("La boda no sustituye a ningún cónyuge anterior."))])
        p.app.abrir(pregunta)

    def planes(m):
        if not sigue(m):
            return
        elegido = _pareja(p, m)
        if not elegido:
            return p.decir(tr("Por ahora no hay una propuesta mutua."), True)
        d = p.sis.nucleo.estado()
        d.setdefault("matrimonios", []).append({"a": m["id"], "b": elegido["id"], "dia": p.dia})
        registro.refrescar(False)
        p.decir(tr("{a} y {b} se eligen mutuamente y celebran su boda.").format(a=m["nombre"], b=elegido["nombre"]), True)

    def opciones():
        miembros = NE.miembros(p)
        ayuda = tr("Se conservan los matrimonios anteriores. Para otra boda, la nueva pareja debe aceptar primero la invitación al núcleo.")
        yield Opcion(tr("Matrimonios de tu personaje"), ayuda=ayuda)
        for pid, r in j.relaciones.items():
            if conyuge(p, pid):
                yield Opcion(tr("Casados con {nombre} desde el día {dia}.").format(
                    nombre=p.nombre_social(pid), dia=r.get("boda_dia", p.dia)), ayuda=ayuda)
        for m in miembros.values():
            if _pretendiente(p, m):
                yield Opcion(tr("Proponer matrimonio a {nombre}").format(nombre=m["nombre"]), lambda x=m: proponer(x),
                             ayuda=tr("Ambos debéis aceptar. Hace falta una relación con al menos 85 de afinidad."))
        yield Opcion(tr("Matrimonios entre miembros del núcleo"), ayuda=ayuda)
        for boda in _uniones(p):
            a, b = miembros.get(boda["a"]), miembros.get(boda["b"])
            if a and b:
                yield Opcion(tr("{a} y {b}, desde el día {dia}.").format(a=a["nombre"], b=b["nombre"], dia=boda["dia"]), ayuda=ayuda)
        for m in miembros.values():
            if _perfil(p, m):
                yield Opcion(tr("Invitar a {nombre} a elegir pareja para casarse").format(nombre=m["nombre"]), lambda x=m: planes(x),
                             ayuda=tr("Si dos personas se eligen y ambas aceptan, celebran su boda sin dejar otras relaciones."))

    if _activo(p):
        registro = Menu(p.app, tr("Matrimonios del núcleo"), opciones)
        p.app.abrir(registro)
