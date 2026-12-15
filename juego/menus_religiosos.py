"""Gestión voluntaria de la biblioteca en Opciones y en el menú de comunidades."""
from . import actualizador as A, biblioteca_religiosa as B
from .i18n import tr
from .menus import Menu, Opcion


def opcion(app):
    return Opcion(tr("Componentes religiosos"), lambda: abrir(app),
                  ayuda=tr("Instala o desinstala El Testamento de la Verdad. No forma parte de la descarga automática."))


def abrir(app):
    from .menus_actualizar import Tarea, _abrir

    def ejecutar(confirmacion, quitar):
        if not app.pila or app.pila[-1] is not confirmacion:
            return
        app.cerrar(confirmacion)
        if (not app.pila or app.pila[-1] is not menu or getattr(app, "act_tarea", None)
                or getattr(app, "tareas_fondo", []) or any(isinstance(p, Tarea) for p in app.pila)):
            app.decir(tr("Espera a que finalice la otra descarga."), True)
            return

        def trabajo(tarea):
            return B.quitar(tarea) if quitar else B.instalar(tarea, abrir=_abrir(app))

        def fin(resultado, error):
            if resultado == "instalada":
                frase = tr("Colección instalada. El sitio vuelve a estar disponible en Puerto Bravo. Ábrelo en Comunidades, creencias y política.")
            elif resultado == "ausente":
                frase = tr("Colección desinstalada. En Puerto Bravo, el sitio ha cerrado porque su responsable no encontró a nadie que lo alojara. Puedes reinstalarlo cuando quieras.")
            elif isinstance(error, A.Cancelado):
                frase = tr("Cancelado.")
            elif isinstance(error, B.Conservada):
                frase = tr("La colección contiene cambios o no coincide con el paquete. Se conserva sin modificar.")
            elif isinstance(error, A.ErrorActualizacion):
                frase = str(error)
            else:
                frase = tr("No se pudo completar la operación. Revisa el espacio, los archivos y los permisos.")
            if app.pila and app.pila[-1] is menu:
                menu.refrescar(False)
            app.decir(frase, True)

        tarea = Tarea(app, tr("Verificando la colección para desinstalarla") if quitar else
                      tr("Instalando El Testamento de la Verdad"), trabajo, fin)
        tarea.cancelacion_segura = True
        app.abrir(tarea)

    def confirmar(quitar):
        if not app.pila or app.pila[-1] is not menu:
            return
        pregunta = tr("¿Desinstalar la colección? Se conservarán las bibliotecas personales.") if quitar else tr(
            "¿Instalar la colección? Si el archivo no está junto al juego, se descargará de GitHub. Reserva {gb} GB libres.")
        if not quitar:
            pregunta = pregunta.format(gb=4)
        confirmar_menu = Menu(app, pregunta, [
            Opcion(tr("Ahora no"), lambda: app.cerrar(confirmar_menu),
                   ayuda=tr("Vuelve sin cambiar la colección ni descargar nada.")),
            Opcion(tr("Desinstalar") if quitar else tr("Instalar"), lambda: ejecutar(confirmar_menu, quitar),
                   ayuda=tr("Comprueba los archivos antes de retirarlos. La lectura sigue contando en tu partida.")
                   if quitar else tr("Instala el ZIP local o descarga una copia verificada. Escape cancela la operación."))])
        app.abrir(confirmar_menu)

    def opciones():
        estado = B.estado()
        if estado == "protegida":
            frase = tr("La carpeta del componente contiene otros archivos. No se modificará.")
            return [Opcion(frase, lambda: app.decir(frase, True),
                           ayuda=tr("La carpeta se conserva tal como está. Escape vuelve al menú anterior."))]
        quitar = estado == "instalada"
        texto = tr("Desinstalar El Testamento de la Verdad") if quitar else tr(
            "Instalar El Testamento de la Verdad. {mb} MB").format(mb=(B.TAMANO + 999999) // 1000000)
        return [Opcion(texto, lambda: confirmar(quitar),
                       ayuda=tr("Se comprueban los originales antes de desinstalar. Si has añadido o cambiado algo, se conserva toda la carpeta.")
                       if quitar else tr("La descarga incluye los documentos y las grabaciones originales. Puedes usar el ZIP del componente sin conexión."))]

    menu = Menu(app, tr("Componentes religiosos"), opciones)
    app.abrir(menu)
    return menu
