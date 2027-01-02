"""Cobro conjunto de artículos. Ni los servicios ni el resto de acciones del local pasan por la caja."""
from .cesta_compras import CestaCompras, MAXIMO_UNIDADES
from .i18n import tr
from .defensa import cargas


class CajaArticulos(CestaCompras):
    """Cada referencia cotiza precio y unidades disponibles. Solo se entrega tras validar la cesta entera."""

    def __init__(self, p, menu):
        self.p, self.j, self.menu, self.mundo = p, p.j, menu, p.mundo
        self.directa = menu is None
        if self.directa:
            actual = p.app.pila[-1] if p.app.pila else None
            self.menu = lambda: actual
        self.fichas = {}
        self.mercado = {}
        super().__init__(p.app, self.cobrar, self.en_tienda)

    def en_tienda(self):
        return (self.app.partida is self.p and self.p.j is self.j and self.p.mundo is self.mundo
                and self.app.pila and self.app.pila[-1] is self.menu() and self.j.salud > 0 and not self.p.transicion)

    def linea(self, opcion, clave, cotizar, entregar):
        if self.directa:  # Opciones sueltas, sin menú de compra al que volver tras pagar.
            return opcion
        precio, maximo = cotizar()
        if maximo <= 0 or precio < 0 or clave in self.fichas:
            return opcion
        self.fichas[clave] = (cotizar, entregar)
        def individual():
            opcion.accion()
            if self.en_tienda():
                self.menu().refrescar(False)

        return self.opcion(clave, opcion.texto, precio, maximo, ayuda=opcion.ayuda,
                           etiqueta=lambda n: opcion.texto, individual=individual)

    def objeto(self, opcion, ident, precio, *, unico=False, unidades=1, permiso=None):
        def cotizar():
            if (unico and self.j.objetos.get(ident)) or (permiso and not permiso()):
                return 0, 0
            return int(precio() if callable(precio) else precio), 1 if unico else MAXIMO_UNIDADES

        def entregar(n):
            self.j.objetos[ident] = int(self.j.objetos.get(ident, 0) or 0) + n * unidades

        return self.linea(opcion, ("objeto", ident), cotizar, entregar)

    def arma(self, opcion, a, factor, precio_arma=None, permiso=None):
        ident = a["id"]
        nueva = ident not in self.j.armas
        tipo = a["tipo"]
        if (ident not in self.p.armas_d or ident not in self.p.orden_armas
                or (not nueva and tipo not in ("fuego", "explosivo", "defensa"))):
            return opcion
        if nueva and precio_arma:
            base, aid = precio_arma(a)
            if aid:
                self.mercado[("arma", ident)] = aid
        else:
            base, aid = int(a["precio"] * factor), None

        def cotizar():
            if (ident not in self.j.armas) != nueva or (permiso and not permiso()):
                return 0, 0
            if nueva:
                if precio_arma and precio_arma(a) != (base, aid):
                    return 0, 0
                return base, 1
            if tipo == "defensa":
                return base, int(self.j.armas[ident]["cargador"] < cargas(a))
            return int(a.get("precio_balas", 0) * factor), MAXIMO_UNIDADES if a.get("balas", 0) else 0

        def entregar(n):
            if tipo == "defensa" and not nueva:
                self.j.armas[ident]["cargador"] = cargas(a)
            else:
                self.p.dar_arma(ident, a.get("balas", 0) * n)

        return self.linea(opcion, ("arma", ident), cotizar, entregar)

    def articulo(self, opcion, ficha):
        ident = ficha["id"]

        def cotizar():
            if not self.p.modo_adulto() or ficha not in self.p.articulos_intimos():
                return 0, 0
            cantidad = int(not self.j.intimos.get(ident)) if ficha.get("duradero") else MAXIMO_UNIDADES
            return ficha["precio"], cantidad

        def entregar(n):
            self.j.intimos[ident] = self.j.intimos.get(ident, 0) + n * ficha.get("unidades", 1)

        return self.linea(opcion, ("articulo", ident), cotizar, entregar)

    def cobrar(self, pedido):
        total = 0
        for clave, n in pedido.items():
            precio, maximo = self.fichas[clave][0]()
            if self.precios[clave] != precio or maximo < n:
                self.app.son("error")
                self.app.decir(tr("El precio o la disponibilidad ha cambiado. Revisa el pedido en el mostrador."), True)
                self.menu().refrescar(False)
                return False
            if clave in self.mercado and not self.p.sis.mercado_precios.confirmar(self.mercado[clave], precio):
                return False
            total += precio * n
        if not self.p.pagar(total):
            return False
        for clave, n in pedido.items():
            self.fichas[clave][1](n)
        self.p.son("dinero", cat="interfaz")
        self.app.decir(tr("Compra realizada. {resumen}.").format(resumen=self.resumen(pedido)), True)
        self.menu().refrescar(False)
        return True

    def cierre(self):
        return [self.todo()] if self.fichas else []
