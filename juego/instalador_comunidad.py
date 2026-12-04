"""Prepara el verificador nativo y su inventario para la edición separada."""
import json
import os
import shutil
from .i18n import tr


EJECUTABLE = "PuertoBravoActualizar.exe"


def ruta_guardia():
    from . import rutas
    return os.path.join(rutas.base(), EJECUTABLE)


def preparar(programa, nueva, copia, trabajo, plan):
    from . import actualizador as A, edicion_comunidad as E
    origen = ruta_guardia()
    if not os.path.isfile(origen) or not os.path.isfile(origen + ".config"):
        raise A.ErrorActualizacion(tr("Falta el verificador nativo de actualización: {ruta}").format(ruta=origen))
    E.sin_enlaces(os.path.dirname(origen))
    ruta = os.path.join(trabajo, "comunidad-instalar.exe")
    for destino in (ruta, ruta + ".config"):
        if os.path.lexists(destino):
            raise A.ErrorActualizacion(tr("Ya existe un verificador en esta actualización: {ruta}").format(ruta=destino))
    huella = A.sha256_de(origen)
    huella_config = A.sha256_de(origen + ".config")
    shutil.copy2(origen, ruta)
    shutil.copy2(origen + ".config", ruta + ".config")
    if A.sha256_de(ruta) != huella or A.sha256_de(ruta + ".config") != huella_config:
        raise A.ErrorActualizacion(tr("El verificador de actualización ha cambiado: {ruta}").format(ruta=ruta))
    alcances = []
    exactos = ["lib", "data/datos", "data/idiomas", "data/source", "data/" + E.MARCADOR]
    for sub, archivos in plan:
        if archivos is None:
            alcances.append(sub)
        else:
            nombres = [os.path.join(sub, n) for n in archivos]
            alcances.extend(nombres)
            # Robocopy compara tamaño y fecha, no contenido. Se comprueba cada
            # binario nuevo sin exigir borrar otros archivos del mismo destino.
            exactos.extend(nombres)
    alcances.extend(os.path.join("data", s) for s in ("datos", "mods", "docs", "idiomas", "source", E.MARCADOR))
    d = dict(programa=os.path.abspath(programa), nueva=os.path.abspath(nueva), copia=os.path.abspath(copia),
             alcances=sorted(set(alcances)), exactos=sorted(set(exactos)), guardia_sha256=huella, guardia_config_sha256=huella_config,
             marca_anterior=A.sha256_de(os.path.join(programa, "data", E.MARCADOR)),
             marca_nueva=A.sha256_de(os.path.join(nueva, "data", E.MARCADOR)))
    with open(os.path.join(trabajo, "comunidad-instalar.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return ruta
