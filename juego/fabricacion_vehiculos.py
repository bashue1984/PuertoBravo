"""Fabricación local con componentes, dinero y tiempo reales."""
import math

from . import empresa_temporal as ET, espiritu_estado as E, ciclo_vida as C, realismo_vehiculos as RV
from . import epocas, rehabilitacion as RH, vehiculos_epocas as VE, alivio_actividades as AA
from . import recursos_infinitos as RI
from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion

AJ = Ajustes("fabricacion_vehiculos", {
    "componentes_por_cien_kg": 2, "coste_pct": 10, "horas": 8,
    "masa_minima": 100, "precio_minimo": 1000,
})


def _numero(n, defecto):
    return float(n) if isinstance(n, (float, int)) and not isinstance(n, bool) and math.isfinite(n) and n > 0 else defecto


def coste(modelo):
    masa = _numero(modelo.get("masa"), AJ("masa_minima"))
    valor = _numero(modelo.get("valor"), _numero(modelo.get("precio"), AJ("precio_minimo")))
    return (max(1, math.ceil(masa / 100 * AJ("componentes_por_cien_kg"))),
            max(1, math.ceil(valor * AJ("coste_pct") / 100)),
            max(1., AJ("horas")))


def disponible(p, modelo):
    return (modelo.get("id") in p.modelos and
            (epocas.vale_en(modelo, epocas.actual(p), "vehiculo")
             or ET.conocido(p, "vehiculo", modelo["id"]) or VE.prototipo(p, modelo["id"]) is not None))


def motivo(p, l, modelo):
    if (not E.local(p) or not E.puede_actuar(p) or C.edad(p) < 18 or p.j.salud <= 0
            or not RH.restaurado(p, l) or not RH.ficha(l)["reciclaje"] or not RH._aqui(p, l)):
        return tr("Debes estar en tu fábrica restaurada para fabricar un vehículo.")
    if p.modelos.get(modelo.get("id")) is not modelo or not disponible(p, modelo):
        return tr("Ese modelo todavía no se fabrica aquí. Trae un ejemplar de otra época o introduce su plano.")
    if modelo.get("barco") and VE.puerto(p) is None:
        return tr("No hay un embarcadero disponible en esta época.")
    piezas, euros, _ = coste(modelo)
    if not RI.hay(p, piezas=piezas):
        return tr("No tienes los componentes necesarios.")
    if p.j.dinero < euros:
        return tr("No tienes dinero suficiente para fabricar ese vehículo.")
    return ""


def fabricar(p, l, modelo):
    razon = motivo(p, l, modelo)
    if razon:
        p.decir(razon, True)
        return None
    recibo = ET.preparar(p, "vehiculo", modelo["id"], lugar=l, motivo="fabricacion")
    if recibo is None:
        return None
    piezas, euros, horas = coste(modelo)
    if AA.pasar(p, horas, recibo) is None:
        return None
    # El reloj puede cambiar de cuerpo, agotar fondos o completar otro encargo.
    if not ET.vigente(p, recibo) or motivo(p, l, modelo):
        return None
    if not p.pagar_sin_fiar(euros):
        return None
    if not RI.gastar(p, piezas=piezas):
        p.j.dinero += euros
        return None
    x, y = p.mundo.punto_libre(l.x, l.y)
    v = p.crear_vehiculo(modelo["id"], x, y, 0, None)
    p.mio_sec += 1
    v.mio, v.mio_n, v.propio = True, p.mio_sec, True
    v.cerrado = False
    VE.ident(v)
    if modelo.get("barco"):
        ficha = p._veh_fuera_dict(v)
        RV.guardar_vehiculo(v, ficha, movimiento=True)
        VE.amarrar(p, ficha, {"modelo": modelo["id"], "nombre": v.nombre, "astillero": {}})
        p.quitar_vehiculo(v)
    else:
        p.ultimo_veh = v
    ET.confirmar(p, recibo)
    p.j.stats["vehiculos_fabricados"] = p.j.stats.get("vehiculos_fabricados", 0) + 1
    p.son("mision_ok", cat="interfaz")
    p.decir(tr("Fabricas {nombre} con {piezas} componentes y {euros} euros. El ejemplar queda estacionado, o amarrado si es un barco, y su modelo puede producirse en ambas épocas.").format(
        nombre=v.nombre, piezas=piezas, euros=euros), True)
    return v


def menu(p, l):
    jugador, cuerpo, mapa = p.j, C.cuerpo(p), p.mundo

    def hacer(modelo):
        if p.j is jugador and C.cuerpo(p) is cuerpo and p.mundo is mapa and E.local(p):
            fabricar(p, l, modelo)
            if p.j is jugador and C.cuerpo(p) is cuerpo and p.mundo is mapa:
                m.refrescar(False)

    def opciones():
        if not E.local(p) or p.j is not jugador or C.cuerpo(p) is not cuerpo or p.mundo is not mapa:
            return []
        ops = []
        for modelo in p.modelos.values():
            if not disponible(p, modelo):
                continue
            piezas, euros, horas = coste(modelo)
            ops.append(Opcion(tr("{nombre}: {piezas} componentes, {euros} euros y {horas} horas").format(
                nombre=modelo["nombre"], piezas=piezas, euros=euros, horas=horas),
                lambda modelo=modelo: hacer(modelo),
                ayuda=tr("Fabrica un ejemplar real. Consume componentes y dinero después del tiempo de trabajo, si sigues siendo la misma persona en la misma fábrica. El éxito conserva su plano; cancelar o carecer de recursos no lo descubre.")))
        return ops
    m = Menu(p.app, tr("Fabricación de vehículos"), opciones)
    p.app.abrir(m)


def opciones_fabrica(p, l):
    if not RH.restaurado(p, l) or not RH.ficha(l)["reciclaje"]:
        return []
    return [Opcion(tr("Fabricar un vehículo"), lambda: menu(p, l),
        ayuda=tr("Consulta los modelos de esta época, los planos introducidos y los prototipos que has traído. Cada ejemplar requiere componentes, dinero y tiempo."))]
