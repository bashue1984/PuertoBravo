"""Puente serializado entre la actividad y las dos partidas independientes."""
import json
import os

os.environ["PUERTOBRAVO_IDIOMA"] = "en"
_sesiones = {}


def accion(modo, clave, raiz):
    if modo not in ("original", "paseo"):
        raise ValueError("Unknown game mode")
    if modo not in _sesiones:
        if clave != "inicio":
            return ""
        carpeta = os.path.join(raiz, modo)
        os.makedirs(carpeta, exist_ok=True)
        if modo == "original":
            import data  # Chaquopy extrae los mapas antes de cargar juego.
            from original import Original
            _sesiones[modo] = Original(carpeta)
        else:
            from paseo import Paseo
            _sesiones[modo] = Paseo(carpeta)
    evento = _sesiones[modo].accion(clave)
    if not evento:
        return ""
    if evento.get("salir"):
        _sesiones.pop(modo, None)
    return json.dumps(evento, ensure_ascii=False, allow_nan=False)
