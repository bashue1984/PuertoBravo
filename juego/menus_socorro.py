"""Un único menú para responder o delegar, sin interrumpir al abrir una llamada."""
from . import socorro_aurora as A, socorro_vial as V
from .i18n import tr
from .menus import Menu, Opcion


def opciones_movil(s):
    op = Opcion(tr("Ayuda vecinal"), lambda: abrir(s),
                ayuda=tr("Lee los avisos de tráfico y las rectificaciones. Responde a la Aurora, resuelve un roce o ayuda con un reparto. Escape para volver."))
    op.grupo_movil = "gente"
    return [op]


def abrir(s):
    p = s.p
    j, mapa = p.j, p.mundo
    if not s.opciones_movil():
        return

    def ejecutar(accion):
        if (p.j is not j or p.mundo is not mapa or not p.app.pila or p.app.pila[-1] is not pantalla
                or not s.opciones_movil()):
            return
        texto = accion()
        pantalla.refrescar(hablar=False)
        p.decir(texto or tr("Esta opción ya no está disponible."), True)

    def alternar(k):
        d = s.datos(True)
        d[k] = not d.get(k, True)
        if not d[k] and k == "activo":
            s.limpiar()
        return tr("Activado.") if d[k] else tr("Desactivado.")

    def opciones():
        ops = []
        def item(nombre, accion, ayuda):
            ops.append(Opcion(nombre, lambda: ejecutar(accion), ayuda=ayuda))

        def fila(texto):
            ops.append(Opcion(texto, lambda: p.decir(texto, True),
                              ayuda=tr("Pulsa Intro para volver a escuchar este aviso.")))

        ayudas = tr("La ayuda es local. Pausarla conserva los encargos y los favores. Puedes silenciar los avisos y seguir leyéndolos aquí.")
        if not s.activo():
            item(tr("Activar la ayuda vecinal"), lambda: alternar("activo"), ayudas)
            return ops
        d = s.estado()
        f = A.llamada(s)
        if f:
            fila(A.nombre(s, f))
            ayuda = tr("Solo el traslado gasta el favor. El vehículo viaja contigo. No se cobra dinero ni se consume tiempo.")
            for k, titulo in [
                    ("taller", tr("Remolque al taller")),
                    ("hospital", tr("Traslado al hospital")),
                    ("gps", tr("Indicaciones al taller")),
                    ("esperar", tr("Pedir que espere")),
                    ("rechazar", tr("Rechazar sin perder confianza"))]:
                if k != "esperar" or not f.get("espera"):
                    item(titulo, lambda k=k: A.responder(s, f, k), ayuda)
        r = d.get("roce")
        if r and s.calle():
            fila(tr("Roce con {nombre}.").format(nombre=r["nombre"]))
            ayuda = tr("Habla mientras siga cerca. Ningún acuerdo borra infracciones ni lesiones.")
            for k, titulo in [
                    ("disculpa", tr("Pedir disculpas por el roce")),
                    ("salud", tr("Preguntar si se ha hecho daño")),
                    ("pagar", tr("Ofrecer {n} euros para reparaciones").format(n=r["importe"])),
                    ("irse", tr("Seguir mi camino"))]:
                item(titulo, lambda k=k: V.resolver(s, r, k), ayuda)
        cola = d.get("cola")
        if cola and cola["animal"] and s.calle():
            item(tr("Llamar al granjero"), lambda: V.despejar(s, cola),
                 tr("A menos de treinta metros, pide que calme al animal que bloquea el paso."))
        pedido = d.get("encargo")
        if pedido:
            fila(tr("Reparto de {nombre}. Paquetes pendientes, {n}.").format(
                nombre=pedido["nombre"], n=3-pedido["hechos"]))
            ayuda = tr("Recoge los paquetes a dieciocho metros o menos del vehículo y entrega cada uno en el destino. El relevo solo recoge lo pendiente.")
            if pedido["fase"] == "oferta":
                fila(tr("Vehículo a {n} metros al {rumbo}.").format(**V.ubicacion(p, pedido)))
                if s.calle():
                    item(tr("Aceptar el reparto vecinal"), lambda: V.prestar(s, pedido, "aceptar"), ayuda)
            if pedido["fase"] == "reparto" and s.calle():
                item(tr("GPS al destino del reparto"), lambda: V.prestar(s, pedido, "gps"), ayuda)
                item(tr("Entregar un paquete"), lambda: V.prestar(s, pedido, "entregar"), ayuda)
            if pedido["fase"] != "relevo":
                item(tr("Pedir un relevo"), lambda: V.prestar(s, pedido, "relevo"), ayuda)
            else:
                fila(tr("Ya se ha pedido ayuda."))
        senal = d.get("senal")
        ayuda = tr("Sigue tres pulsos direccionales, escucha las indicaciones o deja la búsqueda en manos de un explorador. El reloj no avanza de golpe.")
        if senal:
            l = p.lugares.get(senal["destino"])
            if senal["fase"] == "seguir" and l:
                fila(A.direccion(p, l))
            if senal["fase"] == "explorar":
                fila(tr("Explorador en camino."))
            if senal.get("origen") and s.calle():
                item(tr("Regresar al punto de partida"), lambda: A.terminar(s, senal, True), ayuda)
            item(tr("Cerrar la búsqueda aquí"), lambda: A.terminar(s, senal), ayuda)
        elif s.calle():
            l = A.objetivo(s)
            if l:
                for k, titulo in [
                        ("texto", tr("Dirección de la señal de la Aurora")),
                        ("seguir", tr("Seguir la señal de la Aurora")),
                        ("explorar", tr("Enviar un explorador"))]:
                    item(titulo, lambda k=k: A.buscar(s, l, k), ayuda)
        for parte in reversed(d.get("partes", [])):
            fila(s.leer(parte))
        titulo = tr("Silenciar avisos vecinales") if s.datos().get("voz", True) else tr("Oír avisos vecinales")
        item(titulo, lambda: alternar("voz"), ayudas)
        item(tr("Pausar la ayuda vecinal"), lambda: alternar("activo"), ayudas)
        return ops

    pantalla = Menu(p.app, tr("Ayuda vecinal"), opciones)
    p.app.abrir(pantalla)
