"""Servicios de la localidad. No se guardan las coordenadas que se derivan del mapa."""
import math
import random

from .subsistemas import Estado


class EstadoRedes(Estado):
    CAMPOS = (("datos", "redes_municipales", {}),)


def cuenta(p):
    return p.j.redes.datos


def localidad(p):
    mundo = p.mundo
    origen = getattr(mundo, "localidad", None)
    if not getattr(mundo, "epoca", None) and origen:
        mundo = getattr(p, "mapas", {}).get(origen, mundo)
    return mundo


def era(p):
    return int(getattr(localidad(p), "epoca", None) or getattr(p.mundo, "epoca", None) or 2026)


def zona(p, *, crear=True):
    mapa = str(p.mundo.id).split("::interior::", 1)[0]
    clave = str(era(p)) + ":" + mapa
    if not crear:
        return cuenta(p).get("zonas", {}).get(clave, {})
    return cuenta(p).setdefault("zonas", {}).setdefault(clave, {})


def disponible(p):
    cfg = getattr(p, "cfg", {})
    return bool(hasattr(getattr(p, "j", None), "redes") and getattr(p, "mundo", None)
                and getattr(cfg, "v", cfg).get("servicios_urbanos", True)
                and not getattr(p, "en_servidor", False)
                and not getattr(p, "online_activo", lambda: False)()
                and not getattr(p, "es_anfitrion", lambda: False)()
                and not getattr(getattr(p, "app", None), "enlace", None))


# El índice es estable aunque se consulten los puntos en distinto orden.
SITIOS = ("alcantarilla", "registro", "depuradora", "basura", "contenedor", "contenedor_2", "contenedor_3",
          "vertedero", "parque", "limpieza", "rio", "presa", "linea", "centralita", "cabina",
          "cobre", "fibra", "solar", "eolica", "hidraulica", "carbon", "gas", "nuclear", "biomasa",
          "geotermica", "mareas", "diesel", "orilla", "correo", "contenedor_1", "repetidor",
          "f_chocolate", "f_matadero", "f_carne", "f_leche", "f_pan", "f_zumos",
          "selva", "poblado", "costa", "cantera", "pozo_mina", "plataforma", "refineria",
          "textil", "jugueteria", "joyero", "fundicion", "canteria", "muebles", "ceramica", "papel",
          "confeccion", "confiteria", "perfumeria", "imprenta", "salon", "burdel", "bazar", "taller_deuda",
          "montana", "cueva", "polar", "estanque", "lago", "volcan", "reserva_natural",
          "museo_historia", "museo_tecnologia", "museo_vehiculos", "museo_extincion",
          "parque_marino", "zoo_safari", "zoo_montana", "parque_tematico", "atracciones", "recinto_ferial",
          "circo", "feria_itinerante", "circo_itinerante", "caravanas", "calzada", "nudo",
          "conservatorio", "auditorio", "pinacoteca", "jardin_exposicion", "tribuna_abierta")


def respaldo(p, servicio):
    """El operador con reserva tiene una segunda acometida para la vivienda."""
    cfg = getattr(p, "cfg", {})
    if not disponible(p) or not getattr(cfg, "v", cfg).get("proveedores", True):
        return False
    contrato = zona(p).get("proveedores", {}).get("hogar", {}).get(servicio, {})
    return contrato.get("marca") == "Horizonte" and contrato["fin"] > p.dia


def mapa_exterior(p):
    """Los recintos guardan el origen. Las plantas permanentes indican el mapa de su localidad."""
    m = p.mundo
    if m.tipo != "interior":
        return m
    return getattr(m, "origen", None) or p.mapas.get(m.localidad, m)


def punto(p, ident, *, exterior=False):
    m = mapa_exterior(p) if exterior else p.mundo
    return punto_mapa(m, ident)


def punto_mapa(m, ident):
    tabla = getattr(m, "_puntos_redes", None)
    if tabla is None:
        tabla = {}
        azar = random.Random("redes:" + str(m.id))
        for clave in SITIOS:
            mejor, distancia = None, -1
            for _ in range(60):
                x = azar.uniform(.06, .94) * m.ancho
                y = azar.uniform(.06, .94) * m.alto
                xy = m.punto_libre(x, y)
                if not m.transitable(*xy):
                    continue
                if getattr(m, "tipo", None) != "mar" and m.superficie(*xy) == "agua":
                    continue
                d = min((math.dist(xy, v) for v in tabla.values()), default=100)
                if d > distancia:
                    mejor, distancia = xy, d
                if d >= 19:
                    break
            tabla[clave] = mejor or m.punto_libre(m.ancho / 2, m.alto / 2)
        m._puntos_redes = tabla
    return tabla[ident]
