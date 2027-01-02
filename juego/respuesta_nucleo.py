"""Turnos de auxilio entre miembros del núcleo y vecinos que piden ayuda."""
import math
import random

from . import auxilio_nucleo, ayuda_bano as AB, ayuda_cotidiana as AC, contactos_vivos
from . import crisis_cotidianas as CC, cuidados_nucleo, espiritu_estado, estado_infancia
from . import hechiceros_npc, justicia_npc, necesidades_npc as N, nucleo_estado as NE, posesion_estado
from .i18n import tr


_AZAR = random.Random()


def _se_ofrece():
    return _AZAR.random() < .5


def _urgencia(p, vida, q, fila=None):
    """Las urgencias físicas y mentales se atienden antes que las necesidades cotidianas."""
    ficha = (fila or {}).get("cuerpo") or {}
    crisis = getattr(q, "crisis_cotidiana", None) or ficha.get("crisis_cotidiana") or {}
    if (q is not None and NE.herida_grave(q)
            or 0 < N._num((fila or {}).get("salud")) <= NE.SALUD_GRAVE
            or crisis.get("tipo") in ("grito", "fragmentos", "espiritu")
            or N._num((vida.get("estres_social") or {}).get("estres")) >= AB._UMBRAL):
        return 2
    if p.vida_realista() and (AC.motivos(p, q, vida, AB._UMBRAL)
            or N._num((ficha.get("caida_cotidiana") or {}).get("resta")) > 0
            or any(N._num(ficha.get(k)) >= AB._UMBRAL for k in N.CAMPOS_NPC)):
        return 1
    return 0


def _dispuesto(p, q):
    if q is None:
        return True  # Los miembros ausentes pueden responder por telepatía.
    return (AB._disponible(p, q) and not NE.herida_grave(q) and q.tipo != "animal"
            and not getattr(q, "deportivo", False) and not getattr(q, "de_mision", False)
            and not getattr(q, "agresor", False) and not hechiceros_npc.maldad_voluntaria(p, q)
            and not (getattr(q, "crisis_cotidiana", None) or {}).get("tipo")
            and not (getattr(q, "caida_cotidiana", None) or {}).get("resta")
            and not posesion_estado.controlado(p, q))


def _cerca(p, escena, a, b):
    sala, vehiculo, _, gente = escena
    if a is None or b is None or a is b or a not in gente or b not in gente:
        return False
    if sala:
        return (a in sala.posiciones and b in sala.posiciones
                and math.dist(sala.posiciones[a], sala.posiciones[b]) <= AB._RADIO)
    if vehiculo:
        return True
    return (not getattr(a, "veh", None) and not getattr(b, "veh", None) and CC._aqui(p, a) and CC._aqui(p, b)
            and a.dist(b.x, b.y) <= AB._RADIO and justicia_npc.linea_visible(p, a, b))


def _vecino(p, escena, q):
    """Un vecino solo responde a alguien presente, sin usar el vínculo mental."""
    if q is None:
        return None
    for a in escena[3]:
        if (a is not None and a is not q and not NE.miembro(p, a) and _dispuesto(p, a)
                and not NE.espiritual(p, a) and _cerca(p, escena, a, q) and _se_ofrece()):
            return a
    return None


def _turno(p, miembros):
    # Solo se rastrea una ficha ausente por turno además de los cuerpos con síntomas.
    # Validar al intervenir evita confundir a dos personas o reactivar a un fallecido.
    actores = {NE.identidad(p, q): q for q in N.actores(p)}
    sala = getattr(p, "_combate_interior", None)
    for grupo in (p.personas, getattr(sala, "gente", ())):
        for q in grupo:
            if ident := NE.identidad(p, q):
                actores[ident] = q
    alertas, libres = [], []
    for i, m in enumerate(miembros):
        q = actores.get(m["cuerpo"])
        nivel = _urgencia(p, m["vida"], q)
        if nivel or i == 0 and q is None:
            destino = auxilio_nucleo._destino(p, m)
            if destino is None:
                continue
            q, fila = destino
            nivel = _urgencia(p, m["vida"], q, fila)
            if nivel:
                alertas.append((nivel, m, destino))
                continue
        if _dispuesto(p, q):
            libres.append(m)

    escena = AB.escena(p)
    for _, m, destino in sorted(alertas, key=lambda r: -r[0]):
        for a in libres:
            if a["cuerpo"] == m["cuerpo"]:
                continue
            origen = auxilio_nucleo._destino(p, a)
            if (origen is None or not _dispuesto(p, origen[0]) or _urgencia(p, a["vida"], *origen)):
                continue
            if cuidados_nucleo._apoyar(p, m, *destino, autor=a["vida"]):
                return tr("{a} ayuda a {b} por telepatía.").format(a=a["nombre"], b=m["nombre"])
            break
        else:
            vecino = _vecino(p, escena, destino[0])
            if vecino and cuidados_nucleo._apoyar(p, m, *destino, autor=vecino):
                return tr("{a} atiende la petición de ayuda de {b}.").format(a=vecino.nombre, b=m["nombre"])

    if not libres or not p.vida_realista():
        return ""
    # Una persona que guarda silencio o ya rechazó el apoyo conserva su decisión.
    for a in libres:
        q = actores.get(a["cuerpo"])
        if q is None or q not in escena[3] or NE.espiritual(p, q):
            continue
        origen = auxilio_nucleo._destino(p, a)
        if origen is None or origen[0] is not q or not _se_ofrece():
            return ""
        for r in AB.peticiones(p):
            b = r.persona
            if (b is None or b.tipo == "animal" or NE.miembro(p, b) or CC.en_silencio(p, b)
                    or not _cerca(p, escena, q, b)):
                continue
            if AC.atender(p, r, r.motivos, autor=q):
                return tr("{a} atiende la petición de ayuda de {b}.").format(a=a["nombre"], b=r.nombre)
        break
    return ""


def paso(p, minutos):
    """Como máximo una respuesta por ronda, aunque se salten días de golpe."""
    if (minutos <= 0 or not math.isfinite(minutos) or not NE.local(p) or not NE.miembros(p)
            or p.transicion or p.j.salud <= 0 or not espiritu_estado.puede_actuar(p)
            or posesion_estado.activa(p) or estado_infancia.activa(p)):
        return ""
    sis = p.sis.nucleo
    total = getattr(sis, "_minutos_auxilio", 0.) + minutos
    sis._minutos_auxilio = total % 2
    if total < 2:
        return ""
    miembros = [m for m in NE.vivos(p) if contactos_vivos.disponible_nucleo(p, m)]
    if not miembros:
        return ""
    i = getattr(sis, "_turno_auxilio", 0) % len(miembros)
    sis._turno_auxilio = i + 1
    return _turno(p, miembros[i:] + miembros[:i])
