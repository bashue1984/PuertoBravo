"""Consulta narrada de la infancia, independiente del sistema de logros."""
from . import infancia_diario as D, notas_infancia
from .i18n import tr
from .infancia_actividades import DIAS_ANIO
from .menus import Menu, Opcion


def titulo():
    return tr("Expediente de tu infancia")


def _ayuda_compartida():
    return tr("Lees la infancia compartida de esta partida. Consultarla no repite actividades ni concede premios.")


def ayuda():
    return tr("Consulta tu escolaridad, resultados reales y vivencias infantiles. Es un registro personal de solo lectura, separado de los logros del juego. Si quedan deberes correctivos, una opción aparte permite resolverlos sin cambiar calificaciones, conceder premios ni adelantar el reloj.")


def _cuerpo(p):
    return (getattr(p.j, "ciclo_vida", None) or {}).get("jugador")


def _vigente(p, jugador, cuerpo, origen):
    return (p.app.partida is p and p.j is jugador and _cuerpo(p) is cuerpo
            and bool(p.app.pila and p.app.pila[-1] is origen))


def opcion(p, origen):
    """Captura el propietario; un menú cerrado o cubierto no abre otro expediente."""
    jugador, cuerpo = p.j, _cuerpo(p)

    def abrir():
        menu = origen()
        if _vigente(p, jugador, cuerpo, menu):
            _abrir(p, jugador, cuerpo)

    o = Opcion(titulo(), abrir, ayuda=_ayuda_compartida() + " " + ayuda())
    o.grupo_movil = "tu"
    return o


def _nombre(p, fila):
    ficha = next((a for a in p.datos.get("infancia_actividades", [])
                  if a.get("id") == fila.get("actividad")), None)
    return tr(ficha["nombre"]) if ficha else tr("Actividad: {id}").format(id=fila.get("actividad", ""))


def _resultado(fila):
    return {"completada": tr("actividad completada"),
            "practica_fallo": tr("práctica tras una respuesta incorrecta"),
            "practica_repetida": tr("práctica repetida sin otro premio")}.get(
                fila.get("resultado"), tr("Resultado no registrado"))


def _evaluacion(fila):
    valor = fila.get("evaluacion")
    if valor == "correcta":
        return tr("Evaluación real: respuestas correctas, {n} de {n}.").format(n=fila["veces"])
    if valor == "incorrecta":
        return tr("Evaluación real: ninguna respuesta correcta de {n}; cuenta como práctica.").format(n=fila["veces"])
    return tr("No se registró una calificación.")


def _linea(p, fila):
    comienzo = fila["primera"]
    return tr("Día {dia}, edad {edad}: {actividad}. {resultado}; {n} veces, {minutos} minutos en total.").format(
        dia=comienzo["dia"], edad=round(comienzo["edad_dias"] / DIAS_ANIO, 2),
        actividad=_nombre(p, fila), resultado=_resultado(fila),
        n=fila["veces"], minutos=fila["minutos"]) + " " + _evaluacion(fila)


def _detalle(fila):
    contadores = tr("Asistencias registradas: {asistencias}; tareas: {tareas}; faltas: {faltas}; avisos: {avisos}.").format(
        **{k: fila.get(k, 0) for k in D.CONTADORES})
    if not all(k in fila for k in D.CONTADORES):
        contadores = tr("No se guardó un desglose de asistencia para esta entrada.")
    fin = fila["fin"]
    return _evaluacion(fila) + " " + contadores + " " + tr(
        "Última finalización: día {dia}, edad {edad}. Leer esta entrada no repite la actividad.").format(
            dia=fin["dia"], edad=round(fin["edad_dias"] / DIAS_ANIO, 2))


def _totales(datos):
    return tr("Totales guardados: {asistencias} días de asistencia, {tareas} tareas, {faltas} faltas y {avisos} avisos.").format(
        **{k: datos.get(k, 0) for k in D.CONTADORES})


def _abrir(p, jugador, cuerpo, archivo=None):
    ident = cuerpo.get("id") if isinstance(cuerpo, dict) else ""
    ficha = D.compartida(p) if archivo is None else archivo["expediente"]
    filas = ficha.get("filas", [])

    def listado(escolar):
        if not _vigente(p, jugador, cuerpo, menu):
            return
        elegidas = [f for f in filas if not escolar or f.get("tipo") in ("escuela", "tarea", "ausencia", "nota")]
        ops = [Opcion(_linea(p, f), ayuda=_detalle(f)) for f in elegidas]
        if not ops:
            ops = [Opcion(tr("No hay entradas registradas para este apartado."), ayuda=tr(
                "Las partidas antiguas pueden conservar totales, pero no notas ni elecciones diarias. No se reconstruyen hechos que no se guardaron."))]
        p.app.abrir(Menu(p.app, tr("Escolaridad y resultados") if escolar else tr("Cuenta de tu infancia"), ops,
                        intro=tr("Solo lectura. Flechas para recorrer las entradas, Intro para volver a oírlas y F1 para sus resultados y asistencia.")))

    resumen = _totales(ficha.get("totales", {}))
    detalle = tr("Estos son los totales nativos, que pueden incluir años anteriores al diario. No equivalen a calificaciones ni reconstruyen entradas antiguas.")
    propia = None
    if archivo is None:
        resumen = tr("Infancia compartida") + ". " + resumen
        detalle = _ayuda_compartida() + " " + detalle
        if ficha["persona"] != ident:
            propia = D.personal(jugador.infancia.datos, ident)
            resumen += " " + tr("Expediente personal") + ". " + _totales(propia["totales"])
    ops = [Opcion(resumen, ayuda=detalle),
           Opcion(tr("Escolaridad y resultados"), lambda: listado(True), ayuda=tr(
                "Lee las clases en el centro o en casa, los deberes, las ausencias y los avisos. Las lecciones nativas no asignan notas numéricas; solo se muestra una evaluación si hubo una pregunta real.")),
           Opcion(tr("Cuenta de tu infancia"), lambda: listado(False), ayuda=tr(
                "Lee las elecciones registradas de escuela, casa, parques, juegos y amistades. La alimentación rutinaria, el descanso y los avances automáticos no llenan el diario."))]
    tarea = None
    if archivo is None:
        def abrir_anterior(registro):
            if _vigente(p, jugador, cuerpo, menu):
                _abrir(p, jugador, cuerpo, registro)

        if propia and propia["filas"]:
            ops.append(Opcion(tr("Expediente personal"), lambda: abrir_anterior({"expediente": propia}),
                              ayuda=ayuda()))
        if notas_infancia.pendiente(p.sis.infancia) is not None:
            tarea = notas_infancia.opcion(p.sis.infancia, lambda: menu)
            ops.append(tarea)
        for registro in p.sis.espiritu.expedientes():
            if registro["id"] == ident:
                continue

            nombre = (registro.get("nombre", "") + " " + registro.get("apellido", "")).strip()
            ops.append(Opcion(tr("Expediente anterior: {nombre}, día {dia}").format(
                nombre=nombre, dia=registro.get("dia", 0)), lambda r=registro: abrir_anterior(r),
                ayuda=tr("Hechos guardados de un cuerpo anterior, atribuidos a quien los vivió. No se inventan notas ni actividades.")))
    menu = Menu(p.app, titulo(), lambda: [o for o in ops if o is not tarea
                or notas_infancia.pendiente(p.sis.infancia) is not None],
                intro=_ayuda_compartida() if archivo is None else ayuda())
    p.app.abrir(menu)
