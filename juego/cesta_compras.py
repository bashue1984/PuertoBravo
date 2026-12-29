"""Una cesta por visita. El vendedor vuelve a validar la compra antes de cobrarla."""
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


MAXIMO_UNIDADES = 100000  # Mismo máximo que Mayúsculas más Intro en Menu.


def repartir(maximos, capacidad):
    """Reparte los huecos entre referencias, sin gastar unidades agotadas ni iterar por unidad."""
    pendientes = {k: n for k, n in maximos.items() if n > 0}
    pedido = {}
    while pendientes and capacidad:
        cuota = max(1, capacidad // len(pendientes))
        for k in tuple(pendientes):
            n = min(pendientes[k], cuota, capacidad)
            pedido[k] = pedido.get(k, 0) + n
            capacidad -= n
            pendientes[k] -= n
            if not pendientes[k]:
                del pendientes[k]
            if not capacidad:
                break
    return pedido


class CestaCompras:
    """Solo las cantidades ajustadas están marcadas. Sin marcas, Intro conserva la compra individual."""

    def __init__(self, app, pagar, vigente=lambda: True, formato=euros, *, ajustar_todo=None):
        self.app = app
        self.pagar = pagar
        self.vigente = vigente
        self.formato = formato
        self.ajustar_todo = ajustar_todo
        self.precios = {}
        self.maximos = {}
        self.nombres = {}
        self.cantidades = {}
        self.ocupada = False

    def agregar(self, ident, precio, maximo, nombre=None):
        if nombre:
            self.nombres[ident] = nombre
        self.precios[ident] = precio
        self.maximos[ident] = maximo

    def resumen(self, pedido):
        total = sum(self.precios[k] * n for k, n in pedido.items())
        return tr("{tipos} productos, {n} unidades, {precio}").format(
            tipos=len(pedido), n=sum(pedido.values()), precio=self.formato(total))

    def _comprar(self, pedido):
        if self.ocupada or not self.vigente():
            return
        if not pedido or any(type(n) is not int or not 1 <= n <= self.maximos.get(k, 0) for k, n in pedido.items()):
            self.app.son("error")
            self.app.decir(tr("Revisa las cantidades y las existencias. No se ha comprado nada."), True)
            return
        self.ocupada = True
        try:
            if self.pagar(dict(pedido)):
                self.cantidades.clear()
        finally:
            self.ocupada = False

    def opcion(self, ident, nombre, precio, maximo, ayuda="", *, etiqueta=None, individual=None):
        self.agregar(ident, precio, maximo, nombre)

        def texto():
            n = self.cantidades.get(ident, 0)
            base = etiqueta(n or 1) if etiqueta else tr("{nombre}: {precio}").format(nombre=nombre, precio=self.formato(precio))
            if not maximo:
                return base + ". " + tr("Agotado")
            if n:
                base += ". " + tr("En la cesta: {n}").format(n=n)
            if self.cantidades:
                base += ". " + tr("Total de la cesta: {resumen}").format(resumen=self.resumen(self.cantidades))
            return base

        def ajustar(delta):
            if not self.vigente() or self.ocupada:
                return
            n = min(maximo, self.cantidades.get(ident, 1) + delta)
            if n > 0:
                self.cantidades[ident] = n
            else:
                self.cantidades.pop(ident, None)

        def aceptar():
            if not self.cantidades and individual is not None:
                if self.vigente() and not self.ocupada:
                    individual()
            else:
                self._comprar(self.cantidades or {ident: 1})

        def escribir(n):
            self._comprar({**self.cantidades, ident: n})

        instrucciones = tr("Derecha e izquierda ajustan y marcan cada cantidad. Baja a cero para quitarla. Intro paga toda la cesta o, si está vacía, el artículo actual. Mayúsculas más Intro escribe la cantidad y paga la cesta.")
        return Opcion(texto, aceptar, ajuste=ajustar, varios=escribir, callado=True,
                      ayuda=instrucciones + (" " + ayuda if ayuda else ""))

    def todo(self):
        def preguntar():
            if not self.vigente() or self.ocupada:
                return
            pedido = {k: n for k, n in self.maximos.items() if n > 0}
            if self.ajustar_todo:
                pedido = self.ajustar_todo(pedido)
            if not pedido:
                self.app.son("error")
                self.app.decir(tr("No hay artículos disponibles o no queda espacio suficiente."), True)
                return

            def aceptar():
                if self.app.pila and self.app.pila[-1] is menu:
                    self.app.cerrar(menu)
                    self._comprar(pedido)

            def linea(k, maximo):
                def cambiar(delta):
                    n = min(maximo, pedido.get(k, 0) + delta)
                    if n > 0:
                        pedido[k] = n
                    else:
                        pedido.pop(k, None)
                def texto():
                    return tr("{nombre}: {n}. Total de la cesta: {resumen}").format(
                        nombre=self.nombres[k], n=pedido.get(k, 0), resumen=self.resumen(pedido))
                return Opcion(texto, aceptar, ajuste=cambiar,
                              ayuda=tr("Izquierda reduce la cantidad. Derecha la aumenta hasta la propuesta inicial. Intro confirma todo el pedido."))

            opciones = [Opcion(lambda: tr("Confirmar compra: {resumen}").format(resumen=self.resumen(pedido)), aceptar,
                               ayuda=tr("Pagas una sola vez por todas las cantidades indicadas. Escape cancela sin cobrar."))]
            opciones.extend(linea(k, n) for k, n in pedido.items() if k in self.nombres)
            opciones.append(Opcion(tr("Cancelar"), lambda: self.app.cerrar(menu), ayuda=tr("Vuelves a la tienda sin pagar.")))
            menu = Menu(self.app, tr("Comprar todo"), opciones)
            self.app.abrir(menu)

        return Opcion(tr("Comprar todo"), preguntar,
                      ayuda=tr("Selecciona la cantidad máxima disponible de cada artículo. Revisa las unidades y el precio total antes de confirmar."))
