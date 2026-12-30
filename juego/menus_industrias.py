"""Acceso con teclado a fábricas, tiendas y servicios de barrio."""
from types import SimpleNamespace

from . import almacen_industrial as A, industrias as I, redes_urbanas as R, saneamiento
from . import alivio_actividades
from .formato import euros
from .i18n import tr
from .impactos_urbanos import suspendida
from .menus import Menu, Opcion


def disponible(p):
    return (saneamiento.activo(p) and not p.transicion and not p.jus_preso()
            and not getattr(p, "_combate_interior", None) and p.mundo.tipo not in ("mar", "recinto"))


def opcion(p, seccion=None, anio=None, vigente=None):
    titulo = tr("Fábricas y tiendas locales")
    if anio is not None:
        titulo = tr("Talleres y mercado de {anio}").format(anio=anio)
    elif seccion == "todo":
        titulo = tr("Todos los departamentos locales")
    elif seccion:
        titulo = tr("Producción local. {grupo}").format(grupo=I.GRUPOS[seccion])
    j, mundo = p.j, p.mundo

    def abrir():
        if (p.app.partida is not p or p.j is not j or p.mundo is not mundo
                or (vigente and not vigente()) or not disponible(p)):
            return
        negocio = Comercio(p, anio)
        if anio is not None:
            I.comercio_diario(p, anio)
        if seccion:
            negocio.mostrar(titulo, lambda: negocio.estantes(seccion))
        else:
            negocio.mostrar(titulo, negocio.lista)

    return Opcion(titulo, abrir, ayuda=tr("Consulta las existencias y compra en el mercado. Marca una fábrica para ponerla en marcha."))


def opciones_epoca(p, anio, vigente):
    if not disponible(p) or not I.catalogo(p, anio):
        return []
    return [opcion(p, anio=anio, vigente=vigente)]


def tienda(p, seccion):
    return [opcion(p, seccion)] if disponible(p) and any(
        seccion == "todo" or v["grupo"] == seccion for v in I.catalogo(p).values()) else []


def mostrador(p, validar):
    """La mercancía local se cobra aparte, sin tocar la cesta de los pasillos."""
    if not saneamiento.activo(p) or not I.catalogo(p):
        return []
    titulo = tr("Todos los departamentos locales")

    def abrir():
        if validar() and saneamiento.activo(p):
            comercio = Comercio(p, None, validar)
            comercio.mostrar(titulo, lambda: comercio.estantes("todo"))

    return [Opcion(titulo, abrir, ayuda=tr("Compra una unidad al momento. Tu pedido de los pasillos se conserva."))]


class Comercio:
    def __init__(self, p, anio, validar=None):
        self.validar = validar
        self.p, self.j, self.mundo, self.anio = p, p.j, p.mundo, anio
        self.zona = A.zona(p, anio)
        self.origen = p.app.pila[-1] if p.app.pila else None

    def vigente(self):
        p = self.p
        return (p.app.partida is p and p.mundo is self.mundo and p.j is self.j
                and (disponible(p) if self.validar is None else saneamiento.activo(p) and self.validar())
                and A.zona(p, self.anio) is self.zona
                and (not self.origen or self.origen in p.app.pila))

    def mostrar(self, titulo, filas):
        app = self.p.app

        def preparar(op):
            accion = op.accion

            def ejecutar():
                if not self.vigente() or not app.pila or app.pila[-1] is not menu:
                    return
                aviso = accion()
                if self.vigente() and app.pila and app.pila[-1] is menu:
                    menu.refrescar(False)
                    if isinstance(aviso, str) and aviso:
                        self.p.decir(aviso, True)

            if accion:
                op.accion = ejecutar
            return op

        def opciones():
            items = filas() if self.vigente() else []
            return [preparar(o) for o in items] or [Opcion(tr("Sin existencias"))]

        menu = Menu(app, titulo, opciones)
        app.abrir(menu)

    def catalogo(self):
        return I.catalogo(self.p, self.anio)

    def ir(self, k, nombre):
        p = self.p
        if saneamiento._calle(p):
            p.fijar_gps(*R.punto(p, k), nombre, radio=R.regla(p, "radio", 8))
            p.repetir_gps_suave()

    def donde(self, k, nombre):
        if motivo := suspendida(self.p, k, self.anio):
            return [Opcion(motivo, ayuda=motivo)]
        if self.anio is not None or R.alcance(self.p, k):
            return []
        texto = self.p.situar(*R.punto(self.p, k), nombre)
        return [Opcion(texto, lambda: self.ir(k, nombre),
                       ayuda=tr("Intro marca la ruta. Abre el local de nuevo al llegar."))]

    def lista(self):
        p, anio = self.p, self.anio
        cat = self.catalogo()
        plantas = I.fabricas(p, anio)
        titulo = tr("Almacén, compras y encargos")
        ops = [Opcion(titulo, lambda: self.mostrar(titulo, self.almacen),
                      ayuda=tr("Consulta materiales, encarga ingredientes, carga un vehículo o usa tus compras."))]
        if anio is None:
            nombre = tr("Galería comercial del barrio")
            ops.append(Opcion(nombre, lambda nombre=nombre: self.mostrar(nombre, self.galeria),
                              ayuda=tr("Marca el mercado en el GPS. Allí puedes recorrer todos los departamentos.")))
        for grupo, nombre in I.GRUPOS.items():
            if any(d["grupo"] == grupo for d in cat.values()):
                ops.append(Opcion(nombre, lambda g=grupo, n=nombre: self.mostrar(n, lambda: self.estantes(g)),
                                  ayuda=tr("El comercio y el supermercado venden del mismo estante.")))
        if I.adultos(p) and anio is None:
            for k, n in (("burdel", tr("Burdel")), ("salon", tr("Salón de masajes"))):
                ops.append(Opcion(n, lambda k=k, n=n: self.mostrar(n, lambda: self.local(k, n)),
                                  ayuda=tr("Solo para mayores de edad. Todos los encuentros son voluntarios.")))
        for k, n in I.PLANTAS.items():
            d = next((x for x in cat.values() if x["planta"] == k), None)
            if not d:
                continue
            estado = tr("En propiedad") if k in plantas else euros(d["coste"])
            ops.append(Opcion(f"{n}. {estado}", lambda k=k, n=n: self.mostrar(n, lambda: self.planta(k, n)),
                              ayuda=tr("Compra el taller, elige una línea y contrata personal si lo deseas.")))
        return ops

    def galeria(self):
        ruta = self.donde("bazar", tr("Galería comercial del barrio"))
        if ruta:
            return ruta
        return [Opcion(n, lambda g=g, n=n: self.mostrar(n, lambda: self.estantes(g)), ayuda=tr("Ver el surtido."))
                for g, n in I.GRUPOS.items() if any(d["grupo"] == g for d in self.catalogo().values())]

    def local(self, k, n):
        p = self.p
        if not I.adultos(p):
            return []
        ruta = self.donde(k, n)
        if ruta:
            return ruta

        def atender():
            if motivo := suspendida(p, k):
                return motivo
            if not I.adultos(p) or not R.alcance(p, k) or p.sin_consentimiento():
                return
            if k == "burdel":
                x, y = R.punto(p, k)
                from . import menus_adultos  # el menú del club también conoce los comercios
                menus_adultos.club(p, SimpleNamespace(nombre=n, x=x, y=y))
            elif p.pagar(35):
                alivio = alivio_actividades.pasar(p, .5)
                if self.vigente():
                    alivio_actividades.terminar(p, alivio)
                    p.cambiar_animo(6)
                    return tr("Termina el masaje. Te sientes mejor.")

        if k == "burdel":
            return [Opcion(tr("Entrar en el salón privado"), atender,
                           ayuda=tr("Habla con los acompañantes adultos que estén de turno."))]
        return [Opcion(tr("Masaje de relajación, {e}").format(e=euros(35)), atender,
                       ayuda=tr("Media hora de descanso para aliviar la tensión."))]

    def estantes(self, grupo):
        p, a = self.p, self.anio
        if motivo := suspendida(p, "bazar", a):
            return [Opcion(motivo, ayuda=motivo)]
        ops = []
        for d in self.catalogo().values():
            if grupo not in ("todo", d["grupo"]):
                continue
            texto = tr("{nombre}. Quedan {n}. {e}").format(
                nombre=d["nombre"], n=I.disponibles(p, d, a), e=euros(d["precio"]))
            ops.append(Opcion(texto, lambda d=d: I.adquirir(p, d, a),
                              ayuda=tr("Comprar una unidad. Procedencia, {planta}.").format(planta=I.PLANTAS[d["planta"]])))
        if grupo in ("todo", "intimos") and I.adultos(p):
            for art in p.articulos_intimos():
                if art["id"] not in self.catalogo():
                    ops.append(Opcion(f"{art['nombre']}. {euros(art['precio'])}",
                                      lambda art=art: suspendida(p, "bazar", a) or I.adultos(p) and p.comprar_articulo(art), ayuda=art["desc"]))
        return ops

    def almacen(self):
        p, a = self.p, self.anio
        cat, etiquetas = self.catalogo(), I.nombres(p, a)
        ops = []
        for k, precio in I.PEDIDOS.items():
            if any(k in d["materiales"] for d in cat.values()):
                ops.append(Opcion(tr("Pedir cinco unidades. {nombre}, {e}").format(
                    nombre=etiquetas[k], e=euros(precio * 5)), lambda k=k: I.mayorista(p, k, a),
                    ayuda=tr("Entrega directa en este almacén.")))
        for k, n in A.existencias(p, a).items():
            if n and k in etiquetas:
                ops.append(Opcion(f"{etiquetas[k]}, {n}", ayuda=tr("Material para la producción local.")))
        bolsa = R.cuenta(p).get("compras", {})
        for k, d in cat.items():
            if bolsa.get(k):
                ops.append(Opcion(f"{d['nombre']}, {bolsa[k]}", lambda d=d: I.usar(p, d),
                                  ayuda=tr("Intro permite jugar, leer o consumir dulces. Los demás artículos se conservan.")))
            if a is None and k in I.CARGAS and (bolsa.get(k) or A.existencias(p).get(k)):
                ops.append(Opcion(tr("Cargar para una obra. {nombre}").format(nombre=d["nombre"]),
                                  lambda k=k: I.cargar(p, k), ayuda=tr("Usa un vehículo de carga.")))
        return ops

    def planta(self, k, n):
        ruta = self.donde(k, n)
        if ruta:
            return ruta
        p, a = self.p, self.anio
        lineas = [d for d in self.catalogo().values() if d["planta"] == k]
        if not lineas:
            return []
        f = I.fabricas(p, a).get(k)
        if not f:
            d = lineas[0]
            return [Opcion(tr("Comprar el taller, {e}").format(e=euros(d["coste"])),
                           lambda: I.comprar_planta(p, d, a) if not self.donde(k, n) else None,
                           ayuda=", ".join(x["nombre"] for x in lineas))]
        ops = []
        if f.get("turno"):
            def cancelar():
                f.pop("turno", None)
                return tr("Turnos cancelados.")
            producto = self.catalogo().get(f["turno"], {}).get("nombre", tr("En pausa"))
            ops.append(Opcion(tr("Cancelar turnos. {producto}. {informe}").format(
                producto=producto, informe=f.get("informe", "") if f["turno"] in self.catalogo() else ""), cancelar,
                ayuda=tr("No se cobra por cancelar.")))
        for d in lineas:
            ops.append(Opcion(tr("{nombre}. Almacén, {n}").format(
                nombre=d["nombre"], n=A.existencias(p, a).get(d["id"], 0)), lambda d=d: self.mostrar(d["nombre"], lambda: self.linea(d)),
                ayuda=tr("Producir, contratar, repartir o recoger.")))
        return ops

    def linea(self, d):
        p, a, k = self.p, self.anio, d["planta"]
        etiquetas = I.nombres(p, a)
        materiales = ", ".join(etiquetas.get(i, i) for i in d["materiales"])

        def accion(f, *args):
            return lambda: f(*args) if not self.donde(k, I.PLANTAS[k]) and d["id"] in self.catalogo() else ""

        ayuda = tr("Un equipo por planta. Solo se paga si hay producción. Contratar otra línea sustituye la anterior.")
        if any(i in I.PEDIDOS for i in d["materiales"]):
            ayuda += " " + tr("El personal compra el cacao y la esencia que falten. Coste adicional máximo por tanda, {e}.").format(
                e=euros(sum(I.PEDIDOS.get(i, 0) for i in d["materiales"])))
        ops = [Opcion(tr("Producir {n}. Materiales, {lista}").format(n=d["unidades"], lista=materiales),
                      accion(I.producir, p, d, a), ayuda=tr("Una hora en la calle o una acción en una visita por turnos.")),
               Opcion(tr("Contratar para almacenar. {e} por día").format(e=euros(I.SALARIO)), accion(I.contratar, p, d, False, a), ayuda=ayuda),
               Opcion(tr("Contratar para abastecer la tienda. {e} por día").format(e=euros(I.SALARIO)), accion(I.contratar, p, d, True, a), ayuda=ayuda),
               Opcion(tr("Vender a las tiendas por {e} la unidad").format(e=euros(I.precio(d))),
                      accion(I.distribuir, p, d, a), ayuda=tr("Entrega todas las unidades que quepan."))]
        if d["grupo"] != "insumos" and d["id"] != "cable":
            ops.append(Opcion(tr("Retirar una unidad para ti"), accion(I.adquirir, p, d, a, True),
                              ayuda=tr("No se cobra por recoger lo que produces.")))
        return ops
