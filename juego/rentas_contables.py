"""El mismo abono de alquileres para medianoche y liquidaciones acumuladas."""
from . import hacienda_local as HL


def abonar_rentas(p, total, ingresos=None):
    if total > 0:
        p.hon()["caja"] = p.hon().get("caja", 0) + HL.gravable(p, total, ingresos)
        total -= p._hon_embargar(total)
        p.j.dinero += total
        p.j.stats["dinero_ganado"] += total
        p.son("dinero", cat="interfaz", vol=0.6)
    else:
        p.j.dinero = max(0, p.j.dinero + total)
    return total
