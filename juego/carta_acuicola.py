"""Platos servidos con la cosecha de la lonja. Se cobra y se descuenta una sola ración."""
from . import venta_marisco as VM
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def _restaurante(p, l):
    if l.tipo in ("comida", "pizzeria", "bar", "taberna", "restaurante", "hotel", "marisqueria"):
        return True
    return any(f.get("lugar") == l.id and "mesa" in f.get("modos", ())
               for f in p.datos.get("comercios_historicos", ()) if isinstance(f, dict))


def opciones(p, l, origen, comprar, factor):
    if not _restaurante(p, l) or not next(VM.ofertas(p), None):
        return []
    app, j, mundo = p.app, p.j, p.mundo

    def activo(menu):
        return (app.partida is p and p.j is j and p.mundo is mundo and app.pila and app.pila[-1] is menu
                and origen in app.pila and VM.local(p) and not p.transicion and p.j.salud > 0)

    def carta():
        for ident, nombre, n, importe in VM.ofertas(p):
            precio = max(1, int(importe * factor(p, l)))
            if ident in ("ostra", "mejillon", "vieira", "almeja"):
                plato = tr("Cazuela de {nombre} con hierbas")
            elif ident in VM.MARISCO:
                plato = tr("Arroz con {nombre}")
            else:
                plato = tr("Lomo de {nombre} con patatas")
            yield ident, plato.format(nombre=nombre), n, precio

    def abrir():
        if not activo(origen) or entrada not in origen.opciones:
            return

        def pedir(o, ident, plato, precio):
            if not activo(menu) or o not in menu.opciones:
                return

            def cobrar(total):
                if not any(k == ident and importe == total for k, _, _, importe in carta()):
                    menu.refrescar(False)
                    p.decir(tr("Ha cambiado la carta. Revisa el precio y las raciones."), True)
                    return False
                if not p.pagar(total):
                    return False
                if not VM.consumir(p, ident):
                    j.dinero += total
                    return False
                menu.refrescar(False)
                return True

            comprar(p, dict(nombre=plato, precio=precio, hambre=45, sed=5, salud=12), cobrar=cobrar)()

        def opcion(ident, plato, n, precio):
            o = Opcion(tr("{plato}. {precio}. Raciones, {n}").format(plato=plato, precio=euros(precio), n=n),
                       lambda: pedir(o, ident, plato, precio),
                       ayuda=tr("Intro paga el plato y lo consume aquí. La ración sale de la última cosecha disponible."))
            return o

        def filas():
            return [opcion(*fila) for fila in carta()] or [Opcion(tr("Se ha agotado la cosecha. Abastece al restaurante en la lonja."))]

        menu = Menu(app, titulo, filas)
        app.abrir(menu)

    titulo = tr("Pescado y marisco de criadero")
    entrada = Opcion(titulo, abrir, ayuda=tr("Platos de las granjas acuícolas mientras queden raciones en la red de restaurantes."))
    return [entrada]
