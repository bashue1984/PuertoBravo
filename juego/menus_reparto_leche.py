"""Menús de reparto presenciales, con una autorización distinta por acción."""
from . import ciclo_vida as C, envases_leche as EL, energia_vehiculos as EV
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def _texto(r):
    motivo = r.get("motivo")
    if motivo == "aceptado":
        return tr("Compras la carga por {precio}. Al terminar cobrarás {salario}.").format(
            precio=euros(r["precio"]), salario=euros(r["salario"]))
    if motivo == "entregado":
        return tr("Leche entregada. El hogar paga {precio}.").format(precio=euros(r["precio"]))
    if motivo == "cobrado":
        return tr("Ronda terminada: cobras {salario}.").format(salario=euros(r["salario"]))
    if motivo == "envases_recogidos":
        return tr("Recoges {cantidad} botellas vacías. Su fianza solo se cobra al devolver cada serie una vez.").format(cantidad=r["cantidad"])
    if motivo == "envases_devueltos":
        return tr("Devuelves {cantidad} botellas y recuperas {precio}.").format(cantidad=r["cantidad"], precio=euros(r["precio"]))
    return {
        "npc": tr("Has cambiado la opción de reparto de los NPC. Una ronda que ya está en marcha termina normalmente."),
        "recarga": tr("Recarga consultada. Se necesita un vehículo eléctrico libre junto al depósito, batería pendiente y dinero suficiente."),
        "contabilidad": tr("No se ha confirmado el reparto. Conservas el dinero y la mercancía; vuelve a intentarlo."),
        "contexto": tr("Esta acción de reparto ya no corresponde a tu situación actual."),
        "ocupado": tr("No puedes aceptar otra ronda hoy o mientras tienes un trabajo, misión o búsqueda pendiente."),
        "precio": tr("El precio o el salario ha cambiado. Revisa el reparto antes de aceptar."),
        "deposito": tr("El depósito no tiene leche o fondos suficientes para otra ronda."),
        "clientes": tr("Un hogar no dispone del dinero necesario para este pedido."),
        "dinero": tr("No llevas dinero suficiente para comprar la carga."),
        "capacidad": tr("No puedes cargar toda la leche. Libera espacio en el inventario."),
        "carga": tr("No llevas suficiente leche sin caducar para este hogar."),
        "pedido": tr("No hay un pedido pendiente aquí o todavía faltan entregas."),
        "cancelado": tr("Reparto cancelado. Conservas la leche comprada, sin cobrar el salario."),
        "gps": tr("El GPS indica la siguiente entrega o el regreso al depósito."),
    }.get(motivo, "")


def menu(p, l):
    if not p.sis.reparto_leche.preparar(l):
        return None
    m = MenuReparto(p, l)
    p.app.abrir(m)
    return m


def opciones_lugar(p, l, refrescar=None, padre=None):
    """El menú nativo suministra su instancia como padre para rechazar callbacks antiguos."""
    s = p.sis.reparto_leche
    c = s.configuracion()
    if (c is None or l.id not in [c["deposito"]] + [x["lugar"] for x in c["clientes"]]
            or not s.preparar(l)):
        return []
    jugador, mundo, vehiculo = p.j, p.mundo, p.j.veh
    cuerpo = (getattr(jugador, "ciclo_vida", {}) or {}).get("jugador", {}).get("id")
    generacion = jugador.stats.get("generacion", 0)
    usado = False

    def abrir():
        nonlocal usado
        if (usado or padre is None or not p.app.pila or p.app.pila[-1] is not padre
                or opcion not in padre.opciones or p.j.veh is not vehiculo
                or p.j is not jugador or p.mundo is not mundo or p.j.stats.get("generacion", 0) != generacion
                or (getattr(p.j, "ciclo_vida", {}) or {}).get("jugador", {}).get("id") != cuerpo):
            return
        usado = True
        menu(p, l)

    opcion = Opcion(tr("Reparto de leche"), abrir, ayuda=tr(c["ayuda"]))
    return [opcion]


class MenuReparto(Menu):
    def __init__(self, p, l):
        self.p, self.l, self.s = p, l, p.sis.reparto_leche
        self.jugador, self.cuerpo, self.mundo = p.j, C.cuerpo(p)["id"], p.mundo
        self.vehiculo = p.j.veh
        self.datos = p.j.reparto_leche.datos
        self.generacion_personaje = p.j.stats.get("generacion", 0)
        self.generacion = 0
        super().__init__(p.app, tr("Reparto de leche"), self.opciones_reparto)

    def aqui(self):
        return (self.p.sis.reparto_leche is self.s
                and self.vehiculo is self.p.j.veh
                and self.datos is self.p.j.reparto_leche.datos
                and self.generacion_personaje == self.p.j.stats.get("generacion", 0)
                and self.s.aqui(self.l, jugador=self.jugador, cuerpo=self.cuerpo, mundo=self.mundo))

    def vigente(self, generacion=None):
        return (self.aqui() and bool(self.app.pila) and self.app.pila[-1] is self
                and (generacion is None or generacion == self.generacion))

    def refrescar(self, hablar=True):
        self.generacion += 1
        super().refrescar(hablar)

    def al_entrar(self):
        if not self.aqui():
            if self.app.pila and self.app.pila[-1] is self:
                self.app.cerrar(self)
            return
        super().al_entrar()

    def _volver(self):
        # Aunque el vehículo se haya movido y la compra haya caducado,
        # el jugador siempre puede cerrar el menú que tiene delante.
        if self.app.pila and self.app.pila[-1] is self:
            super()._volver()

    def accion(self, funcion):
        generacion, usado = self.generacion, False

        def hacer():
            nonlocal usado
            if usado or not self.vigente(generacion):
                return
            usado = True
            permiso = lambda: self.vigente(generacion)
            solicitud = self.s.solicitud(self.l, permiso)
            r = funcion(self.l, solicitud)
            if self.vigente(generacion):
                self.refrescar(False)
                self.app.decir(_texto(r), True)
        return hacer

    def opciones_reparto(self):
        c, b = self.s.configuracion(), self.s.resumen()
        if c is None or not b or not self.aqui():
            return []
        t = b.get("contrato")
        opciones = []
        if t and t.get("estado") == "activo":
            if self.l.id == c["deposito"] and len(t["entregados"]) == 4:
                opciones.append(Opcion(tr("Cobrar salario: {salario}").format(salario=euros(t["reserva"])),
                    self.accion(self.s.cobrar), ayuda=tr("Cobra una sola vez el salario reservado y completa el servicio laboral.")))
            elif self.l.id in [x["lugar"] for x in t["clientes"]] and self.l.id not in t["entregados"]:
                opciones.append(Opcion(tr("Entregar la leche de este hogar"), self.accion(self.s.entregar),
                    ayuda=tr("Entrega la cantidad pedida de leche sin caducar. El hogar recibe los lotes y paga con su saldo real.")))
            opciones.append(Opcion(tr("Marcar siguiente destino en el GPS"), self.accion(self.s.marcar_destino),
                ayuda=tr("Indica el siguiente hogar pendiente. Tras las cuatro entregas, indica el depósito.")))
            opciones.append(Opcion(tr("Cancelar el reparto"), self.accion(self.s.cancelar),
                ayuda=tr("No cobras el salario ni completas el trabajo. La leche que has pagado sigue siendo tuya. No podrás aceptar otra ronda en este mismo día.")))
        elif self.l.id == c["deposito"]:
            precio = self.p.precio_producto(self.l, self.p.producto(c["producto"]))
            total = precio * sum(x["cantidad"] for x in c["clientes"])
            salario = int(c["salario"] * self.p.mult_trabajo("leche"))
            opciones.append(Opcion(tr("Aceptar cuatro entregas: carga {precio}, salario {salario}").format(
                precio=euros(total), salario=euros(salario)), self.accion(
                    lambda l, solicitud: self.s.aceptar(l, solicitud)
                    if solicitud and solicitud.precio == precio and solicitud.salario == salario
                    and solicitud.precio * solicitud.cantidad == total
                    else dict(ok=False, motivo="precio")), ayuda=tr(c["ayuda"])))
        if EL.disponibles(self.s, self.l.id):
            opciones.append(Opcion(tr("Recoger las botellas vacías de este hogar"),
                self.accion(self.s.recoger_envases),
                ayuda=tr("Recoges botellas realmente consumidas. Ocupan la mochila y conservan una fianza respaldada por su serie.")))
        if self.l.id == c["deposito"]:
            opciones.append(Opcion(tr("Devolver botellas y cobrar sus fianzas"), self.accion(self.s.devolver_envases),
                ayuda=tr("Solo se pagan las series emitidas y todavía pendientes. Las copias y botellas sin fianza no producen dinero.")))
            if EV.cercano(self.p, self.l) is not None:
                opciones.append(Opcion(tr("Recargar el vehículo eléctrico aparcado"),
                    self.accion(self.s.cargar_electrico),
                    ayuda=tr("Pagas la electricidad y pasa el tiempo necesario. Una recarga interrumpida conserva el crédito sin gastar en ese vehículo.")))
            habilitado = b.get("reparto_npc", {}).get("habilitado", True)
            opciones.append(Opcion(tr("Rondas de NPC en vida realista: {estado}").format(estado=tr("sí") if habilitado else tr("no")),
                self.accion(self.s.alternar_npc),
                ayuda=tr("Repartidores y repartidoras conducen rutas reales con stock, fondos y batería limitados. No entregan a distancia ni reciben salarios repetidos.")))
        if not opciones:
            opciones.append(Opcion(tr("No hay entregas pendientes en este lugar"),
                ayuda=tr("Acude al Mercado Central para consultar las rondas de leche.")))
        opciones.append(Opcion(tr("Volver"), self._volver, ayuda=tr("Vuelve atrás. También sirve Escape.")))
        return opciones
