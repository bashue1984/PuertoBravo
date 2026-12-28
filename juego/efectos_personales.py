"""Efectos cortos optativos del jugador. Solo se cargan al usarlos y no sustituyen otros avisos."""
import os

from . import rutas, sintesis


def preparar(mez, clave, reserva):
    """Una pista WAV local para una acción concreta, o su señal normal si falta o está dañada."""
    ruta = os.path.join(rutas.PACKS, "comunidad", "player", clave + ".wav")
    if not os.path.isfile(ruta):
        return reserva
    nombre = clave + "@player"
    if nombre in mez.sonidos:
        return nombre
    try:
        datos = sintesis.leer_audio(ruta, mono=True, maximo=6)
    except (ValueError, RuntimeError, OSError):
        return reserva
    if len(datos) <= 8:
        return reserva
    mez.registrar(nombre, datos)
    return nombre
