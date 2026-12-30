"""Presupuesto municipal del mandato propio. Las cifras del índice de tiendas son reglas de la simulación."""
from . import espiritu_estado, pacifismo, posesion_estado
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


AJ = Ajustes("hacienda_local", {
    "fiscal": 60, "donativos": 18, "honradez": 12, "paz": 10,
    "variacion": 2, "limite": 20, "aprobacion": 4, "prestigio": 2,
})


def opciones(si_no, depende):
    return si_no("hacienda_local", tr("Hacienda municipal y donativos"),
                 tr("En tu mandato puedes pagar obras de tu bolsillo y cambiar los impuestos municipales por donativos. En esta simulación, los precios locales suben con la recaudación y bajan con los donativos. Solo en partidas locales."),
                 depende=depende)


def _cargo(p):
    poder = getattr(getattr(p, "j", None), "poder", None)
    alcalde = poder.get("alcaldia") if isinstance(poder, dict) else None
    return alcalde.get("cargo") if isinstance(alcalde, dict) else None


def vigente(p, mid):
    return (bool(mid) and _cargo(p) == mid and p.cfg["hacienda_local"] and p.cfg["politica_municipal"] == "efectos"
            and p.cfg["alcaldia"] == "todo" and espiritu_estado.local(p) and p.alc_eres_alcalde(mid))


def _localidad(p, mapa):
    m = p.mapas.get(mapa)
    return getattr(m, "localidad", None) or mapa


def mandato(p):
    mid = _cargo(p)
    return mid if vigente(p, mid) and mid == _localidad(p, p.mundo.id) else None


def _puede(p, mid):
    return (vigente(p, mid) and not posesion_estado.activa(p) and not espiritu_estado.en_espiritu(p)
            and p.j.salud > 0 and not p.transicion and not p.jus_preso())


def _cuenta(p, mid):
    titular = p.alc_l(mid)["jugador"]
    if not isinstance(titular.get("hacienda"), dict):
        titular["hacienda"] = {}
    return titular["hacienda"]


def voluntaria(p, mid):
    return vigente(p, mid) and _cuenta(p, mid).get("voluntaria") is True


def exento(p, l):
    return bool(l and _cargo(p) and voluntaria(p, _localidad(p, l.mapa)))


def gravable(p, total, ingresos):
    """Solo se descuenta lo que se ha identificado como ingreso del municipio exento."""
    if not ingresos or not voluntaria(p, _cargo(p)):
        return total
    exentos = sum(n for lid, n in ingresos.items() if n > 0 and exento(p, p.lugares.get(lid)))
    return max(0, total - exentos)


def _entero(d, k, defecto=0):
    return d[k] if type(d.get(k)) is int else defecto


def _indice(p, mid):
    limite = min(50, AJ.entero("limite"))
    return min(limite, max(-limite, _entero(_cuenta(p, mid), "indice")))


def repartir(p, total, ingresos):
    """El desglose fiscal no incorpora fletes ni cambia el destino de los cobros."""
    if voluntaria(p, _cargo(p)):
        return p.repartir_ingresos_negocios(total, desglose_fiscal=ingresos)
    return p.repartir_ingresos_negocios(total)


def factor(p, lid):
    mid = _cargo(p)
    if not vigente(p, mid):
        return 1.
    lugar = p.lugares.get(lid)
    mapa = lugar.mapa if lugar is not None else p.mundo.id
    return 1 + _indice(p, mid) / 100 if _localidad(p, mapa) == mid else 1.


def _honrada(p, mid):
    return not (p.alc_l(mid)["corrupcion"] or p.alc_yo().get("fase") or p.alc_yo().get("inv"))


def porcentaje(p, mid):
    extra = AJ("honradez") + (AJ("paz") if pacifismo.activo(p) else 0) if _honrada(p, mid) else 0
    return min(100, int(AJ("donativos") + extra + p.alc_aprobacion(mid) / 3))


def ingresos(p, mid, total, base):
    if voluntaria(p, mid):
        total = max(0, total - base * min(100, AJ("fiscal")) / 100) + base * porcentaje(p, mid) / 100
    return int(round(total))


def dia(p, mid):
    """El índice avanza una sola vez al cerrar el presupuesto, nunca al consultar el menú."""
    if not vigente(p, mid):
        return
    d = _cuenta(p, mid)
    if _entero(d, "dia", -1) >= p.dia:
        return
    d["dia"] = p.dia
    donativos = voluntaria(p, mid)
    d["indice"] = _indice(p, mid) + (-1 if donativos else 1) * AJ.entero("variacion")
    d["indice"] = _indice(p, mid)
    if not donativos:
        return
    if _honrada(p, mid):
        p._alc_tocar(mid, todos=2 if pacifismo.activo(p) else 1)
    if p.dia - _entero(d, "protesta", -7) >= 7:
        p.po_noticia(tr("La oficina tributaria de {loc} protesta por el cierre de la recaudación. El ayuntamiento publica sus donativos.").format(loc=p.alc_nombre_loc(mid)))
        d["protesta"] = p.dia


def aportar(p, mid, coste, *, donativo=False):
    """Un pago de bolsillo, sin crédito, reembolso ni acceso a la cuenta municipal."""
    if not _puede(p, mid) or type(coste) is not int or coste <= 0 or p.j.dinero < coste:
        p.decir(tr("Necesitas el cargo y el importe completo en el bolsillo."), True)
        return False
    p.j.dinero -= coste
    d = _cuenta(p, mid)
    if donativo:
        l = p.alc_l(mid)
        l["arcas"] = int(l.get("arcas") or 0) + coste
    d["pagado"] = _entero(d, "pagado") + coste
    p.son("caja", cat="interfaz")
    if not donativo or _entero(d, "donado", -1) < p.dia:
        if donativo:
            d["donado"] = p.dia
        p._alc_tocar(mid, todos=AJ("aprobacion"))
        p.cambiar_ciudadania(AJ("prestigio"))
    return True


def pagar_obra(p, mid, coste, propia, error):
    if propia:
        return "" if aportar(p, mid, coste) else tr("No se ha financiado la obra.")
    l = p.alc_l(mid)
    saldo = int(l.get("arcas") or 0)
    if saldo < coste:
        p.app.son("error")
        return error.format(c=coste, a=saldo)
    l["arcas"] = saldo - coste
    return ""


def abrir(p, mid):
    if not _puede(p, mid):
        return
    titular = p.alc_l(mid)["jugador"]

    def actual():
        return (_puede(p, mid) and p.alc_l(mid)["jugador"] is titular
                and p.app.pila and p.app.pila[-1] is menu)

    def resumen():
        if not vigente(p, mid):
            return tr("El mandato ha terminado.")
        cuenta = _cuenta(p, mid)
        saldo = int(p.alc_l(mid).get("arcas") or 0)
        estado = (tr("Sin impuestos municipales. Donativos previstos, {n} por ciento del presupuesto base.").format(n=porcentaje(p, mid))
                  if voluntaria(p, mid) else tr("Recaudación municipal activa."))
        ing, gas = p.alc_cuentas(mid)
        return estado + " " + tr("Arcas, {saldo}. Hoy entran {i} y salen {g}. Índice de precios, {n} sobre 100. Aportaciones propias, {a}. Aprobación, {v} por ciento.").format(
            saldo=euros(saldo), i=euros(ing), g=euros(gas), n=100 + _indice(p, mid),
            a=euros(_entero(cuenta, "pagado")), v=round(p.alc_aprobacion(mid)))

    def cambiar(valor):
        if not actual() or valor == voluntaria(p, mid):
            return
        _cuenta(p, mid)["voluntaria"] = valor
        p.son("notificacion", cat="interfaz")
        menu.refrescar(False)
        p.decir(resumen(), True)

    def donar(n):
        if actual() and aportar(p, mid, n, donativo=True):
            menu.refrescar(False)
            p.decir(resumen(), True)

    def filas():
        filas = [Opcion(resumen, ayuda=tr("El índice afecta a las tiendas de esta localidad. La aprobación, una gestión honrada y el pacifismo animan a donar."))]
        valor = not voluntaria(p, mid)
        filas.append(Opcion(tr("Abolir los impuestos municipales y aceptar donativos") if valor else tr("Restablecer los impuestos municipales"),
                            lambda: cambiar(valor), ayuda=tr("Afecta a la recaudación municipal, a la contribución de las viviendas y a los ingresos identificados de negocios y alquileres locales. Las facturas, las deudas, las multas, las licencias y el fondo social de los trabajadores siguen vigentes.")))
        for importe in (100, 1000, 10000):
            filas.append(Opcion(tr("Donar {n} al ayuntamiento").format(n=euros(importe)), lambda n=importe: donar(n),
                                ayuda=tr("El dinero pasa de tu bolsillo a las arcas. Solo el primer donativo de cada día aumenta tu prestigio.")))
        return filas

    menu = Menu(p.app, tr("Hacienda municipal y donativos"), filas)
    p.app.abrir(menu)
