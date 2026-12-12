"""Reglas de actividades infantiles, separadas del reloj, los menús y el combate."""
import copy
import math


def _numero(valor):
    if isinstance(valor, bool):
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError, OverflowError):
        return None
    return numero if math.isfinite(numero) else None


def _edad_valida(edad):
    edad = _numero(edad)
    return edad if edad is not None and 0 <= edad < 18 else None


def _cuenta(datos, clave):
    valor = _numero(datos.get(clave, 0))
    return max(0, int(valor)) if valor is not None else 0


def _resultado(ok=False, motivo=""):
    return dict(ok=ok, motivo=motivo, minutos=0, habilidades={}, premios=0,
                texto="", texto_en="", practica=False, cuidado="")


class Reglas:
    """Cada partida conserva su propio catálogo; los resultados no tocan el jugador."""

    def __init__(self, catalogo):
        if isinstance(catalogo, dict):
            catalogo = catalogo.get("infancia_actividades", [])
        if not isinstance(catalogo, (list, tuple)):
            raise ValueError("infancia_actividades debe ser una lista")
        self._actividades = {}
        for fila in catalogo:
            if not isinstance(fila, dict):
                raise ValueError("Una actividad debe ser un objeto")
            actividad = copy.deepcopy(fila)
            ident = actividad.get("id")
            minimo = _numero(actividad.get("edad_min"))
            maximo = _numero(actividad.get("edad_max"))
            minutos = _numero(actividad.get("minutos"))
            if (not isinstance(ident, str) or not ident or ident in self._actividades
                    or minimo is None or maximo is None or not 0 <= minimo < maximo <= 18
                    or minutos is None or not 1 <= minutos <= 1440):
                raise ValueError("Actividad infantil inválida")
            actividad.update(edad_min=minimo, edad_max=maximo, minutos=int(minutos))
            for campo in ("experiencia", "premios", "amistad"):
                valor = _numero(actividad.get(campo, 0))
                if valor is None or not 0 <= valor <= 100:
                    raise ValueError("Recompensa infantil inválida")
                actividad[campo] = int(valor)
            self._actividades[ident] = actividad

    def opciones(self, edad):
        edad = _edad_valida(edad)
        if edad is None:
            return []
        return [copy.deepcopy(a) for a in self._actividades.values()
                if a["edad_min"] <= edad < a["edad_max"]]

    def siguiente_edad(self, edad):
        """La primera actividad futura, sin saltar otra etapa ni superar los 18."""
        return min((a["edad_min"] for a in self._actividades.values() if a["edad_min"] > edad),
                   default=18)

    def realizar(self, datos, edad, actividad, dia, *, acierto=True):
        """Aplica una elección válida y entrega las ganancias para que las use la partida."""
        if not isinstance(datos, dict):
            return _resultado(motivo="datos")
        edad = _edad_valida(edad)
        if edad is None:
            return _resultado(motivo="edad")
        if not isinstance(actividad, str):
            return _resultado(motivo="actividad")
        a = self._actividades.get(actividad)
        if a is None:
            return _resultado(motivo="actividad")
        if not a["edad_min"] <= edad < a["edad_max"]:
            return _resultado(motivo="edad")
        numero_dia = _numero(dia)
        if numero_dia is None or numero_dia < 0 or not numero_dia.is_integer():
            return _resultado(motivo="dia")
        dia = int(numero_dia)
        anterior = _numero(datos.get("actividad_dia", dia))
        if anterior is not None and dia < anterior:
            return _resultado(motivo="dia_anterior")
        if not isinstance(acierto, bool):
            return _resultado(motivo="acierto")
        # Día 1 es lunes, como en el calendario nativo. Guardería y preescolar
        # siguen disponibles con cuidados durante el fin de semana.
        if edad >= 6 and a.get("tipo") in ("escuela", "ausencia", "nota") and (dia - 1) % 7 >= 5:
            return _resultado(motivo="no_lectivo")
        if a.get("salida") and datos.get("sin_salidas_dia") == dia:
            return _resultado(motivo="sin_salidas")
        resultado = _resultado(ok=True)
        resultado["minutos"] = int(a["minutos"])
        resultado["cuidado"] = a.get("cuidado", "")
        if not acierto:
            resultado.update(motivo="practica", practica=True,
                             texto=a.get("texto_practica", ""), texto_en=a.get("texto_practica_en", ""))
            return resultado
        guardados = datos.get("actividad_grupos")
        grupos = [g for g in guardados if isinstance(g, str)] if (datos.get("actividad_dia") == dia
                                                                and isinstance(guardados, list)) else []
        grupo = a.get("grupo", "")
        repetida = bool(grupo and grupo in grupos)
        if repetida and grupo == "asistencia":
            return _resultado(motivo="asistencia_realizada")
        nuevo = copy.deepcopy(datos)
        nuevo["actividad_dia"] = dia
        nuevo["actividad_grupos"] = grupos
        nuevo["ultima_actividad"] = actividad
        if grupo and not repetida:
            grupos.append(grupo)
        if repetida:
            resultado.update(motivo="repetida", practica=True,
                             texto=a.get("texto_repetido", ""), texto_en=a.get("texto_repetido_en", ""))
        else:
            habilidad = a.get("habilidad")
            experiencia = int(a.get("experiencia", 0))
            if habilidad and experiencia:
                resultado["habilidades"] = {habilidad: experiencia}
            resultado["premios"] = int(a.get("premios", 0))
            nuevo["vales"] = _cuenta(nuevo, "vales") + resultado["premios"]
            nuevo["amistad"] = min(100, _cuenta(nuevo, "amistad") + int(a.get("amistad", 0)))
            tipo = a.get("tipo")
            if tipo == "escuela":
                nuevo["asistencias"] = _cuenta(nuevo, "asistencias") + 1
                nuevo["asistencia_ultimo_dia"] = dia
            elif tipo == "tarea":
                nuevo["tareas"] = _cuenta(nuevo, "tareas") + 1
            elif tipo in ("ausencia", "nota"):
                campo = "faltas" if tipo == "ausencia" else "avisos"
                nuevo[campo] = _cuenta(nuevo, campo) + 1
                nuevo["sin_salidas_dia"] = dia
            resultado.update(texto=a.get("texto", ""), texto_en=a.get("texto_en", ""))
        datos.clear()
        datos.update(nuevo)
        return resultado
