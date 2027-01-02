"""Procedencia comercial por título canónico; las consultas no mueven bienes."""
from . import premisas_identidad as PI, espiritu_estado as E, posesion_estado as PE
from .i18n import tr
from . import pacifismo, titulos_comerciales, hacienda_local as HL, nucleo_estado as NE

TIPOS = ("exportacion", "contrabando", "taller_armas")
_CLASES = {}


def configurar(tipos):
    _CLASES.clear()
    _CLASES.update({t["id"]: t for t in tipos})


def modo_inicial(p, l):
    if l is None:
        return "legal"
    if l.tipo in TIPOS:
        return "criminal"
    if any(getattr(p.j, k, {}).get(l.id, {}).get("tapadera") for k in ("empresa", "locales")):
        return "criminal"
    especial = l.get("especial")
    tipo = next((t for t in p.datos.get("tipos_negocio_mas", [])
                 if isinstance(t, dict) and t.get("id") == especial), _CLASES.get(especial, {}))
    if tipo.get("ilegal"):
        return "criminal"
    return "mixto" if tipo.get("produccion") or tipo.get("produccion_nombre") or l.get("discoteca") else "legal"


def origen(p, l):
    """Un mostrador y una puerta de otra época usan el mismo título que su sede."""
    r = PI.origen(p, l)
    if r is None or getattr(p, "lugares", {}).get(getattr(r, "id", None)) is not r:
        return None
    if r.tipo in TIPOS or r.tipo == "negocio":
        return r
    comercio = getattr(getattr(p, "sis", None), "comercio_local", None)
    return (comercio.negocio(r) if comercio else None) or r


def datos(p):
    return getattr(getattr(p.j, "comunidad", None), "negocios_operacion", {})


def firma(p, l):
    r = origen(p, l)
    if r is None or p.lugares.get(r.id) is not r:
        return (None, "legal", -1)
    f = datos(p).get("modos", {}).get(r.id, {})
    modo = f.get("modo")
    if modo not in ("legal", "criminal", "mixto"):
        modo = modo_inicial(p, r)
    return (r.id, modo, f.get("generacion", 0))


def criminal(p, l):
    return firma(p, l)[1] == "criminal"


def convertido(p, l):
    return bool(datos(p).get("modos")) and firma(p, l)[2] > 0


def procedencia(p, l):
    ident, modo, generacion = firma(p, l)
    return {"negocio": ident, "modo": modo, "generacion": generacion}


def ingreso(p, l, cantidad):
    """Clasifica solo el abono que este negocio acaba de entregar al dueño."""
    if cantidad > 0 and actividad(p, l):
        p.hon_negro(cantidad)


def actividad(p, l, antes=False):
    """Un local sin conversión conserva sus actividades nativas mixtas."""
    return criminal(p, l) if convertido(p, l) else antes


def legalizado(p, l):
    return convertido(p, l) and not criminal(p, l)


def titular(p, l):
    r = origen(p, l)
    if r is None or r.tipo in ("casa", "monumento"):
        return False
    if r.tipo in TIPOS:
        return r.id in (p.j.imperio or {}).get("locales", ())
    if p.j.locales.get(r.id, {}).get("modo") == "propio":
        return True
    return (r.id in p.j.propiedades and
            (r.tipo == "negocio" or p.sis.comercio_local.negocio(r) is r
             or p.j.rehabilitaciones.get(r.id, {}).get("restaurado", False)))


def en_venta(p, l):
    return (l.tipo in TIPOS and E.local(p) and E.puede_actuar(p) and not PE.activa(p)
            and p.lugares.get(l.id) is l and not p.transicion and p.j.salud > 0
            and not p.imp_tuyo(l) and l.id not in p.j.propiedades
            and E.finito(l.get("precio")) and l.get("precio") > 0
            and l.id not in (p.j.trucos or {}).get("deudas", {})
            and not any(c.get("lugar") == l.id for c in p.j.creditos))


def registrar(p, l, *, tramitar=True, precio=None):
    """Conserva un solo título, incluido cuando se compra con financiación."""
    vendedor = p.sis.patrimonio_epocas.titular_nucleo(l) if tramitar and NE.miembros(p) else None
    if l.tipo in TIPOS:
        p.imp()["locales"].append(l.id)
        p.j.stats["locales_crimen"] = p.j.stats.get("locales_crimen", 0) + 1
    else:
        p.j.propiedades.append(l.id)
        if l.tipo == "negocio":
            titulos_comerciales.completar(p)
    if vendedor:
        p.sis.patrimonio_epocas.venta_nucleo(l, vendedor, l.get("precio", 0) if precio is None else precio)


def disponible(p, l):
    return (E.local(p) and E.puede_actuar(p) and not PE.activa(p) and not p.transicion
            and p.j.salud > 0 and titular(p, l)
            and (l.tipo not in TIPOS or not p.imp_precintado(l)))


def cambiar(p, l, modo, antes):
    r = origen(p, l)
    if (r is None or not disponible(p, r) or firma(p, r) != antes
            or modo not in ("legal", "criminal") or modo == antes[1]):
        return False
    if modo == "criminal" and pacifismo.avisar(p):
        return False
    d = datos(p).setdefault("modos", {}).setdefault(r.id, {})
    d.update(modo=modo, generacion=antes[2] + 1)
    if modo == "legal":
        for estado in (p.j.empresa, p.j.locales):
            if r.id in estado:
                estado[r.id]["tapadera"] = False
    return True


def articulo(p, l):
    catalogo = {x["id"]: x for x in p.datos.get("operacion_negocio", ()) if isinstance(x, dict) and x.get("id")}
    a = catalogo.get(l.tipo, catalogo.get("general"))
    if (a and a.get("nombre") and all(type(a.get(k)) is int and a[k] > 0 for k in ("coste", "venta"))):
        return a


def ficha(p, l):
    return datos(p).get("modos", {}).get(firma(p, l)[0], {})


def oferta(p, l):
    """Un pedido diario por título. El cambio de modo no renueva el cupo."""
    ident, modo, gen = firma(p, l)
    if gen < 1:
        return None
    a = articulo(p, p.lugares[ident])
    f = ficha(p, l)
    lote = f.get("lotes", {}).get(modo)
    if lote:
        return (ident, modo, gen, p.dia, "vender", lote["nombre"], lote["venta"])
    if a and f.get("ultimo") != p.dia:
        return (ident, modo, gen, p.dia, "comprar", a["nombre"], a["coste"], a["venta"])


def tramitar(p, l, pedido):
    r = origen(p, l)
    if not pedido or r is None or not disponible(p, r) or oferta(p, r) != pedido:
        return False
    _, modo, _, dia, accion, nombre, importe = pedido[:7]
    if modo == "criminal" and pacifismo.avisar(p):
        return False
    f = ficha(p, r)
    if accion == "comprar":
        if not E.finito(p.j.dinero) or p.j.dinero < importe:
            p.decir(tr("No llevas efectivo suficiente para este lote."), True)
            return False
        lote = dict(procedencia(p, r), nombre=nombre, coste=importe, venta=pedido[7], dia=dia)
        p.j.dinero -= importe
        f.setdefault("lotes", {})[modo] = lote
        f["ultimo"] = dia
    else:
        lote = f["lotes"].pop(modo)
        f["ultima_venta"] = dict(lote, dia_venta=dia)
        ingreso(p, r, importe)
        p.dar_dinero(importe)
    return True


def reservar(p, lid, cantidad):
    if cantidad > 0 and actividad(p, p.lugares.get(lid)):
        cajas = datos(p).setdefault("cajas", {})
        cajas[lid] = cajas.get(lid, 0) + cantidad


def retirar(p, lid, saldo, extra=False):
    """El saldo previo conserva su procedencia incluso si la tienda cambió de modo."""
    marcado = min(saldo, datos(p).get("cajas", {}).pop(lid, 0))
    if marcado > 0:
        p.hon_negro(marcado + (marcado // 10 if extra else 0))


def repartir(p, ingresos):
    """Solo se clasifica el abono real, descontados embargo y límite de cada caja."""
    if pacifismo.activo(p):
        ingresos = {lid: n for lid, n in ingresos.items() if not criminal(p, p.lugares.get(lid))}
    if p.j.cobro_negocios != "recoger":
        from . import plantas_comerciales as PL
        ingresos = {lid: PL.repartir(p, lid, n) for lid, n in ingresos.items()}
    total = sum(ingresos.values())
    if total <= 0 or not datos(p).get("modos"):
        return HL.repartir(p, total, ingresos)
    j = p.j
    antes = dict(j.cajas)
    saldo = j.dinero + j.banco
    recoger = j.cobro_negocios == "recoger"
    HL.repartir(p, total, ingresos)
    if recoger:
        for lid in ingresos:
            reservar(p, lid, j.cajas.get(lid, 0) - antes.get(lid, 0))
    else:
        abonado = min(total, max(0, j.dinero + j.banco - saldo))
        sucio = sum(n for lid, n in ingresos.items() if actividad(p, p.lugares.get(lid)))
        if abonado and sucio > 0:
            p.hon_negro(int(abonado * min(total, sucio) // total))
