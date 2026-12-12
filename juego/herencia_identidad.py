"""Frontera personal del testamento antiguo, sin alterar el mundo heredado."""
import copy

from . import ciclo_vida as C, progreso_protegido as PP


def pareja_disponible(p, ident):
    """Un cuerpo conocido muerto, desaparecido o ya jugador no es otro heredero."""
    e = getattr(p.j, "ciclo_vida", {}) or {}
    r = e.get("sociales", {}).get("social:" + str(ident))
    if r is None:
        return True
    c = r.get("cuerpo", {}) if isinstance(r, dict) else {}
    return (bool(c.get("id")) and c.get("id") != e.get("jugador", {}).get("id")
            and not any(r.get(k) or c.get(k) for k in ("muerto", "desaparecido", "pendiente")))


def candidato(p, relevo):
    return C.social(p, relevo[2:]) if relevo.startswith("p:") else None


def cambio(p):
    # Ningún pico anterior se registra durante el escalado nativo de la herencia.
    return PP.carga(p.j)


def cambiar(p, edad, persona=None):
    e = C.estado(p)
    viejo = e["jugador"]
    viejo["muerto"] = True
    anterior = {"cuerpo": copy.deepcopy(viejo),
                "infancia_datos": copy.deepcopy(p.j.infancia.datos)}
    nuevo = persona["cuerpo"] if persona is not None else C.nuevo_cuerpo(p, edad=edad)
    e["jugador"] = nuevo
    e.pop("muerte_pendiente", None)
    if persona is not None:
        persona["jugador"] = True
    p.j.infancia.datos = {}
    # Una referencia retenida de la vida anterior ya no modifica los mapas actuales.
    for nombre in PP.MAPAS:
        setattr(p.j, nombre, copy.deepcopy(getattr(p.j, nombre)))
    return anterior
