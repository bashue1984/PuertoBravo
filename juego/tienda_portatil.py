"""Acceso al objeto ganado y protección de sus menús nativos reutilizados."""
import copy

from .i18n import tr
from . import dormir_calle
from .menus import Menu, SALIDAS
from .vehicle_conversion import local

STORAGE = "tienda_trucos"


def reason(p, jugador=None, mapa=None, saving=False, dormir=False):
    if (not local(p) or p not in p.app.pila or jugador is not None and p.j is not jugador
            or mapa is not None and p.mundo is not mapa):
        return tr("La tienda solo se usa en tu partida local activa.")
    if not (getattr(p.j, "trucos", None) or {}).get("tienda"):
        return tr("Aún no tienes tienda de campaña: te la da el truco de alquilar la última casa.")
    if p.transicion:
        return tr("Espera a que termine la transición.")
    aire = dormir_calle.en_vuelo(p)
    if dormir and (p.caida or p.en_el_aire() and not aire):
        return tr("Aquí no se puede dormir.")
    if p.j.veh is not None:
        if not p.truco_en_vehiculo_al_sitio():
            return tr("Baja del vehículo o activa el acceso a edificios desde vehículos.")
    elif not aire and (p.mundo.tipo in ("mar", "recinto") or p.interior or p.nadando or p.buceando):
        return tr("La tienda se monta a pie, al aire libre y en tierra firme.")
    if p.j.estrellas and (saving or dormir and not aire):
        return tr("Con la policía detrás no es momento.")
    if saving and p.mision:
        return tr("No se puede guardar durante una misión.")
    return ""


def check(p, jugador=None, mapa=None, saving=False, dormir=False):
    texto = reason(p, jugador, mapa, saving, dormir)
    if texto:
        p.app.son("error")
        p.decir(texto, True)
        return False
    return True


def guard_menu(p, menu, saving=False, context=None, descansar=None, guardar=None):
    """Conserva las acciones nativas y cubre también submenús/confirmaciones."""
    if not isinstance(menu, Menu) or getattr(menu, "_tienda_guardada", False):
        return
    menu._tienda_guardada = True
    jugador, mapa = context or (p.j, p.mundo)
    fuente = menu._fuente

    def opciones():
        ops = list(fuente() if callable(fuente) else fuente)
        for o in ops:
            accion = o.accion
            if accion is None or o.texto.startswith(SALIDAS) or getattr(accion, "_tienda_guardada", False):
                continue
            def guarded(accion=accion):
                if not check(p, jugador, mapa, saving or accion is guardar, dormir=accion is descansar):
                    return
                anteriores = tuple(p.app.pila)
                result = accion()
                for nueva in tuple(p.app.pila):
                    if nueva not in anteriores:
                        guard_menu(p, nueva, saving, (jugador, mapa))
                return result
            guarded._tienda_guardada = True
            o.accion = guarded
        return ops
    menu._fuente = opciones
    menu.refrescar(False)


def carry_over(p, viejo):
    if not (viejo.get("trucos") or {}).get("tienda"):
        return
    almacen = (viejo.get("almacen") or {}).get(STORAGE)
    if isinstance(almacen, dict):
        p.j.almacen[STORAGE] = copy.deepcopy(almacen)
