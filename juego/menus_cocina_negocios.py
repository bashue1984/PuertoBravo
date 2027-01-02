"""Los menús de las cocinas de tus negocios (cocina_negocios.py): en el local y, a distancia, en el móvil."""
from . import cocina_negocios as CN
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def opciones_lugar(p, l):
    """En el menú de un negocio de comida tuyo."""
    cn = p.sis.cocina_negocios
    if not cn.lleva(l) or not cn.platos(l, True):
        return []
    return [Opcion(lambda: tr("La cocina: {estado}").format(estado=cn.estado_txt(l)), lambda: menu(p, l, True),
                   ayuda=tr("El género por ingredientes: lo que queda, pedir, traer lo de tu granja, los platos de la carta y quién repone. Lo que falta deja de servirse."))]


def opciones_movil(p):
    if not p.sis.cocina_negocios.negocios():
        return []
    return [Opcion(tr("Las cocinas de tus negocios"), lambda: menu_todas(p),
                   ayuda=tr("El género por ingredientes de tus bares y restaurantes, para mirarlo y pedir sin ir."))]


def menu_todas(p):
    app, cn = p.app, p.sis.cocina_negocios

    def ops():
        return [Opcion((lambda l=l: tr("{local}: {estado}").format(local=l.nombre, estado=cn.estado_txt(l))), (lambda l=l: menu(p, l, False)),
                       ayuda=tr("Intro abre su cocina.")) for l, _ in cn.negocios()] + [Opcion(tr("Volver"), lambda: app.cerrar(m))]
    m = Menu(app, tr("Las cocinas de tus negocios"), ops)
    app.abrir(m)
    return m


def _quien_txt(p, l):
    cn = p.sis.cocina_negocios
    que = cn.cocina(l).get("repone", "opciones")
    if p.sis.almacenes.gestionado(l.id):
        return tr("la política de Gestión de stock")
    return {"encargado": tr("tu encargado, sin preguntar"), "tu": tr("tú")}.get(que, tr("lo que dice Opciones"))


def menu(p, l, aqui):
    """La cocina de un negocio. Con aqui, estás en el local y puedes dejar lo que llevas encima."""
    app, cn = p.app, p.sis.cocina_negocios
    cn._mirar(l, cn._estado(l))

    def hacer(f):
        def g():
            f()
            if m in app.pila:
                m.refrescar(False)
        return g

    def pedir(urgente):
        return hacer(lambda: cn.pedir(l, cn.lo_que_falta(l), urgente))

    def cambiar_repone():
        c = cn.cocina(l)
        k = CN.REPONE.index(c.get("repone", "opciones")) if c.get("repone") in CN.REPONE else 0
        c["repone"] = CN.REPONE[(k + 1) % len(CN.REPONE)]
        app.son("menu_ajuste")
        app.decir(tr("Repone {quien}.").format(quien=_quien_txt(p, l)), True)

    def cambiar_propio():
        c = cn.cocina(l)
        c["propio"] = not c.get("propio")
        app.son("menu_ajuste")
        app.decir(tr("Primero lo de tu granja: sí.") if c["propio"] else tr("Primero lo de tu granja: no."), True)

    def ops():
        c, falta = cn.cocina(l), cn.lo_que_falta(l)
        n = sum(falta.values())
        lista = [Opcion(tr("Cómo está: {estado}").format(estado=cn.estado_txt(l)), ayuda=tr("Lo que se puede servir ahora y lo que se acaba."))]
        if cn.en_camino(l):
            lista.append(Opcion(tr("Viene un reparto de camino"), ayuda=tr("Lo que trae ya está descontado de lo que falta.")))
        if n:
            lista.append(Opcion(tr("Pedir lo que falta: {n} raciones, {euros}").format(n=n, euros=euros(cn.coste(l, falta))), pedir(False), callado=True,
                                ayuda=tr("Llena la cocina. Se paga con la caja del local y, si no llega, con tu dinero.")))
            if p.sis.clientela.con_repartidor():
                lista.append(Opcion(tr("Pedirlo urgente: {euros}").format(euros=euros(cn.coste(l, falta, True))), pedir(True), callado=True,
                                    ayuda=tr("Cuesta más, pero llega en menos de una hora.")))
        granja = cn.de_granja(l)
        if granja:
            lista.append(Opcion(tr("Traer lo de tu granja: {n} raciones").format(n=sum(x[3] for x in granja)), hacer(lambda: cn.traer_granja(l)), callado=True,
                                ayuda=tr("De tu huerto, tu silo, tu ganado, tus colmenas y tu obrador. Solo pagas el porte, y es lo mejor que puedes servir.")))
        encima = cn.de_encima(l) if aqui else []
        if encima:
            lista.append(Opcion(tr("Dejar lo que llevas para la cocina: {lista}").format(lista=CN.junta(sorted({cn.nombre_ing(x[0]) for x in encima}))),
                                hacer(lambda: cn.dejar_encima(l)), callado=True,
                                ayuda=tr("Tu pesca, lo de tu estanque y tu ahumadero, y la compra que llevas encima. No se cobra nada. Lo pescado en veda no vale.")))
        if cn.caducados(l):
            lista.append(Opcion(tr("Tirar lo caducado"), hacer(lambda: cn.tirar(l)), callado=True,
                                ayuda=tr("Servirlo trae quejas, y si viene Sanidad, multa. Si tienes granja, va al compostador.")))
        lista += [Opcion(tr("Los ingredientes, uno a uno"), lambda: menu_ingredientes(p, l), ayuda=tr("Cuánto queda de cada uno, y pedirlo suelto.")),
                  Opcion(tr("Los platos de la carta"), lambda: menu_platos(p, l), ayuda=tr("Qué lleva cada uno, si se puede servir, y quitarlo o ponerlo en la carta."))]
        if cn.completo():
            lista.append(Opcion(lambda: tr("Proveedor: {nombre}").format(nombre=CN.proveedor(cn.cocina(l).get("prov"))["nombre"]), lambda: menu_proveedor(p, l, m),
                                ayuda=tr("De quién se compra: cambia el precio, la calidad y lo que aguanta lo fresco.")))
        lista.append(Opcion(lambda: tr("Quién repone: {quien}").format(quien=_quien_txt(p, l)), hacer(cambiar_repone), callado=True,
                            ayuda=tr("Intro cambia entre lo que dice Opciones en Cuando se acaba el género, tu encargado sin preguntar, o tú. Sin encargado ni empleados, siempre tú. "
                                     "Con una política activa en Gestión de stock, manda ella.")))
        if p.sis.despensa_campo.si():
            lista.append(Opcion(tr("Al reponer el encargado, primero lo de tu granja: {estado}").format(estado=tr("sí") if c.get("propio") else tr("no")), hacer(cambiar_propio), callado=True,
                                ayuda=tr("Con sí, antes de comprar trae lo que haya en tu granja. Ojo si lo quieres para tu casa o para venderlo.")))
        return lista + [Opcion(tr("Volver"), lambda: app.cerrar(m))]
    m = Menu(app, tr("La cocina de {local}").format(local=l.nombre), ops)
    app.abrir(m)
    return m


def menu_ingredientes(p, l):
    app, cn = p.app, p.sis.cocina_negocios

    def pedir(i):
        def f():
            n = cn.lo_que_falta(l).get(i, 0)
            cn.pedir(l, {i: n} if n else {})
            m.refrescar(False)
        return f

    def texto(i, tope):
        lotes = [x for x in cn.cocina(l)["lotes"] if x["id"] == i]
        t = tr("{cosa}: {n} de {tope} raciones").format(cosa=cn.nombre_ing(i).capitalize(), n=cn.raciones(l, i), tope=tope)
        viene = cn.en_camino(l, i)
        if viene:
            t += ", " + tr("viene más de camino")
        cad = min((x["cad"] for x in lotes if x["cad"]), default=0) if cn.completo() else 0
        return t + (", " + p.cad_txt({"cad": cad}) if cad else "")

    def ops():
        uso = cn.uso(l)
        falta = cn.lo_que_falta(l)
        orden = sorted(uso, key=lambda i: (cn.raciones(l, i) / float(max(1, cn.tope(l, i, uso))), cn.nombre_ing(i)))
        return [Opcion(texto(i, cn.tope(l, i, uso)), pedir(i), callado=True,
                       ayuda=tr("Lo llevan: {platos}.").format(platos=CN.junta(x["nombre"].lower() for x in cn.platos(l) if i in CN.PLATOS[x["id"]])) + " "
                       + (tr("Intro pide {n} raciones por {euros}.").format(n=falta[i], euros=euros(cn.coste(l, {i: falta[i]}))) if i in falta else tr("No hace falta pedir."))) for i in orden
                ] + [Opcion(tr("Volver"), lambda: app.cerrar(m))]
    m = Menu(app, tr("Los ingredientes de {local}. Arriba, lo que más falta").format(local=l.nombre), ops)
    app.abrir(m)
    return m


def menu_platos(p, l):
    app, cn = p.app, p.sis.cocina_negocios

    def cambiar(x):
        def f():
            e = cn._estado(l)
            c = cn._mirar(l, e)
            fuera = list(c.get("fuera") or [])
            if x["id"] in fuera:
                fuera.remove(x["id"])
            elif len(cn.platos(l)) <= 1:
                app.son("error")
                return app.decir(tr("Algo tendrás que servir: deja al menos un plato."), True)
            else:
                fuera.append(x["id"])
            c["fuera"] = fuera
            cn._apuntar(l, e, c)
            app.son("menu_ajuste")
            m.refrescar(False)
            return app.decir(texto(x), True)
        return f

    def texto(x):
        if x["id"] in (cn.cocina(l).get("fuera") or []):
            return tr("{plato}: fuera de la carta").format(plato=x["nombre"])
        falta = cn.falta_para(l, x["id"])
        return tr("{plato}: no se puede servir, falta {lista}").format(plato=x["nombre"], lista=CN.junta(falta)) if falta else tr("{plato}: en la carta").format(plato=x["nombre"])

    def ops():
        return [Opcion((lambda x=x: texto(x)), cambiar(x), callado=True,
                       ayuda=tr("Lleva {lista}. Intro lo quita de la carta o lo vuelve a poner. Lo que quitas no gasta ni hay que reponerlo, pero con menos donde elegir el negocio da algo menos.").format(
                           lista=CN.junta(cn.nombre_ing(i) for i in CN.PLATOS[x["id"]]))) for x in cn.platos(l, True)] + [Opcion(tr("Volver"), lambda: app.cerrar(m))]
    m = Menu(app, tr("Los platos de {local}").format(local=l.nombre), ops)
    app.abrir(m)
    return m


def menu_proveedor(p, l, padre):
    app, cn = p.app, p.sis.cocina_negocios

    def elegir(x):
        def f():
            cn.cocina(l)["prov"] = x["id"]
            app.cerrar(m)
            padre.refrescar(False)
            app.decir(tr("Desde ahora se compra a {nombre}.").format(nombre=x["nombre"]), True)
        return f
    m = Menu(app, tr("A quién se compra"), [
        Opcion(tr("{nombre}: precio, {pct} por ciento; calidad, {cal} de 100").format(nombre=x["nombre"][:1].upper() + x["nombre"][1:], pct=int(CN.num(x, "precio_pct", 100)),
                                                                                     cal=int(CN.num(x, "calidad", 60))), elegir(x), callado=True, ayuda=x.get("desc") or None)
        for x in CN.PROVEEDORES] + [Opcion(tr("Volver"), lambda: app.cerrar(m))])
    app.abrir(m)
    return m
