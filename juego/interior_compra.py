"""Estantería y caja físicas sobre la compra nativa, sin otro inventario comercial."""
import copy
import math

from . import ciclo_vida as C, espiritu_estado, posesion_estado, compra_actor as CA
from .i18n import tr
from .compra import AJ as COCINA, cesta_tienda
from .cesta_compras import CestaCompras, repartir
from . import inventario_lotes as L, menus_industrias
from .menus import Menu, Opcion


class Compras:
    def __init__(self, sistema):
        self.sistema, self.p = sistema, sistema.p
        self.pedidos = {}

    def _firma(self, s):
        p = self.p
        return p.j, C.cuerpo(p)["id"], p.j.veh, s, s.l, s.mundo.origen, posesion_estado.firma(p), CA.firma(p, s)

    def _cerca(self, s, punto):
        xy = self.p.pos() if s._contexto is not None else s.xy
        return math.hypot(punto["x"] - xy[0], punto["y"] - xy[1]) <= s.plano.datos["radio_interaccion"]

    def vigente(self, s, firma, punto=None):
        p = self.p
        if self._firma(s) != firma or not self.sistema.vigente(s) or punto is not None and not self._cerca(s, punto):
            return False
        if posesion_estado.activa(p):
            return CA.actor(p, s) is not None and CA.abierto(p, s)
        return (not espiritu_estado.observador(p) and self.sistema.abierto(s.l)
                and p.sis.comercio_local.negocio(s.l) is None)

    def _pedido(self, s):
        firma = self._firma(s)
        actual = self.pedidos.get(s)
        if actual is None or actual["firma"] != firma:
            actual = self.pedidos[s] = {"firma": firma, "cosas": {}}
        return actual["cosas"]

    def cancelar(self, s):
        self.pedidos.pop(s, None)

    def _todo(self, s, vigente, al_pagar):
        p = self.p
        if not posesion_estado.activa(p):
            return cesta_tienda(p, s.l, vigente, al_pagar).todo()

        def cobrar(pedido):
            presupuesto = CA.cotizar(p, s, pedido)
            if not presupuesto or any(o["precio"] != cesta.precios[o["id"]] for o in presupuesto["lineas"]):
                p.decir(tr("El precio o la disponibilidad ha cambiado. Revisa el pedido en el mostrador."), True)
                return False
            if not CA.pagar(p, s, presupuesto, vigente):
                return False
            al_pagar()
            return True

        def ajustar(pedido):
            usadas = L.cantidad(L.guardados(CA.actor(p, s)))
            return repartir(pedido, max(0, COCINA.entero("capacidad_encima") - usadas)) if usadas is not None else {}

        cesta = CestaCompras(p.app, cobrar, vigente, ajustar_todo=ajustar)
        for pid, o in CA.ofertas(p, s.l).items():
            limite = COCINA.entero("capacidad_encima") if o["disponibles"] is None else o["disponibles"]
            cesta.agregar(pid, o["precio"], limite, o["producto"]["nombre"])
        return cesta.todo()

    def estante(self, s, punto):
        p, firma = self.p, self._firma(s)
        if not self.vigente(s, firma, punto):
            return False
        pasillos = punto.get("pasillos", [])
        def productos():
            if posesion_estado.activa(p):
                return [o["producto"] for o in CA.ofertas(p, s.l).values()
                        if not pasillos or o["producto"].get("pasillo") in pasillos]
            return [prod for pa, genero in p.surtido(s.l) if not pasillos or pa["id"] in pasillos for prod in genero]
        def elegir(prod):
            if not p.app.pila or p.app.pila[-1] is not pantalla:
                return
            if not self.vigente(s, firma, punto) or p.producto(prod["id"]) != prod:
                return
            oferta = CA.ofertas(p, s.l).get(prod["id"]) if posesion_estado.activa(p) else None
            agotado = (oferta is None or oferta["disponibles"] == 0) if posesion_estado.activa(p) else p.agotado(s.l, prod)
            if agotado:
                p.decir(tr("Hoy no queda ese producto. No se ha añadido al pedido."), True)
                return
            pedido = self._pedido(s)
            pedido[prod["id"]] = pedido.get(prod["id"], 0) + 1
            p.decir(tr("{nombre}: {cantidad} en el pedido. Aún no se ha comprado; paga en el mostrador.").format(
                nombre=prod["nombre"], cantidad=pedido[prod["id"]]), True)
        def vigente():
            return (p.app.pila and p.app.pila[-1] is pantalla and self.vigente(s, firma, punto)
                    and self.sistema.dependiente(s) is not None)

        def opciones():
            lista = [Opcion(tr("{nombre}: {precio} euros").format(nombre=prod["nombre"], precio=p.precio_producto(s.l, prod)),
                            lambda prod=copy.deepcopy(prod): elegir(prod),
                            ayuda=p.producto_ayuda(prod)) for prod in productos()]
            lista.append(self._todo(s, vigente, lambda: self._pedido(s).clear()))
            return lista
        pantalla = Menu(p.app, tr(punto["nombre"]), opciones,
                        intro=tr("Intro añade una unidad al pedido pendiente. Camina hasta el mostrador para pagar."),
                        espiritu=posesion_estado.activa(p))
        p.app.abrir(pantalla)
        return True

    def mostrador(self, s):
        p, firma, punto = self.p, self._firma(s), s.plano.mostrador
        if not self.vigente(s, firma, punto):
            return False
        dependiente = self.sistema.dependiente(s)
        if dependiente is None:
            p.decir(tr("No hay un dependiente disponible para atender la caja."), True)
            return True
        pedido = copy.deepcopy(self._pedido(s))
        productos = {ident: copy.deepcopy(p.producto(ident)) for ident in pedido}
        departamentos = []
        if s.l.tipo == "tienda" and not posesion_estado.activa(p):
            departamentos = menus_industrias.mostrador(p, lambda: self.vigente(s, firma, punto)
                                                       and self.sistema.dependiente(s) is dependiente)
        if not pedido:
            if departamentos:
                p.app.abrir(Menu(p.app, s.l.nombre, departamentos))
                return True
            p.decir(tr("Tu pedido está vacío. Elige productos en las estanterías antes de pagar."), True)
            return True
        if any(prod is None for prod in productos.values()):
            p.decir(tr("El precio o la disponibilidad ha cambiado. Revisa el pedido en el mostrador."), True)
            return True
        presupuesto = CA.cotizar(p, s, pedido) if posesion_estado.activa(p) else None
        if posesion_estado.activa(p) and presupuesto is None:
            return False
        precio = presupuesto["total"] if presupuesto is not None else p.compra_total(s.l, pedido)
        consumido = False
        def valido():
            return (not consumido and p.app.pila and p.app.pila[-1] is pantalla
                    and self.vigente(s, firma, punto) and self._pedido(s) == pedido
                    and self.sistema.dependiente(s) is dependiente)
        def pagar():
            nonlocal consumido
            if not valido():
                return
            if presupuesto is not None:
                if CA.pagar(p, s, presupuesto, valido):
                    self._pedido(s).clear()
                consumido = True
                p.app.cerrar(pantalla)
                return
            if (p.compra_total(s.l, pedido) != precio
                    or any(p.producto(ident) != prod or p.agotado(s.l, prod) for ident, prod in productos.items())):
                p.decir(tr("El precio o la disponibilidad ha cambiado. Revisa el pedido en el mostrador."), True)
                return
            consumido = True
            if p.comprar_productos(s.l, pedido):
                self._pedido(s).clear()
                p.decir(tr("Pedido pagado. Los productos están en tus pertenencias."), True)
            p.app.cerrar(pantalla)
        def cerrar():
            nonlocal consumido
            consumido = True
            self._pedido(s).clear()
            p.app.cerrar(pantalla)

        def vaciar():
            if valido():
                cerrar()
                p.decir(tr("Pedido cancelado sin cobrar ni retirar productos."), True)
        pantalla = Menu(p.app, tr("Pedido del mostrador: {precio} euros").format(precio=precio), [
            Opcion(tr("Pagar el pedido"), pagar,
                   ayuda=tr("Compra una vez el pedido mediante la caja nativa. Conserva precios, disponibilidad, capacidad y caducidad.")),
            Opcion(tr("Vaciar el pedido"), vaciar, ayuda=tr("Descarta el pedido pendiente sin mover dinero ni objetos.")),
            self._todo(s, valido, cerrar),
            *departamentos,
        ], espiritu=posesion_estado.activa(p))
        p.app.abrir(pantalla)
        return True
