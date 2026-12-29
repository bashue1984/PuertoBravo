"""Compras del módulo. Los lotes ocupan la bolsa habitual y la condena conserva el saldo."""
from .cesta_compras import CestaCompras, MAXIMO_UNIDADES, repartir
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def _catalogo(p):
    reglas = next((r for r in p.datos.get("prision_prologo", []) if r.get("id") == "condena"), {})
    productos = reglas.get("economato", "agua_botella,chocolatina,manzanas,toallitas,cepillo")
    limite = reglas.get("maximo_economato", 4)
    if not isinstance(productos, str) or type(limite) is not int or not 1 <= limite <= MAXIMO_UNIDADES:
        return {}
    ofertas = {}
    for ident in productos.split(","):
        prod = p.producto(ident.strip())
        if prod and prod.get("precio", 0) > 0:
            ofertas[prod["id"]] = (prod["nombre"], int(prod["precio"]), limite)
    return ofertas


def opcion(p, preso, presente):
    """Se puede entrar desde el menú de condena o al volver de visita tras una fuga."""
    j, app = p.j, p.app

    def vigente():
        return p.j is j and app.partida is p and j.salud > 0 and not p.transicion and preso is not None and presente()

    def saldo():
        return int(preso.get("peculio", 0))

    def abrir():
        if not vigente():
            return
        ofertas = _catalogo(p)

        def pagar(pedido):
            n = sum(pedido.values())
            total = sum(ofertas[k][1] * v for k, v in pedido.items())
            if _catalogo(p) != ofertas or total > saldo() or p.encima_cabe(n) < n:
                app.son("error")
                app.decir(tr("Revisa el precio, el peculio y el espacio en la bolsa. No se ha comprado nada."), True)
                return False
            lotes = [p._lote_de(p.producto(k), v) for k, v in pedido.items()]
            preso["peculio"] = saldo() - total
            for lote in lotes:
                p._meter(j.encima, lote)
            j.stats["compras"] = j.stats.get("compras", 0) + 1
            j.stats["gastado_comida"] = j.stats.get("gastado_comida", 0) + total
            p.son("caja", cat="interfaz")
            app.decir(tr("Pagas {total}. Te quedan {saldo} en el peculio.").format(
                total=euros(total), saldo=euros(saldo())), True)
            return True

        cesta = CestaCompras(app, pagar, lambda: vigente() and app.pila and app.pila[-1] is m,
                             ajustar_todo=lambda maximos: repartir(maximos, p.encima_cabe(sum(maximos.values()))))
        ops = [cesta.opcion(k, nombre, precio, limite, p.producto_ayuda(p.producto(k)))
               for k, (nombre, precio, limite) in ofertas.items()]
        ops.append(cesta.todo())
        m = Menu(app, lambda: tr("Economato. Peculio disponible: {saldo}").format(saldo=euros(saldo())), ops)
        app.abrir(m)

    return Opcion(tr("Economato de la prisión"), abrir, ayuda=tr(
        "Compra comida, bebidas y artículos de aseo con el peculio del taller y las visitas. La compra va a tu bolsa."))
