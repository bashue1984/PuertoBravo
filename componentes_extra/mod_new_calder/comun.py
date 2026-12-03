"""Lo que comparten las piezas del generador de New Calder, 1929: rutas, nombres de los bandos y ayudas para escribir
las misiones igual que en Rocaviva (diálogos, decisiones, pasos con condición).

Los textos van en español, con las marcas de género del protagonista ([o|a], [él|ella]...). El protagonista habla en
los diálogos como «Dani»; el narrador como «Narrador».
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "herramientas"))

import crear_mods_ejemplo as CME          # noqa: E402  (las tablas del juego y las ayudas de los mods de ejemplo)

ARMAS, VEHICULOS = CME.ARMAS, CME.VEHICULOS
clon, D = CME.clon, CME.D

ARCHIVO = os.path.join(RAIZ, "data", "mods", "new_calder.json")
MAPA = "new_calder"

# Los bandos de New Calder, por su nombre: así los nombran los barrios y las decisiones
VARRONE, SCARANO, KINNANE = "Familia Varrone", "Familia Scarano", "Los de Kinnane"


def _dec(clave, pregunta, *opciones):
    """Una decisión: cada opción es (texto, ayuda, lo que se dice al elegirla, {efectos})."""
    return {"tipo": "decision", "clave": clave, "pregunta": pregunta,
            "opciones": [dict(zip(("texto", "ayuda", "dice"), o[:3]), **(o[3] if len(o) > 3 else {})) for o in opciones]}


def si(paso, clave, opcion):
    """Este paso solo se juega si en la decisión «clave» se eligió esa opción."""
    return dict(paso, si_clave=clave, si_opcion=opcion)


def cruce(paso, *condiciones, minimo=None):
    """Este paso solo se juega si se cumplen las condiciones «clave:opción» (todas, o al menos «minimo»)."""
    d = dict(paso, si_cruce=list(condiciones))
    if minimo is not None:
        d["si_cruce_min"] = minimo
    return d


def ir(lugar, texto, **kw):
    return dict({"tipo": "ir", "lugar": lugar, "texto": texto}, **kw)


def L(i, j, lado, pos=36):
    return {"bloque": [i, j], "lado": lado, "pos": pos}


def P(i, j, x, y):
    return {"bloque": [i, j], "xy": [x, y]}


def lugar(ident, nombre, tipo, donde, desc, **kw):
    d = {"id": ident, "nombre": nombre, "tipo": tipo}
    d.update(donde)
    d["desc"] = desc
    d.update(kw)
    return d
