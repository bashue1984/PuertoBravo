"""Formularios del editor para las actividades de la infancia."""
from juego.i18n import tr


def c(k, e, t="texto", ayuda="", **kw):
    campo = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    campo.update(kw)
    return campo


def _campos():
    campos = [
        c("id", tr("Identificador"), req=True,
          ayuda=tr("Nombre interno único de la actividad, en minúsculas y sin espacios.")),
        c("nombre", tr("Nombre de la actividad"), req=True),
        c("nombre_en", tr("Nombre de la actividad en inglés")),
        c("ayuda", tr("Ayuda de la actividad"), "largo"),
        c("ayuda_en", tr("Ayuda de la actividad en inglés"), "largo"),
        c("edad_min", tr("Edad mínima incluida"), "decimal", req=True, minimo=0, maximo=17.999,
          ayuda=tr("Años cumplidos; puede tener decimales. Tiene que ser menor que la edad máxima.")),
        c("edad_max", tr("Edad máxima excluida"), "decimal", req=True, minimo=0, maximo=18,
          ayuda=tr("Al cumplir esta edad deja de ofrecerse la actividad. Como mucho, dieciocho años.")),
        c("minutos", tr("Duración en minutos"), "entero", req=True, minimo=1, maximo=1440),
        c("lugar", tr("Lugar existente de la salida"),
          ayuda=tr("Identificador opcional del lugar. La salida respeta su disponibilidad y horario; debe terminar antes del cierre.")),
        c("tipo", tr("Clase de actividad"), "opcion", req=True, ops=[
            ("cuidado", tr("Cuidados familiares")), ("escuela", tr("Asistencia a clase")),
            ("tarea", tr("Deberes")), ("ausencia", tr("Faltar a clase")),
            ("amistad", tr("Amistad entre menores de la misma edad")), ("nota", tr("Nota en clase")),
            ("juego", tr("Juego o deporte supervisado"))]),
        c("cuidado", tr("Cuidado que recibe"), "opcion", ops=[
            ("alimentacion", tr("Comida y bebida")), ("descanso", tr("Descanso"))]),
        c("grupo", tr("Categoría histórica de la actividad"),
          ayuda=tr("Dato conservado para partidas antiguas. Cada actividad tiene su propia recompensa anual; esta categoría no comparte ni bloquea premios.")),
        c("habilidad", tr("Habilidad practicada"), "opcion", ops=[
            ("conduccion", tr("Conducción")), ("punteria", tr("Puntería")),
            ("resistencia", tr("Resistencia")), ("pesca", tr("Pesca"))]),
        c("experiencia", tr("Experiencia por la primera victoria"), "entero", minimo=0, maximo=100),
        c("premios", tr("Vales para premios por la primera victoria"), "entero", minimo=0, maximo=100),
        c("forma", tr("Forma física por la primera victoria anual"), "entero", minimo=0, maximo=100),
        c("amistad", tr("Puntos de amistad"), "entero", minimo=0, maximo=100),
        c("salida", tr("Requiere permiso para salir"), "si_no",
          ayuda=tr("No se puede elegir si hoy se han suspendido las salidas.")),
        c("autonomia", tr("Permite autonomía entre dieciséis y diecisiete años"), "si_no",
          ayuda=tr("Entre dieciséis y diecisiete años, solo las malas notas realmente evaluadas y la baja asistencia juntas limitan la autonomía según los umbrales definidos. Pasar notas, practicar o carecer de datos no la impide. No desbloquea contenido adulto.")),
        c("prueba", tr("Se juega una prueba antes del resultado"), "si_no",
          ayuda=tr("La interfaz debe comprobar el resultado de una prueba real, sin pedir que el jugador declare que ganó.")),
    ]
    for clave, nombre, ingles in (
        ("texto", tr("Resultado de la actividad"), tr("Resultado de la actividad en inglés")),
        ("texto_practica", tr("Resultado de un intento de práctica"), tr("Resultado de un intento de práctica en inglés")),
        ("texto_repetido", tr("Resultado cuando el premio anual ya se cobró"),
         tr("Resultado cuando el premio anual ya se cobró, en inglés")),
    ):
        campos.append(c(clave, nombre, "largo", req=True))
        campos.append(c(clave + "_en", ingles, "largo"))
    for clave in ("nombre", "ayuda", "texto", "texto_repetido"):
        campos.append(c(clave + "_autonomo", tr("Texto cuando hay autonomía: {campo}").format(campo=clave), "largo"))
        campos.append(c(clave + "_autonomo_en", tr("Texto inglés cuando hay autonomía: {campo}").format(campo=clave), "largo"))
    return campos


def aplicar(esquemas, secciones):
    """Añade el formulario y una sola entrada en la lista de secciones."""
    esquemas["actividad_infancia"] = {
        "titulo": tr("Actividad de la infancia"),
        "resumen": lambda d: d.get("nombre") or d.get("id", ""),
        "campos": _campos(),
    }
    if not any(clave == "infancia_actividades" for clave, _, _ in secciones):
        secciones.append(("infancia_actividades", tr("Infancia: actividades"), "actividad_infancia"))

    esquemas["regla_autonomia_infancia"] = {
        "titulo": tr("Autonomía según el expediente escolar"), "resumen": lambda d: d.get("id", ""),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("edad_min", tr("Edad mínima para autonomía"), "entero", minimo=16, maximo=17, req=True),
            c("evaluaciones_min", tr("Mínimo de evaluaciones reales para limitar"), "entero", minimo=2, maximo=100, req=True),
            c("aciertos_pct_min", tr("Porcentaje mínimo de evaluaciones aprobadas"), "entero", minimo=1, maximo=100, req=True),
            c("jornadas_min", tr("Mínimo de jornadas observadas para limitar"), "entero", minimo=2, maximo=100, req=True),
            c("asistencia_pct_min", tr("Porcentaje mínimo de asistencia observada"), "entero", minimo=1, maximo=100, req=True),
        ],
    }
    if not any(clave == "infancia_autonomia" for clave, _, _ in secciones):
        secciones.append(("infancia_autonomia", tr("Infancia: autonomía demostrada"), "regla_autonomia_infancia"))

    esquemas["amistad_infancia"] = {
        "titulo": tr("Amistad de la infancia"), "resumen": lambda d: d.get("id", ""),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("lugar", tr("Lugar del reencuentro tras la prisión"), "ref", ref="lugar", req=True),
            c("descripcion", tr("Descripción de la amistad adulta"), "largo", req=True),
            c("salida", tr("Saludo al salir de prisión"), "largo", req=True),
        ],
    }
    if not any(clave == "infancia_amistad" for clave, _, _ in secciones):
        secciones.append(("infancia_amistad", tr("Infancia: reencuentro"), "amistad_infancia"))
