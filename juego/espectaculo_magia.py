"""Una demostración inocua entre compañeros. Solo reaccionan quienes pueden verlos."""
from . import equipo_especial, justicia_npc, necesidades_npc, nucleo_estado, traje_sigilo_estado
from .i18n import tr


def _opinion(q):
    # El espectador conserva su opinión entre funciones. No asignar credo por su oficio o facción.
    clave = str((getattr(q, "ciclo_vida", None) or {}).get("id") or q.nombre)
    return sum((i + 1) * ord(c) for i, c in enumerate(clave)) % 6


def actuar(p, q):
    texto = tr("No hay heridas ni angustia. Los dos dibujáis figuras de luz para el público.")
    if traje_sigilo_estado.activo(p):
        return texto
    publico = [e for e in p.personas if e is not q and e is not p.j and e.tipo != "animal"
               and necesidades_npc.humano(e) and not nucleo_estado.miembro(p, e)
               and e.dist(q.x, q.y) <= 18 and not equipo_especial.incapacitado(p, e)
               and justicia_npc.linea_visible(p, e, q)]
    if not publico:
        return texto
    e = min(publico, key=lambda e: e.dist(q.x, q.y))
    respuesta = _opinion(e)
    if respuesta == 0:
        frase = tr("{nombre} protesta: Mi fe no es un espectáculo.")
    elif respuesta == 1:
        frase = tr("{nombre} protesta: No creo en dioses. ¡No intentes venderme milagros!")
    else:
        frase = tr("{nombre} aplaude las luces.")
    return texto + " " + frase.format(nombre=e.nombre)
