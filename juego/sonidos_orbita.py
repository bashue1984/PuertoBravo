"""Señales de Meridiano. Los sonidos de serie también sirven si falta el paquete."""
import os

from . import rutas, sintesis


def sonar(app, aviso):
    clave = "meridiano_" + aviso
    if clave not in app.mez.sonidos:
        ruta = os.path.join(rutas.DATOS, "sonidos_meridiano", aviso + ".mp3")
        try:
            datos = sintesis.leer_audio(ruta, mono=False, maximo=3)
        except (OSError, RuntimeError, ValueError):
            datos = ()
        if len(datos) <= 8:
            return app.son("error" if aviso == "rechazo" else "menu_ok", cat="interfaz")
        app.mez.registrar(clave, datos)
    return app.son(clave, cat="interfaz", vol=.22)
