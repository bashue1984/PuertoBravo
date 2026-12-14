"""Cambio de actividad y pedidos de la empresa seleccionada."""
from . import negocio_legalidad as NL, posesion_estado as PE
from .i18n import tr
from .menus import Menu, Opcion


def nombre(modo):
    if modo == "mixto":
        return tr("actividad mixta")
    return tr("actividad delictiva") if modo == "criminal" else tr("actividad legítima")


def opciones(p, l, padre, permiso=None):
    real = NL.origen(p, l)
    if real is None or not NL.disponible(p, real):
        return []
    from . import ciclo_vida
    j, mundo, vehiculo = p.j, p.mundo, p.j.veh
    cuerpo, control = ciclo_vida.cuerpo(p)["id"], PE.firma(p)
    firma = NL.firma(p, real)

    def vigente():
        return (p.j is j and p.mundo is mundo and j.veh is vehiculo and PE.firma(p) == control
                and j.ciclo_vida.get("jugador", {}).get("id") == cuerpo and NL.origen(p, l) is real
                and NL.disponible(p, real) and NL.firma(p, real) == firma
                and (permiso is None or permiso()))

    def abrir():
        if not p.app.pila or p.app.pila[-1] is not padre() or not vigente():
            return

        def actual():
            return (len(p.app.pila) >= 2 and p.app.pila[-1] is m and p.app.pila[-2] is padre()
                    and vigente())

        def convertir(modo):
            if not actual() or not NL.cambiar(p, real, modo, firma):
                return
            p.app.cerrar(m)
            if p.app.pila and p.app.pila[-1] is padre():
                padre().refrescar(False)
            p.son("mision_ok", cat="interfaz")
            p.decir(tr("{local} pasa a tener {modo}. Las deudas, el dinero previo y las existencias conservan su origen.").format(
                local=real.nombre, modo=nombre(modo)), True)

        def ejecutar(pedido):
            if not actual() or not NL.tramitar(p, real, pedido):
                return
            m.refrescar(False)
            p.son("caja")
            texto = tr("Lote adquirido y preparado. {producto}. Coste de {importe} euros.") if pedido[4] == "comprar" else tr("Lote vendido. {producto}. Cobras {importe} euros.")
            p.decir(texto.format(producto=tr(pedido[5]), importe=pedido[6]) + " " + nombre(firma[1]), True)

        def lista():
            ops = []
            if firma[1] != "legal":
                ops.append(Opcion(tr("Convertir en negocio legítimo"), lambda: convertir("legal"),
                    ayuda=tr("Los nuevos pedidos, la producción y las ventas serán legales. Cesa la actividad clandestina. No limpia bienes ni dinero anteriores.")))
            if firma[1] != "criminal":
                ops.append(Opcion(tr("Convertir en negocio criminal"), lambda: convertir("criminal"),
                    ayuda=tr("Los nuevos pedidos y ventas tendrán procedencia delictiva. Los nuevos ingresos del negocio se anotarán como dinero sin justificar.")))
            pedido = NL.oferta(p, real)
            if pedido:
                titulo = tr("Adquirir y preparar {producto} por {importe} euros") if pedido[4] == "comprar" else tr("Vender {producto} por {importe} euros")
                ops.append(Opcion(titulo.format(producto=tr(pedido[5]), importe=pedido[6]), lambda: ejecutar(pedido),
                    ayuda=tr("Un lote por negocio y día. Se paga con efectivo. Los lotes anteriores se conservan aparte y solo se venden en su modalidad de origen.")))
            elif NL.convertido(p, real):
                ops.append(Opcion(tr("Sin pedido disponible"),
                    ayuda=tr("Los pedidos se renuevan cada día si hay mercancía configurada para este local.")))
            return ops

        m = Menu(p.app, tr("Actividad de {local}. Ahora tiene {modo}.").format(local=real.nombre, modo=nombre(firma[1])), lista)
        p.app.abrir(m)

    return [Opcion(tr("Gestionar actividad y mercancía. Ahora tiene {modo}.").format(modo=nombre(firma[1])), abrir,
                   ayuda=tr("Elige si este negocio funcionará de forma legítima o criminal y consulta sus pedidos. Solo se modifica este título."))]
