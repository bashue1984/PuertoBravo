"""Protección del cuerpo jugador vigente, sin revivir vidas archivadas ni PNJ."""
import math

from . import espiritu


def vigente(p):
    if (getattr(p.app, "partida", None) is not p
            or getattr(p, "_herencia_iniciada", False)
            or getattr(p, "_herencia_consumida", False)):
        return False
    e = getattr(p.j, "ciclo_vida", {}) or {}
    c = e.get("jugador", {})
    return not c.get("desaparecido") and (not c.get("muerto") or bool(e.get("muerte_pendiente")))


def inmortal(p):
    return vigente(p) and p.truco("inmortal")


def sin_dano(p):
    return vigente(p) and (espiritu.en_espiritu(p) or p.cfg["invulnerable"] or p.truco("invencible"))


def limitar_salud(p, salud):
    """El inmortal todavía recibe daño; uno es el mínimo finito, no una curación."""
    if not inmortal(p) and not (vigente(p) and espiritu.en_espiritu(p)):
        return salud
    return max(1.0, salud) if math.isfinite(salud) else 1.0


def evitar_muerte(p, *, natural=False):
    """Consume solo una muerte protegida antes de hospital, custodia o sucesión."""
    if not vigente(p):
        return False
    e = getattr(p.j, "ciclo_vida", {}) or {}
    c = e.get("jugador", {})
    enfermedad = (e.get("muerte_pendiente")
                  and c.get("causa_muerte", c.get("agonia", {}).get("causa")) == "enfermedad")
    eterno = p.truco("inmortal") or espiritu.en_espiritu(p)
    protegido = eterno or (p.truco("inmunidad_enfermedades") and enfermedad if natural else sin_dano(p))
    if not protegido:
        return False
    p.j.salud = max(1.0, p.j.salud) if math.isfinite(p.j.salud) else 1.0
    if eterno or natural:
        e.pop("muerte_pendiente", None)
        c["muerto"] = False
        c.pop("causa_muerte", None)
        c.pop("agonia", None)
        c["enfermedad"] = {}
    # Una protección personal no restaura la carrocería ni deja al conductor
    # dentro de un vehículo destruido por otra ruta nativa.
    v = p.j.veh
    if v is not None and (getattr(v, "muerto", False) or v.salud <= 0):
        p.salir_vehiculo(forzado=True)
    return True
