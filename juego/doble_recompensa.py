"""Valores beneficiosos del doble: copia plana y suma sin multiplicadores de práctica."""
import math

from .habilidades_catalogo import HABILIDADES

ATRIBUTOS = ("salud_max", "salud", "blindaje", "foco", "animo",
             "ciudadania", "reputacion", "cocina_practica")
MAPAS = {"vida_prot": ("forma",), "joyeria": ("habilidad",), "trucos": ("espiritu",)}


def numero(valor, no_negativo=False):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return None
    try:
        n = float(valor)
    except (OverflowError, ValueError):
        return None
    return n if math.isfinite(n) and (not no_negativo or n >= 0) else None


def _habilidades(j):
    # Las habilidades de un mod ya presentes también conservan sus puntos.
    return set(HABILIDADES) | {k for k in j.hab if isinstance(k, str) and k}


def capturar(p):
    """Devuelve datos JSON independientes; jamás copia identidades, permisos ni mínimos."""
    j = p.j
    datos = {"v": 1, "atributos": {}, "hab": {}}
    for clave in ATRIBUTOS:
        n = numero(getattr(j, clave, None), no_negativo=True)
        if n is not None:
            datos["atributos"][clave] = n
    for grupo, claves in MAPAS.items():
        origen = getattr(j, grupo, {})
        datos[grupo] = {}
        if isinstance(origen, dict):
            for clave in claves:
                n = numero(origen.get(clave, 0.0), no_negativo=True)
                if n is not None:
                    datos[grupo][clave] = n
    for clave in sorted(_habilidades(j)):
        n = numero(j.hab.get(clave, 0.0), no_negativo=True)
        if n is not None:
            datos["hab"][clave] = n
    return datos


def _suma(actual, extra):
    antes, puntos = numero(actual), numero(extra, no_negativo=True)
    if antes is None or puntos is None:
        return None
    nuevo = antes + puntos
    return nuevo if math.isfinite(nuevo) else antes


def aplicar(p, datos):
    """Suma valores permitidos y devuelve sus deltas reales. El subsistema autoriza y liquida una sola vez."""
    if not isinstance(datos, dict) or type(datos.get("v")) is not int or datos["v"] != 1:
        return {}
    j = p.j
    cambios = {"v": 1, "atributos": {}, "hab": {}}
    origen = datos.get("atributos", {})
    if isinstance(origen, dict):
        for clave in ATRIBUTOS:
            if clave not in origen:
                continue
            antes = numero(getattr(j, clave, None))
            nuevo = _suma(antes, origen[clave])
            if nuevo is None:
                continue
            if clave == "salud":
                maximo = numero(j.salud_max)
                if maximo is None:
                    nuevo = antes
                else:
                    nuevo = max(antes, min(nuevo, maximo))
            setattr(j, clave, nuevo)
            cambios["atributos"][clave] = max(0.0, float(getattr(j, clave)) - antes)
    for grupo, claves in MAPAS.items():
        origen, destino = datos.get(grupo, {}), getattr(j, grupo, {})
        cambios[grupo] = {}
        if not isinstance(origen, dict) or not isinstance(destino, dict):
            continue
        for clave in claves:
            if clave not in origen:
                continue
            antes = numero(destino.get(clave, 0.0))
            nuevo = _suma(antes, origen[clave])
            if nuevo is None:
                continue
            destino[clave] = nuevo
            cambios[grupo][clave] = max(0.0, float(destino[clave]) - antes)
    origen = datos.get("hab", {})
    if isinstance(origen, dict):
        for clave in sorted(_habilidades(j)):
            if clave not in origen:
                continue
            antes = numero(j.hab.get(clave, 0.0))
            nuevo = _suma(antes, origen[clave])
            if nuevo is None:
                continue
            nivel_antes = p.nivel(clave) if antes >= 0 else 0
            j.hab[clave] = nuevo
            despues = float(j.hab[clave])
            cambios["hab"][clave] = max(0.0, despues - antes)
            nivel_despues = p.nivel(clave) if despues >= 0 else 0
            if nivel_despues > nivel_antes:
                p.sis.habilidades.al_subir(clave, nivel_antes, nivel_despues)
    return cambios
