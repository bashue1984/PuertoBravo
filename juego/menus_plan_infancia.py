"""Preferencias de infancia y acceso supervisado al expediente universitario real."""
import math
import random

from . import ciclo_vida as C, infancia_rutina as R, universidad as U
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def _vigente(s, menu):
    return (s._vigente() and getattr(menu, "_infancia_jugador", None) is s.j
            and getattr(menu, "_plan_persona", C.cuerpo(s.p)["id"]) == C.cuerpo(s.p)["id"]
            and s.datos.get("fase") == "infancia" and not s.avanzando
            and s.p.app.pila and s.p.app.pila[-1] is menu
            and s.edad < 18 and not s._muerto())


def _abrir(s, titulo, opciones):
    m = Menu(s.p.app, titulo, opciones)
    m._infancia_jugador = s.j
    m._plan_persona = C.cuerpo(s.p)["id"]
    s.p.app.abrir(m)
    return m


def _si(valor):
    return tr("Sí") if valor else tr("No")


def _estado(s):
    if R.terminado(s):
        return tr("Estudios escolares terminados. La universidad está disponible si está activada en las opciones.")
    return tr("Cursos escolares: {cursos} de 12. Ritmo de estudio: {ritmo} por año de calendario.").format(
        cursos=round(R.cursos(s) / R.DIAS_ANIO, 2), ritmo=R.ritmo(s))


def ajustes(s, origen):
    if not _vigente(s, origen):
        return

    def cambiar(ident=None):
        if not _vigente(s, menu):
            return
        if ident is None:
            R.activar(s)
        elif R.activo(s):
            R.elegir(s, ident, R.via(ident) not in R.seleccion(s))
        menu.refrescar()

    def opciones():
        ops = [Opcion(tr("Acciones automáticas: {estado}").format(estado=_si(R.activo(s))), cambiar,
                      ayuda=tr("Activa o pausa este plan. Al jugar una actividad apta, se añade al plan. Aquí puedes marcar o quitar cada actividad. Las preguntas, compras y decisiones personales nunca se responden por ti.")),
               Opcion(_estado(s), ayuda=tr("Con clases en el centro y en casa estudias a doble ritmo. Tras completar ambas modalidades, elige saltar cursos para cuadruplicar el ritmo. La edad y los permisos personales no cambian."))]
        if R.activo(s):
            for ficha in s.opciones():
                if not R.elegible(s, ficha):
                    continue
                ident = ficha["id"]
                nombre = tr(ficha["nombre"])
                if ident in R.CENTRO:
                    nombre = tr("Asistir al centro desde preescolar hasta secundaria")
                elif ident in R.CASA:
                    nombre = tr("Estudiar en casa durante primaria y secundaria")
                ops.append(Opcion(tr("{actividad}: {estado}").format(actividad=nombre, estado=_si(R.via(ident) in R.seleccion(s))),
                                  lambda ident=ident: cambiar(ident),
                                  ayuda=tr("Terminar turno repite esta actividad cuando esté disponible. Conserva los requisitos de edad y horario. Solo recibe su recompensa una vez por año.")))
        return ops

    menu = _abrir(s, tr("Plan de actividades de la infancia"), opciones)


def opciones(s, origen):
    ops = [Opcion(tr("Acciones automáticas de la infancia: {estado}").format(estado=_si(R.activo(s))),
                  lambda: ajustes(s, origen),
                  ayuda=tr("Elige las clases, los juegos sin prueba y las salidas que quieres repetir. El plan se guarda con este personaje. Sin plan, terminar turno conserva el avance anual."))]
    if R.activo(s):
        ops.append(Opcion(_estado(s), ayuda=tr("El ritmo escolar se mide en el calendario. Los cursos adelantados no desbloquean actividades reservadas a otras edades.")))
    if R.terminado(s) and U.activo(s.p):
        ops.append(Opcion(tr("Universidad durante la infancia"), lambda: universidad(s, origen),
                          ayuda=tr("Elige una carrera, paga la matrícula o pide una beca. Las clases y los exámenes pueden hacerse seguidos. Tú respondes a cada pregunta. Con el plan activo, una clase inicia la asistencia a todas las sesiones de las asignaturas que pagues.")))
    return ops


def salto(s, ficha, menu):
    if ficha.get("id") != "faltar_clase" or not _vigente(s, menu) or not R.adelantar(s):
        return False
    s.p.son("timbre_clase", cat="interfaz")
    s.p.decir(tr("Adelantas cursos. Con las dos modalidades completas estudias cuatro cursos por año de calendario. No se registra ninguna falta."), True)
    menu.refrescar(False)
    return True


def _apta(s):
    p = s.p
    return (R.terminado(s) and U.activo(p) and not p.uni_motivo()
            and not p.en_servidor and not p.j.estrellas)


def _beca(s, c):
    d = R.estado(s)
    return (_apta(s) and s.datos.get("faltas") == 0 and not d.get("beca_usada")
            and s.j.dinero + s.j.banco < U.AJ("beca_renta")
            and not s.p.uni_prog(c["id"])["beca"])


def _tiempo(s, menu, c, horas):
    p = s.p
    if not _vigente(s, menu) or not _apta(s) or p.uni_actual() is not c:
        return False
    cuerpo = C.cuerpo(p)
    n = horas * 60
    duracion = s._avanzar_reloj(n)
    if not _vigente(s, menu):
        if p.app.pila and p.app.pila[-1] is menu:
            p.app.cerrar(menu)
        return False
    return (math.isclose(n, duracion) and C.cuerpo(p) is cuerpo and p.uni_actual() is c and _apta(s))


def _clases(s, menu, c):
    p = s.p
    pr = p.uni_prog(c["id"])
    if pr["pagada"] != pr["asig"] or p.uni_acabada(c):
        return
    while pr["clases"] < c["clases"]:
        if not _tiempo(s, menu, c, U.AJ("clase_horas")):
            return
        apuntes = p.uni_lecciones(c, U.lecciones_por_clase(p))
        if apuntes:
            profesor, materia = p.uni_profesor(c), p.uni_asignatura(c)
            pr.setdefault("apuntes_infancia", {}).setdefault(str(pr["asig"]), []).extend(
                t.replace("{profesor}", profesor).replace("{asignatura}", materia) for t in apuntes)
        p.uni_sumar_prep(c, U.AJ("prep_apuntes"))
        p.uni_fin_clase(c, tiempo_contado=True)
        if not R.activo(s):
            break
        R.estado(s)["asistencia_uni"] = True
    p.son("timbre_clase", cat="interfaz")
    p.decir(tr("{asignatura}. Sesiones cursadas: {n} de {total}. Preparación: {prep}.").format(
        asignatura=p.uni_asignatura(c), n=pr["clases"], total=c["clases"], prep=U.nota_txt(pr["prep"])), True)


def _examen(s, origen, c):
    p = s.p
    preguntas = random.sample(c["preguntas"], min(len(c["preguntas"]), max(1, U.AJ.entero("preguntas_examen"))))
    if not preguntas:
        p.decir(tr("Esta asignatura no tiene preguntas disponibles."), True)
        return
    pr = p.uni_prog(c["id"])
    curso = pr["asig"]
    cuerpo, dia, reloj = C.cuerpo(p), p.dia, p.reloj

    def preguntar(n, aciertos):
        q = preguntas[n]

        def responder(k):
            if (not _vigente(s, menu) or not _apta(s) or C.cuerpo(p) is not cuerpo
                    or p.uni_actual() is not c or p.uni_prog(c["id"]) is not pr
                    or pr["asig"] != curso or pr["pagada"] != curso or pr["clases"] < c["clases"]
                    or p.dia != dia or p.reloj != reloj):
                return
            p.app.cerrar(menu)
            if not _vigente(s, origen):
                return
            bien = aciertos + int(k == q["correcta"])
            if n + 1 < len(preguntas):
                preguntar(n + 1, bien)
            elif _tiempo(s, origen, c, U.AJ("examen_horas")):
                nota = p.uni_nota(c, bien, len(preguntas))
                texto = p.uni_corregir(c, nota, continua=True)
                origen.refrescar(False)
                p.decir(texto, True)

        indices = list(range(len(q["opciones"])))
        random.shuffle(indices)
        filas = [Opcion(q["opciones"][i], lambda i=i: responder(i),
                        ayuda=tr("Responde a esta pregunta. Escape cancela el examen sin calificarlo.")) for i in indices]
        titulo = tr("Pregunta {n} de {total}: {pregunta}").format(n=n + 1, total=len(preguntas), pregunta=q["pregunta"])
        menu = _abrir(s, titulo, filas)

    preguntar(0, 0)


def universidad(s, origen):
    if not _vigente(s, origen) or not _apta(s):
        return
    p = s.p

    def opciones_uni():
        c = p.uni_actual()
        prog = p.uni_prog(c["id"]) if c else {}
        fecha = p.dia, p.reloj
        estado = prog.get("asig"), prog.get("pagada"), prog.get("clases"), prog.get("beca")
        ops = []

        def accion(f):
            def ejecutar():
                if (not _vigente(s, menu) or not _apta(s) or p.uni_actual() is not c
                        or (p.dia, p.reloj) != fecha or c and p.uni_prog(c["id"]) is not prog
                        or (prog.get("asig"), prog.get("pagada"), prog.get("clases"), prog.get("beca")) != estado):
                    return
                f()
                if _vigente(s, menu):
                    menu.refrescar(False)
            return ejecutar

        if c is not None and c["id"] not in p.uni()["graduados"]:
            if p.uni_acabada(c):
                def graduar():
                    if _tiempo(s, menu, c, U.AJ("graduacion_horas")):
                        p.decir(p.uni_graduar(c, tiempo_contado=True), True)
                ops.append(Opcion(tr("Graduarte en {carrera}").format(carrera=c["nombre"]), accion(graduar),
                                  ayuda=tr("Recibe el título real de la carrera aprobada. Lo conservarás al llegar a la edad adulta.")))
            else:
                asignatura = p.uni_asignatura(c)
                if not prog["beca"]:
                    if _beca(s, c):
                        def beca_escolar():
                            if _beca(s, c):
                                R.estado(s)["beca_usada"] = True
                                prog["beca"] = True
                                p.son("titulo", cat="interfaz")
                                p.decir(U.AJ.frase("frases_beca_si"), True)
                        ops.append(Opcion(tr("Solicitar beca de estudios adelantados"), accion(beca_escolar),
                                          ayuda=tr("Una vez por infancia, al terminar la escuela sin faltas y con menos de {limite} entre efectivo y banco. Se pierde al suspender un examen.").format(limite=euros(U.AJ.entero("beca_renta")))))
                    ops.append(Opcion(tr("Pedir una beca"), accion(lambda: p.uni_pedir_beca(c)),
                                      ayuda=tr("Solicita la beca ordinaria de la universidad por notas o prestigio e ingresos.")))
                if prog["pagada"] != prog["asig"]:
                    def pagar():
                        if p.uni_pagar(c) and R.activo(s) and R.estado(s).get("asistencia_uni"):
                            _clases(s, menu, c)
                    ops.append(Opcion(tr("Pagar la matrícula de {asignatura}: {euros}").format(asignatura=asignatura, euros=euros(p.uni_precio(c))),
                                      accion(pagar), ayuda=tr("Cada asignatura se paga al empezarla. Con asistencia automática, al pagar continúas hasta el examen.")))
                elif prog["clases"] < c["clases"]:
                    ops.append(Opcion(tr("Asistir a clase de {asignatura}").format(asignatura=asignatura), accion(lambda: _clases(s, menu, c)),
                                      ayuda=tr("Tomas apuntes. El plan activo repite las sesiones pagadas hasta el examen. Sin plan, una sesión cada vez. Cada sesión consume su duración normal.")))
                else:
                    ops.append(Opcion(tr("Presentarte al examen de {asignatura}").format(asignatura=asignatura), accion(lambda: _examen(s, menu, c)),
                                      ayuda=tr("Contesta las preguntas de tu carrera. Puedes repetir el examen sin esperar al día siguiente.")))
            def ver_apuntes():
                notas = prog.get("apuntes_infancia", {})
                filas = [Opcion(tr("{materia}. {texto}").format(materia=materia, texto=nota), ayuda=tr("Apunte guardado. Usa las flechas para repasar los demás.")) for n, materia in enumerate(c["asignaturas"])
                         for nota in dict.fromkeys(notas.get(str(n), []))]
                if filas:
                    _abrir(s, tr("Apuntes de esta carrera"), filas)
            if prog.get("apuntes_infancia"):
                ops.append(Opcion(tr("Apuntes de esta carrera"), accion(ver_apuntes),
                                  ayuda=tr("Vuelve a escuchar las explicaciones de las clases cursadas. No pasa tiempo ni cambia la nota.")))
        resumen = p.uni_resumen()
        if c or p.uni()["graduados"]:
            ops.append(Opcion(resumen, ayuda=tr("Consulta tus estudios, las clases y los títulos que conservas.")))
        for otra in U.CARRERAS:
            if otra is c or otra["id"] in p.uni()["graduados"]:
                continue
            ops.append(Opcion(tr("Matricularte en {nombre}. Prestigio necesario: {prestigio}.").format(
                nombre=otra["nombre"], prestigio=otra["prestigio"]), accion(lambda otra=otra: p.uni_matricular(otra)),
                ayuda=otra["desc"] or tr("Elegir carrera conserva el progreso de las anteriores. Tú decides cuándo pagar.")))
        if not ops:
            ops.append(Opcion(tr("Ya has terminado todas las carreras disponibles."), ayuda=tr("Ya no quedan asignaturas pendientes en esta lista.")))
        return ops

    menu = _abrir(s, tr("Universidad durante la infancia"), opciones_uni)
