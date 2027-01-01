"""Selección local de blancos hostiles. El daño se resuelve con Partida.danar_persona."""
import math

from . import ciclo_vida as C, equipo_especial, espiritu_estado as E, estado_infancia, justicia_npc
from . import necesidades_npc, noqueo, nucleo_estado, pacifismo, posesion_estado
from . import reacciones_derrota, trucos_armas as A, trucos_contacto
from .entidades import Persona


def permitido(p, *, prision_adulta=False):
    return (E.local(p) and not p.transicion and not E.en_espiritu(p) and not posesion_estado.activa(p)
            and (not estado_infancia.en_curso(p)
                 or prision_adulta and estado_infancia.prision_jugable(p) and p.mundo is p._combate_interior.mundo)
            and C.adulto(p) and not pacifismo.activo(p)
            and p.j.salud > 0 and not p.rendido and not equipo_especial.incapacitado(p, p.j)
            and not (p.mision and p.mision.get("def", {}).get("solo_punos")))


def enemigo(p, q):
    """Solo combatientes ordinarios. También se consulta tras una baja, sin cambiar su identidad."""
    if (not isinstance(q, Persona) or q.tipo not in ("enemigo", "banda") or q.tag
            or not q.hostil or not reacciones_derrota.enemigo(p, q)
            or getattr(q, "mapa", p.mundo.id) != p.mundo.id or necesidades_npc.oculto(p, q)
            or posesion_estado.controlado(p, q) or nucleo_estado.estate(p, q) or nucleo_estado.unidos(p, p.j, q)
            or getattr(q, "banda", None) and q.banda == getattr(p.j, "banda_nombre", "")
            or any(getattr(q, k, None) for k in ("_familia_id", "_vida_social_id", "conocido", "mision", "prision_id",
                                                "caza", "rehen", "desaparecido", "inmortal", "invencible", "protegido"))):
        return False
    ficha = getattr(q, "ficha", None) or {}
    cuerpo = getattr(q, "ciclo_vida", None) or {}
    if not isinstance(ficha, dict) or not isinstance(cuerpo, dict) or ficha.get("contacto_id") or cuerpo.get("desaparecido"):
        return False
    return all(isinstance(n, (int, float)) and math.isfinite(n) and n >= minimo
               for n, minimo in ((getattr(q, "edad", 18), 18), (ficha.get("edad", 18), 18),
                                 (cuerpo.get("edad_dias", 18 * C.ANIO), 18 * C.ANIO)))


def valido(p, q, *, mapa_entero=False):
    """Revalidar justo antes de cada golpe. El primero puede disolver el grupo o terminar la misión."""
    return (permitido(p) and necesidades_npc.humano(q) and enemigo(p, q)
            and not (getattr(q, "ciclo_vida", None) or {}).get("muerto")
            and not noqueo.indefenso(q) and not equipo_especial.incapacitado(p, q)
            and not any(getattr(q, k, None) for k in ("inconsciente", "dormido", "atrop_suelo"))
            and not justicia_npc.sometido(p, q) and not trucos_contacto.protegido(p, q)
            and A.valido(p, q) and (mapa_entero or justicia_npc.linea_visible(p, p.j, q)))


def objetivos(p, alcance, radio, maximo):
    """El alcance del arma afecta al centro. La zona que lo rodea mantiene su radio físico."""
    centro = p.objetivo
    if (type(maximo) is not int or maximo < 1 or not valido(p, centro)
            or not (A.fijado(p, centro) or A.distancia(p, centro) <= alcance)):
        return ()
    pos = A.posicion(p, centro)
    cercanos = []
    for q in dict.fromkeys(p.personas):
        if q is centro or not isinstance(q, Persona):
            continue
        distancia = math.dist(pos, A.posicion(p, q))
        if distancia <= radio and valido(p, q) and justicia_npc.linea_visible(p, centro, q):
            cercanos.append((distancia, q))
    cercanos.sort(key=lambda par: par[0])
    return (centro, *(q for _, q in cercanos[:maximo - 1]))
