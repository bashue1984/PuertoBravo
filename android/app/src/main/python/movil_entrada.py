"""Teclas SDL que usa el juego, sin crear una ventana ni abrir un dispositivo."""
import string
import sys
from types import ModuleType, SimpleNamespace


# El motor espera códigos de tecla SDL (ASCII o scancode con la marca alta).
_SCAN = {
    "capslock": 57, "printscreen": 70, "insert": 73, "home": 74, "pageup": 75,
    "end": 77, "pagedown": 78, "right": 79, "left": 80, "down": 81, "up": 82,
    "numlock": 83, "kp_enter": 88, "lctrl": 224, "lshift": 225, "lalt": 226,
    "lgui": 227, "rctrl": 228, "rshift": 229, "ralt": 230, "rgui": 231,
    **{f"f{i}": 57 + i for i in range(1, 13)}, **{f"kp{i}": 88 + i for i in range(1, 10)}
}
CODIGO = {k: 1 << 30 | v for k, v in _SCAN.items()}
CODIGO.update({k: ord(k) for k in string.ascii_lowercase + string.digits})
CODIGO.update(escape=27, tab=9, backspace=8, delete=127, space=32, **{"return": 13})
_SIGNOS = dict(backquote=96, minus=45, backslash=92, leftbracket=91, rightbracket=93,
               semicolon=59, quote=39, period=46, comma=44, slash=47, less=60, equals=61)
CODIGO.update(_SIGNOS)
NOMBRES = {v: k for k, v in CODIGO.items()}
_ALIAS = {"enter": "return", "esc": "escape", "ctrl": "lctrl", "shift": "lshift", "alt": "lalt",
          "arriba": "up", "abajo": "down", "izquierda": "left", "derecha": "right",
          "norte": "up", "sur": "down", "oeste": "left", "este": "right",
          "aceptar": "return", "atras": "escape", "ayuda": "f1", "estado": "v",
          **{chr(v): k for k, v in _SIGNOS.items()}}
MODS = {"shift": 3, "ctrl": 192, "alt": 768}


def aplicar():
    if "pygame" in sys.modules:
        return
    pg = ModuleType("pygame")
    for k, v in CODIGO.items():
        setattr(pg, "K_" + (k if len(k) == 1 else k.upper()), v)
    for k, v in MODS.items():
        setattr(pg, "KMOD_" + k.upper(), v)
    pg.KMOD_MODE, pg.KMOD_LSHIFT = 0x4000, 1
    pg.KEYDOWN, pg.KEYUP = 768, 769
    pg.event = SimpleNamespace(Event=lambda tipo, **campos: SimpleNamespace(type=tipo, **campos))
    pg.error = RuntimeError
    pg.init = pg.quit = lambda: None
    pg.time = SimpleNamespace(Clock=lambda: None)
    pg.key = SimpleNamespace(name=lambda k: NOMBRES.get(k, ""))
    pg.mixer = SimpleNamespace(quit=lambda: None)
    sys.modules["pygame"] = pg


def pulsacion(clave):
    partes = clave.lower().split("+")
    mod = 0
    for nombre in partes[:-1]:
        if nombre not in MODS:
            return None
        mod |= MODS[nombre]
    nombre = _ALIAS.get(partes[-1], partes[-1])
    key = CODIGO.get(nombre)
    if key is None:
        return None
    texto = chr(key) if 32 <= key < 127 else ""
    return key, mod, texto.upper() if mod & MODS["shift"] else texto
