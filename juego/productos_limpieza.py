"""Droguería: un único inventario de usos para casa, lavandería y equipo personal."""
from . import estado_redes, espiritu_estado, hacienda_local as HL, maquinas_limpieza as ML, posesion_estado
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def _activo(p):
    return (estado_redes.disponible(p) and espiritu_estado.puede_actuar(p) and not posesion_estado.activa(p)
            and not espiritu_estado.en_espiritu(p) and p.j.salud > 0)


def catalogo(p):
    filas = []
    vistos = set()
    for d in p.datos.get("productos_limpieza", ()):
        if (isinstance(d, dict) and isinstance(d.get("id"), str) and d["id"] and d["id"] not in vistos
                and all(isinstance(d.get(k), str) and d[k].strip() for k in ("nombre", "desc"))
                and isinstance(d.get("tareas"), list) and all(isinstance(k, str) for k in d["tareas"])
                and all(type(d.get(k)) is int and 0 < d[k] <= limite for k, limite in (
                    ("precio", 10000), ("dosis", 10000), ("dano", 10000), ("alcance", 100), ("cadencia", 60)))):
            filas.append(d)
            vistos.add(d["id"])
    return filas


def _armario(p):
    datos = estado_redes.cuenta(p)
    if not isinstance(datos.get("productos"), dict):
        datos["productos"] = {}
    return datos["productos"]


def _usos(p, ident):
    n = _armario(p).get(ident)
    return n if type(n) is int and n > 0 else 0


def disponibles(p, tarea=None):
    if not _activo(p):
        return []
    return [dict(d, usos=n) for d in catalogo(p) if (tarea is None or tarea in d["tareas"]) and (n := _usos(p, d["id"]))]


def gastar(p, ident, tarea):
    if any(d["id"] == ident for d in disponibles(p, tarea)):
        armario = _armario(p)
        armario[ident] -= 1
        if not armario[ident] and tarea != "arma" and p.j.arma == "envase_" + ident and ML.es_producto(p, p.j.arma):
            p.j.arma = "punos"
        return True
    p.decir(tr("No te queda ese producto para esta tarea."), True)
    return False


def tienda(p, l):
    if not _activo(p):
        return []
    tipo = p.tipo_tienda(l)
    if not tipo or tipo["id"] == "panaderia":
        return []
    mundo = p.mundo

    def precio(d):
        return max(1, round(d["precio"] * HL.factor(p, l.id)))

    def comprar(d, importe):
        if (not _activo(p) or p.mundo is not mundo or not p.app.pila or p.app.pila[-1] is not menu
                or d not in catalogo(p) or precio(d) != importe or not p.pagar(importe)):
            return
        ident = d["id"]
        n = _usos(p, ident) + d["dosis"]
        _armario(p)[ident] = n
        menu.refrescar(False)
        p.decir(tr("{nombre}. Te quedan {n} usos.").format(nombre=d["nombre"], n=n), True)

    def filas():
        return [Opcion(tr("{nombre}, {precio} por {n} usos. Tienes {saldo}").format(
            nombre=d["nombre"], precio=euros(precio(d)), n=d["dosis"], saldo=_usos(p, d["id"])),
            lambda d=d, importe=precio(d): comprar(d, importe), callado=True, ayuda=d["desc"]) for d in catalogo(p)]

    titulo = tr("Droguería y productos de limpieza")
    menu = Menu(p.app, titulo, filas, intro=tr("Intro compra un envase y lo paga al momento."))
    return [Opcion(titulo, lambda: p.app.abrir(menu),
                   ayuda=tr("Detergentes, lejía y otros productos para casa y la colada. Elige uno y pulsa Intro para comprarlo."))]


def inventario(p):
    def lista():
        if not disponibles(p):
            return [Opcion(tr("No te quedan productos de limpieza."),
                           ayuda=tr("Se venden en supermercados, tiendas de barrio, bazares y gasolineras."))]
        return [Opcion(tr("{nombre}. Te quedan {n} usos.").format(nombre=d["nombre"], n=d["usos"]),
                       ayuda=d["desc"]) for d in disponibles(p)] + ML.opciones_productos(p)
    return Opcion(tr("Mis productos de limpieza"), lambda: p.app.abrir(Menu(p.app, tr("Mis productos de limpieza"), lista)),
                  ayuda=tr("Consulta los envases y usos restantes o elige un producto para llevar en la mano."))


def tareas_casa(casa, l, faltan, obtener_menu):
    p = casa.p
    filas = []

    def hacer(d, tarea):
        menu = obtener_menu()
        if (not casa.activa() or l.id not in casa.mias() or not p.app.pila or p.app.pila[-1] is not menu
                or not any(f in menu.opciones for f in filas)
                or casa.suciedad(l.id, tarea) <= 0):
            return
        if gastar(p, d["id"], tarea["id"]):
            texto = casa.limpiar(l, [tarea], rendimiento=2)
            menu.refrescar(False)
            p.decir(texto + " " + tr("{nombre}. Te quedan {n} usos.").format(nombre=d["nombre"], n=_usos(p, d["id"])), True)

    for d in disponibles(p):
        for tarea in faltan:
            if tarea["id"] in d["tareas"]:
                filas.append(Opcion(tr("{tarea} con {nombre}. Usos, {n}").format(tarea=tarea["nombre"], nombre=d["nombre"], n=d["usos"]),
                                    lambda d=d, t=tarea: hacer(d, t), callado=True,
                                    ayuda=tr("Gastas un uso y completas la tarea en la mitad de tiempo.")))
    return filas
