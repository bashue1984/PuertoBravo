"""Faltas deliberadas de peatones al sentir urgencia. Los accidentes no son delitos."""
import math
import uuid
from random import random

from . import bano, ciclo_vida, delitos_peatones as calle, espiritu_estado, estres_personas
from . import justicia_npc as J, necesidades_npc as N, pacifismo, posesion_estado, traje_sigilo_estado
from . import trato_privado, trucos_armas, trucos_policia, trucos_robo, trucos_supervivencia
from .i18n import tr


def _autor(p, q):
    if q.tipo != "policia":
        return calle._autor(p, q)
    # Un agente de servicio jamás elige esta acción. Solo lo considera un rebelde libre.
    return (trucos_policia.rebelde(p, q) and q in p.personas and q.activo and not q.tag
            and getattr(q, "mapa", p.mundo.id) == p.mundo.id and q.estado in ("quieto", "pasea")
            and not any(getattr(q, k, None) for k in ("veh", "rehen", "reducido", "ko", "inofensivo",
                                                       "prision_id", "inocente", "_vida_social_id"))
            and N.disponible_para_servicio(p, q) and not calle.protegido(p, q)
            and not p._va_contigo(q) and not trucos_robo.tomado(q)
            and J._despierto(p, q) and p.sis.salud_social.puede_combatir(q)
            and estres_personas.actitud(p, q) == "disfruta")


def _blanco(p, q):
    pos = trucos_armas.posicion(p, q)
    elegido, distancia = None, 2.
    for v in [p.j] + list(p.personas):
        if v is q or (v is not p.j and not N.humano(v)):
            continue
        d = math.dist(pos, trucos_armas.posicion(p, v))
        if d > distancia or traje_sigilo_estado.activo(p, v):
            continue
        if v is p.j:
            if (p.j.veh or p.rendido or p.nadando or p.caida or espiritu_estado.en_espiritu(p) or posesion_estado.activa(p)
                    or not ciclo_vida.adulto(p) or not J._despierto(p, v)):
                continue
        elif (not calle._libre(p, v) or not N.disponible_para_servicio(p, v)
              or getattr(q, "banda", None) and q.banda == getattr(v, "banda", None)):
            continue
        if J.linea_visible(p, q, v):
            elegido, distancia = v, d
    return elegido


def decidir(p, q, *, al_buscar=False, reaccion="normal"):
    """Una sola decisión al cruzar el aviso. Si no actúa, sigue su rutina normal."""
    if (not N.humano(q) or p.interior or not p.vida_realista() or bano.modo(p) != "realista"
            or getattr(q, "ganas_bano", 0) < bano.AJ("aviso" if al_buscar else "urge") or not calle._calle(p)
            or not _autor(p, q) or (reaccion == "normal" and random() >= .08)):
        return False
    dirigida = reaccion == "dirigir"
    victima = _blanco(p, q) if dirigida or (reaccion == "normal" and random() < .2) else None
    if dirigida and (victima is None or pacifismo.activo(p)):
        return False
    if reaccion == "normal" and victima is not None and trato_privado.iniciativa_npc(p, q, victima):
        return True
    q.ganas_bano = 0.
    visto = not traje_sigilo_estado.activo(p, q) and J.observado(p, q, victima)
    evento = "incivismo:" + uuid.uuid4().hex
    if victima is None:
        if visto:
            J.infraccion(p, q, 1., "incivismo", evento)
        texto = tr("{nombre} hace sus necesidades en la vía pública.").format(nombre=q.nombre)
    else:
        J.registrar(p, q, victima, puntos=2., tipo="acoso", testigo=visto, evento=evento, justificable=False)
        if victima is p.j:
            if trucos_supervivencia.higiene(p):
                texto = tr("{nombre} intenta ensuciarte la ropa a propósito.").format(nombre=q.nombre)
            else:
                p.j.suciedad = min(100., p.j.suciedad + 20)
                texto = tr("{nombre} te ha ensuciado la ropa a propósito.").format(nombre=q.nombre)
        else:
            victima.suciedad = min(100., victima.suciedad + 20)
            texto = tr("{nombre} acosa a {victima} y le ensucia la ropa.").format(nombre=q.nombre, victima=victima.nombre)
    if visto and J._ve(p, p.j, q):
        p.decir(texto)
    return True
