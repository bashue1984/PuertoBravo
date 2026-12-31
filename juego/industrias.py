"""Talleres, existencias y distribución por localidad. La tienda y la fábrica comparten cada entrega."""
from collections import Counter

from . import constructor, consumibles, reservas_locales
from . import almacen_industrial as A, estado_redes as ER, familia_cuidados, joyeria, redes_urbanas as R, vestuario
from .formato import euros
from .i18n import tr
from .impactos_urbanos import suspendida


PLANTAS = {
    "textil": tr("Fábrica textil"),
    "jugueteria": tr("Fábrica de juguetes"),
    "joyero": tr("Taller de joyería"),
    "fundicion": tr("Fundición y trefilería"),
    "canteria": tr("Taller de cantería"),
    "muebles": tr("Aserradero y fábrica de muebles"),
    "ceramica": tr("Tejar y alfarería"),
    "papel": tr("Fábrica de papel"),
    "imprenta": tr("Imprenta"),
    "confeccion": tr("Fábrica de ropa"),
    "confiteria": tr("Confitería para adultos"),
    "perfumeria": tr("Perfumería y accesorios íntimos"),
}
GRUPOS = {
    "prendas": tr("Tienda de ropa"),
    "juegos": tr("Juguetería y librería"),
    "joyas": tr("Joyería"),
    "obra": tr("Ferretería y muebles"),
    "insumos": tr("Almacén de suministros"),
    "intimos": tr("Tienda para adultos"),
}
INSUMOS = {
    "madera": tr("Madera"), "fibra": tr("Fibra vegetal"),
    "aceite_ballena": tr("Aceite de ballena"), "cacao_dulce": tr("Cacao azucarado"),
    "esencia": tr("Esencia de flores"), "pescado": tr("Pescado"),
    "carne_caza": tr("Carne de caza"), "combustible": tr("Combustible"),
}
# El mayorista ofrece insumos agrícolas. No sustituye los depósitos de mineral o el bosque.
PEDIDOS = {"esencia": 9, "cacao_dulce": 12}
SALARIO = 8


def adultos(p):
    return p.modo_adulto() and familia_cuidados.jugador_adulto(p)


def catalogo(p, anio=None):
    if not ER.disponible(p):
        return {}
    fecha = ER.era(p) if anio is None else anio
    return {d["id"]: d for d in p.datos.get("industrias", ())
            if d.get("id") and d.get("nombre") and d.get("grupo") in GRUPOS and d.get("planta") in PLANTAS
            and d.get("materiales") and all(type(d.get(k)) is int and d[k] > 0 for k in ("precio", "coste", "unidades"))
            and type(d.get("desde")) is int and d["desde"] <= fecha and (d["grupo"] != "intimos" or adultos(p))}


def nombres(p, anio=None):
    return {**INSUMOS, **{d["id"]: d["nombre"] for d in p.datos.get("recursos_mineros", ())},
            **{k: d["nombre"] for k, d in catalogo(p, anio).items()}}


def fabricas(p, anio=None):
    return A.zona(p, anio).setdefault("industrias", {})


def tienda(p, anio=None):
    return A.zona(p, anio).setdefault("estantes", {})


def disponibles(p, d, anio=None):
    # Primera remesa del comerciante. El resto viene de las líneas locales.
    return tienda(p, anio).get(d["id"], d["unidades"])


def precio(d):
    return max(1, d["precio"] * 2 // 3)


def comprar_planta(p, d, anio=None):
    k = d["planta"]
    if k in fabricas(p, anio) or catalogo(p, anio).get(d["id"]) != d:
        return ""
    if motivo := suspendida(p, k, anio):
        return motivo
    if not p.pagar(d["coste"]):
        return ""
    fabricas(p, anio)[k] = {"tandas": 0}
    return tr("Ahora la planta es tuya.")


def suministros(p, d, anio):
    if anio is not None or ER.era(p) < 1880:
        return True
    return R.suministro(p, "luz") and R.suministro(p, "agua")


def distribuir(p, d, anio=None, limite=None):
    k, stock = d["id"], A.existencias(p, anio)
    if catalogo(p, anio).get(k) != d:
        return ""
    if motivo := suspendida(p, d["planta"], anio) or suspendida(p, "bazar", anio):
        return motivo
    n = min(stock.get(k, 0), 10 * d["unidades"] - disponibles(p, d, anio))
    if limite is not None:
        n = min(n, limite)
    if n <= 0:
        return tr("Sin mercancía o sin espacio en la tienda.")
    stock[k] -= n
    tienda(p, anio)[k] = disponibles(p, d, anio) + n
    p.dar_dinero(n * precio(d))
    return tr("Entregas {n} unidades y cobras {e}.").format(n=n, e=euros(n * precio(d)))


def producir(p, d, anio=None, personal=False):
    f = fabricas(p, anio).get(d["planta"])
    if not f or catalogo(p, anio).get(d["id"]) != d:
        return ""
    if motivo := suspendida(p, d["planta"], anio):
        return motivo
    if personal and f.get("venta") and (motivo := suspendida(p, "bazar", anio)):
        return motivo
    if not suministros(p, d, anio):
        return tr("Falta agua o electricidad.")
    k = d["id"]
    stock = A.existencias(p, anio)
    ingredientes = [i for i in d["materiales"] if i != "carbon" or not reservas_locales.infinito(p)]
    falta = Counter(ingredientes) - Counter(stock)
    compra = 0
    if personal:
        for insumo, precio_unidad in PEDIDOS.items():
            compra += precio_unidad * falta.pop(insumo, 0)
    if falta:
        etiquetas = nombres(p, anio)
        return tr("Faltan materiales. {lista}").format(
            lista=", ".join(f"{etiquetas.get(i, i)}, {n}" for i, n in falta.items()))
    if personal:
        if f.get("turno") != k or f.get("ultimo") == p.dia:
            return ""
        if f.get("venta") and disponibles(p, d, anio) > 9 * d["unidades"]:
            return tr("La tienda está llena.")
        if p.j.dinero < SALARIO + compra or not p.pagar(SALARIO + compra):
            return tr("Falta dinero para el turno.")
        f["ultimo"] = p.dia
    for ingrediente in ingredientes:
        if stock.get(ingrediente, 0):
            stock[ingrediente] -= 1
    stock[k] = stock.get(k, 0) + d["unidades"]
    f["tandas"] += 1
    if personal and f.get("venta"):
        return distribuir(p, d, anio, limite=d["unidades"])
    if not personal:
        p.son("motor_electrico" if (ER.era(p) if anio is None else anio) >= 1880 else "menu_ok", cat="interfaz", vol=.45)
        if anio is None:
            p.pasar_horas(1)
    return tr("Tanda terminada. {nombre}, {n}.").format(nombre=d["nombre"], n=d["unidades"])


def contratar(p, d, vender, anio=None):
    f = fabricas(p, anio).get(d["planta"])
    if not f or catalogo(p, anio).get(d["id"]) != d:
        return ""
    if motivo := suspendida(p, d["planta"], anio):
        return motivo
    f.update(turno=d["id"], venta=vender, informe="")
    return tr("Equipo contratado para el próximo día de actividad.")


def jornada(p, anio=None):
    propias = fabricas(p, anio)
    if not propias:
        return
    actuales = catalogo(p, anio)
    # La materia intermedia puede alimentar una línea posterior en la misma jornada.
    for d in actuales.values():
        f = propias.get(d["planta"])
        if f and f.get("turno") == d["id"] and f.get("ultimo") != p.dia:
            f["informe"] = producir(p, d, anio, personal=True)


def _prenda(p, k):
    return next((x for x in p.datos.get("prendas", ()) if x.get("id") == k), None)


def adquirir(p, d, anio=None, propio=False):
    """Una sola salida del estante o de la fábrica, con destino al inventario apropiado."""
    k, g = d["id"], d["grupo"]
    if catalogo(p, anio).get(k) != d:
        return ""
    if motivo := suspendida(p, d["planta"] if propio else "bazar", anio):
        return motivo
    stock = A.existencias(p, anio)
    n = stock.get(k, 0) if propio else disponibles(p, d, anio)
    if n < 1:
        return tr("Agotado. Abastece la tienda desde la fábrica.")
    art = p.articulo_intimo(k) if g == "intimos" else None
    if g == "prendas":
        pr = _prenda(p, k)
        if not pr or vestuario.es_tuyo(p, "prenda", pr["nombre"]):
            return tr("No necesitas otra prenda igual.")
    if g == "joyas" and (not joyeria.activo(p) or not joyeria.pieza_def(k)):
        return tr("Activa la joyería para guardar la pieza.")
    if art and art.get("duradero") and p.j.intimos.get(k):
        return tr("Ya tienes este artículo.")
    if propio and (g == "insumos" or k == "cable"):
        return ""
    if not propio and not p.pagar(d["precio"]):
        return ""
    if propio:
        stock[k] -= 1
    else:
        tienda(p, anio)[k] = n - 1
    if g == "prendas":
        vestuario.guardar(p, "prenda", pr)
    elif g == "joyas":
        gema = {"piedra": "diamante", "quilates": .45, "calidad": 64} if k == "sortija" else None
        pieza = joyeria.nueva_pieza(p, k, "oro" if gema else "plata", gema, cert=joyeria.certificado(p))
        joyeria.estado(p)["piezas"].append(pieza)
    elif art:
        p.j.intimos[k] = p.j.intimos.get(k, 0) + 1
    elif g == "insumos" or k == "cable":
        stock[k] = stock.get(k, 0) + 1
    else:
        bolsa = ER.cuenta(p).setdefault("compras", {})
        bolsa[k] = bolsa.get(k, 0) + 1
    p.son("caja", cat="interfaz", vol=.5)
    return tr("Recoges {nombre}.").format(nombre=d["nombre"])


def usar(p, d):
    k = d["id"]
    bolsa = ER.cuenta(p).get("compras", {})
    if k not in catalogo(p) or bolsa.get(k, 0) <= 0:
        return ""
    if d["grupo"] == "intimos":
        if not adultos(p):
            return ""
        if not consumibles.conservar(p):
            bolsa[k] -= 1
        p.ha_comido(10)
        p.cambiar_animo(4)
        return tr("Disfrutas de la golosina de cacao.")
    if d["grupo"] == "juegos":
        p.cambiar_animo(4)
        p.pasar_horas(.25)
        return tr("Un rato de ocio con {nombre}.").format(nombre=d["nombre"])
    return ""


CARGAS = {"ladrillo": "ladrillos", "bloque": "arena", "cable": "cable", "acero": "acero", "tablon": "madera"}


def cargar(p, k):
    m = CARGAS.get(k)
    st = A.existencias(p)
    bolsa = ER.cuenta(p).get("compras", {})
    if not m or st.get(k, 0) + bolsa.get(k, 0) < 1:
        return ""
    v, capacidad = constructor.vehiculo_carga(p)
    if v is None or capacidad <= constructor.carga_total(p):
        return tr("Acerca un vehículo de carga con espacio.")
    origen = bolsa if bolsa.get(k) else st
    origen[k] -= 1
    carga = constructor.estado(p)["carga"]
    carga[m] = carga.get(m, 0) + 1
    return tr("Una unidad a bordo para las obras.")


def mayorista(p, k, anio=None):
    if k not in PEDIDOS or not any(k in v["materiales"] for v in catalogo(p, anio).values()):
        return ""
    if not p.pagar(PEDIDOS[k] * 5):
        return ""
    st = A.existencias(p, anio)
    st[k] = st.get(k, 0) + 5
    return tr("Pedido de cinco unidades entregado.")


def comercio_diario(p, anio=None):
    z = A.zona(p, anio)
    if z.get("dia_comercio") == p.dia:
        return
    z["dia_comercio"] = p.dia
    estantes = z.get("estantes", {})
    if estantes and not suspendida(p, "bazar", anio):
        for k, d in catalogo(p, anio).items():
            if k not in estantes or suspendida(p, d["planta"], anio):
                continue
            if d["planta"] not in fabricas(p, anio):
                estantes[k] = max(estantes[k], d["unidades"])
            elif estantes[k]:
                estantes[k] = max(0, estantes[k] - d["unidades"])
    jornada(p, anio)
