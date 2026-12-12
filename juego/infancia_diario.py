"""Hechos de la infancia por identidad, sin reconstruir ni ejecutar decisiones."""
import copy
import math


CLAVE = "diario_elecciones"
CONTADORES = ("asistencias", "tareas", "faltas", "avisos")


def _momento(cuerpo, dia, minuto):
    if (not isinstance(cuerpo, dict) or not isinstance(cuerpo.get("id"), str)
            or not cuerpo["id"] or type(dia) is not int or dia < 1):
        return None
    edad = cuerpo.get("edad_dias")
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x)
           for x in (edad, minuto)):
        return None
    if edad < 0 or not 0 <= minuto < 1440:
        return None
    return {"dia": dia, "minuto": float(minuto), "edad_dias": float(edad)}


def preparar(cuerpo, dia, minuto, actividad, fichas, resultado, datos=None, acierto=True):
    """Captura la elección válida antes de que el reloj pueda cambiar de persona."""
    ficha = next((a for a in fichas if a.get("id") == actividad), None)
    inicio = _momento(cuerpo, dia, minuto)
    if (ficha is None or inicio is None or not resultado.get("ok")
            or ficha.get("cuidado") or ficha.get("tipo") == "cuidado"):
        return None
    desenlace = ("practica_repetida" if resultado.get("motivo") == "repetida"
                 else "practica_fallo" if resultado.get("practica") else "completada")
    datos = datos if isinstance(datos, dict) else {}
    evaluacion = ("correcta" if acierto else "incorrecta") if ficha.get("prueba") else "sin_calificacion"
    return {"persona": cuerpo["id"], "actividad": actividad,
            "tipo": str(ficha.get("tipo", "")), "grupo": str(ficha.get("grupo", "")),
            "resultado": desenlace, "inicio": inicio, "minutos": int(resultado["minutos"]),
            "evaluacion": evaluacion,
            "contadores": {k: datos.get(k, 0) for k in CONTADORES}}


def registrar(datos, eleccion, cuerpo, dia, minuto):
    """Confirma únicamente una actividad completada por el mismo cuerpo vivo."""
    if not isinstance(datos, dict) or not isinstance(eleccion, dict):
        return False
    fin = _momento(cuerpo, dia, minuto)
    if (fin is None or cuerpo.get("muerto") or cuerpo.get("desaparecido")
            or eleccion["persona"] != cuerpo["id"]):
        return False
    diario = datos.get(CLAVE)
    if diario is not None and (not isinstance(diario, dict) or diario.get("v") != 1
                               or not isinstance(diario.get("personas"), dict)):
        return False
    if diario is None:
        diario = {"v": 1, "personas": {}}
        datos[CLAVE] = diario
    personas = diario["personas"]
    persona = eleccion["persona"]
    dias = personas.get(persona)
    if dias is not None and not isinstance(dias, dict):
        return False
    if dias is None:
        dias = personas[persona] = {}
    clave_dia = str(eleccion["inicio"]["dia"])
    filas = dias.get(clave_dia)
    if filas is not None and not isinstance(filas, list):
        return False
    if filas is None:
        filas = dias[clave_dia] = []
    claves = ("actividad", "tipo", "grupo", "resultado", "evaluacion")
    fila = next((r for r in filas if isinstance(r, dict)
                 and all(r.get(k) == eleccion[k] for k in claves)), None)
    if fila is None:
        fila = {k: eleccion[k] for k in claves}
        fila.update(veces=0, minutos=0, primera=copy.deepcopy(eleccion["inicio"]))
        filas.append(fila)
    if type(fila.get("veces")) is not int or type(fila.get("minutos")) is not int:
        return False
    fila["veces"] += 1
    fila["minutos"] += eleccion["minutos"]
    fila["ultima"] = copy.deepcopy(eleccion["inicio"])
    fila["fin"] = fin
    for k in CONTADORES:
        antes, despues = eleccion["contadores"][k], datos.get(k, 0)
        if type(antes) is int and type(despues) is int:
            fila[k] = fila.get(k, 0) + max(0, despues - antes)
    return True


def entradas(datos, persona):
    """Consulta copias de los hechos de una persona; jamás deduce historia antigua."""
    diario = datos.get(CLAVE) if isinstance(datos, dict) else None
    if not isinstance(diario, dict) or diario.get("v") != 1:
        return []
    personas = diario.get("personas", {})
    dias = personas.get(persona, {}) if isinstance(personas, dict) else {}
    if not isinstance(dias, dict):
        return []
    claves = sorted((k for k in dias if isinstance(k, str) and k.isdecimal()), key=int)
    return [dict(copy.deepcopy(fila), persona=persona) for k in claves
            if isinstance(dias[k], list) for fila in dias[k] if isinstance(fila, dict)]
