"""Mismo taller en la ciudad, en el pasado y a bordo de Meridiano."""
from . import armas_epocas as armas, programa_llaves, recursos_infinitos as RI
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def titulo():
    return tr("Taller entre épocas")


def reservas(p):
    def n(clave, ilimitada):
        return tr("Sin límite") if ilimitada(p) else RI.disponible(p, clave)
    return tr("Agua, {a}. Materiales, {m}. Piezas, {p}.").format(
        a=n("agua", RI.agua), m=n("materiales", RI.materiales), p=n("piezas", RI.piezas))


def abrir(p, d, reglas, vigente):
    if not vigente():
        return

    actual = None

    def informar(texto):
        menu.refrescar(False)
        p.app.decir(texto + " " + reservas(p), True)

    def fabricar(turno, ident, coste):
        if not valido(turno):
            return
        if not RI.hay(p, **coste):
            return informar(tr("Faltan recursos. Recoge o compra un lote."))
        if ident == "radar":
            if d.get("radar") or not RI.gastar(p, **coste):
                return
            d["radar"] = True
            return informar(tr("Radar instalado. Dos casillas más de alcance para el radar y el emisor."))
        if not armas.fabricar(p, ident):
            return informar(tr("No se puede entregar otra unidad."))
        RI.gastar(p, **coste)
        informar(tr("Recibes el arma y su munición."))

    def comprar(turno):
        if not valido(turno):
            return
        if p.j.dinero < reglas["precio"]:
            return informar(tr("No tienes suficiente dinero."))
        if RI.abastecer(p, agua=3, materiales=3, piezas=3):
            p.j.dinero -= reglas["precio"]
            informar(tr("Lote recibido."))

    def valido(turno):
        return (vigente() and p.app.pila and p.app.pila[-1] is menu and actual is turno)

    def filas():
        nonlocal actual
        actual = turno = object()
        ops = [Opcion(reservas(p), lambda: informar(titulo())),
               Opcion(tr("Comprar tres unidades de cada recurso por {precio}").format(precio=euros(reglas["precio"])),
                      lambda: comprar(turno))]
        programa = programa_llaves.opcion(p, lambda: valido(turno), informar)
        if programa:
            ops.append(programa)
        proyectos = []
        if not d.get("radar"):
            proyectos.append(("radar", tr("Radar de Meridiano"), 2))
        if armas.disponible(p):
            proyectos.extend((k, p.armas_d[k]["nombre"], n) for n, k in enumerate(armas.ASEDIO, 1)
                             if k in p.armas_d and k not in p.j.armas)
        for ident, nombre, n in proyectos:
            coste = dict(agua=1, materiales=n, piezas=n)
            texto = tr("Fabricar {nombre}. Agua, 1. Materiales, {n}. Piezas, {n}.").format(nombre=nombre, n=n)
            ops.append(Opcion(texto, lambda i=ident, c=coste: fabricar(turno, i, c)))
        return ops

    menu = Menu(p.app, titulo(), filas)
    p.app.abrir(menu)
