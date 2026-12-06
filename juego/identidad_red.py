"""Tu identidad en los servidores: la llave con la que cada servidor te reconoce (sale de enlinea.py).

Son 32 bytes que no salen nunca de tu ordenador. Se crean la primera vez, y solo cuando el archivo no existe: si está
pero no se puede leer (un disco que falla, un antivirus, un guardado cortado a medias), no se crea otra encima. Con otra
llave cada servidor te tomaría por otra persona y perderías tus personajes, tu dinero y tus propiedades. Entonces se
deja el archivo como está, se apunta en el registro y el juego te dice que puedes recuperar la copia que guardaste
(issue 119, B1).
"""
from .i18n import tr
import binascii
import os
import shutil
import sys

from . import registro, rutas

PREFIJO = "PB1-"
_estado = {"danada": None}      # la ruta de la identidad que no se ha podido leer en esta sesión, si la hay


def varias_instancias():
    """Solo en las copias de pruebas: permite abrir el juego varias veces, cada una con su identidad."""
    return os.path.exists(rutas.data("config", "varias_instancias.txt"))


def perfil():
    """El perfil con el que se ha abierto esta copia (--perfil=2). Fuera de las copias de pruebas no se hace caso."""
    if not varias_instancias():
        return ""
    for a in sys.argv[1:]:
        if a.startswith("--perfil="):
            return "".join(c for c in a[9:] if c.isalnum())[:12]
    return ""


def _archivo_identidad():
    p = perfil()
    return rutas.archivo_config("identidad" + ("_" + p if p else ""))


def _guardar(ruta, s):
    from . import cifrado
    cifrado.escribir_json(ruta, {"semilla": binascii.hexlify(s).decode("ascii"), "aviso": tr("Esta es tu identidad en los servidores. No la compartas.")})


def identidad(crear=True):
    """La llave de este juego, o None si no hay (con ``crear`` en False) o si el archivo está y no se puede leer."""
    from . import cifrado
    ruta = _archivo_identidad()
    if os.path.exists(ruta):
        try:
            s = binascii.unhexlify(cifrado.leer_json(ruta)["semilla"])
            if len(s) == 32:
                _estado["danada"] = None
                return s
            error = "la semilla no tiene 32 bytes"
        except (OSError, ValueError, KeyError, TypeError, binascii.Error) as e:
            error = "%s: %s" % (type(e).__name__, e)
        if _estado["danada"] != ruta:                    # una vez por sesión en el registro, con el porqué
            registro.error("red", "La identidad de los servidores no se puede leer: se deja como está y no se crea otra", ruta=ruta, error=error)
        _estado["danada"] = ruta
        return None
    if not crear:
        return None
    s = os.urandom(32)
    _guardar(ruta, s)
    _estado["danada"] = None
    return s


def danada():
    """La ruta de la identidad que está y no se ha podido leer, o None si no pasa nada."""
    if _estado["danada"] is not None and not os.path.exists(_estado["danada"]):
        _estado["danada"] = None
    return _estado["danada"]


def aviso_danada():
    """Lo que se le dice al jugador cuando su identidad está dañada."""
    return tr("Tu identidad en los servidores está dañada y no se puede leer. El juego no ha creado otra, para que no pierdas tus personajes. "
              "Si guardaste una copia, recupérala en Jugar en un servidor, Tu identidad en los servidores, Recuperar una identidad guardada. "
              "Si no tienes copia y quieres empezar con una identidad nueva, borra el archivo {ruta} y vuelve a entrar.").format(ruta=danada() or _archivo_identidad())


def exportar_identidad():
    s = identidad()
    return PREFIJO + binascii.hexlify(s).decode("ascii") if s is not None else ""


def importar_identidad(texto):
    t = "".join((texto or "").split())
    if t.upper().startswith(PREFIJO):
        t = t[len(PREFIJO):]
    try:
        s = binascii.unhexlify(t)
    except (ValueError, binascii.Error):
        return False
    if len(s) != 32:
        return False
    ruta = _archivo_identidad()
    if danada() == ruta:                                 # la dañada no se pierde: queda al lado, por si se puede rescatar
        try:
            shutil.copy2(ruta, ruta + ".danada")
        except OSError as e:
            registro.error("red", "No se ha podido apartar la identidad dañada antes de recuperar la copia", error=str(e))
    _guardar(ruta, s)
    _estado["danada"] = None
    return True
