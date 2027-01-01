"""Invitados de la familia a una boda celebrada en la casa de los padres."""
from . import contactos_vivos, equipo_especial, familia_cuidados, familia_origen, necesidades_npc, nucleo_estado
from .i18n import tr


def _casa(p):
    casa = p.lugares.get("casa_padres")
    if not casa or p.transicion or not nucleo_estado.local(p) or p.jus_preso():
        return None
    s = getattr(p, "_combate_interior", None)
    if s is not None:
        return casa if s.l is casa and p.sis.interiores_fisicos.vigente(s) else None
    if getattr(p, "_local", None) is casa and p.mundo is p.mapas.get(casa.mapa):
        return casa


def _invitados(p, casa, vida):
    """Cada persona acude a los votos y vuelve a su hogar, sin crear otro cuerpo ni cambiar su domicilio."""
    s = getattr(p, "_combate_interior", None)
    calle = s._contexto[0]["personas"] if s and s._contexto else p.personas
    vistos = {vida["jugador"].get("id")}
    for q, f in getattr(p, "_familia_actores", {}).items():
        c = f.get("cuerpo") or {}
        if (vida["familia"].get(f.get("id")) is not f or f.get("jugador") or f.get("mapa") != casa.mapa
                or c.get("id") in vistos or c is not getattr(q, "ciclo_vida", None) or q not in calle
                or getattr(q, "necesidades_mapa", None) != casa.mapa or getattr(q, "necesidades_lugar", None) != f.get("lugar")
                or not contactos_vivos.disponible(p, f) or nucleo_estado.espiritual(p, c)
                or f.get("salud", 100) <= 0 or f.get("traslado") or f.get("cuidado") or c.get("agonia")
                or not necesidades_npc.humano(q) or q.hostil or q.estado in ("huye", "ataca", "detenido")
                or any(getattr(q, k, None) for k in ("veh", "rehen", "reducido", "dormido", "inconsciente", "prision_id"))
                or equipo_especial.incapacitado(p, q)):
            continue
        vistos.add(c["id"])
        yield f


def celebrar(p, relacion):
    """Se llama una vez al aceptar los votos, nunca al abrir la propuesta."""
    relacion.pop("asistentes_boda", None)
    vida = getattr(p.j, "ciclo_vida", None) or {}
    if not vida.get("familia") or not vida.get("jugador"):
        return ""
    casa = _casa(p)
    if not casa:
        return ""
    invitados = list(_invitados(p, casa, vida))
    if not invitados:
        return ""
    relacion["asistentes_boda"] = [f["id"] for f in invitados]
    for f in invitados:
        familia_cuidados.mejorar_bienestar(f, 25.)
    nombres = ", ".join(familia_origen.nombre(f) for f in invitados)
    return " " + tr("En casa de tus padres hay abrazos y lágrimas de alegría. Asistentes a la boda: {nombres}.").format(nombres=nombres)
