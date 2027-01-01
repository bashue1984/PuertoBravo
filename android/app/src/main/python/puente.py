"""Puente serializado entre la actividad y las dos partidas independientes."""
import json
import os
import sys

import movil_idioma as idioma

_sesiones = {}


def _iniciar_idioma(codigo):
    if codigo != idioma.actual():
        idioma.seleccionar(codigo)
        # Los módulos del motor de escritorio resuelven numerosos textos al
        # importarlos. La portada pide confirmar antes de cerrar ambas sesiones.
        # Sólo se descartan los módulos propios, en el hilo único del motor.
        _sesiones.clear()
        for nombre in tuple(sys.modules):
            if nombre.partition(".")[0] in ("juego", "paseo_pb", "paseo", "original", "enlace_frente"):
                sys.modules.pop(nombre)
        import gc
        gc.collect()
    os.environ["PUERTOBRAVO_IDIOMA"] = codigo


def accion(modo, clave, raiz, codigo="en", posiciones=True, detalles=False,
           subtitulos=True, seguidas=False, fin_voz=0, locucion=-1):
    if modo not in ("original", "paseo"):
        raise ValueError("Unknown game mode")
    if clave == "inicio":
        _iniciar_idioma(codigo)
    elif codigo != idioma.actual():
        return ""
    if modo not in _sesiones:
        if clave != "inicio":
            return ""
        carpeta = os.path.join(raiz, modo)
        os.makedirs(carpeta, exist_ok=True)
        if modo == "original":
            import data  # Chaquopy extrae los mapas antes de cargar juego.
            from original import Original
            _sesiones[modo] = Original(carpeta, posiciones, detalles)
        else:
            from paseo import Paseo
            _sesiones[modo] = Paseo(carpeta)
    if modo == "original":
        _sesiones[modo].configurar_voz(posiciones, detalles, subtitulos, seguidas, fin_voz, locucion)
    evento = _sesiones[modo].accion(clave)
    if not evento:
        return ""
    if evento.get("salir"):
        _sesiones.pop(modo, None)
    return json.dumps(evento, ensure_ascii=False, allow_nan=False)
