"""Intercambios presenciales: cada confirmación pertenece al menú y cuerpo actuales."""
from . import navegacion_interiores as N, muebles_portatiles as MP
from .i18n import tr
from .formato import euros
from .menus import Menu, Opcion
from .trapero import es_suyo, ficha


def menu_lugar(p, l):
    if not p.sis.trapero.preparar(l):
        return None
    m = MenuTrapero(p, l)
    if not m.aqui():
        return None
    p.app.abrir(m)
    return m


class MenuTrapero(Menu):
    def __init__(self, p, l, direccion=None, oferta=None):
        self.p, self.l, self.s = p, l, p.sis.trapero
        self.jugador, self.cuerpo, self.ciclo = p.j, N.cuerpo_actual(p), p.j.ciclo
        self.vida = p.j.stats.get("generacion", 0)
        self.origen, self.vehiculo = p.mundo, p.j.veh
        self.direccion, self.oferta, self.cantidad = direccion, oferta, 1
        self.generacion, self.ocupado = 0, False
        super().__init__(p.app, lambda: tr("{nombre}. Llevas {dinero}.").format(
            nombre=l.nombre, dinero=euros(p.j.dinero)), self.filas)

    def aqui(self):
        return (self.p.sis.trapero is self.s and self.p.j.ciclo == self.ciclo
                and self.p.j.stats.get("generacion", 0) == self.vida
                and N.presente(self.p, self.l, jugador=self.jugador, cuerpo=self.cuerpo,
                               origen=self.origen, vehiculo=self.vehiculo)
                and self.s.preparar(self.l))

    def vigente(self, generacion=None):
        return (bool(self.app.pila) and self.app.pila[-1] is self and self.aqui()
                and (generacion is None or generacion == self.generacion))

    def accion(self, hacer):
        generacion = self.generacion

        def ejecutar():
            if not self.ocupado and self.vigente(generacion):
                return hacer()
        ejecutar._trapero_guardada = True
        return ejecutar

    def refrescar(self, hablar=True):
        self.generacion += 1
        super().refrescar(False)
        for o in self.opciones:
            if o.accion and o.accion != self._volver and (hasattr(o, "_trapero_original")
                    or not getattr(o.accion, "_trapero_guardada", False)):
                hacer = getattr(o, "_trapero_original", o.accion)
                o._trapero_original = hacer
                o.accion = self.accion(hacer)
        self._opciones_base = tuple(self.opciones)
        if hablar:
            self.leer()

    def al_entrar(self):
        if not self.aqui():
            if self.app.pila and self.app.pila[-1] is self:
                self.app.cerrar(self)
            return
        super().al_entrar()

    def _volver(self):
        if self.app.pila and self.app.pila[-1] is self:
            super()._volver()

    def abrir(self, direccion, oferta=None):
        self.app.abrir(MenuTrapero(self.p, self.l, direccion, oferta))

    def cambiar(self, delta, maximo, generacion):
        if self.vigente(generacion):
            self.cantidad = max(1, min(maximo, self.cantidad + delta))
            self.refrescar(False)

    def filas(self):
        if not self.aqui():
            return []
        cuentas = self.s.cuentas(self.l)
        if cuentas is None:
            return [Opcion(tr("La trapería no está disponible."),
                           ayuda=tr("No se puede verificar su caja y no se mueve dinero ni inventario."))]
        if self.direccion is None:
            f = ficha(self.p, self.l)
            return [Opcion(tr("Caja: {dinero}. Existencias: {cantidad} de {capacidad}.").format(
                dinero=euros(cuentas["efectivo"]), cantidad=cuentas["unidades"], capacidad=cuentas["capacidad"]),
                ayuda=tr("La caja y el almacén son finitos; el calendario no los repone.")),
                Opcion(tr("Vender lo que llevo"), self.accion(lambda: self.abrir("vender")), ayuda=tr(f["ayuda"])),
                Opcion(tr("Comprar y recuperar objetos"), self.accion(lambda: self.abrir("comprar")),
                    ayuda=tr("Compras existencias reales del trapero, incluidos los objetos que le vendiste. Conservan su procedencia y ocupan su espacio normal."))]
        if self.oferta is not None:
            return self.confirmacion()
        ops = []
        for o in self.s.ofertas(self.l, self.direccion):
            procedencia = tr("robado") if o["robado"] else tr("sin marca de robo")
            if MP.es_mueble(o.get("objeto")):
                procedencia += tr("; estado {porcentaje} por ciento").format(porcentaje=int(MP.condicion(o["objeto"])))
            ops.append(Opcion(tr("{nombre}: {precio} por unidad; {cantidad} disponibles; {procedencia}.").format(
                nombre=tr(o["nombre"]), precio=euros(o["precio"]), cantidad=o["disponibles"], procedencia=procedencia),
                self.accion(lambda o=o: self.abrir(self.direccion, o)),
                ayuda=tr("Consulta este objeto o componente antes de confirmar. Aún no se transfiere nada.")))
        return ops or [Opcion(tr("No hay objetos disponibles para este intercambio."),
                               ayuda=tr("Solo se aceptan los objetos portátiles indicados y los componentes reales de vehículos. No se compran muebles instalados."))]

    def confirmacion(self):
        o = self.s._oferta_actual(self.l, self.oferta)
        if o is None:
            return [Opcion(tr("Ese objeto ya no está disponible para este intercambio."),
                           ayuda=tr("Vuelve a la lista para consultar las existencias actuales."))]
        # Regenerar el menú muestra la tasación nueva y requiere otra confirmación.
        self.oferta = o
        maximo = min(20, o["disponibles"])
        self.cantidad = max(1, min(maximo, self.cantidad))
        cantidad, generacion, token = self.cantidad, self.generacion, None
        permiso = lambda: self.vigente(generacion)
        ops = []
        if o["tipo"] == "componentes":
            ops.append(Opcion(tr("Cantidad: {cantidad}").format(cantidad=cantidad),
                ajuste=lambda d: self.cambiar(d, maximo, generacion),
                ayuda=tr("Izquierda y derecha cambian las unidades, entre una y {maximo}. Todavía no compras ni pagas.").format(maximo=maximo)))

        def confirmar():
            nonlocal token
            if token is None:
                token = self.s.solicitud(self.l, o, cantidad, permiso)
            self.ocupado = True
            try:
                r = self.s.transferir(self.l, token)
                if self.vigente(generacion):
                    self.refrescar(False)
                    self.app.decir(r["texto"], True)
                return r
            finally:
                self.ocupado = False

        reparacion = self.s.reparacion(self.l, o)
        if reparacion is not None:
            def reparar():
                solicitud = self.s.solicitud(self.l, o, 1, permiso)
                r = self.s.reparar(self.l, solicitud)
                if self.vigente(generacion):
                    self.refrescar(False)
                    self.app.decir(r["texto"], True)
                return r
            ops.append(Opcion(tr("Reparar: {precio}, {piezas} componentes").format(
                precio=euros(reparacion["precio"]), piezas=reparacion["componentes"]),
                self.accion(reparar), ayuda=tr("Repara este mueble portátil. Consume materiales y dinero reales; conserva su procedencia y lleva tiempo.")))
        verbo = tr("Vender") if self.direccion == "vender" else tr("Comprar")
        ops.append(Opcion(tr("{accion} {cantidad} de {nombre}: {precio}").format(
            accion=verbo, cantidad=cantidad, nombre=tr(o["nombre"]), precio=euros(o["precio"] * cantidad)),
            self.accion(confirmar),
            ayuda=tr("Confirma una sola transferencia al precio mostrado. Si cambia la tasación, debes revisarla de nuevo. Vender objetos robados conserva las consecuencias del mercado negro.")))
        return ops
