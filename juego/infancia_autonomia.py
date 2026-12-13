"""Autonomía: solo notas realmente evaluadas y asistencia observada pueden limitarla."""
import copy

from . import ciclo_vida as C, infancia_diario as D
from .infancia_actividades import anio_calendario


def regla(p):
    filas = p.datos.get("infancia_autonomia", [])
    if not isinstance(filas, list) or len(filas) != 1 or not isinstance(filas[0], dict):
        return None
    r = filas[0]
    limites = {"edad_min": (16, 17), "evaluaciones_min": (2, 100),
               "aciertos_pct_min": (1, 100), "jornadas_min": (2, 100), "asistencia_pct_min": (1, 100)}
    if any(type(r.get(k)) is not int or not minimo <= r[k] <= maximo
           for k, (minimo, maximo) in limites.items()):
        return None
    return r


def _entero(n):
    return n if type(n) is int and n >= 0 else 0


def expediente(p):
    cuerpo = C.cuerpo(p)
    anio = anio_calendario(p.dia)
    filas = [f for f in D.entradas(p.j.infancia.datos, cuerpo["id"])
             if isinstance(f.get("primera"), dict) and type(f["primera"].get("dia")) is int
             and 1 <= f["primera"]["dia"] <= p.dia and anio_calendario(f["primera"]["dia"]) == anio]
    evaluadas = [f for f in filas if f.get("tipo") in ("escuela", "tarea")
                 and f.get("resultado") == "completada" and f.get("evaluacion") in ("correcta", "incorrecta")]
    return {"asistencias": sum(_entero(f.get("asistencias")) for f in filas if f.get("tipo") == "escuela"),
            "faltas": sum(_entero(f.get("faltas")) for f in filas if f.get("tipo") == "ausencia"),
            "avisos": sum(_entero(f.get("avisos")) for f in filas),
            "correctas": sum(_entero(f.get("veces")) for f in evaluadas if f["evaluacion"] == "correcta"),
            "incorrectas": sum(_entero(f.get("veces")) for f in evaluadas if f["evaluacion"] == "incorrecta")}


def limitada(p):
    """Una práctica fallida nunca se convierte en una calificación suspensa."""
    r = regla(p)
    if r is None:
        return False
    e = expediente(p)
    notas = e["correctas"] + e["incorrectas"]
    jornadas = e["asistencias"] + e["faltas"]
    malas_notas = notas >= r["evaluaciones_min"] and e["correctas"] * 100 < notas * r["aciertos_pct_min"]
    baja_asistencia = jornadas >= r["jornadas_min"] and e["asistencias"] * 100 < jornadas * r["asistencia_pct_min"]
    return malas_notas and baja_asistencia


def demostrada(p):
    r = regla(p)
    return bool(r is not None and r["edad_min"] <= C.edad(p) < 18 and not limitada(p)
                and not C.cuerpo(p).get("muerto") and not C.cuerpo(p).get("desaparecido"))


def ejemplar(p):
    """Una advertencia amable requiere evidencia positiva; no basta con desconocerla."""
    e = expediente(p)
    return (e["correctas"] > 0 and e["incorrectas"] == 0 and e["asistencias"] > 0
            and e["faltas"] == 0 and e["avisos"] == 0)


def permitida(p, actividad):
    return actividad.get("autonomia") is True and demostrada(p)


def presentar(p, actividad):
    a = copy.deepcopy(actividad)
    if permitida(p, a):
        for campo in ("nombre", "ayuda", "texto", "texto_repetido"):
            for sufijo in ("", "_en"):
                clave = campo + "_autonomo" + sufijo
                if a.get(clave):
                    a[campo + sufijo] = a[clave]
    return a
