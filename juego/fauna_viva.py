"""Acciones comunes a encuentros del exterior, de las viviendas y de la parcela."""
from . import alimentos_infinitos, cadena_trofica as red, catalogo_fauna as catalogo, comedor_local
from . import cuaderno_campo as campo, espiritu_estado, estado_infancia
from .i18n import tr
from .menus import Opcion


def activo(p):
    return (red.activa(p) and espiritu_estado.local(p) and espiritu_estado.puede_actuar(p)
            and not p.transicion and p.j.salud > 0 and not estado_infancia.en_curso(p)
            and not p.sis.posesion.vista_remota())


def bolsa(p, clase):
    return campo.archivo(p).setdefault("capturas", {}).setdefault(clase, {})


def cantidad(p, ident, clase):
    n = bolsa(p, clase).get(ident)
    return n if type(n) is int and n > 0 else 0


def guardar(p, ident, clase, cantidad=1):
    if (clase not in ("vivo", "pieza", "carne", "mascota") or type(cantidad) is not int or cantidad < 1
            or not red.activa(p) or not (f := catalogo.ficha(p, ident)) or f["grupo"] == "planta"
            or (clase in ("pieza", "carne") and not f["raciones"]) or (clase == "mascota" and not f.get("adoptable"))):
        return False
    d = bolsa(p, clase)
    d[ident] = d.get(ident, 0) + cantidad
    return True


def gastar(p, ident, clase):
    """El truco conserva las unidades poseídas. No altera los cupos ni el inventario de una tienda."""
    if not activo(p) or not (n := cantidad(p, ident, clase)):
        return False
    if not alimentos_infinitos.activo(p):
        if n == 1:
            del bolsa(p, clase)[ident]
        else:
            bolsa(p, clase)[ident] = n - 1
    return True


def accion(p, titulo, ayuda, fn):
    j, mundo, app = p.j, p.mundo, p.app
    cuerpo = j.comunidad.ciclo_vida.get("jugador")

    def ejecutar():
        if (not app.pila or opcion not in getattr(app.pila[-1], "opciones", ()) or not activo(p)
                or p.j is not j or p.mundo is not mundo or cuerpo is not j.comunidad.ciclo_vida.get("jugador")):
            return
        menu = app.pila[-1]
        mensaje = fn()
        if app.pila and app.pila[-1] is menu and activo(p) and p.j is j and p.mundo is mundo:
            menu.refrescar(False)
            if mensaje:
                p.decir(mensaje, True)

    opcion = Opcion(titulo, ejecutar, ayuda=ayuda)
    return opcion


def estudiar(p, f, anio=None, detalle=""):
    if not activo(p) or not campo.disponible(p):
        return ""
    tema = dict(id="fauna_" + f["id"], tipo="fauna", nombre=f["nombre"], sonido=catalogo.sonido(f),
                detalle=detalle or tr("Observación directa de un ejemplar vivo. Conserva el lugar y el año del estudio."))
    if not campo.guardar(p, campo.lugar(p, anio), tema, "nota"):
        return tr("Ya consta en el archivo de campo.")
    p.son(tema["sonido"], vol=.45, cat="interfaz")
    return tr("Has anotado la observación en tu archivo de campo.")


def opciones_encuentro(p, ident, disponibles, retirar, anio=None, *, detalle="", protegido=False):
    f = catalogo.ficha(p, ident)
    if not f or not activo(p) or not disponibles():
        return []
    nombre = f["nombre"]
    filas = []

    def tomar(tipo):
        if protegido or not disponibles() or not retirar():
            return tr("No hay capturas disponibles. Consulta los cupos y las reservas.")
        p.son(catalogo.sonido(f), cat="interfaz", vol=.45)
        if tipo == "pieza" and not f["raciones"]:
            return tr("Retiras la plaga. No se aprovecha para comer.")
        guardar(p, ident, tipo)
        if tipo == "mascota":
            return tr("Ahora cuidas de este animal. {nombre}.").format(nombre=nombre)
        return tr("En tu inventario, {nombre}. Cantidad, {n}.").format(nombre=nombre, n=cantidad(p, ident, tipo))

    if campo.disponible(p):
        filas.append(accion(p, tr("Estudiar sin capturar"), detalle or tr("Guarda un apunte sin retirar al animal."),
                            lambda: estudiar(p, f, anio, detalle) if disponibles() else ""))
    if protegido:
        filas.append(Opcion(tr("Solo observación. Reserva, especie protegida o cupo agotado.")))
        return filas
    filas.append(accion(p, tr("Capturar con vida"), tr("Guarda el ejemplar vivo en el inventario."), lambda: tomar("vivo")))
    if f.get("adoptable"):
        filas.append(accion(p, tr("Adoptar como mascota"), tr("El animal pasa a estar a tu cuidado."), lambda: tomar("mascota")))
    if f["raciones"] or f["grupo"] == "insecto":
        titulo = tr("Pescar para consumo") if f["grupo"] == "agua" else tr("Cazar para consumo") if f["raciones"] else tr("Eliminar la plaga")
        filas.append(accion(p, titulo, tr("Retira un ejemplar. Si es comestible, puedes despiezarlo en el inventario."), lambda: tomar("pieza")))
    return filas


def despiece(p, ident):
    f = catalogo.ficha(p, ident)
    if not f or not f["raciones"] or not gastar(p, ident, "pieza"):
        return ""
    guardar(p, ident, "carne", f["raciones"])
    p.son("cesta", cat="interfaz")
    return tr("Despiece de {nombre}. Raciones obtenidas, {n}.").format(nombre=f["nombre"], n=f["raciones"])


def consumir(p, f):
    if not activo(p) or not f["raciones"] or not cantidad(p, f["id"], "carne"):
        return
    plato = dict(nombre=tr("Guiso de {nombre}").format(nombre=f["nombre"]), precio=0, hambre=45, sed=5, salud=12)
    comedor_local.comprar(p, plato, cobrar=lambda total: gastar(p, f["id"], "carne"))()


def cuidar(p, f, presa=""):
    ident = f["id"]
    if not activo(p) or not cantidad(p, ident, "mascota"):
        return ""
    if presa and (presa not in f.get("presas", ()) or not gastar(p, presa, "vivo")):
        return ""
    d = bolsa(p, "vinculos")
    d[ident] = min(100, d.get(ident, 0) + (10 if presa else 3))
    p.son(catalogo.sonido(f), cat="interfaz", vol=.4)
    return tr("Tu mascota, {nombre}. Confianza, {n} de 100.").format(nombre=f["nombre"], n=d[ident])


def mascotas(p, f, anio):
    yield accion(p, tr("Pasar tiempo con tu mascota"), tr("Aumenta la confianza de este animal."), lambda: cuidar(p, f))
    for presa in f.get("presas", ()):
        if cantidad(p, presa, "vivo") and (alimento := catalogo.ficha(p, presa)):
            yield accion(p, tr("Dar de comer. {nombre}").format(nombre=alimento["nombre"]),
                         tr("Usa una captura viva para alimentar a tu mascota."), lambda k=presa: cuidar(p, f, k))
