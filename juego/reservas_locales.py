"""Balance de recursos. Las reservas del subsuelo no incluyen los lotes del almacén."""
from . import estado_redes as ER, conservacion_urbana as CU, equipos_mineros as EM
from .equipos_mineros import catalogo
from .almacen_industrial import existencias, zona
from .i18n import tr


def operativa(p, d, anio=None):
    return all(CU.abierto(p, k, anio) for k in EM.claves(d))


def estado(p, anio=None):
    return zona(p, anio).setdefault("mineria", {})


def queda(p, d, anio=None):
    return estado(p, anio).get("reservas", {}).get(d["id"], d["reserva"])


def extraer(p, d, n, anio=None):
    if not operativa(p, d, anio):
        return 0
    anterior = queda(p, d, anio)
    retirado = max(0, min(anterior, n))
    estado(p, anio).setdefault("reservas", {})[d["id"]] = anterior - retirado
    return retirado


def publico(p, k):
    """Un combustible fuera del catálogo de la época mantiene las reglas de la partida."""
    if not ER.disponible(p):
        return True
    falta = zona(p).get("mineria", {}).get("reservas", {}).get(k)
    if falta is not None and falta <= 0:
        return False
    estado = CU._leer(p).get("estado", {})
    if not estado.get("equipo:" + k, 100) or not estado.get("plataforma", 100):
        d = catalogo(p).get(k)
        if d and not operativa(p, d):
            return False
    return True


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
    if d and (not operativa(p, d) or queda(p, d) < n):
        p.decir(tr("No hay combustible a la venta. Usa una reserva propia de la refinería."), True)
        return False
    if coste and not p.pagar(coste):
        return False
    if d:
        extraer(p, d, n)
    return True
