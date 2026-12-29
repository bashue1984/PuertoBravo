"""Vigencia de visitas y rutas, independiente de las pantallas que las abren."""
from . import ciclo_vida as C, espiritu_estado as E, estado_infancia, posesion_estado


def activo(p):
    return (E.local(p) and p.cfg["vida_comunidades"] and E.puede_actuar(p)
            and not posesion_estado.activa(p) and not estado_infancia.en_curso(p)
            and not p.jus_preso() and p.j.salud > 0 and not p.j.ciclo_vida.get("muerte_pendiente"))


def vigencia(p):
    j, c, mapa = p.j, C.cuerpo(p), p.mundo

    def vigente(menu):
        return (p.app.pila and p.app.pila[-1] is menu and p.j is j and p.mundo is mapa
                and activo(p) and C.cuerpo(p) is c and not c.get("muerto") and not c.get("pendiente"))
    return vigente
