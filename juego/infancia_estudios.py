"""Estudios elegidos en la infancia, con el reloj y el expediente del mismo personaje."""
import math

from . import ciclo_vida as C, universidad as U
from .formato import euros
from .i18n import tr
from .vida import HAB_NOMBRE


def apta(s):
    p = s.p
    return (s._vigente() and s.datos.get("fase") == "infancia" and s.edad < 18 and not s._muerto()
            and not p.en_servidor and not p.j.estrellas and U.activo(p) and not p.uni_motivo())


def avanzar(s, horas, avance=None):
    """Una sesión interrumpida por el paso a la edad adulta o por la muerte no da crédito."""
    cuerpo, jugador = C.cuerpo(s.p), s.j
    minutos = horas * 60
    transcurrido = s._avanzar_reloj(minutos, cuidado=avance is not None, avance=avance)
    return (apta(s) and s.j is jugador and C.cuerpo(s.p) is cuerpo
            and math.isclose(transcurrido, minutos))


def anotar_clase(p, c):
    pr = p.uni_prog(c["id"])
    apuntes = p.uni_lecciones(c, U.lecciones_por_clase(p))
    if apuntes:
        profesor, materia = p.uni_profesor(c), p.uni_asignatura(c)
        pr.setdefault("apuntes_infancia", {}).setdefault(str(pr["asig"]), []).extend(
            t.replace("{profesor}", profesor).replace("{asignatura}", materia) for t in apuntes)
    p.uni_sumar_prep(c, U.AJ("prep_apuntes"))
    p.uni_fin_clase(c, tiempo_contado=True)


def _sin_fondos(p, precio):
    return tr("El plan se detiene. La próxima sesión cuesta {precio} y llevas {saldo}.").format(
        precio=euros(precio), saldo=euros(p.j.dinero))


def _universidad(s, avance, c):
    """Una sesión por día. Una matrícula cubre todas las clases de la asignatura."""
    p = s.p
    pr = p.uni_prog(c["id"])
    graduar = p.uni_acabada(c)
    clase = not graduar and pr["clases"] < c["clases"]
    horas = U.AJ("graduacion_horas" if graduar else "clase_horas" if clase else "examen_horas")
    if horas * 60 > avance["restante"]:
        return ""
    if not graduar and pr["pagada"] != pr["asig"] and not p.uni_pagar(c):
        return _sin_fondos(p, p.uni_precio(c))
    if not graduar and not clase and not c["preguntas"]:
        return tr("Esta asignatura no tiene preguntas disponibles.")
    if not avanzar(s, horas, avance) or p.uni_actual() is not c:
        return tr("La sesión de estudios se ha interrumpido.")
    if graduar:
        return p.uni_graduar(c, tiempo_contado=True)
    if clase:
        anotar_clase(p, c)
    else:
        p.uni_corregir(c, 10.0, continua=True)
    return ""


def sesion(s, avance, acciones):
    """Terminar turno se detiene al graduarse, al dominar los cursos o si falta la matrícula."""
    p = s.p
    if not apta(s):
        return ""
    c = p.uni_actual()
    if c and "grado:" + c["id"] in acciones and c["id"] not in p.uni()["graduados"]:
        return _universidad(s, avance, c)
    if not p.uni()["graduados"] or avance["restante"] < 240:
        return ""
    cursos = [h for h in HAB_NOMBRE if "curso:" + h in acciones and p.nivel(h) < 10]
    if not cursos or p.j.curso_dia == p.dia and not p.truco_estudiar():
        return ""
    # La academia comparte el límite diario. Alternar evita relegar los demás cursos elegidos.
    indice = avance.get("proximo_curso", 0) % len(cursos)
    hab = cursos[indice]
    precio = p.precio("curso", 250)
    if p.j.dinero < precio:
        return _sin_fondos(p, precio)
    if not p.curso(hab, avanzar=lambda horas: avanzar(s, horas, avance)):
        return tr("La sesión de estudios se ha interrumpido.")
    avance["proximo_curso"] = indice + 1
    if all(p.nivel(h) >= 10 for h in cursos):
        return tr("Has alcanzado el nivel máximo en todos los cursos seleccionados.")
    return ""
