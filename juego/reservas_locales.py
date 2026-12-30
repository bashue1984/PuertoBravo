"""Balance de recursos. Las reservas del subsuelo no incluyen los lotes del almacén."""
from . import estado_redes as ER
from .almacen_industrial import existencias, zona
from .i18n import tr


def catalogo(p, anio=None):
    if not ER.disponible(p):
        return {}
    fecha = ER.era(p) if anio is None else anio
    return {d["id"]: d for d in getattr(p, "datos", {}).get("recursos_mineros", ())
            if d.get("id") and d.get("nombre") and d.get("sitio") in ("cantera", "pozo_mina", "plataforma")
            and type(d.get("desde")) is int and fecha >= d["desde"]
            and all(type(d.get(k)) is int and 1 <= d[k] <= 1000000 for k in ("reserva", "precio", "tanda"))
            and type(d.get("demanda")) is int and 0 <= d["demanda"] <= 1000000}


def estado(p, anio=None):
    return zona(p, anio).setdefault("mineria", {})


def queda(p, d, anio=None):
    return estado(p, anio).get("reservas", {}).get(d["id"], d["reserva"])


def extraer(p, d, n, anio=None):
    anterior = queda(p, d, anio)
    retirado = max(0, min(anterior, n))
    estado(p, anio).setdefault("reservas", {})[d["id"]] = anterior - retirado
    return retirado


def publico(p, k):
    """Un combustible fuera del catálogo de la época mantiene las reglas de la partida."""
    if not ER.disponible(p):
        return True
    falta = zona(p).get("mineria", {}).get("reservas", {}).get(k)
    return falta is None or falta > 0


def entrega_publica(p):
    """El vehículo de un vecino nunca gasta los lotes del jugador ni usa sus trucos."""
    d = catalogo(p).get("crudo")
    return not d or extraer(p, d, 1) > 0


def infinito(p):
    return ER.disponible(p) and p.truco("combustible_infinito")


def gas(p):
    if not ER.disponible(p) or infinito(p):
        return True
    return existencias(p).get("gas", 0) > 0 or ("gas" in catalogo(p) and publico(p, "gas"))


def cocinar(p):
    """Una receta consume una unidad aunque se utilicen los fogones y el horno."""
    if not ER.disponible(p) or infinito(p):
        return
    almacen = existencias(p)
    if almacen.get("gas", 0):
        almacen["gas"] -= 1
    elif (d := catalogo(p).get("gas")):
        extraer(p, d, 1)


def propio(p, n=1):
    return ER.disponible(p) and (infinito(p) or zona(p).get("existencias", {}).get("combustible", 0) >= n)


def repostar(p, coste, n=1):
    """Un lote completo por entrega. No se descuenta nada si no se puede completar la compra."""
    if type(n) is not int or n < 1:
        return False
    if not ER.disponible(p):
        return not coste or p.pagar(coste)
    if infinito(p):
        return True
    if propio(p, n):
        existencias(p)["combustible"] -= n
        return True
    d = catalogo(p).get("crudo")
    if d and queda(p, d) < n:
        p.decir(tr("No hay combustible a la venta. Usa una reserva propia de la refinería."), True)
        return False
    if coste and not p.pagar(coste):
        return False
    if d:
        extraer(p, d, n)
    return True
