"""Entrega de trenes y tranvías físicos, con su tripulación y sin duplicarlos."""
from . import nucleo_estado, posesion_estado, vehiculo_nucleo
from .i18n import tr


def guia(p, que, t):
    # Consultar sin crear tripulación ni reemplazar la caché de otro tranvía.
    if t is None or (que == "tren") != (t is getattr(p, "tren", None)):
        return None
    from . import cubiertas
    return cubiertas._estado(p, None, t, crear=False).get("equipo", {}).get("guia")


def solicitar(p, que, t, conductor, miembro, cercano, aceptar):
    """Revalidar vehículo, conductor y parada al confirmar el préstamo o regalo."""
    def vigente():
        actual = cercano()
        return (actual and actual[2] is t and guia(p, que, t) is conductor and not p.transicion
                and p.app.pila and p.app.pila[-1] is p and p.j.salud > 0
                and (t["parado"] if que == "tren" else t["espera"] > 0)
                and not conductor.muerto and conductor.salud > 0 and not conductor.hostil
                and not getattr(conductor, "desaparecido", False)
                and not nucleo_estado.espiritual(p, conductor) and not posesion_estado.controlado(p, conductor)
                and nucleo_estado.ficha(p, conductor) is miembro)

    modelo = "ferro_regional" if que == "tren" else "ferro_tranvia"
    nombre = p.modelos[modelo]["nombre"] if modelo in p.modelos else tr("Tren") if que == "tren" else tr("Tranvía")
    return vehiculo_nucleo.acordar(p, conductor, nombre, vigente, aceptar)


def ocupar(p, cabina, t, tranvia):
    """Retirar el vehículo del tráfico o reservarlo hasta devolver los mandos."""
    sv = cabina.sv
    regalo = sv.get("regalo_nucleo")
    prestamo = sv.get("prestamo_nucleo")
    if t.get("canal") is not None:
        t["canal"].parar()
        t["canal"] = None
    if tranvia:
        if regalo:
            p.tranvias[:] = [otro for otro in p.tranvias if otro is not t]
        else:
            t["a_bordo"] = True
            sv["tranvia_mundo"] = t
    else:
        p.tren = None
    if regalo or not tranvia:
        # Al salir del tráfico, la cabina de préstamo conserva el equipo del tren.
        retirado = getattr(p, "_cabinas_ferro", {}).pop(id(t), None)
        if prestamo:
            cabina._equipo_prestado = retirado
    if prestamo:
        cabina._tren_prestado = None if tranvia else t
        cabina._origen_prestamo = p.mundo


def devolver(p, cabina):
    # El tranvía ya ha recuperado su posición. Un tren no se duplica en otra ciudad.
    if getattr(cabina, "_tren_prestado", None) and p.mundo is cabina._origen_prestamo and p.tren is None:
        p.tren = cabina._tren_prestado
        if getattr(cabina, "_equipo_prestado", None):
            p._cabinas_ferro[id(p.tren)] = cabina._equipo_prestado
