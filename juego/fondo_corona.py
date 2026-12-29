"""El reloj y las aportaciones del escudo pertenecen a cada país de la campaña."""
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion

COSTE, TOPE = 50_000_000, 2_500_000
TAQUILLA, GASTOS = 200_000, 50_000
LOTE = 100_000


def _libro(pais):
    e = pais.setdefault("escudo", {})
    for k, v in dict(mes=1, dia=1, saldo=COSTE, cuotas=0, especie=0, funciones=0,
                     patrocinio=0, ayudas=[], pendiente=0, vivienda=0, suministros=0, sanidad=0).items():
        e.setdefault(k, v)
    return e


def _abonar(e, origen, cantidad):
    pago = min(cantidad, e["saldo"])
    e[origen] += pago
    e["saldo"] -= pago
    return pago


def _cerrar(pais, e, mes):
    # Cerrar un mes liquida la función pendiente una sola vez. Los días omitidos no generan funciones.
    _abonar(e, "funciones", e["pendiente"])
    e["pendiente"] = 0
    if not mes and e["dia"] < 30:
        e["dia"] += 1
        return
    e["mes"] += 1
    e["dia"] = 1
    e["ayudas"] = []
    pais["fondos"] += pais["ingresos"]
    cuota = int(pais["fondos"]) // 20
    if e["saldo"]:
        pais["fondos"] -= _abonar(e, "cuotas", min(TOPE, cuota))
    elif pais["servicios"]:
        pais["fondos"] -= cuota
        e["vivienda"] += cuota // 3
        e["suministros"] += cuota // 3
        e["sanidad"] += cuota - 2 * (cuota // 3)


def _resumen(pais, e):
    return tr("{pais}. Escudo activo desde el primer día. Mes {mes}, día {dia}. Quedan {saldo}.").format(
        pais=tr(pais["nombre"]), mes=e["mes"], dia=e["dia"], saldo=euros(e["saldo"]))


def opciones(p, pais, vigente):
    abierto = None

    def abrir():
        nonlocal abierto
        if vigente() and abierto not in p.app.pila:
            abierto = _menu(p, pais, vigente)

    return [Opcion(tr("Libro público del escudo"), abrir,
                   ayuda=tr("El escudo cuesta {coste}. Está activo aunque el país no pueda pagar. Sin intereses ni sanciones. El libro tiene su propio calendario.").format(coste=euros(COSTE)))]


def _menu(p, pais, vigente):
    app, e = p.app, _libro(pais)
    titulo = tr("Libro público del escudo")
    turno = 0

    def valido(n, m):
        return (n == turno and vigente() and pais.get("escudo") is e and menu in app.pila
                and app.pila[-1] is m)

    def actualizar():
        nonlocal turno
        turno += 1
        menu.refrescar(False)
        app.decir(_resumen(pais, e), True)

    def cierre(n, mes):
        if valido(n, menu):
            _cerrar(pais, e, mes)
            actualizar()

    def ayuda(n, tipo):
        if valido(n, menu) and e["saldo"] and tipo not in e["ayudas"]:
            e["ayudas"].append(tipo)
            _abonar(e, "especie", LOTE)
            actualizar()

    def funcion(n):
        if valido(n, menu) and e["saldo"] and not e["pendiente"]:
            e["pendiente"] = (TAQUILLA - GASTOS) // 10
            actualizar()

    def patrocinar(n):
        if not valido(n, menu) or not e["saldo"]:
            return
        importe = e["saldo"]
        aviso = tr("No llevas suficiente efectivo para pagar todo el saldo.")
        if p.j.dinero < importe:
            app.decir(aviso, True)
            return

        def aceptar():
            if not valido(n, confirmacion):
                return
            app.cerrar(confirmacion)
            if not valido(n, menu) or e["saldo"] != importe:
                return
            if p.j.dinero < importe:
                app.decir(aviso, True)
            elif p.pagar_sin_fiar(importe):
                _abonar(e, "patrocinio", importe)
                actualizar()

        pregunta = tr("¿Pagar {importe} de tu dinero en efectivo por el escudo de {pais}?").format(
            importe=euros(importe), pais=tr(pais["nombre"]))
        confirmacion = Menu(app, pregunta, [
            Opcion(tr("Cancelar"), lambda: app.cerrar(confirmacion) if valido(n, confirmacion) else None, ayuda=pregunta),
            Opcion(tr("Sí, pagar el saldo completo"), aceptar, ayuda=pregunta)])
        app.abrir(confirmacion)

    def filas():
        n = turno
        reglas = tr("Al cerrar el mes entra la renta y se paga el 5 por ciento del dinero disponible, hasta {tope} o el saldo pendiente. Tras liquidarlo, el 5 por ciento va a los servicios si están activos.").format(tope=euros(TOPE))
        reloj = tr("Cada mes tiene 30 días. El cierre del mes también liquida el día de hoy. El tiempo de la partida no avanza.")
        yield Opcion(_resumen(pais, e), ayuda=reglas)
        yield Opcion(tr("Tesoro disponible {fondos}. Ingreso mensual {ingresos}.").format(
            fondos=euros(pais["fondos"]), ingresos=euros(pais["ingresos"])), ayuda=reglas)
        yield Opcion(tr("Pagos del tesoro {cuotas}. En especie {especie}. Funciones {funciones}. Patrocinio {patrocinio}.").format(
            cuotas=euros(e["cuotas"]), especie=euros(e["especie"]), funciones=euros(e["funciones"]),
            patrocinio=euros(e["patrocinio"])), ayuda=reglas)
        yield Opcion(tr("Vivienda {vivienda}. Suministros {suministros}. Sanidad {sanidad}.").format(
            vivienda=euros(e["vivienda"]), suministros=euros(e["suministros"]), sanidad=euros(e["sanidad"])), ayuda=reglas)
        yield Opcion(tr("Cerrar el día. Función pendiente de abono {pago}.").format(
            pago=euros(min(e["pendiente"], e["saldo"]))), lambda: cierre(n, False), ayuda=reloj)
        yield Opcion(tr("Cerrar el mes del libro"), lambda: cierre(n, True), ayuda=reloj + " " + reglas)
        if e["saldo"]:
            if not e["pendiente"]:
                yield Opcion(tr("Organizar una función benéfica"), lambda: funcion(n),
                             ayuda=tr("Taquilla {venta}, gastos {gastos}. Al cerrar el día se abona el 10 por ciento del beneficio neto.").format(venta=euros(TAQUILLA), gastos=euros(GASTOS)))
            detalle = tr("La comunidad aporta hasta {importe} en cada categoría una vez al mes.").format(importe=euros(LOTE))
            for k, nombre in (("comida", tr("Ayuda local en alimentos")), ("saber", tr("Ayuda local en conocimientos")),
                              ("medicina", tr("Ayuda local en medicinas"))):
                if k not in e["ayudas"]:
                    yield Opcion(nombre, lambda k=k: ayuda(n, k), ayuda=detalle)
            yield Opcion(tr("Pagar de mi bolsillo el saldo completo"), lambda: patrocinar(n),
                         ayuda=tr("Pago voluntario en efectivo, previa confirmación. No se usa el banco ni el tesoro público."))

    menu = Menu(app, titulo, filas)
    app.abrir(menu)
    return menu
