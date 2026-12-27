"""Repasos de teoría. Una respuesta incorrecta no gasta la convocatoria del examen."""
from .i18n import tr


def activo(p):
    from .necesidades_npc import local
    if not local(p):
        return False
    try:
        return bool(p.cfg["examenes_practica"])
    except (KeyError, AttributeError, TypeError):
        return False


def repaso(preguntas):
    """Acepta tanto preguntas del carné como las del campus y la academia."""
    respuestas = []
    for q in preguntas:
        if isinstance(q, dict):
            pregunta, solucion = q["pregunta"], q["opciones"][q["correcta"]]
        else:
            pregunta, solucion = q[:2]
        respuestas.append(tr("{pregunta} Respuesta correcta: {solucion}.").format(pregunta=pregunta, solucion=solucion))
    return tr("Simulacro. Te recomiendo repetir el examen hasta acertarlas todas. {respuestas} Puedes volver a intentarlo ahora.").format(
        respuestas=" ".join(respuestas))
