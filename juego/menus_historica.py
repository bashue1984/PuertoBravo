"""Consulta accesible y decisiones consentidas de la vida de 1929."""
from . import ciclo_vida as C, espiritu_estado as E, familia_historica as F, vidas_epocas as V
from . import diario_guerra, prensa_trayectoria, trayectoria, menus_ugarte
from .historia_ajustes import AJ, numero
from .i18n import tr
from .menus import Menu, Opcion, EntradaTexto


def opciones_movil(s):
    return [Opcion(tr("Vida y familia de 1929"), lambda: abrir(s),
        ayuda=tr("Consulta las vidas separadas, la casa, la familia histórica y sus fuentes de crianza. Las decisiones físicas requieren estar en 1929 y ser una persona adulta."))]


def abrir(s):
    p, j, cuerpo = s.p, s.j, C.cuerpo(s.p)
    menu = None

    def vigente():
        return p.app.partida is p and p.j is j and C.cuerpo(p) is cuerpo and p.app.pila and p.app.pila[-1] is menu

    def hacer(funcion):
        if vigente():
            if not funcion(s):
                p.decir(tr("Ahora no se cumplen las condiciones de esta decisión familiar."), True)
            menu.refrescar(True)

    def localizar(clave):
        if not vigente():
            return
        l = F._lugar(s, clave)
        if l is not None:
            p.gps_a_lugar(l)

    def cambiar_simulacion():
        if vigente() and E.puede_actuar(p) and V.actual(p):
            l = V.actual(p)
            l["familia_activa"] = not l.get("familia_activa", True)
            menu.refrescar(True)

    def opciones():
        l, f = V.actual(p), F.datos(s)
        if l is None:
            return [Opcion(tr("Abre el diario de la notaría para conocer esta vida."),
                ayuda=tr("El diario de la notaría abre la historia de 1929 y permite conocer a su protagonista."))]
        actual = tr("1929") if V.epoca(p) == V.PASADO else tr("el presente")
        ops = [Opcion(tr("Vida actual: {epoca}. Nombre: {nombre}. Edad: {edad}.").format(
            epoca=actual, nombre=(j.nombre + " " + j.apellido).strip(), edad=int(C.edad(p))),
            ayuda=tr("Consulta la identidad y la edad del cuerpo que controlas ahora. Esta fila no cambia de personaje.")),
            Opcion(tr("Cada cuerpo conserva sus pertenencias, su edad y sus contactos. Las vidas comparten un alma; solo la primera experiencia como espíritu revela esa conexión."),
                ayuda=tr("Las pertenencias y la familia pertenecen a cada persona. Los recuerdos del alma se revelan al experimentar la forma de espíritu."))]
        if p.truco("legado_epocas"):
            ops[1] = Opcion(tr("Llevarlo todo entre vidas"), ayuda=tr(
                "Tus recuerdos, equipo, fondos y progreso te acompañan. Cada vida conserva su identidad."))
        elif p.truco("inventario_epocas"):
            ops[1] = Opcion(tr("Compartes el inventario con tu otra vida. Tu edad y tus contactos siguen siendo tuyos."), ayuda=tr("Al cambiar entre 1929 y el presente, ambas vidas usan lo que llevas sin tener que empaquetarlo. Si lo desactivas, los objetos se quedan con quien los lleva. El dinero, las casas y las relaciones siguen separados. Solo sin conexión."))
        ops.extend(menus_ugarte.opciones(p))
        ops.extend(diario_guerra.opciones(p, menu))
        if prensa_trayectoria.fama(p):
            ops.append(Opcion(tr("Recortes de prensa") + ". " + trayectoria.balance(l["titanic"]["trayectoria"]),
                              lambda: trayectoria.recortes(p) if vigente() else None,
                              ayuda=tr("Repasa tus contratos y su repercusión en las noticias.")))
        if f.get("iniciada"):
            pareja = F.pareja(s) if V.epoca(p) == V.PASADO else None
            nombre = (pareja or {}).get("nombre") or tr("la pareja histórica")
            obra = f.get("obra") or {}
            estado = tr("terminada") if obra.get("terminada") else tr("en construcción") if obra else tr("sin comenzar")
            ops.append(Opcion(tr("Casa familiar: {estado}.").format(estado=estado),
                ayuda=tr("Consulta si la obra aún no ha empezado, está en curso o ha terminado. Esta fila no contrata una construcción.")))
            ops.append(Opcion(tr("Consultar los resúmenes de crianza"), lambda: resumenes(s),
                ayuda=tr("Los resúmenes distinguen elecciones realmente guardadas de periodos desconocidos. Nunca crean notas escolares.")))
            if V.epoca(p) == V.PASADO and C.adulto(p) and E.puede_actuar(p):
                ops.extend([
                    Opcion(tr("Visitar el solar o la casa familiar"), lambda: localizar("lugares_hogar"),
                        ayuda=tr("Marca el solar o la casa de esta vida en el GPS. Debes viajar hasta allí; esta opción no te traslada.")),
                    Opcion(tr("Compartir un paseo con {nombre}").format(nombre=nombre), lambda: hacer(F.cita),
                        ayuda=tr("En el solar familiar, dos personas adultas vivas comparten tiempo voluntariamente.")),
                    Opcion(tr("Acordar una relación de pareja"), lambda: hacer(F.formalizar),
                        ayuda=tr("Ambas personas deben ser adultas, estar vivas, no tener parentesco y haber desarrollado suficiente afinidad.")),
                    Opcion(tr("Construir la casa familiar: {precio} euros").format(precio=int(numero("precio_obra"))),
                        lambda: hacer(F.construir),
                        ayuda=tr("Contratas la obra en el solar. Se cobra una vez y termina tras el plazo de calendario; después es una casa utilizable.")),
                    Opcion(tr("Localizar el hospital de 1929"), lambda: localizar("hospitales"),
                        ayuda=tr("Marca el hospital de esta época en el GPS, sin cambiar tu posición ni la vida que controlas.")),
                    Opcion(tr("Acordar un nacimiento futuro"), lambda: hacer(F.nacimiento),
                        ayuda=tr("En el hospital, con la casa construida y tu pareja adulta conforme. Debe transcurrir la gestación. Las dos familias conservan progenitores distintos.")),
                    Opcion(tr("Cambiar el nombre de esta vida"), lambda: renombrar(s),
                        ayuda=tr("Solo cambia el nombre guardado de esta persona histórica; no edita ni elimina personajes incluidos con el juego.")),
                ])
        ops.append(Opcion(lambda: tr("Progresión familiar histórica: {estado}").format(
            estado=tr("sí") if l.get("familia_activa", True) else tr("no")), cambiar_simulacion,
            ayuda=tr("Permite el desarrollo familiar y sus resúmenes. No combina identidades ni cambia los parentescos del presente.")))
        return ops

    menu = Menu(p.app, tr("Vida y familia de 1929"), opciones, espiritu=E.observador(p))
    p.app.abrir(menu)


def renombrar(s):
    p, j, cuerpo = s.p, s.j, C.cuerpo(s.p)
    entrada = None

    def listo(nombre):
        if (p.app.partida is not p or p.j is not j or C.cuerpo(p) is not cuerpo
                or not E.puede_actuar(p) or V.epoca(p) != V.PASADO or not nombre.strip()):
            return
        j.nombre = nombre.strip()[:40]
        V.guardar_actual(p)
    entrada = EntradaTexto(p.app, tr("Nombre de la persona de 1929"), listo)
    p.app.abrir(entrada)


def resumenes(s):
    l = V.actual(s.p)
    filas = l.get("resumenes", []) if l else []
    ops = []
    for r in filas[-365:]:
        fuente = r.get("fuente")
        if fuente is None:
            texto = tr("Día {dia}, edad {edad}: sin registro original; no se inventa una actividad.").format(
                dia=r["dia"], edad=r["edad"])
        else:
            ficha = next((x for x in s.p.datos.get("infancia_actividades", []) if x.get("id") == fuente.get("actividad")), {})
            texto = tr("Día {dia}, edad {edad}: {actividad}. Fuente: día {original}; resultado original: {resultado}.").format(
                dia=r["dia"], edad=r["edad"], actividad=ficha.get("nombre") or fuente["actividad"],
                original=fuente["primera"]["dia"], resultado=fuente.get("resultado", ""))
        ops.append(Opcion(texto,
            ayuda=tr("Lee este resumen y su fuente original. Una entrada sin registro no concede actividades ni notas inventadas.")))
    if not ops:
        ops.append(Opcion(tr("Todavía no hay resúmenes de crianza. No se reconstruye una infancia ausente."),
            ayuda=tr("Los resúmenes aparecen con el desarrollo de la familia histórica y solo usan el diario infantil realmente guardado.")))
    s.p.app.abrir(Menu(s.p.app, tr("Fuentes de la crianza histórica"), ops, espiritu=True))
