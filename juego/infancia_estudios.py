"""Estudios elegidos en la infancia, con el reloj y el expediente del mismo personaje."""
import math

from . import ciclo_vida as C, universidad as U, credito_estudios as CE
from .i18n import tr
from .vida import HAB_NOMBRE


def apta(s, *, universidad=True):
    p = s.p
    return (s._vigente() and s.datos.get("fase") == "infancia" and s.edad < 18 and not s._muerto()
            and not p.en_servidor and not p.j.estrellas
            and (not universidad or U.activo(p) and not p.uni_motivo()))


def avanzar(s, horas, avance=None, *, universidad=True):
    """Una sesión interrumpida por el paso a la edad adulta o por la muerte no da crédito."""
    cuerpo, jugador = C.cuerpo(s.p), s.j
    minutos = horas * 60
    transcurrido = s._avanzar_reloj(minutos, cuidado=avance is not None, avance=avance)
    return (apta(s, universidad=universidad) and s.j is jugador and C.cuerpo(s.p) is cuerpo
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


def matricula(s, c):
    return s.p.uni_pagar(c, pagar=lambda n: CE.financiar(s, n))


def curso(s, hab, avance=None):
    return s.p.curso(hab, pagar=lambda n: CE.financiar(s, n),
                     avanzar=lambda horas: avanzar(s, horas, avance, universidad=False))


def pendientes(p):
    return [c for c in U.CARRERAS if c["id"] not in p.uni()["graduados"]]


def _universidad(s, avance, c, *, prision=False):
    """Una sesión por día. Una matrícula cubre todas las clases de la asignatura."""
    p = s.p
    pr = p.uni_prog(c["id"])
    graduar = p.uni_acabada(c)
    clase = not graduar and pr["clases"] < c["clases"]
    horas = U.AJ("graduacion_horas" if graduar else "clase_horas" if clase else "examen_horas")
    if horas * 60 > avance["restante"] or prision and p.reloj + horas * 60 >= 1440:
        return ""
    if prision and p.uni_actual() is not c:
        # La admisión anticipada solo rige para esta matrícula. El grado original
        # conserva sus requisitos para las demás partidas y para la vida adulta.
        if not p.uni_matricular(dict(c, prestigio=0)):
            return ""
    if not graduar and pr["pagada"] != pr["asig"] and not matricula(s, c):
        return tr("La sesión de estudios se ha interrumpido.")
    if not graduar and not clase and not c["preguntas"]:
        return tr("Esta asignatura no tiene preguntas disponibles.")
    if not avanzar(s, horas, avance, universidad=not prision) or p.uni_actual() is not c:
        return tr("La sesión de estudios se ha interrumpido.")
    if graduar:
        return p.uni_graduar(c, tiempo_contado=True)
    if clase:
        anotar_clase(p, c)
    else:
        p.uni_corregir(c, 10.0, continua=True)
    return ""


def _habilidades(p, acciones):
    return [h for h in HAB_NOMBRE if "curso:" + h in acciones and p.nivel(h) < 10]


def _alternar_curso(s, avance, cursos):
    indice = avance.get("proximo_curso", 0) % len(cursos)
    if not curso(s, cursos[indice], avance):
        return False
    avance["proximo_curso"] = indice + 1
    return True


def sesion_prision(s, avance, acciones):
    """El prólogo reserva los estudios desde el nacimiento. A los nueve años,
    primera edad posible al adelantar cursos, se cursan los dos planes por separado.
    El cambio de día corresponde siempre a la rutina, también al graduarse."""
    p = s.p
    if (not s.datos.get("inicio_prision") or not acciones or avance.get("pausado")
            or avance.get("dia_estudios") == p.dia or s.edad < 9 or not apta(s, universidad=False)):
        return
    avance["dia_estudios"] = p.dia
    grados = [c for c in pendientes(p) if "grado:" + c["id"] in acciones and c["preguntas"]]
    if grados and not p.uni_motivo():
        actual = p.uni_actual()
        _universidad(s, avance, actual if actual in grados else grados[0], prision=True)
    if (p.reloj + 240 >= 1440 or avance["restante"] < 240 or p.j.curso_dia == p.dia
            or avance.get("pausado") or not apta(s, universidad=False)):
        return
    cursos = _habilidades(p, acciones)
    if cursos:
        _alternar_curso(s, avance, cursos)


def sesion(s, avance, acciones):
    """Una sesión de grado y, después del primer título, una de habilidad independiente."""
    p = s.p
    if not apta(s, universidad=False):
        return ""
    grados = [c for c in pendientes(p) if "grado:" + c["id"] in acciones] if apta(s) else []
    if grados:
        c = p.uni_actual()
        if c not in grados:
            # Si un grado aún pide demasiado prestigio, otro puede abrirle el paso.
            c = next((g for g in grados if p.j.ciudadania >= g["prestigio"] or p.truco_admision()), None)
            if c is not None and not p.uni_matricular(c):
                return tr("La sesión de estudios se ha interrumpido.")
        if c is None:
            if not p.uni()["graduados"] or not _habilidades(p, acciones):
                return tr("Aún no tienes el prestigio necesario para las carreras seleccionadas.")
        else:
            aviso = _universidad(s, avance, c)
            if aviso:
                if c["id"] not in p.uni()["graduados"]:
                    return aviso
                grados.remove(c)
                if not grados and not _habilidades(p, acciones):
                    return aviso
    if not p.uni()["graduados"] or avance["restante"] < 240:
        return ""
    cursos = _habilidades(p, acciones)
    if not cursos or p.j.curso_dia == p.dia and not p.truco_estudiar():
        return ""
    if not _alternar_curso(s, avance, cursos):
        return tr("La sesión de estudios se ha interrumpido.")
    if not grados and all(p.nivel(h) >= 10 for h in cursos):
        return tr("Has alcanzado el nivel máximo en todos los cursos seleccionados.")
    return ""
