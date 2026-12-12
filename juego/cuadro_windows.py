"""El cuadro de texto de Windows (1.8.6, foro 1052 y 1058): escribir en cualquier idioma, con el método de entrada que
uses, y editar a gusto lo escrito.

El cuadro de texto del juego recoge lo que mandas letra a letra. Con algunos métodos de entrada (chino, vietnamita,
japonés...) y para editar un texto largo (seleccionarlo entero, borrarlo, moverte por él) es más cómodo un cuadro de
edición de Windows de verdad: lo lee el lector de pantalla como cualquier otro y acepta todo lo que acepta Windows.

En cualquier cuadro de texto del juego, F2 abre este cuadro con lo que lleves escrito; Aceptar (o Intro) lo devuelve al
juego y Cancelar (o Escape) lo deja como estaba. Con la opción «Escribir en el cuadro de Windows» (Opciones, Accesibilidad)
en «siempre», se abre solo cada vez que el juego te pide un texto.

Es un diálogo de Windows hecho en memoria con su plantilla (DialogBoxIndirectParamW), sin nada más que ctypes. Fuera de
Windows, o si algo falla, devuelve None y se sigue escribiendo en el cuadro del juego.
"""
import ctypes
import struct
import sys

from .i18n import tr
from . import registro

IDOK, IDCANCEL, ID_EDIT = 1, 2, 100
WM_INITDIALOG, WM_COMMAND, WM_CLOSE = 0x0110, 0x0111, 0x0010
DS_MODALFRAME, DS_CENTER, DS_SETFONT = 0x80, 0x0800, 0x40
WS_POPUP, WS_CAPTION, WS_SYSMENU, WS_VISIBLE, WS_CHILD, WS_TABSTOP, WS_BORDER = 0x80000000, 0x00C00000, 0x00080000, 0x10000000, 0x40000000, 0x00010000, 0x00800000
ES_AUTOHSCROLL, ES_PASSWORD, ES_MULTILINE, ES_AUTOVSCROLL, ES_WANTRETURN = 0x80, 0x20, 0x4, 0x40, 0x1000
BS_DEFPUSHBUTTON, BS_PUSHBUTTON, SS_LEFT = 0x1, 0x0, 0x0
EM_SETSEL, EM_LIMITTEXT = 0x00B1, 0x00C5


def disponible():
    return sys.platform == "win32"


def _alinear(b):
    return b + b"\x00" * ((4 - len(b) % 4) % 4)


def _texto(t):
    return (str(t) + "\x00").encode("utf-16-le")


def _item(estilo, x, y, cx, cy, ident, clase, texto):
    """Un control de la plantilla: DLGITEMTEMPLATE, su clase (por número) y su texto."""
    b = struct.pack("<IIhhhhH", estilo, 0, x, y, cx, cy, ident)
    b += struct.pack("<HH", 0xFFFF, clase) + _texto(texto) + struct.pack("<H", 0)
    return _alinear(b)


def plantilla(titulo, etiqueta, secreto=False, largo=False):
    """La plantilla del diálogo: el título, una etiqueta, el cuadro de edición, Aceptar y Cancelar."""
    estilo = WS_POPUP | WS_CAPTION | WS_SYSMENU | DS_MODALFRAME | DS_CENTER | DS_SETFONT
    alto_edit = 60 if largo else 14
    alto = 52 + alto_edit
    cab = struct.pack("<IIHhhhh", estilo, 0, 4, 0, 0, 260, alto)
    cab += struct.pack("<HH", 0, 0) + _texto(titulo)                       # sin menú, clase de diálogo de serie
    cab += struct.pack("<H", 9) + _texto("Segoe UI")                       # la fuente
    cab = _alinear(cab)
    estilo_edit = WS_CHILD | WS_VISIBLE | WS_BORDER | WS_TABSTOP | ES_AUTOHSCROLL
    if secreto:
        estilo_edit |= ES_PASSWORD
    if largo:
        estilo_edit |= ES_MULTILINE | ES_AUTOVSCROLL
    cab += _item(WS_CHILD | WS_VISIBLE | SS_LEFT, 7, 7, 246, 10, 0xFFFF, 0x0082, etiqueta)                 # STATIC
    cab += _item(estilo_edit, 7, 19, 246, alto_edit, ID_EDIT, 0x0081, "")                                 # EDIT
    cab += _item(WS_CHILD | WS_VISIBLE | WS_TABSTOP | BS_DEFPUSHBUTTON, 146, 26 + alto_edit, 50, 14, IDOK, 0x0080, tr("Aceptar"))
    cab += _item(WS_CHILD | WS_VISIBLE | WS_TABSTOP | BS_PUSHBUTTON, 203, 26 + alto_edit, 50, 14, IDCANCEL, 0x0080, tr("Cancelar"))
    return cab


def pedir(titulo, inicial="", maximo=120, secreto=False, ventana=None):
    """Abre el cuadro de Windows y devuelve lo escrito, o None si se cancela o no se puede abrir."""
    if not disponible():
        return None
    try:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        LRESULT = ctypes.c_ssize_t
        DLGPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t)
        resultado = {"texto": None}

        def proc(hwnd, msg, wparam, lparam):
            if msg == WM_INITDIALOG:
                edit = user32.GetDlgItem(ctypes.c_void_p(hwnd), ID_EDIT)
                user32.SendMessageW(ctypes.c_void_p(edit), EM_LIMITTEXT, max(1, int(maximo)), 0)
                user32.SetWindowTextW(ctypes.c_void_p(edit), str(inicial or ""))
                user32.SendMessageW(ctypes.c_void_p(edit), EM_SETSEL, 0, -1)
                user32.SetFocus(ctypes.c_void_p(edit))
                return 0
            if msg == WM_COMMAND:
                ident = wparam & 0xFFFF
                if ident == IDOK:
                    edit = user32.GetDlgItem(ctypes.c_void_p(hwnd), ID_EDIT)
                    n = user32.GetWindowTextLengthW(ctypes.c_void_p(edit))
                    buf = ctypes.create_unicode_buffer(n + 1)
                    user32.GetWindowTextW(ctypes.c_void_p(edit), buf, n + 1)
                    resultado["texto"] = buf.value
                    user32.EndDialog(ctypes.c_void_p(hwnd), IDOK)
                    return 1
                if ident == IDCANCEL:
                    user32.EndDialog(ctypes.c_void_p(hwnd), IDCANCEL)
                    return 1
            if msg == WM_CLOSE:
                user32.EndDialog(ctypes.c_void_p(hwnd), IDCANCEL)
                return 1
            return 0
        llamada = DLGPROC(proc)
        datos = plantilla(titulo, titulo, secreto=secreto, largo=maximo > 200)
        buf = ctypes.create_string_buffer(datos, len(datos))
        user32.DialogBoxIndirectParamW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, DLGPROC, ctypes.c_ssize_t]
        user32.DialogBoxIndirectParamW.restype = ctypes.c_ssize_t
        r = user32.DialogBoxIndirectParamW(None, buf, ctypes.c_void_p(ventana) if ventana else None, llamada, 0)
        if r == IDOK and resultado["texto"] is not None:
            return resultado["texto"].replace("\r\n", " ").replace("\n", " ")[:maximo]
        return None
    except Exception:                                            # frontera con Windows: si falla, se escribe en el cuadro del juego
        registro.excepcion("cuadro_windows", "No se ha podido abrir el cuadro de texto de Windows")
        return None


def ventana_del_juego():
    try:
        import pygame
        return pygame.display.get_wm_info().get("window")
    except (ImportError, AttributeError, RuntimeError):
        return None
