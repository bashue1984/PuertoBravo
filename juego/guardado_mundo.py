"""Orquesta la preparación del mundo antes de serializar una partida."""
from . import trucos_ferrocarril, trucos_policia, trucos_conflictos, trucos_armas
from . import posesion_estado as PE
from . import riesgos_persistentes, sucesion_laboral, familia_cuidados, guerras_persistentes


def preparar(p):
    trucos_ferrocarril.guardar(p)
    trucos_policia.guardar(p)
    trucos_conflictos.guardar(p)
    trucos_armas.guardar(p)
    riesgos_persistentes.guardar(p)
    sucesion_laboral.guardar(p)
    familia_cuidados.guardar(p)
    px, py = (p.j.x, p.j.y) if PE.activa(p) else p.pos()
    guerras_persistentes.guardar(p)
    p.eventos.emitir("antes_guardar")
    return px, py


def jugador(p, px, py):
    """La ficha del alma y sus acompañantes se guarda desde su propia localidad."""
    j = p.j.a_dict()
    j["x"], j["y"] = px, py
    j["mapa"] = p.mundo.id
    if p.mundo.tipo == "recinto":
        j["mapa"], j["x"], j["y"] = p.vuelta_arena()
    j["guardaespaldas"] = sum(1 for q in p.personas if q.tipo == "aliado" and not q.muerto and not getattr(q, "de_banda", False))
    p.sis.posesion.guardar_vista(j)
    return j
