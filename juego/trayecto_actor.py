"""Billetes y vuelos directos con el cuerpo real. No se mueve el perfil del espíritu."""
import math
from typing import NamedTuple

from . import acceso_propietarios, control_actor as A, posesion_estado as PE, nucleo_estado as NE
from . import inventario_npc as I, justicia_npc as J, necesidades_npc as N
from . import vehiculo_actor as VA, vuelo as V, vuelo_libre as VL, vuelo_actor_estado as VE
from .i18n import tr
from .menus import Menu, Opcion


class Ruta(NamedTuple):
    salida: object
    llegada: object
    horas: float
    euros: int
    combustible: float


def _disponible(p, l):
    m = p.mapas.get(l.mapa)
    return (m is not None and m is not p.mundo and m.lugares.get(l.id) is l
            and getattr(m, "epoca", None) == getattr(p.mundo, "epoca", None)
            and p.mapa_jugable(m.id) and not p.sis.mundo_abierto.cerrada(m.id)
            and p.lugar_abierto(l))


def rutas(p, q, v):
    if (not PE.dirigido(p, q) or not p.sis.posesion.autorizada() or NE.miembro(p, q)
            or not N.humano(q) or A.inmovil(p, q) or p.truco_tiempo(1.) <= 0 or p.transicion
            or getattr(q, "veh", None) is not v or getattr(p, "_combate_interior", None) is not None
            or p.mundo.tipo in ("mar", "interior", "recinto")):
        return []
    disponibles = []
    if v is None:
        if p.sis.mundo_vida.huelga_transporte():
            return []
        buscado = J.denunciado(p, q)
        estaciones = [l for l in p.mundo.lugares.values() if l.tipo == "tren"
                      and l.mapa == p.mundo.id and q.dist(l.x, l.y) <= 7 and N._abierto(p, l)
                      and (not buscado or acceso_propietarios.permite(p, l, q))]
        if not estaciones:
            return []
        salida = min(estaciones, key=lambda l: q.dist(l.x, l.y))
        for l in p.lugares.values():
            if l.tipo != "tren" or not _disponible(p, l):
                continue
            saltos = p.saltos_por_tierra(salida.mapa, l.mapa)
            if saltos:
                coste = p.precio("tren_base", 10) + p.precio("tren_salto", 12) * saltos
                disponibles.append(Ruta(salida, l, .5 * saltos, max(0, coste), 0.))
    else:
        if (VA.vehiculo(p, q) is not v or not v.modelo.get("vuela") or v.fase != "tierra"
                or v.alt != 0 or abs(v.vel) > .5 or not VL.motor_disponible(p, v)
                or not VE.finito(v.queroseno) or not 0 <= v.queroseno <= 100):
            return []
        modelo = V.aeronave(v.modelo)
        salida = p._campo_cerca(v, pista=modelo["pista"])
        if salida is None or not N._abierto(p, salida):
            return []
        for d in p.vuelo_destinos(v):
            km = d["km"]
            if not VE.finito(km) or km <= 0:
                continue
            consumo = km * 100. / modelo["autonomia"] if p.vuelo_con_combustible() else 0.
            for l in d["campos"]:
                if _disponible(p, l):
                    disponibles.append(Ruta(salida, l, max(.05, km / modelo["crucero"]), 0, consumo))
    return sorted(disponibles, key=lambda r: (r.horas, r.llegada.mapa, r.llegada.id))


def _viajar(p, q, v, ruta):
    if ruta not in rutas(p, q, v):
        p.decir(tr("Ese trayecto ya no está disponible para este cuerpo."), True)
        return False
    l = ruta.llegada
    mapa = p.mapas[l.mapa]
    if v is None:
        if not I.pagar(p, q, ruta.euros):
            p.decir(tr("Este cuerpo no tiene suficiente dinero para el billete."), True)
            return False
        x, y = l.x, l.y
    else:
        if v.queroseno < ruta.combustible:
            p.decir(tr("Falta queroseno para llegar. Reposta antes de salir."), True)
            return False
        x, y, direccion = mapa.plaza_junto_a(l)
    if not p.sis.viaje_poseido.cambiar(q, mapa, x, y, v):
        # El controlador rechaza antes de tocar el mundo. Se devuelve el billete.
        if v is None:
            q.dinero += ruta.euros
            q.tr_bolsillo["dinero"] = q.dinero
        return False
    if v is not None:
        VE.anclar(p, q)
        v.queroseno -= ruta.combustible
        v.dir, v.rumbo = direccion, direccion * 90.
        VE.sincronizar(v, q)
    p.sis.posesion.antes_guardar()
    p.pasar_horas(ruta.horas)
    p.sis.posesion.vigilar()
    if PE.dirigido(p, q) and not q.muerto:
        p.son("aterrizaje" if v is not None else "tren_silbato", vol=.8)
        p.decir(tr("{nombre} llega a {lugar}. Son las {hora}.").format(
            nombre=q.nombre, lugar=l.nombre, hora=p.hora_txt()), True)
    return True


def menu(p, q, v):
    opciones = []
    generacion = PE.firma(p)
    bolsillo = getattr(q, "tr_bolsillo", None)

    def elegir(ruta):
        def ir():
            if (p.app.pila and p.app.pila[-1] is pantalla and PE.firma(p) == generacion
                    and getattr(q, "tr_bolsillo", None) is bolsillo):
                return _viajar(p, q, v, ruta)
            return False
        return ir

    for ruta in rutas(p, q, v):
        l = ruta.llegada
        coste = (tr("Billete de {precio} euros").format(precio=ruta.euros) if v is None
                 else tr("{pct} por ciento de queroseno").format(pct=math.ceil(ruta.combustible)))
        texto = tr("{ciudad}, {lugar}. {coste}. {minutos} minutos.").format(
            ciudad=p.mapas[l.mapa].nombre, lugar=l.nombre, coste=coste, minutos=round(60 * ruta.horas))
        opciones.append(Opcion(texto, elegir(ruta), ayuda=tr("Viaja con el cuerpo actual. El trayecto consume el tiempo y los recursos indicados.")))
    if not opciones:
        p.decir(tr("Sin trenes disponibles. Acércate a una estación abierta. La huelga o la búsqueda de este cuerpo impiden viajar.")
                if v is None else tr("Sin vuelos disponibles. Detén la aeronave en un campo abierto y deja el motor en marcha."), True)
        return False
    pantalla = Menu(p.app, tr("Billetes de tren del cuerpo") if v is None else tr("Vuelos directos del cuerpo"),
                    opciones, espiritu=True)
    p.app.abrir(pantalla)
    return True
