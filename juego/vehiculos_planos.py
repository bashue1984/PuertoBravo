"""Un plano de vehículo solo se descubre al confirmar una venta real."""
from . import empresa_temporal as ET


def vendido(p, l, v):
    d = ET.consultar(p).get("vehiculos", {}).get("instancias", {}).get(getattr(v, "_rv_id", None))
    if not isinstance(d, dict) or d.get("era") != ET.epoca(p) or d.get("modelo") != v.modelo["id"]:
        return False
    if d.get("venta"):
        return False
    recibo = ET.preparar(p, "vehiculo", v.modelo["id"], lugar=l,
        evento="desguace:" + v._rv_id, motivo="venta_desguace")
    if recibo is None:
        return False
    d["venta"] = True
    return ET.confirmar(p, recibo)

