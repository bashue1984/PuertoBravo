"""Un único catálogo para el inventario, las armerías y los trucos locales."""
from . import equipo_frente as E, infancia_pertenencias, trucos_armas
from .datos_equipo_fs import ARMAS, CLASES, VEHICULOS
from .i18n import tr
from .menus import Menu, Opcion
from .caja_articulos import CajaArticulos


def opcion(p, **opciones):
    if not E.defensa_propia.local(p) or "fs_fusil" not in p.armas_d or infancia_pertenencias.menor(p):
        return []
    if not (opciones.get("comprar") or opciones.get("truco") or
            any(i.startswith("fs_") for i in p.j.armas) or E.disponible(p, "botiquin") or
            p.j.comunidad.nucleo.get("material_frente", {}).get("equipo")):
        return []
    return [Opcion(tr("Equipo de Frente Sonoro"), lambda: abrir(p, **opciones))]


def abrir(p, al_elegir=None, comprar=None, factor=1., precio=None, truco=False):
    app, j = p.app, p.j
    raiz = len(app.pila)
    padre = app.pila[-1] if raiz else None
    armas = {k: p.armas_d["fs_" + k] for k in ARMAS if "fs_" + k in p.armas_d and
             (comprar or truco or "fs_" + k in j.armas)}
    extras = {k: E.nombre(f[0]) for k, f in ARMAS.items() if f[1] in ("observar", "herramienta")}
    extras.update(bengala=tr("Bengala"), detector=tr("Detector"), sacos=tr("Sacos de arena"),
                  alambrada=tr("Alambrada"), bunker=tr("Búnker"), nido=tr("Nido de ametralladora"))

    def vigente():
        return (app.partida is p and p.j is j and E.defensa_propia.local(p) and
                (not raiz or len(app.pila) >= raiz and app.pila[raiz - 1] is padre))

    def elegir(k):
        if not vigente():
            return
        a = armas[k]
        i = a["id"]
        if comprar:
            if i in j.armas and a["tipo"] == "cuerpo":
                return app.decir(tr("Ya tienes esta arma."), True)
            return comprar(a)()
        if truco:
            if not trucos_armas.pendiente(p, i):
                p.dar_arma(i, a.get("balas", 0))
                p.truco_hecho(a["nombre"])
        elif i in j.armas:
            while len(app.pila) > raiz:
                app.cerrar(app.pila[-1])
            al_elegir()
            p.elegir_arma(i)

    def etiqueta(k):
        a = armas[k]
        txt = a["nombre"]
        if comprar:
            if a["id"] not in j.armas:
                return txt + ", " + str(precio(a)[0])
            if a["tipo"] != "cuerpo":
                return txt + ", " + tr("Munición") + ", " + str(int(a["precio_balas"] * factor))
        if a["id"] == j.arma:
            txt += tr(", en la mano")
        return txt

    def armar(c):
        if not vigente():
            return
        for k in CLASES[c][1]:
            if k in extras:
                adquirir(k)
            elif k in armas and not trucos_armas.pendiente(p, "fs_" + k):
                p.dar_arma("fs_" + k, armas[k].get("balas", 0))
        p.truco_hecho(E.nombre(CLASES[c][0]))

    def adquirir(k):
        if not E.disponible(p, k):
            E.estado(p).setdefault("equipo", []).append(k)

    def usar(k):
        if not vigente():
            return
        if truco:
            adquirir(k)
            return p.truco_hecho(extras[k])
        app.decir(E.usar(p, k), True)

    def vehiculo(k):
        if not vigente():
            return
        if k is None:
            E.estado(p).pop("puesto", None)
            return app.decir(tr("Puesto original"), True)
        n = E.nombre(VEHICULOS[k][0])
        if VEHICULOS[k][1] == "fijo":
            if truco:
                adquirir(k)
            if E.disponible(p, k):
                E.estado(p)["puesto"] = k
                if truco:
                    p.truco_hecho(n)
                app.decir(n + ". " + tr("Usa F en un puesto fijo de la base."), True)
        elif truco:
            if E.entregar(p, k):
                p.truco_hecho(n)
            else:
                app.decir(tr("Sal al exterior. Los barcos se entregan en el mar y los vehículos terrestres en tierra."), True)

    def lista(titulo, filas):
        if not vigente():
            return
        if len(filas) > 28:
            paginas = []
            for i in range(0, len(filas), 24):
                grupo = filas[i:i + 24]
                nombre = str(i + 1) + " – " + str(i + len(grupo)) + ". " + grupo[0].texto
                paginas.append(Opcion(nombre, lambda g=grupo: lista(titulo, g)))
            filas = paginas
        app.abrir(Menu(app, titulo, filas))

    def catalogo(titulo, claves):
        if not vigente():
            return

        def filas():
            caja = CajaArticulos(p, lambda: menu)
            ops = [caja.arma(Opcion(lambda k=k: etiqueta(k), lambda k=k: elegir(k), ayuda=armas[k]["desc"]),
                             armas[k], factor, precio, permiso=vigente) for k in claves]
            if len(ops) > 28:
                grupos = []
                for i in range(0, len(ops), 24):
                    parte = claves[i:i + 24]
                    nombre = str(i + 1) + " – " + str(i + len(parte)) + ". " + ops[i].texto
                    grupos.append(Opcion(nombre, lambda parte=parte: catalogo(titulo, parte)))
                ops = grupos
            return ops + caja.cierre()

        menu = Menu(app, titulo, filas)
        app.abrir(menu)

    def grupo(titulo, filas):
        if filas:
            ops.append(Opcion(titulo, lambda: lista(titulo, filas)))

    ops = []
    if truco:
        grupo(tr("Clases de soldado"), [Opcion(E.nombre(v[0]), lambda k=k: armar(k)) for k, v in CLASES.items()])
    if not comprar:
        grupo(tr("Equipo de campaña"), [Opcion(n, lambda k=k: usar(k)) for k, n in extras.items()
                                       if truco or E.disponible(p, k)])
        for medio, titulo in (("fijo", tr("Puestos fijos")), ("tierra", tr("Vehículos terrestres")),
                              ("aire", tr("Aeronaves")), ("agua", tr("Embarcaciones"))):
            filas = [Opcion(E.nombre(f[0]), lambda k=k: vehiculo(k))
                     for k, f in VEHICULOS.items() if f[1] == medio and
                     (truco or (medio == "fijo" and E.disponible(p, k)))]
            if filas and medio == "fijo":
                filas.insert(0, Opcion(tr("Puesto original"), lambda: vehiculo(None)))
            grupo(titulo, filas)
    if j.veh and not comprar:
        grupo(tr("Armamento de este vehículo"), [Opcion(lambda k=k: etiqueta(k), lambda k=k: elegir(k))
              for k in j.veh.modelo.get("armas_fs", ()) if k in armas])
    for tipo, titulo in (("fuego", tr("Armas de fuego")), ("explosivo", tr("Explosivos")), ("cuerpo", tr("Cuerpo a cuerpo"))):
        claves = [k for k, a in armas.items() if a["tipo"] == tipo]
        if comprar and claves:
            ops.append(Opcion(titulo, lambda titulo=titulo, claves=claves: catalogo(titulo, claves)))
        else:
            grupo(titulo, [Opcion(lambda k=k: etiqueta(k), lambda k=k: elegir(k), ayuda=armas[k]["desc"])
                           for k in claves])
    lista(tr("Equipo de Frente Sonoro"), ops)
