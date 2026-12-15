"""Información y surtidor del vehículo de un cuerpo poseído, con su propio bolsillo."""
import math

import pygame

from . import combustible as C, control_actor, encuentros, energia_vehiculos
from . import inventario_npc, mundo, navegacion_interiores, vehiculos_electricos as EL
from .formato import euros
from .i18n import tr
from .menus import Opcion


def informar(p, q, v, tecla):
    rumbo = tr("Vas hacia el {cardinal}").format(cardinal=mundo.cardinal(v.rumbo)) + "."
    if tecla == pygame.K_k:
        return rumbo
    if tecla == pygame.K_c:
        return p.mundo.describir(v.x, v.y) + ". " + rumbo
    salud = tr("{nombre}: salud {salud}.").format(nombre=q.nombre, salud=int(q.salud))
    vehiculo = p.vehiculo_estado_txt(v) if tecla == pygame.K_w else p.altura_txt(v)
    if v.modelo.get("vuela"):
        vehiculo += tr(" Queroseno: {porcentaje} por ciento.").format(porcentaje=int(v.queroseno))
    return salud + " " + vehiculo.strip() if vehiculo else salud


def _surtidor(p, q, v):
    s = p.sis.posesion
    if (s.actor() is not q or s.vehiculo_dirigido() is not v or not s.autorizada()
            or control_actor.inmovil(p, q) or p.truco_tiempo(1.) <= 0 or p.transicion
            or p.mapas.get(p.mundo.id) is not p.mundo or getattr(q, "mapa", p.mundo.id) != p.mundo.id
            or any(getattr(q, k, None) is not None for k in ("po_id", "pe_id", "id_red"))
            or not navegacion_interiores.vehiculo_repostable(p, v)
            or abs(v.vel) > .5 or v.ardiendo >= 0 or getattr(v, "arranque_npc", 0.) > 0
            or p.mundo.tipo in ("recinto", "interior", "mar") or getattr(p, "_combate_interior", None)):
        return None
    l = p.surtidor_cercano()
    if (l is None or l.mapa != p.mundo.id or p.lugares.get(l.id) is not l
            or p.mundo.lugares.get(l.id) is not l or not C.tiene_surtidor(l)
            or math.hypot(v.x - l.x, v.y - l.y) > 16 or q.dist(l.x, l.y) > 16
            or not p.lugar_abierto(l) or not encuentros.local_abierto(p, l, cliente=True)[0]):
        return None
    return l


def _oferta(p, v, l):
    precio = EL.precio_kwh(l) if EL.electrico(v.modelo) else C.precio_litro(l)
    falta = C.capacidad(v) - p.litros(v)
    if not math.isfinite(precio) or precio <= 0 or not math.isfinite(falta) or falta < .5:
        return None
    return v.conductor_npc["recibo"], EL.electrico(v.modelo), precio, falta


def opciones(p, q, v, vigente):
    """Una oferta fija por parada. Se vuelve a comprobar antes de pagar."""
    def actual():
        return vigente() and p.sis.posesion.vehiculo_dirigido() is v

    def estado():
        if actual():
            p.decir(informar(p, q, v, pygame.K_w), True)

    ops = [Opcion(tr("Estado del vehículo del cuerpo"), estado,
                  ayuda=tr("Escucha su velocidad, estado y reservas. Se consulta el vehículo de esta persona."))]
    if (v.modelo.get("barco") or v.modelo.get("vuela") or energia_vehiculos.electrico(v)
            or C.deposito(v.modelo) <= 0 or not p.gasta(v)):
        return ops

    l = _surtidor(p, q, v)

    def buscar():
        if actual():
            lugar = p.surtidor_cercano()
            p.decir(p.situar(lugar.x, lugar.y, lugar.nombre) if lugar is not None else
                    tr("No hay surtidores en este mapa."), True)

    ops.append(Opcion(tr("Localizar la gasolinera más cercana"), buscar,
                      ayuda=tr("Detente a menos de 16 metros de un surtidor abierto y vuelve a abrir el menú del cuerpo para ver los precios.")))
    oferta = _oferta(p, v, l) if l is not None else None
    if oferta is None:
        return ops
    _, electrico, tarifa, falta = oferta

    def opcion(cantidad):
        importe = max(1, int(round(cantidad * tarifa)))
        titulo = (tr("Cargar {cantidad} kWh en {lugar} por {precio}") if electrico else
                  tr("Repostar {cantidad} litros en {lugar} por {precio}"))

        def aceptar():
            if not actual():
                return
            if _surtidor(p, q, v) is not l or _oferta(p, v, l) != oferta:
                p.decir(tr("La oferta ya no es válida. Vuelve a abrir el menú del cuerpo."), True)
                return
            if not inventario_npc.pagar(p, q, importe):
                p.decir(tr("El cuerpo no tiene dinero suficiente para repostar."), True)
                return
            # El repostaje nativo conserva el sonido y la capacidad real. La caja del jugador no interviene.
            if not p.repostar(v, cantidad, gratis=True):
                q.dinero += importe
                q.tr_bolsillo["dinero"] = q.dinero
                p.decir(tr("El vehículo no admite la carga. Se ha devuelto el dinero al cuerpo."), True)
                return
            p.sis.posesion._cerrar_menus()
            p.decir(tr("{nombre} paga {precio}.").format(nombre=q.nombre, precio=euros(importe))
                    + p.combustible_txt(v), True)

        return Opcion(titulo.format(cantidad=round(cantidad, 2), lugar=l.nombre, precio=euros(importe)),
                      aceptar, ayuda=tr("El conductor paga de su bolsillo la cantidad anunciada. Conservas tu dinero y tu cuenta bancaria."))

    ops.append(opcion(falta))
    if falta > 10.:
        ops.append(opcion(10.))
    return ops
