"""Lo que se guarda del protagonista de los estudios por cursos, las vacaciones del trabajo y los viajes en familia:
las vacaciones de tu contrato fijo (vacaciones.py, en j.vacaciones), tus propios cursos en el instituto para adultos
(cursos_adultos.py, en j.cursos) y los viajes con los tuyos (viaje_familia.py, en j.viajes_familia).

Lo de cada hijo va en su ficha, en h["curso"] (cursos_hijos.py). Una partida de antes lo lee todo como sin empezar, y
cada mecánica lo pone en algo razonable la primera vez."""
from .subsistemas import Estado


class EstadoVacaciones(Estado):
    CAMPOS = (("contrato", "vac_contrato", ""),      # de qué contrato son: «empleo:día en que empezó»
              ("saldo", "vac_saldo", 0.0),           # los días que te quedan por pedir
              ("plan", "vac_plan", {}),              # las vacaciones concedidas: {"ini", "fin"}, los dos días incluidos
              ("periodo", "vac_periodo", 0),         # los días de este periodo que ya has pasado de vacaciones
              ("turnos", "vac_turnos", 0),           # los turnos que llevabas al acabar el último día mirado
              ("visto", "vac_visto", -1),            # el último día ya mirado
              ("seguidos", "vac_seguidos", 0),       # los periodos seguidos trabajados sin un día de descanso pedido
              ("negado", "vac_negado", {}))          # la última negativa: {"dia", "ini", "dias", "otra", "insistido"}


class EstadoCursos(Estado):
    CAMPOS = (("n", "cur_n", 0),                     # el curso en el que estás matriculado: 0, ninguno
              ("clases", "cur_clases", 0),           # las clases a las que has ido este curso
              ("notas", "cur_notas", {}),            # {asignatura: preparación de 0 a 10}
              ("suspensas", "cur_suspensas", []),    # las asignaturas que te quedan para la recuperación
              ("examen", "cur_examen", -1),          # el primer día en que puedes presentarte (o recuperar)
              ("intentos", "cur_intentos", 0),       # los exámenes hechos en este curso: 0, ninguno; 1, falta la recuperación
              ("hoy", "cur_hoy", {}),                # {"clase" o "repaso" o "examen": día}
              ("repes", "cur_repes", 0),             # los cursos que has repetido
              ("historial", "cur_historial", []))    # [{"n", "media", "repe"}] de los cursos pasados


class EstadoViajesFamilia(Estado):
    CAMPOS = (("hechos", "vfa_hechos", []),          # los últimos viajes: [{"dia", "destino", "quienes", "recuerdo"}]
              ("ultimo", "vfa_ultimo", -99))         # el día en que volviste del último
