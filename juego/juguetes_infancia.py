"""La juguetería comparte mercancía con la galería y la fábrica. Solo se ofrecen juegos."""
from contextvars import ContextVar

from . import conservacion_urbana as CU, estado_redes as ER, industrias as I, menus_infancia
from .cesta_compras import CestaCompras, MAXIMO_UNIDADES
from .formato import euros
from . import apoyo_economico as AE
from .i18n import tr
from .menus import Menu


ID = "visita_jugueteria"
# Solo durante s.realizar. No se guarda un menú, una cesta o un pedido pendiente en una partida.
_COMPRA = ContextVar("pedido_jugueteria", default=None)


def _oferta(p):
    return {k: d for k, d in I.catalogo(p).items() if d["grupo"] == "juegos"}


def _tutor(s):
    compras = s.p.sis.infancia_compras
    if compras.autonoma(ID):
        return True
    tutor = compras._tutor()
    return tutor["id"] if tutor else None


def disponible(s):
    return (s.activa() and s.datos.get("fase") == "infancia" and 0 <= s.edad < 18
            and ER.disponible(s.p) and CU.abierto(s.p, "bazar") and bool(_oferta(s.p)))


def _cantidades(p, fichas):
    return {k: max(0, min(MAXIMO_UNIDADES, I.disponibles(p, d))) for k, d in fichas.items()}


def _coste(p, pedido, precios):
    fichas = _oferta(p)
    maximos = _cantidades(p, fichas)
    if not pedido or any(type(n) is not int or not 1 <= n <= maximos.get(k, 0)
                         or fichas[k]["precio"] != precios.get(k) for k, n in pedido.items()):
        return None
    return sum(precios[k] * n for k, n in pedido.items())


def _agotado():
    return tr("La juguetería espera otra entrega. Conservas tu dinero.")


def excursion(s):
    """Se llama al confirmar la salida. El plan automático pide todas las unidades de cada juego."""
    p = s.p
    if not disponible(s) or s._muerto() or not _tutor(s):
        return ""
    contexto = _COMPRA.get()
    if contexto:
        origen, pedido, precios, vigente = contexto
        if origen is not s or not vigente():
            return ""
    elif s.avanzando:
        fichas = _oferta(p)
        precios = {k: d["precio"] for k, d in fichas.items()}
        pedido = {k: n for k, n in _cantidades(p, fichas).items() if n}
    else:
        return ""
    total = _coste(p, pedido, precios)
    if total is None:
        return _agotado()
    if p.j.dinero < total:
        AE.completar(p, total)
    falta = max(0, total - p.j.dinero)
    if falta and not (s.avanzando or s.datos.get("inicio_prision")):
        return tr("Te falta dinero para esta cesta.")
    if falta:
        # El mismo fiado familiar que las compras de comida al empezar en prisión.
        h = p.hon()
        if not h["fiado"]:
            h["fiado_dia"] = p.dia
        h["fiado"] += falta
        p.j.dinero = 0
    elif not p.pagar_sin_fiar(total):
        return ""
    bolsa = ER.cuenta(p).setdefault("compras", {})
    fichas, tienda = _oferta(p), I.tienda(p)
    for k, n in pedido.items():
        tienda[k] = I.disponibles(p, fichas[k]) - n
        bolsa[k] = bolsa.get(k, 0) + n
    if not any(_cantidades(p, fichas).values()):
        p.sis.infancia_compras.registrar_agotada(ID)
    p.son("caja", cat="interfaz", vol=.5)
    texto = tr("Juguetería. Recoges {n} artículos por {importe}.").format(
        n=sum(pedido.values()), importe=euros(total))
    if falta:
        texto += " " + tr("La familia deja a deber {importe}.").format(importe=euros(falta))
    return texto


def abrir(s, ficha, menu):
    if (ficha.get("id") != ID or not menus_infancia.vigente(s, menu)
            or s.avanzando or not disponible(s)):
        return
    p, tutor = s.p, _tutor(s)
    if not tutor:
        p.decir(tr("Para ir a la juguetería necesitas compañía o permiso para ir por tu cuenta."), True)
        return
    jugador, mundo, dia, datos = p.j, p.mundo, p.dia, s.datos
    fichas = _oferta(p)
    precios = {k: d["precio"] for k, d in fichas.items()}
    maximos = _cantidades(p, fichas)
    if not any(maximos.values()):
        return p.decir(_agotado(), True)

    def vigente():
        return (p.app.partida is p and p.j is jugador and p.mundo is mundo and s.datos is datos
                and p.dia == dia and not s.avanzando and p.app.pila[-2:] == [menu, tienda]
                and disponible(s) and _tutor(s) == tutor)

    def pagar(pedido):
        if not vigente():
            return False
        total = _coste(p, pedido, precios)
        if total is None:
            p.decir(_agotado(), True)
            return False
        if not datos.get("inicio_prision") and not AE.alcanza(p, total):
            p.decir(tr("Te falta dinero para esta cesta."), True)
            return False
        marca = _COMPRA.set((s, pedido, precios, vigente))
        try:
            r = s.realizar(ID)
        finally:
            _COMPRA.reset(marca)
        if p.app.pila and p.app.pila[-1] is tienda:
            p.app.cerrar(tienda)
            if menus_infancia.vigente(s, menu):
                menus_infancia.resultado(s, r)
                menu.refrescar(False)
        return r["ok"]

    cesta = CestaCompras(p.app, pagar, vigente)
    opciones = [cesta.opcion(k, tr(d["nombre"]), precios[k], maximos[k]) for k, d in fichas.items()]
    opciones.append(cesta.todo())
    titulo = tr("Juguetería. Tienes {importe}.").format(importe=euros(p.j.dinero))
    ayuda = tr("Solo hay juguetes y libros. La fábrica y las tiendas comparten existencias.")
    if datos.get("inicio_prision"):
        ayuda += " " + tr("La familia compra a crédito si falta dinero.")
    tienda = Menu(p.app, titulo, opciones, intro=ayuda)
    p.app.abrir(tienda)
