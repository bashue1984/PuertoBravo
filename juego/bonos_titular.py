"""Pagas por persona para las plantillas de los negocios del protagonista."""
from collections import deque

from . import espiritu_estado as E, mejoras_automaticas, negocios_vida as NV, posesion_estado


def _pendientes(p):
    for l, _ in mejoras_automaticas._propios(p):
        local = p.j.locales.get(l.id, {})
        if local.get("modo") == "tributo" or p.sis.herencias_hogares.ajena(l.id):
            continue
        empresa = local if local.get("modo") == "propio" else p.j.empresa.get(l.id, {})
        n = int(empresa.get("emp", 0))
        equipo = p.j.negocios_vida.plantilla.get(l.id, ())
        if len(equipo) != n:
            equipo = p.sis.negocios.plantilla(l)
        for persona in equipo:
            animo, satisfaccion = persona.get("animo"), NV.satisfaccion(persona)
            if E.finito(animo) and E.finito(satisfaccion) and 0 <= min(animo, satisfaccion) < 100:
                yield persona, min(animo, satisfaccion)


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
        persona, menor = pendientes.popleft()
        # Una sola paga sube los dos indicadores. El menor marca lo que falta.
        pagas.append(persona)
        if menor + subida < 100:
            pendientes.append((persona, menor + subida))
    if not pagas or not p.pagar(len(pagas) * precio):
        return 0
    for persona in pagas:
        NV.ajustar_plantilla(persona, subida)
    return len(pagas)
