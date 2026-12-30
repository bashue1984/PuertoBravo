"""De la captura a la mesa. La red de reparto comunica el mar con las localidades de una misma época."""
from . import cadena_trofica, catalogo_fauna, comedor_local, estado_redes as R
from .formato import euros
from .i18n import tr
from .menus import Opcion


def _fecha(p, anio):
    return R.era(p) if anio is None else anio


def _activo(p, anio):
    return cadena_trofica.activa(p) and _fecha(p, anio) >= -300000


def _red(p, anio, crear=False):
    clave = str(_fecha(p, anio))
    return _tabla(_tabla(R.cuenta(p), "abastos_fauna", crear), clave, crear)


def _tabla(origen, clave, crear=False):
    if not isinstance(origen.get(clave), dict):
        if not crear:
            return {}
        origen[clave] = {}
    return origen[clave]


def _unidades(tabla, clave):
    n = tabla.get(clave)
    return n if type(n) is int and n > 0 else 0


def _planta(p, sitio, anio):
    # Las averías también activan las necesidades de los clientes que consultan esta carta.
    from . import conservacion_urbana as CU, redes_urbanas
    if not CU.abierto(p, sitio, anio):
        return False
    return (anio is not None or R.era(p) < 1880 or p.mundo.tipo == "mar"
            or redes_urbanas.red_publica(p, "luz") and redes_urbanas.red_publica(p, "agua"))


def precio(p, ident, clase, destino, anio=None):
    """Se vende una sola unidad, ya sea una ración, la pieza entera o el animal vivo."""
    if not _activo(p, anio) or ident == "tortuga":
        return 0
    f = catalogo_fauna.ficha(p, ident)
    if not f.get("raciones"):
        return 0
    if destino == "restaurante" and clase == "carne":
        return f["precio"]
    if destino == "fabrica" and clase in ("carne", "pieza") and _planta(p, "f_carne", anio):
        n = f["raciones"] if clase == "pieza" else 1
        return max(1, f["precio"] * 3 // 4) * n
    if (destino == "matadero" and clase == "vivo" and f["grupo"] in ("tierra", "aire", "reptil", "roedor")
            and _planta(p, "f_matadero", anio)):
        return max(1, f["precio"] * f["raciones"] // 2)
    return 0


def destinos(p, ident, clase, anio=None):
    antiguo = _fecha(p, anio) < 1880
    textos = {
        "restaurante": tr("Vender al comedor por {e}") if antiguo else tr("Vender al restaurante por {e}"),
        "fabrica": tr("Vender al obrador por {e}") if antiguo else tr("Vender a la fábrica de alimentos por {e}"),
        "matadero": tr("Vender al matadero por {e}"),
    }
    return {k: texto.format(e=euros(n)) for k, texto in textos.items() if (n := precio(p, ident, clase, k, anio))}


def entregar(p, ident, clase, destino, anio=None, *, npc=False, cantidad=1):
    """El proveedor descuenta su unidad. La planta despacha las raciones del lote una vez, sin duplicar la materia prima."""
    if type(cantidad) is not int or cantidad < 1:
        return ""
    importe = precio(p, ident, clase, destino, anio) * cantidad
    if not importe:
        return ""
    f = catalogo_fauna.ficha(p, ident)
    n = cantidad if clase == "carne" else f["raciones"] * cantidad
    red = _red(p, anio, True)
    cocina = _tabla(red, "cocina", True)
    cocina[ident] = _unidades(cocina, ident) + n
    if destino != "restaurante":
        sitio = "f_matadero" if destino == "matadero" else "f_carne"
        informe = _tabla(red, sitio, True)
        informe[ident] = _unidades(informe, ident) + n
    texto = tr("La cocina recibe {n} raciones de {nombre}.").format(n=n, nombre=f["nombre"])
    if npc:
        return texto
    p.dar_dinero(importe)
    return texto + " " + tr("Cobras {importe} por el lote.").format(importe=euros(importe))


def envios(p, sitio):
    """Las entregas son de terceros, no lotes que el dueño pueda cobrar otra vez."""
    if sitio not in ("f_matadero", "f_carne") or not _activo(p, None):
        return []
    tabla = _tabla(_red(p, None), sitio)
    ventas = {k: n for k in tabla if (n := _unidades(tabla, k))}
    if not ventas:
        return []
    lista = ", ".join(tr("{nombre}, {n}").format(nombre=f["nombre"], n=n)
                      for k, n in ventas.items() if (f := catalogo_fauna.ficha(p, k)))
    return [Opcion(tr("Envíos a los restaurantes. Raciones, {n}").format(n=sum(ventas.values())),
                   ayuda=tr("Producción de la red de esta época ya entregada a los restaurantes. {lista}.").format(lista=lista))]


def ofertas(p, anio=None, factor=1.0):
    """Cada especie conserva su nombre incluso tras el procesado industrial."""
    if not _activo(p, anio):
        return
    stock = _tabla(_red(p, anio), "cocina")
    for k in stock:
        f = catalogo_fauna.ficha(p, k)
        n = _unidades(stock, k)
        if not n or k == "tortuga" or not f.get("raciones"):
            continue
        if f["grupo"] == "agua":
            plato = tr("Caldereta de {nombre}")
        elif f["grupo"] in ("insecto", "gusano"):
            plato = tr("Crujiente de {nombre}")
        else:
            plato = tr("Estofado de {nombre}")
        yield k, plato.format(nombre=f["nombre"]), n, max(1, int(f["precio"] * 2 * factor))


def _consumir(p, ident, anio):
    stock = _tabla(_red(p, anio), "cocina")
    if not _unidades(stock, ident):
        return False
    stock[ident] -= 1
    if not stock[ident]:
        del stock[ident]
    return True


def restaurante(p, l):
    if l.tipo in ("comida", "pizzeria", "bar", "taberna", "restaurante", "hotel", "marisqueria"):
        return True
    return any(f.get("lugar") == l.id and "mesa" in f.get("modos", ())
               for f in p.datos.get("comercios_historicos", ()) if isinstance(f, dict))


def guarnicion(p, l, oferta):
    """El restaurante sirve a un vecino que ya pagó. Una bebida o una mera consulta no vacía la cocina."""
    if (oferta.get("accion") != "comer" or not oferta.get("hambre") or not oferta.get("precio")
            or oferta.get("especialidad") or not restaurante(p, l)):
        return
    plato = next(ofertas(p), None)
    if plato and _consumir(p, plato[0], None):
        oferta["especialidad"] = plato[0]
        oferta["hambre"] = min(100, oferta["hambre"] + 8)


def opciones(p, origen, factor, anio=None):
    return comedor_local.carta_limitada(
        p, origen, tr("Especialidades de pesca y caza"),
        tr("Cada plato descuenta una ración entregada por ti, por la plantilla o por otros proveedores de esta época."),
        tr("No quedan especialidades. Vende más raciones a la cocina."),
        lambda: ofertas(p, anio, factor()), lambda ident: _consumir(p, ident, anio), lambda: _activo(p, anio))


def opciones_epoca(p, anio):
    return opciones(p, None, lambda: 1.0, anio) if anio is not None else []
