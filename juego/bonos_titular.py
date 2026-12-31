"""Pagas por persona para las plantillas de los negocios del protagonista."""
from collections import deque

from . import espiritu_estado as E, negocios_vida as NV, posesion_estado, premisas_identidad


def _pendientes(p):
    vistos = set()
    for l in p.negocios_tuyos():
        if l.id in vistos or premisas_identidad.es_alias(l) or p.sis.herencias_hogares.ajena(l.id):
            continue
        vistos.add(l.id)
        n = int(p.j.empresa.get(l.id, {}).get("emp", 0))
        equipo = p.j.negocios_vida.plantilla.get(l.id, ())
        if len(equipo) != n:
            equipo = p.sis.negocios.plantilla(l)
        for persona in equipo:
            animo = persona.get("animo")
            if E.finito(animo) and 0 <= animo < 100:
                yield persona, int(animo)


def bonos(p):
    """Devuelve el número de pagas individuales abonadas, sin pedir fiado."""
    if (p is None or not E.local(p) or not E.puede_actuar(p) or posesion_estado.activa(p)
            or p.transicion or p.j.salud <= 0 or not NV.activo(p)):
        return 0
    precio, subida = NV.AJ.entero("paga_precio"), NV.AJ.entero("paga_animo")
    if min(precio, subida) <= 0 or not E.finito(p.j.dinero) or p.j.dinero < precio:
        return 0
    # Una ronda para todos antes de repetir. Un único cobro evita una ráfaga de sonidos de caja.
    limite = int(p.j.dinero) // precio
    pendientes = deque(_pendientes(p))
    pagas = []
    while pendientes and len(pagas) < limite:
        persona, animo = pendientes.popleft()
        animo = min(100, animo + subida)
        pagas.append((persona, animo))
        if animo < 100:
            pendientes.append((persona, animo))
    if not pagas or not p.pagar(len(pagas) * precio):
        return 0
    for persona, animo in pagas:
        persona["animo"] = animo
    return len(pagas)
