"""Venta local por medio, familia y, si las hay, etiquetas personales."""
from . import epocas, ficha_vehiculo, flota_local
from . import compras_flota as CF
from .i18n import tr
from .menus import Menu, Opcion


def ofrecer(p, ops, medio, comprar):
    if not flota_local.local(p):
        return
    familias = [p.modelos[k] for k, tipo in flota_local.TIPOS.items() if tipo == medio
                and p.modelos.get(k, {}).get("familia_local") == k
                and epocas.se_vende_aqui(p, p.modelos[k], "vehiculo")]
    if not familias:
        return
    titulo = {"tierra": tr("Flota local de carretera"), "agua": tr("Flota local de navegación"),
              "aire": tr("Flota local de aviación")}[medio]
    app = p.app

    def abrir():
        if not flota_local.local(p):
            return

        def vender(modelo):
            def accion():
                if not flota_local.local(p):
                    return
                app.cerrar(menu)
                comprar(modelo)()
            return accion

        def variantes(base, lista):
            def elegir():
                def adquirir(ident):
                    if not flota_local.local(p):
                        return
                    modelo = p.modelos[ident]
                    if modelo.get("familia_local") == base["id"] and modelo["id"] == ident:
                        app.cerrar(sub)
                        vender(modelo)()
                ayuda = ficha_vehiculo.ayuda_compra(p, base)
                opciones = [Opcion(CF.rotular(p, p.modelos[ident], nombre), lambda ident=ident: adquirir(ident), ayuda=ayuda)
                            for ident, nombre in lista]
                sub = Menu(app, precio(base), opciones)
                app.abrir(sub)
            return elegir

        def precio(m):
            return CF.rotular(p, m, tr("{nombre}: {precio} euros").format(nombre=m["nombre"], precio=m["precio"]))

        opciones = []
        for base in familias:
            opciones.append(Opcion(precio(base), vender(base), ayuda=ficha_vehiculo.ayuda_compra(p, base)))
            etiquetas = p.modelos.etiquetas(base["id"])
            if etiquetas:
                opciones.append(Opcion(tr("Nombres personales para {nombre}: {n}").format(
                    nombre=base["nombre"], n=len(etiquetas)), variantes(base, etiquetas),
                    ayuda=tr("Elige un nombre para este modelo. El precio y la conducción no cambian.")))
        menu = Menu(app, titulo, opciones, intro=tr("Pulsa F1 para oír la ficha de cada vehículo."))
        app.abrir(menu)

    ops.append(Opcion(titulo, abrir, ayuda=tr("Vehículos de la comarca y tus nombres personales.")))
