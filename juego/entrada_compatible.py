"""Modo compatible del teclado y el mando (1.8.4, foro 906 y 914).

En algún equipo el juego se cerraba de golpe («access violation») justo al leer el teclado y el mando, en el bucle
principal, con el modelo de IA apagado y con el motor de sonido que fuera. Ahí, dentro de SDL, Windows entrega los
mensajes de la ventana y SDL busca mandos por varias vías a la vez (Windows.Gaming.Input, Raw Input y HIDAPI, que abre
cada aparato USB que parece un mando). Un controlador de algún aparato, o un programa que se mete en los demás (un
antivirus, por ejemplo), puede tumbar el juego ahí.

El modo compatible deja a SDL buscar mandos solo por las vías clásicas de Windows (XInput para los de tipo Xbox y
DirectInput para los demás, incluidos los de PlayStation), que son las de toda la vida. Los mandos siguen funcionando.

Opción «entrada_compatible» (Opciones, Registro para informar de fallos): automático (de serie: se pone solo si la
última vez el juego se cerró al leer el teclado y el mando), sí (siempre) o no (nunca). Se aplica al abrir el juego,
porque SDL lee estas pistas al arrancar.
"""
import os

from .i18n import tr
from . import registro

VALORES = ("auto", "si", "no")
# Las pistas de SDL que apagan las vías nuevas de buscar mandos.
PISTAS = {"SDL_JOYSTICK_WGI": "0", "SDL_JOYSTICK_RAWINPUT": "0", "SDL_JOYSTICK_HIDAPI": "0"}
# Sin cable, los mandos de PlayStation se abren en un modo reducido que no manda el botón del micrófono (el «misc» de
# mando.py) ni deja vibrar. Con estas pistas, SDL les pide el modo completo, el mismo que por cable.
PISTAS_PS = ("SDL_JOYSTICK_HIDAPI_PS4_RUMBLE", "SDL_JOYSTICK_HIDAPI_PS5_RUMBLE")


def fallo_al_leer(ruta_sesion):
    """¿Esa sesión se cerró de golpe al leer el teclado y el mando? Lo dice su fallo_grave.log: un «access violation»
    cuya primera línea de Python es el bucle principal del juego (app.py, bucle), que es donde se leen."""
    try:
        with open(os.path.join(ruta_sesion, "fallo_grave.log"), encoding="utf-8", errors="replace") as f:
            texto = f.read()
    except OSError:
        return False
    if "access violation" not in texto.lower():
        return False
    for linea in texto.splitlines():
        linea = linea.strip()
        if linea.startswith("File "):                      # la primera línea de la pila: lo que estaba haciendo
            return "app.py" in linea and linea.endswith(" in bucle")
    return False


def decidir(cfg):
    """Antes de abrir SDL: ¿se usa el modo compatible? En automático, se queda puesto desde que hubo un cierre al
    leer el teclado (cfg «entrada_compatible_puesta»). Devuelve (usar, recien_puesto)."""
    modo = cfg["entrada_compatible"] if cfg["entrada_compatible"] in VALORES else "auto"
    if modo == "si":
        return True, False
    if modo == "no":
        return False, False
    if cfg["entrada_compatible_puesta"]:
        return True, False
    try:
        from . import informe_fallo
        ultimo = informe_fallo.ultimo_fallo()
    except Exception:
        ultimo = None
    if ultimo and fallo_al_leer(ultimo[1]):
        cfg["entrada_compatible_puesta"] = True
        cfg.guardar()
        return True, True
    return False, False


def aplicar(cfg):
    """Pone las pistas de SDL si toca. Se llama antes de pygame.init(). Devuelve si se acaba de poner solo."""
    try:
        usar, nuevo = decidir(cfg)
    except Exception:
        return False
    if usar:
        for k, v in PISTAS.items():
            os.environ[k] = v
    completo = bool(cfg["mando_ps_completo"])
    for k in PISTAS_PS:
        os.environ[k] = "1" if completo else "0"
    registro.info("arranque", "Teclado y mando", mando_ps="completo" if completo else "reducido", modo_compatible="sí" if usar else "no", puesto_solo=nuevo)
    return nuevo


def aviso():
    """Lo que se dice al ponerse solo."""
    return tr("La última vez el juego se cerró al leer el teclado o el mando. Desde ahora usa el modo compatible del teclado y el mando, "
              "que busca los mandos solo por las vías clásicas de Windows; los mandos siguen funcionando. "
              "Se cambia en Opciones, Registro para informar de fallos.")
