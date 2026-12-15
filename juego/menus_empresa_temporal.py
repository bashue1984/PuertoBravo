"""El móvil prepara carga y consulta las empresas de ambas épocas."""
from . import empresa_temporal as ET, carga_epocas as C
from . import ciclo_vida, espiritu_estado as E
from .i18n import tr
from .menus import Menu, Opcion


def opciones_movil(p, *, solo_inmuebles=False):
    ayuda = (tr("Compra y administra edificios de la otra época, incluidos monumentos, sin viajar. Los títulos adquiridos se conservan entre tus dos vidas; cada retorno real desde 1929 liquida los alquileres contratados y negocios operativos.")
             if solo_inmuebles else tr("Prepara mercancía para tu próximo viaje, administra inmuebles y consulta los planos introducidos en ambas épocas."))
    return [Opcion(tr("Empresa entre épocas"), lambda: abrir(p, solo_inmuebles=solo_inmuebles), ayuda=ayuda)]


def abrir(p, *, solo_inmuebles=False):
    from . import patrimonio_epocas, vehiculos_epocas, produccion_objetos
    def opciones():
        if solo_inmuebles:
            return patrimonio_epocas.opciones_movil(p)
        return ([Opcion(tr("Preparar o recuperar carga"), lambda: carga(p),
            ayuda=tr("Elige existencias reales que viajan contigo. Lo no seleccionado sigue perteneciendo a su cuerpo original.")),
            Opcion(tr("Planos compartidos"), lambda: planos(p),
                ayuda=tr("Consulta los productos realmente introducidos o fabricados. Mirar el catálogo no desbloquea nada."))]
            + patrimonio_epocas.opciones_movil(p) + vehiculos_epocas.opciones_transporte(p)
            + produccion_objetos.opciones_movil(p))
    p.app.abrir(Menu(p.app, tr("Empresa entre épocas"), opciones, espiritu=E.observador(p)))


def carga(p):
    j, cuerpo, era = p.j, ciclo_vida.cuerpo(p), ET.epoca(p)
    menu = None

    def vigente():
        return (p.app.partida is p and p.j is j and ciclo_vida.cuerpo(p) is cuerpo
                and ET.epoca(p) == era and p.app.pila and p.app.pila[-1] is menu)

    def hacer(funcion, *args, **kw):
        if vigente():
            bien = funcion(p, *args, **kw)
            p.decir(tr("Carga actualizada.") if bien else tr("No se puede mover esta carga ahora. Revisa el espacio y las armas que ya llevas."), True)
            menu.refrescar(False)

    def nombre(tipo, ident):
        categoria = "objeto" if tipo == "valor" else tipo
        return (ET.definicion(p, categoria, ident) or {}).get("nombre", ident)

    def fila(tipo, ident, pieza, n=1):
        etiqueta = pieza.get("nombre", ident) if tipo == "plato" else nombre(tipo, ident)
        return Opcion(tr("Preparar {nombre}: {n}.").format(nombre=etiqueta, n=n),
            lambda: hacer(C.guardar, tipo, ident, pieza=pieza),
            ayuda=tr("Aparta esta existencia de tu inventario para el próximo cruce real. Puedes recuperarla antes de viajar. No la copia ni desbloquea producción."))

    def opciones():
        ops = []
        for ident, pieza in j.armas.items():
            if ident not in ("punos", "pies"):
                ops.append(fila("arma", ident, pieza))
        for tipo, inventario in (("objeto", j.objetos), ("sustancia", j.sustancias)):
            for ident, n in inventario.items():
                if C._cantidad(n) and ET.definicion(p, tipo, ident) is not None:
                    ops.append(fila(tipo, ident, n, n))
        for pieza in j.mochila:
            ops.append(fila("valor", pieza["id"], pieza))
        for pieza in j.encima:
            if C._cantidad(pieza.get("n")):
                tipo = "plato" if pieza.get("plato") else "producto"
                ops.append(fila(tipo, pieza.get("plato") or pieza["id"], pieza, pieza["n"]))
        for entrada in C.consultar(p):
            if entrada.get("cuerpo") == cuerpo["id"] and entrada.get("era") == era:
                ops.append(Opcion(tr("Recuperar carga: {nombre}.").format(
                    nombre=(entrada["datos"].get("nombre", entrada["ident"]) if entrada["tipo"] == "plato"
                            else nombre(entrada["tipo"], entrada["ident"]))),
                    lambda ident=entrada["id"]: hacer(C.retirar, ident),
                    ayuda=tr("Devuelve esta pieza exacta si hay espacio. Si ya tienes el mismo modelo de arma, guarda primero el que llevas; ninguna pieza se destruye.")))
        return ops or [Opcion(tr("No hay carga disponible."))]
    menu = Menu(p.app, tr("Carga entre épocas"), opciones)
    p.app.abrir(menu)


def planos(p):
    def opciones():
        ops = []
        for categoria, entradas in ET.consultar(p).get("planos", {}).items():
            for ident, plano in entradas.items():
                d = ET.definicion(p, categoria, ident)
                if d is not None:
                    ops.append(Opcion(tr("{nombre}. Producción disponible en 1929 y en el presente.").format(nombre=d.get("nombre", ident)),
                        ayuda=tr("Un resultado real desbloqueó este plano. Los talleres siguen necesitando recursos, tiempo y existencias.")))
        return ops or [Opcion(tr("Todavía no has introducido planos entre épocas."),
                              ayuda=tr("Introduce una muestra o completa una fabricación real para compartir su plano entre 1929 y el presente."))]
    p.app.abrir(Menu(p.app, tr("Planos compartidos"), opciones, espiritu=True))
