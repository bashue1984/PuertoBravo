"""Baterías del propietario jugador; nunca extiende el truco a otros cuerpos."""
from . import energia_vehiculos as EV


def activo(p, q=None):
    return (q is None or q is p.j) and p.truco_fuente("baterias_infinitas")


def sincronizar(p):
    """Recarga lo adquirido sin crear aparatos, cargas externas ni combustible."""
    if not activo(p):
        return
    p.j.movil_vivo.bateria = 100.0
    portatil = p.j.portatil
    if isinstance(portatil, dict) and portatil.get("modelo"):
        portatil["bateria"] = 100.0
    apoyos = p.sis.apoyos_movilidad
    for ident, equipo in apoyos.estado().get("equipo", {}).items():
        ficha = apoyos.ficha(ident)
        if isinstance(equipo, dict) and ficha and ficha["tipo"] == "motor":
            equipo["carga"] = 100.0
    for v in p.vehiculos:
        if EV.electrico(v) and p.es_mio(v) and not v.muerto:
            EV.bateria(v, p)
