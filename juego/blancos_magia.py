"""Elección deliberada para magia y poderes, sin convertir a los vecinos en blancos automáticos."""
import math

from . import ciclo_vida as C, entrenamiento_nucleo, equipo_especial, justicia_npc
from . import necesidades_npc, noqueo, nucleo_combate, nucleo_estado as NE, objetivos_area
from . import posesion_estado, seleccion_robo, trucos_armas as A, trucos_contacto
from .entidades import Persona, Vehiculo


def _vigente(p, q):
    if (not isinstance(q, (Persona, Vehiculo)) or not seleccion_robo.registrada(p, q)
            or not A.valido(p, q) or not math.isfinite(q.salud) or q.salud <= 0):
        return False
    if isinstance(q, Vehiculo):
        return q.ardiendo < 0
    cuerpo = getattr(q, "ciclo_vida", None) or {}
    return (necesidades_npc.humano(q) and not posesion_estado.controlado(p, q)
            and not cuerpo.get("muerto") and not cuerpo.get("desaparecido"))


def _ofensivo(p, q):
    if not objetivos_area.permitido(p, prision_adulta=True) or trucos_contacto.protegido(p, q):
        return False
    if isinstance(q, Persona) and NE.miembro(p, q):
        return p.cfg["entrenamiento_nucleo"] and not NE.espiritual(p, q)
    if (nucleo_combate.blanco_protegido(p, q) or NE.protegido_en_prision(p, q) or q.tag == "mision"
            or any(getattr(q, k, None) for k in ("mision", "rehen", "inmortal", "invencible", "protegido"))):
        return False
    if isinstance(q, Vehiculo):
        return not p.truco_veh_intacto(q)
    ficha = getattr(q, "ficha", None) or {}
    cuerpo = getattr(q, "ciclo_vida", None) or {}
    return (q.tipo != "aliado" and not NE.unidos(p, p.j, q) and not noqueo.indefenso(q)
            and not justicia_npc.sometido(p, q) and not equipo_especial.incapacitado(p, q)
            and not any(getattr(q, k, None) for k in ("inconsciente", "dormido", "atrop_suelo", "inofensivo"))
            and all(isinstance(n, (int, float)) and math.isfinite(n) and n >= minimo
                    for n, minimo in ((getattr(q, "edad", 18), 18), (ficha.get("edad", 18), 18),
                                      (cuerpo.get("edad_dias", 18 * C.ANIO), 18 * C.ANIO))))


def objetivo(p, alcance, *, ofensivo):
    """Una selección caducada nunca se sustituye por el siguiente peatón o vehículo."""
    elegido, q = seleccion_robo.estado(p)
    if not elegido:
        q = p.objetivo
        if not ofensivo or not isinstance(q, Persona) or not q.hostil:
            return None
    if (not _vigente(p, q) or ofensivo and not _ofensivo(p, q)
            or not (A.fijado(p, q) or A.distancia(p, q) <= alcance)
            or not justicia_npc.linea_visible(p, p.j, q)):
        return None
    return q


def golpear(p, q, dano, *, pleno=False):
    """Revalidar antes del golpe y delegar el daño y su autoría al combate normal."""
    if not _vigente(p, q) or not _ofensivo(p, q) or not math.isfinite(dano) or dano <= 0:
        return False
    if isinstance(q, Persona) and NE.miembro(p, q):
        return entrenamiento_nucleo.golpe(p, p.j, q, dano, p.j.arma)
    # Los testigos consultan este instante al recibir el golpe, incluso si el blanco cae.
    p._t_ultimo_ataque = p.t
    if isinstance(q, Vehiculo):
        if pleno:
            dano = max(dano, q.salud * (1. + .25 * q.modelo.get("blindaje_fs", 0)) + 1.)
        p.danar_vehiculo(q, dano, arma_jugador=True)
    elif pleno:
        p.danar_persona(q, q.salud, contacto_letal=True)
    else:
        p.danar_persona(q, dano)
    return True
