"""Un negocio reconoce a su titular incluso durante una búsqueda policial."""
from . import contactos_vivos, negocio_legalidad, necesidades_npc, posesion_estado, sucesion_laboral
from .partida_local import local


def _titular_conocido(p, persona, nombre, cuerpo, pid, titulo):
    """El libro económico usa el nombre. La agenda identifica a la persona sin conceder acceso a un homónimo."""
    agenda = [k for k in p.j.conocidos if isinstance(k, dict) and k.get("nombre") == nombre]
    if titulo:
        k = titulo
    elif len(agenda) == 1 and contactos_vivos.conocido(p, agenda[0]):
        k = agenda[0]
    else:
        return False
    if k.get("vida_id"):
        return k["vida_id"] == cuerpo
    if k.get("social_id"):
        return k["social_id"] == pid and contactos_vivos.social(p, pid)
    if k.get("doble_id"):
        return k["doble_id"] == getattr(persona, "_doble_id", None) and p.sis.doble_jugador.actor is persona
    if k.get("familia_id"):
        familiar = p.j.ciclo_vida.get("familia", {}).get(k["familia_id"], {})
        return bool(cuerpo and familiar.get("cuerpo", {}).get("id") == cuerpo)
    if k.get("apuro_id"):
        return (getattr(persona, "ficha", None) or {}).get("apuro_id") == k["apuro_id"]
    return (getattr(persona, "conocido", None) or {}).get("datos") is k


def es_dueno_npc(p, l, persona):
    """Comprueba el título del cuerpo presente. No cambia el titular ni la búsqueda de nadie."""
    if (not local(p) or not necesidades_npc.humano(persona)
            or not (posesion_estado.controlado(p, persona) or any(q is persona for q in necesidades_npc.actores(p)))):
        return False
    sede = negocio_legalidad.origen(p, l)
    if sede is None:
        return False
    ids = {sede.id, l.id}
    vida = getattr(persona, "ciclo_vida", None) or {}
    if vida.get("muerto") or vida.get("desaparecido"):
        return False
    if permite(p, l):
        from . import plantas_comerciales as PL
        return PL.titular(p, sede.id, persona)
    cuerpo = vida.get("id")
    ficha = getattr(persona, "ficha", None) or {}
    conocido = getattr(persona, "conocido", None) or {}
    pid = getattr(persona, "_vida_social_id", None) or ficha.get("contacto_id")
    if not pid and conocido.get("tipo") == "social":
        pid = conocido["datos"].get("id")
    for lid in ids:
        cesion = p.j.cesiones.get("cedidos", {}).get(lid, {})
        if cesion.get("tipo") == "sueno":
            return bool(pid and cesion.get("pid") == pid and contactos_vivos.social(p, pid))
    for nombre, estado in (p.j.trucos.get("vida") or {}).items():
        if isinstance(estado, dict) and estado.get("negocio") in ids:
            return _titular_conocido(p, persona, nombre, cuerpo, pid, estado.get("titular_negocio"))
    jefe = sucesion_laboral.registro_actor(p, persona)
    if (jefe and jefe.get("lugar") in ids and sucesion_laboral.estados(p).get(jefe["lugar"]) is jefe
            and not any(jefe.get(k) for k in ("muerto", "desaparecido", "resuelto", "empleo_temporal"))):
        return True
    if cuerpo:
        for grupo in ("familia", "sociales", "residentes"):
            for r in p.j.ciclo_vida.get(grupo, {}).values():
                if (r.get("cuerpo", {}).get("id") == cuerpo and contactos_vivos.disponible(p, r)
                        and isinstance(r.get("propiedades"), list) and not ids.isdisjoint(r["propiedades"])):
                    return True
    return False


def permite(p, l, persona=None):
    if l is None or getattr(p, "en_servidor", False):
        return False
    if isinstance(l, str):
        l = p.lugares.get(l)
    if l is None:
        return False
    if persona is not None and persona is not p.j:
        return es_dueno_npc(p, l, persona)
    sede = negocio_legalidad.origen(p, l)
    if sede is None:
        return False
    hogares = getattr(getattr(p, "sis", None), "herencias_hogares", None)
    if hogares and hogares.ajena(sede.id):
        return False
    return (sede.id in p.j.propiedades or l.id in p.j.propiedades
            or p.j.locales.get(l.id, {}).get("modo") == "propio"
            or negocio_legalidad.titular(p, sede))


def actual(p):
    """Solo la sede en uso, nunca un negocio cercano ni un destino del GPS."""
    return permite(p, getattr(p, "_local", None))
