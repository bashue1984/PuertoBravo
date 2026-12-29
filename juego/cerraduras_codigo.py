"""Teclados de visita para puertas de la ciudad y compuertas de Meridiano."""
from . import cerraduras, ciclo_vida as C, espiritu_estado as E, pacifismo, programa_llaves as programa
from .i18n import tr
from .menus import EntradaTexto, Menu, Opcion


def habilitado(p, codigo):
    """La puerta admite visitas cuando tiene un código de juego válido."""
    return (p.cfg["llaves_electronicas"] and isinstance(codigo, str) and len(codigo) == 4
            and codigo.isascii() and codigo.isdigit())


def abrir(p, nombre, codigo, vigente, abrir):
    """La escena valida la puerta y realiza el paso una sola vez al recuperar el foco."""
    app, j, mapa = p.app, p.j, p.mundo
    if not app.pila or not habilitado(p, codigo) or not programa.disponible(p) or not vigente():
        return None
    padre, cuerpo = app.pila[-1], C.cuerpo(p)
    turno, usado = 0, False
    pista = tr("Código de visita: {cifras}.").format(cifras=" ".join(codigo))

    def presente():
        return (p.j is j and p.mundo is mapa and programa.disponible(p)
                and C.cuerpo(p) is cuerpo and vigente())

    def activo(n):
        return (not usado and turno == n and len(app.pila) >= 2 and app.pila[-1] is menu
                and app.pila[-2] is padre and presente())

    def permitir(via):
        if via == "ganzua":
            return not pacifismo.activo(p) and j.objetos.get("ganzua", 0) > 0
        return via == "codigo" or programa.instalado(p)

    def cruzar(n, via):
        nonlocal usado
        if not activo(n) or not permitir(via):
            return
        usado = True
        app.cerrar(menu)
        if not app.pila or app.pila[-1] is not padre or not presente() or not permitir(via):
            return
        if via == "ganzua" and not cerraduras.gastar(p, True):
            return
        p.son("ganzua" if via == "ganzua" else "menu_ok", cat="interfaz")
        abrir()

    def escribir(n):
        if not activo(n):
            return
        atendida = False

        def aceptar(texto):
            nonlocal atendida
            # Al cerrar EntradaTexto se refresca el menú una sola vez.
            if atendida or not entrada.aceptado or texto != entrada.texto or not activo(n + 1):
                return
            atendida = True
            if texto != codigo:
                p.son("error", cat="interfaz")
                return p.decir(tr("Código incorrecto. Pulsa F1 para oír las cuatro cifras."), True)
            cruzar(n + 1, "codigo")

        entrada = EntradaTexto(app, tr("Código de visita"), aceptar, maximo=4, ayuda=pista)
        app.abrir(entrada)

    def filas():
        nonlocal turno
        turno += 1
        n = turno
        opciones = [Opcion(tr("Introducir el código"), lambda: escribir(n), ayuda=pista)]
        if permitir("ganzua"):
            opciones.append(Opcion(tr("Usar una ganzúa"), lambda: cruzar(n, "ganzua"),
                                   ayuda=tr("Abre la puerta y gasta una ganzúa de tu inventario.")))
        if programa.instalado(p):
            opciones.append(Opcion(tr("Usar el programa de llaves"), lambda: cruzar(n, "programa"),
                                   ayuda=tr("Abre la puerta sin gastar una ganzúa ni volver a instalar el programa.")))
        else:
            def actualizar(texto):
                if activo(n):
                    menu.refrescar(False)
                    p.decir(texto, True)

            instalar = programa.opcion(p, lambda: activo(n), actualizar)
            if instalar:
                opciones.append(instalar)
        return opciones

    menu = Menu(app, nombre, filas, intro=tr("Puerta con teclado. Pulsa F1 en la primera opción para oír el código de visita."))
    app.abrir(menu)
    return menu


def terminal(p, l, vigente):
    """Punto de servicio dentro de un centro de datos."""
    app, cuerpo = p.app, C.cuerpo(p)
    d = E.datos(p).get("meridiano")

    def disponible():
        return (programa.disponible(p) and p.cfg["epoca_orbita"] and p.cfg["tecnologia_orbital"]
                and C.cuerpo(p) is cuerpo and E.datos(p).get("meridiano") is d and vigente())

    if not disponible():
        return p.decir(l.desc, True)

    def filas():
        def recargar():
            if app.pila and app.pila[-1] is menu and opcion in menu.opciones and disponible():
                p.decir(programa.recargar(p), True)

        opcion = Opcion(tr("Recargar el traje de Meridiano"), recargar,
                        ayuda=tr("Repara el traje y recupera toda la energía gratis."))
        return [opcion] if disponible() else []

    menu = Menu(app, l.nombre, filas, intro=l.desc)
    app.abrir(menu)
