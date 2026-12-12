"""Fianzas respaldadas: cada botella tiene una serie y se paga una sola vez."""
import uuid

from .recursos_oficios import AJ
from . import mochila

OBJETO = "botella_retornable"


def estado(b):
    e = b.setdefault("envases", {"v": 1, "caja": 0, "series": {}})
    if (not isinstance(e, dict) or e.get("v") != 1 or type(e.get("caja")) is not int
            or e["caja"] < 0 or not isinstance(e.get("series"), dict)):
        return None
    for k, r in e["series"].items():
        if (not isinstance(k, str) or not isinstance(r, dict)
                or r.get("estado") not in ("llena", "vacia", "mochila", "devuelta")
                or type(r.get("importe")) is not int or r["importe"] < 0
                or type(r.get("dia")) is not int or not isinstance(r.get("hogar"), str)):
            return None
    pendiente = sum(r["importe"] for r in e["series"].values() if r["estado"] != "devuelta")
    return e if pendiente == e["caja"] else None


def emitir(s, b, hogar, cantidad):
    e = estado(b)
    precio = int(AJ("fianza_envase"))
    if e is None or b["clientes"].get(hogar, 0) < precio * cantidad:
        return False
    b["clientes"][hogar] -= precio * cantidad
    e["caja"] += precio * cantidad
    for _ in range(cantidad):
        e["series"][uuid.uuid4().hex] = {"hogar": hogar, "importe": precio, "dia": s.p.dia, "estado": "llena"}
    return True


def consumir(s):
    b = s._libro()
    if b is None:
        return
    if "envases" not in b:
        return
    e = estado(b)
    if e is None:
        return
    producto = s.configuracion()["producto"]
    for r in e["series"].values():
        if r["estado"] != "llena" or s.p.dia <= r["dia"]:
            continue
        lotes = b["despensas"].get(r["hogar"], [])
        lote = next((l for l in lotes if l.get("id") == producto and l.get("n", 0) > 0), None)
        if lote is not None:
            lote["n"] -= 1
            lotes[:] = [l for l in lotes if l.get("n", 0) > 0]
            r["estado"] = "vacia"


def disponibles(s, hogar):
    b = s._libro()
    e = estado(b) if b and "envases" in b else None
    return [serie for serie, r in e["series"].items()
            if r["hogar"] == hogar and r["estado"] == "vacia"] if e else []


def recoger(s, l, solicitud):
    if not s._vigente(l, solicitud):
        return s._resultado(False, "contexto")
    series = disponibles(s, l.id)
    if not series or OBJETO not in mochila.CATALOGO:
        return s._resultado(False, "pedido")
    peso = mochila.CATALOGO[OBJETO]["peso"]
    n = min(len(series), int(s.p.moc_libre() / max(.001, peso)))
    if n <= 0:
        return s._resultado(False, "capacidad")
    series = series[:n]

    def cambiar(b):
        e = estado(b)
        if s.p.moc_libre() < n * peso:
            raise ValueError("capacidad cambiada durante la recogida")
        for serie in series:
            r = e["series"][serie]
            r["estado"] = "mochila"
            s.j.mochila.append({"id": OBJETO, "serie_envase": serie, "valor": 0, "robado": False})
    return s._commit(l, solicitud, cambiar, s._resultado(True, "envases_recogidos", cantidad=n))


def devolver(s, l, solicitud):
    if not s._vigente(l, solicitud) or l.id != s.configuracion()["deposito"]:
        return s._resultado(False, "contexto")
    e = estado(s._libro())
    if e is None:
        return s._resultado(False, "deposito")
    aceptados, vistos = [], set()
    for x in s.j.mochila:
        serie = x.get("serie_envase") if isinstance(x, dict) and x.get("id") == OBJETO else None
        r = e["series"].get(serie) if isinstance(serie, str) else None
        if serie not in vistos and r is not None and r["estado"] == "mochila":
            aceptados.append((x, serie))
            vistos.add(serie)
    total = sum(e["series"][serie]["importe"] for _, serie in aceptados)
    if not aceptados or e["caja"] < total:
        return s._resultado(False, "pedido")

    def cambiar(b):
        # La copia transaccional contiene objetos equivalentes, no las referencias originales.
        e = estado(b)
        for original, serie in aceptados:
            x = next(x for x in s.j.mochila if x.get("id") == OBJETO and x.get("serie_envase") == serie)
            s.j.mochila.remove(x)
            e["series"][serie]["estado"] = "devuelta"
        e["caja"] -= total
        s.p.dar_dinero(total)
    return s._commit(l, solicitud, cambiar,
        s._resultado(True, "envases_devueltos", cantidad=len(aceptados), precio=total))
