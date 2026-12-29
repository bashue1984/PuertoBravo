"""Menús presenciales para comer y llevar productos de comercios históricos."""
import copy

from .i18n import tr
from . import negocio_legalidad as NL
from . import menus_operacion_negocio as MON
from .formato import euros
from .cesta_compras import CestaCompras, repartir
from .ciclo_vida import ANIO
from .menus import Menu, Opcion
from . import navegacion_interiores as N


def es_suyo(p, l):
    return l is not None and any(isinstance(s, dict) and s.get("lugar") == l.id
                                for s in p.datos.get("comercios_historicos", []))


def menu_lugar(p, l):
    if not p.sis.comercio_local.preparar(l):
        return None
    m = MenuComercio(p, l)
    if not m.aqui():
        return None
    p.app.abrir(m)
    return m


def _demora(servicio, modo):
    estilo = servicio.get("estilo", "mostrador")
    minutos = servicio.get("minutos", 0)
    if estilo not in ("mostrador", "mesa", "automat") or not isinstance(minutos, int) or isinstance(minutos, bool):
        return None
    if estilo in ("mostrador", "automat"):
        return 0 if minutos == 0 else None
    if not 1 <= minutos <= 60:
        return None
    return minutos if modo == "comer" else 0


def _modo(modo):
    return tr("Comer aquí") if modo == "comer" else tr("Comprar para llevar")


def _ayuda_modo(modo, minutos=0):
    if minutos:
        return tr("Te sientas y esperas {minutos} minutos del mundo. Solo pagas y consumes una unidad si el servicio termina y sigues aquí. El reloj detenido o una interrupción cancelan el pedido sin cobrar.").format(minutos=minutos)
    if modo == "comer":
        return tr("Pides una unidad y la consumes al momento. Se cobra una vez y no se guarda comida en el inventario.")
    return tr("Eliges la cantidad y pagas una vez. La compra queda en tu inventario, ocupa su capacidad normal y conserva su caducidad; no comes al comprar.")


class _MenuComercio(Menu):
    def __init__(self, p, l, titulo, opciones):
        self.p, self.l, self.s = p, l, p.sis.comercio_local
        self.jugador, self.cuerpo = p.j, N.cuerpo_actual(p)
        self.origen, self.vehiculo = p.mundo, p.j.veh
        self.edificio = N.edificio(p, l)
        self.generacion, self.ocupado = 0, False
        super().__init__(p.app, titulo, opciones)

    def aqui(self):
        cuerpo = getattr(self.p.j, "ciclo_vida", {}).get("jugador", {})
        return (self.p.sis.comercio_local is self.s
                and N.presente(self.p, self.l, jugador=self.jugador, cuerpo=self.cuerpo,
                               origen=self.origen, vehiculo=self.vehiculo)
                and N.edificio(self.p, self.l) is self.edificio
                and cuerpo.get("edad_dias", 0) >= 18 * ANIO)

    def vigente(self, generacion=None):
        return (bool(self.app.pila) and self.app.pila[-1] is self and self.aqui()
                and (generacion is None or generacion == self.generacion))

    def accion(self, hacer):
        generacion = self.generacion

        def ejecutar():
            if not self.ocupado and self.vigente(generacion):
                hacer()
        return ejecutar

    def refrescar(self, hablar=True):
        self.generacion += 1
        super().refrescar(False)
        if not any(getattr(o.accion, "__wrapped__", o.accion) == self._volver for o in self.opciones):
            self.opciones.append(Opcion(tr("Volver"), self._volver,
                                       ayuda=tr("Vuelve atrás. También sirve Escape.")))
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
        if self.vigente():
            super()._volver()

    def servicios(self):
        return self.s.servicios(self.l) if self.aqui() else []

    def servicio(self, ident):
        return next((s for s in self.servicios() if s.get("id") == ident), None)

    def resultado(self, resultado):
        if not self.vigente():
            return
        self.refrescar(False)
        if resultado.get("texto"):
            self.app.decir(resultado["texto"], True)


class MenuComercio(_MenuComercio):
    def __init__(self, p, l, servicio=None):
        self.ident = servicio
        super().__init__(p, l, lambda: tr("{nombre}. Llevas {dinero}.").format(
            nombre=l.nombre, dinero=euros(p.j.dinero)), self.opciones_comercio)

    def abrir_productos(self, ident, modo):
        self.app.abrir(MenuProductos(self.p, self.l, ident, modo))

    def opciones_comercio(self):
        servicios = self.servicios()
        if self.ident is not None:
            servicios = [s for s in servicios if s.get("id") == self.ident]
        opciones = []
        if len(servicios) == 1:
            s = servicios[0]
            for modo in ("comer", "llevar"):
                if modo in s.get("modos", []) and _demora(s, modo) is not None:
                    minutos = _demora(s, modo)
                    titulo = tr("Sentarme y consultar la carta: servicio de {minutos} minutos").format(minutos=minutos) if minutos else _modo(modo)
                    opciones.append(Opcion(titulo, self.accion(
                        lambda ident=s["id"], modo=modo: self.abrir_productos(ident, modo)),
                        ayuda=tr(s.get("ayuda", "")) + " " + _ayuda_modo(modo, minutos)))
        else:
            for s in servicios:
                opciones.append(Opcion(tr(s["nombre"]), self.accion(
                    lambda ident=s["id"]: self.app.abrir(MenuComercio(self.p, self.l, ident))),
                    ayuda=tr(s.get("ayuda", ""))))
        if not opciones:
            opciones.append(Opcion(tr("No hay servicios de comida disponibles"),
                                   ayuda=tr("Comprueba el horario y vuelve a abrir este lugar. No se ha comprado nada.")))
        if self.aqui():
            negocio = self.s.oferta_negocio(self.l)
            if negocio["dueno"] or negocio["disponible"]:
                titulo = (tr("Gestionar {nombre}") if negocio["dueno"] else tr("Comprar el negocio {nombre}: {precio}")).format(
                    nombre=negocio["nombre"], precio=euros(negocio["precio"]))
                opcion = Opcion(titulo, self.accion(lambda: self.app.abrir(MenuNegocio(self.p, self.l))),
                    ayuda=tr("Abre la compra o la caja del negocio completo. Los mostradores de Lyons pertenecen a un único negocio; consultar no cobra nada."))
                opcion.comercio_negocio = True
                opciones.append(opcion)
        return opciones


class MenuNegocio(_MenuComercio):
    def __init__(self, p, l):
        super().__init__(p, l, tr("Compra y caja del negocio"), self.opciones_negocio)

    def opciones_negocio(self):
        if not self.aqui():
            return []
        oferta, generacion, token = self.s.oferta_negocio(self.l), self.generacion, None
        permiso = lambda: self.vigente(generacion)
        if oferta["dueno"]:
            def cobrar():
                nonlocal token
                if token is None:
                    token = self.s.solicitud(self.l, "", "caja", permiso)
                self.resultado(self.s.cobrar(self.l, permiso=permiso, solicitud=token))
            caja = self.s.caja(self.l)
            opcion = Opcion(tr("Recoger la caja de ventas: {dinero}").format(dinero=euros(caja["saldo"])),
                self.accion(cobrar),
                ayuda=tr("Retiras todo el saldo de ventas de tu negocio. La caja queda vacía; no se añaden ingresos por turnos ni bonificaciones."))
            opcion.comercio_caja = True
            return [Opcion(tr("Ventas: {ventas}. Ya retirado: {cobrado}.").format(
                ventas=euros(caja["ventas"]), cobrado=euros(caja["cobrado"])),
                ayuda=tr("Resumen de las ventas realmente pagadas y de lo que ya retiraste. Consultarlo no mueve dinero.")), opcion] + MON.opciones(self.p, self.l, lambda: self, self.aqui)
        if not oferta["disponible"]:
            return [Opcion(tr("Este negocio no está en venta."),
                           ayuda=tr("Vuelve al servicio para consultar los pedidos disponibles."))]

        def comprar():
            nonlocal token
            if self.s.oferta_negocio(self.l) != oferta:
                self.resultado({"texto": tr("El precio o la oferta ha cambiado. Revisa el pedido antes de comprar.")})
                return
            if token is None:
                token = self.s.solicitud(self.l, "", "negocio", permiso)
            self.resultado(self.s.comprar_negocio(self.l, permiso=permiso, solicitud=token))

        return [Opcion(tr("Confirmar compra de {nombre}: {precio}").format(
            nombre=oferta["nombre"], precio=euros(oferta["precio"])), self.accion(comprar),
            ayuda=tr("Pagas el precio indicado una sola vez y adquieres el negocio completo. Sus ventas reales quedan en una caja común que debes recoger; no genera ingresos automáticos por turnos."))]


class MenuProductos(_MenuComercio):
    def __init__(self, p, l, servicio, modo):
        self.ident, self.modo = servicio, modo
        super().__init__(p, l, lambda: tr("{modo} en {nombre}").format(
            modo=_modo(modo), nombre=l.nombre), self.opciones_productos)

    def ofertas(self):
        s = self.servicio(self.ident)
        if s is None or self.modo not in s.get("modos", []) or _demora(s, self.modo) is None:
            return []
        return self.s.ofertas(self.l, self.ident, self.modo)

    def minutos(self):
        return _demora(self.servicio(self.ident) or {}, self.modo)

    def opciones_productos(self):
        opciones = []
        ofertas = {o["id"]: o for o in self.ofertas()}
        servicio = copy.deepcopy(self.servicio(self.ident))
        operacion = NL.firma(self.p, self.l)

        def vigente():
            return (not self.ocupado and self.vigente() and self.servicio(self.ident) == servicio
                    and NL.firma(self.p, self.l) == operacion)

        def pagar(pedido):
            token = self.s.solicitud(self.l, self.ident, self.modo, vigente)
            if token is None or any(token.precios.get(k) != ofertas[k]["precio"] for k in pedido):
                self.resultado({"texto": tr("El precio o la oferta ha cambiado. Revisa el pedido antes de comprar.")})
                return False
            resultado = self.s.comprar_cesta(self.l, self.ident, pedido, permiso=vigente, solicitud=token)
            self.resultado(resultado)
            return resultado["ok"]

        cesta = CestaCompras(self.app, pagar, vigente, ajustar_todo=lambda d: repartir(d, self.p.encima_cabe(sum(d.values()))))
        for oferta in ofertas.values():
            producto = self.p.producto(oferta["id"])
            if producto is None:
                continue
            def abrir(ident=oferta["id"]):
                self.app.abrir(MenuPedido(self.p, self.l, self.ident, self.modo, ident))
            nombre = tr("{nombre}: {precio}. Disponibles: {cantidad}.").format(
                nombre=oferta["nombre"], precio=euros(oferta["precio"]), cantidad=oferta["disponibles"])
            ayuda = _ayuda_modo(self.modo, self.minutos()) + " " + self.p.producto_ayuda(producto)
            if self.modo == "llevar":
                opciones.append(cesta.opcion(oferta["id"], oferta["nombre"], oferta["precio"], oferta["maximo"],
                                             ayuda, etiqueta=lambda n, nombre=nombre: nombre, individual=self.accion(abrir)))
            else:
                opciones.append(Opcion(nombre, self.accion(abrir), ayuda=ayuda))
        if opciones and self.modo == "llevar":
            opciones.append(cesta.todo())
        return opciones or [Opcion(tr("No hay productos disponibles"),
                                   ayuda=tr("No puedes comprar desde esta lista vacía. Vuelve al mostrador para consultar sus servicios."))]


class MenuPedido(MenuProductos):
    def __init__(self, p, l, servicio, modo, producto):
        self.producto_id, self.cantidad = producto, 1
        super().__init__(p, l, servicio, modo)

    def cambiar_cantidad(self, delta, maximo, generacion):
        if not self.vigente(generacion):
            return
        self.cantidad = max(1, min(maximo, self.cantidad + delta))
        self.refrescar(False)

    def opciones_productos(self):
        oferta = next((o for o in self.ofertas() if o["id"] == self.producto_id), None)
        if oferta is None:
            return [Opcion(tr("Este producto ya no está disponible"),
                           ayuda=tr("Vuelve a la lista de productos. No se ha cobrado nada."))]
        maximo = min(20, max(0, int(oferta["maximo"])))
        if self.modo == "comer":
            maximo = min(1, maximo)
        if maximo < 1:
            return [Opcion(tr("{nombre}: no quedan unidades disponibles").format(nombre=oferta["nombre"]),
                           ayuda=tr("No hay existencias suficientes para este pedido. No se cobra nada."))]
        self.cantidad = max(1, min(maximo, self.cantidad))
        cantidad, precio, generacion = self.cantidad, oferta["precio"], self.generacion
        opciones = []
        if self.modo == "llevar":
            opciones.append(Opcion(tr("Cantidad: {cantidad}").format(cantidad=cantidad),
                ajuste=lambda delta: self.cambiar_cantidad(delta, maximo, generacion),
                ayuda=tr("Izquierda y derecha cambian las unidades, entre una y {maximo}. Todavía no compras ni pagas.").format(maximo=maximo)))

        token, fase = None, "cotizacion"
        servicio = copy.deepcopy(self.servicio(self.ident))
        minutos = _demora(servicio, self.modo)
        operacion = NL.firma(self.p, self.l)
        contexto = lambda: (self.vigente(generacion) and self.servicio(self.ident) == servicio
                            and NL.firma(self.p, self.l) == operacion)
        permiso = lambda: contexto() and fase in ("cotizacion", "servido")

        def comprar():
            nonlocal token, fase
            actual = next((o for o in self.ofertas() if o["id"] == self.producto_id), None)
            if actual is None or actual["precio"] != precio:
                self.resultado({"texto": tr("El precio o la oferta ha cambiado. Revisa el pedido antes de comprar.")})
                return
            if token is None:
                token = self.s.solicitud(self.l, self.ident, self.modo, permiso)
            if token is None:
                return
            self.ocupado, fase = True, "espera"
            try:
                if minutos and not self.s.esperar(self.l, token, contexto):
                    self.resultado({"texto": tr("El servicio de mesa no terminó. No se ha cobrado ni servido el pedido.")})
                    return
                fase = "servido"
                resultado = self.s.comprar(self.l, self.ident, self.producto_id, cantidad=cantidad,
                                          modo=self.modo, permiso=permiso, solicitud=token)
                self.resultado(resultado)
            finally:
                self.ocupado, fase = False, "cerrado"

        producto = self.p.producto(self.producto_id)
        titulo = (tr("Pedir {nombre}: {precio}; servicio de {minutos} minutos") if minutos
                  else tr("Pagar {precio} por {cantidad} de {nombre}"))
        if servicio.get("estilo") == "automat":
            titulo = tr("Pagar {precio} y abrir el compartimento de {nombre}")
        opciones.append(Opcion(titulo.format(
            precio=euros(precio * cantidad), cantidad=cantidad, nombre=oferta["nombre"], minutos=minutos),
            self.accion(comprar), ayuda=_ayuda_modo(self.modo, self.minutos()) + " " + self.p.producto_ayuda(producto)))
        return opciones
