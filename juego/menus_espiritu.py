"""Continuación del alma y móvil de observación, con callbacks ligados al cuerpo."""
from .i18n import tr
from . import familia_origen, menus_ultratumba
from .menus import Menu, Opcion
from . import memorias_vidas, menus_civicos, ciclo_vida as C, espiritu_estado as E, posesion_estado as PE


def _vivo(p, jugador, cuerpo, modo, menu):
    return (getattr(p.app, "partida", None) is p and p.j is jugador
            and C.cuerpo(p)["id"] == cuerpo and E.en_espiritu(p) == modo
            and bool(p.app.pila) and p.app.pila[-1] is menu)


def _cerrar_hasta_partida(p):
    while p in p.app.pila and p.app.pila[-1] is not p:
        p.app.cerrar(p.app.pila[-1])


def opcion(p):
    return Opcion(tr("Espíritu y reencarnación"), lambda: abrir(p),
                  ayuda=tr("Tu forma actual, el recuerdo de tus vidas y las opciones de continuación en este mismo mundo."))


def resumen(p):
    alma = E.datos(p)
    forma = tr("espíritu observador") if E.observador(p) else (
        tr("espíritu con poderes") if E.en_espiritu(p) else tr("cuerpo físico"))
    recuerdo = tr("Recuerdas tus vidas paralelas.") if memorias_vidas.recuerda(p) else tr("Todavía no conservas recuerdos de otra vida.")
    texto = tr("Forma: {forma}. Reencarnaciones: {n}. {recuerdo}").format(
        forma=forma, n=alma.get("reencarnaciones", 0), recuerdo=recuerdo)
    if E.retorno(p):
        texto += " " + tr("Tus padres son la Diosa Madre y Dios Padre. Conservas el afecto, la confianza y el matrimonio.")
    if E.forma(p).get("poderes"):
        texto += " " + tr("Conservas tus poderes incluso en un cuerpo físico.")
    if E.forma(p).get("ilimitados"):
        texto += " " + tr("Tus estadísticas beneficiosas y habilidades tienen progreso ilimitado.")
    return texto


def abrir(p):
    if PE.activa(p):
        return PE.sistema(p).menu()
    app, jugador, cuerpo, modo = p.app, p.j, C.cuerpo(p)["id"], E.en_espiritu(p)

    def valido():
        return _vivo(p, jugador, cuerpo, modo, menu)

    def confirmar():
        if not valido() or not E.en_espiritu(p):
            return
        def aceptar():
            if not _vivo(p, jugador, cuerpo, modo, confirmacion):
                return
            if p.sis.espiritu.reencarnar():
                _cerrar_hasta_partida(p)
        confirmacion = Menu(app, tr("¿Reencarnar en un nuevo cuerpo adulto?"), [
            Opcion(tr("Sí, reencarnar"), aceptar, ayuda=tr("Conservas este mundo, tu dinero, pertenencias y recuerdos. Recibes un cuerpo de dieciocho años y el progreso de reencarnación.")),
            Opcion(tr("No, seguir como espíritu"), lambda: app.cerrar(confirmacion))], espiritu=True)
        app.abrir(confirmacion)

    def volver():
        if not valido() or E.en_espiritu(p):
            return
        if E.datos(p).get("fin_1929"):
            p.sis.espiritu.entrar()
        elif p.truco_vale_aqui("volver_espiritu"):
            p.truco_hacer("volver_espiritu")
        else:
            app.decir(tr("Termina la historia de 1929 para volver a ser espíritu sin trucos."), True)

    def poderes():
        if not valido() or not p.truco_vale_aqui("espiritu_poderes"):
            return
        p.truco_alternar("espiritu_poderes")
        menu.refrescar(False)

    def opciones():
        lista = [Opcion(lambda: resumen(p), ayuda=tr("El alma conserva sus recuerdos aunque cambie el cuerpo."))]
        if E.en_espiritu(p) or p.sis.posesion.autorizada():
            lista.append(p.sis.posesion.opcion_entrada(valido))
        if E.en_espiritu(p):
            lista.append(Opcion(tr("Reencarnar"), confirmar, ayuda=tr("Vuelve a vivir como adulto en el mundo actual.")))
        elif E.local(p) and C.edad(p) >= 18:
            if E.datos(p).get("fin_1929") or p.truco_vale_aqui("volver_espiritu"):
                lista.append(Opcion(tr("Volver a ser espíritu"), volver,
                    ayuda=tr("Deja tu cuerpo y continúa en este mundo como espíritu. Requiere completar 1929 o tener permiso para usar este truco.")))
            else:
                lista.append(Opcion(tr("Termina la historia de 1929 para volver a ser espíritu sin trucos."),
                    ayuda=tr("Este acceso se desbloquea al completar un desenlace de 1929. Los trucos permiten volver a ser espíritu antes.")))
        if not E.forma(p).get("poderes") and p.truco_vale_aqui("espiritu_poderes"):
            lista.append(Opcion(lambda: tr("Poderes del espíritu: {estado}").format(
                estado=tr("activados") if p.truco("espiritu_poderes") else tr("desactivados")),
                poderes, ayuda=tr("Sin poderes, solo observas y viajas. Con este truco puedes actuar sobre el mundo.")))
        if E.local(p):
            lista.extend(menus_ultratumba.opciones(p, valido))
        lista.append(familia_origen.opcion_arbol(p, valido))
        lista.extend(memorias_vidas.opciones(p, valido))
        return lista
    menu = Menu(app, tr("Espíritu y reencarnación"), opciones, espiritu=True)
    app.abrir(menu)
    return menu


def movil_observador(p):
    """No construye las aplicaciones físicas del teléfono mientras solo observas."""
    app, jugador, cuerpo, modo = p.app, p.j, C.cuerpo(p)["id"], E.en_espiritu(p)

    def hacer(funcion):
        def ejecutar():
            if _vivo(p, jugador, cuerpo, modo, menu) and E.observador(p):
                return funcion()
        return ejecutar

    menu = Menu(app, tr("Móvil del espíritu"), [
        Opcion(tr("Espíritu y reencarnación"), hacer(lambda: abrir(p)),
            ayuda=tr("Consulta tu forma, tus recuerdos y las opciones para volver a vivir en un cuerpo adulto.")),
        Opcion(tr("Observar el lugar"), hacer(lambda: p.sis.espiritu_acciones.inspeccionar()),
            ayuda=tr("Escucha el lugar cercano y, si es un edificio, puedes entrar para observar su interior.")),
        Opcion(tr("Viajar como espíritu"), hacer(lambda: p.sis.espiritu_acciones.menu_viaje()),
            ayuda=tr("Elige otra zona disponible de esta época y viaja allí sin vehículo.")),
        Opcion(tr("Dónde estoy"), hacer(lambda: p.describir_aqui()),
            ayuda=tr("Escucha tu posición y lo que hay a tu alrededor sin cambiar de lugar.")),
        Opcion(tr("Objetivo actual"), hacer(lambda: app.decir(p.objetivo_txt(), True)),
            ayuda=tr("Escucha la información de la persona, el vehículo u otro objetivo que tengas seleccionado.")),
        familia_origen.opcion_arbol(p, lambda: _vivo(p, jugador, cuerpo, modo, menu) and E.observador(p)),
        menus_civicos.opcion(p),
        *p.sis.emisoras_locales.opciones_movil(),
    ], espiritu=True)
    app.abrir(menu)
    return menu
