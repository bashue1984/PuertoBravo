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
