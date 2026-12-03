"""Guardar como recurso escaso (1.8.3): un modo exigente opcional para guardar la partida.

Opción modo_guardar (Opciones, Partidas guardadas, «Guardar la partida»):
- libre, de serie: como siempre, en cualquier momento desde la pausa, con F5 y en tus casas, y el guardado automático.
- casa: solo se guarda durmiendo en una casa tuya; al despertar se guarda sola en la ranura de la partida. No hay guardado
  desde la pausa, ni rápido con F5, ni automático tras las misiones.
- casa_sitios: lo mismo, y además durmiendo en los sitios contados de los datos (de serie, los hoteles, las pensiones y
  la tienda de campaña).
Nunca se quita la recuperación tras un cierre inesperado o al actualizar (recuperado.py, menus_juego.guardar_por_si_acaso):
eso no es guardar, es no perder lo que llevabas. En un servidor en línea tu personaje lo guarda el servidor y esta opción
no cuenta. Los sitios y las frases están en data/datos/ocio_mesa.json, sección guardar_partida.
"""
from .i18n import tr
from .ajustes import Ajustes

AJ = Ajustes("guardar_partida", {"tienda_campana": 1}, {
    "tipos_sitios": ["hotel"],
    "lugares_sitios": [],
    "frases_guardada": [tr("Al despertar, la partida queda guardada.")],
    "frases_no_casa": [tr("Con el modo exigente de guardar, la partida solo se guarda durmiendo en una casa tuya: al despertar se guarda sola.")],
    "frases_no_sitios": [tr("Con el modo exigente de guardar, la partida solo se guarda durmiendo en una casa tuya, en un hotel o una pensión, o en tu tienda de campaña: al despertar se guarda sola.")],
    "frases_aviso": [tr("Atención: desde ahora la partida solo se guarda al dormir. Si te pasa algo entre medias, vuelves a lo último que guardaste. La recuperación tras un cierre del juego sigue funcionando.")],
}, cero=("tienda_campana",))
MODOS = ("libre", "casa", "casa_sitios")


def modo(p):
    if getattr(p, "en_servidor", False):
        return "libre"
    m = p.cfg["modo_guardar"]
    return m if m in MODOS else "libre"


def permitido(p):
    """(se puede guardar ahora a mano, por qué no). Con el modo libre, siempre."""
    m = modo(p)
    if m == "libre":
        return True, ""
    return False, AJ.frase("frases_no_casa" if m == "casa" else "frases_no_sitios")


def cuenta_para_guardar(p, l=None, tienda=False):
    """¿Guarda dormir aquí con el modo de ahora? En una casa tuya, siempre; en los sitios contados, con casa_sitios."""
    m = modo(p)
    if m == "libre":
        return False
    from .mudanza import es_hogar
    if es_hogar(p, l):                                           # una casa tuya, o la de tu pareja si vives allí (mudanza.py)
        return True
    if m != "casa_sitios":
        return False
    if tienda:
        return bool(AJ.entero("tienda_campana"))
    return l is not None and (l.tipo in AJ.lista("tipos_sitios") or l.id in AJ.lista("lugares_sitios"))


def al_dormir(p, l=None, tienda=False):
    """Tras dormir: si cuenta, guarda en la ranura de la partida. Devuelve lo que hay que añadir a la frase, o ""."""
    if not cuenta_para_guardar(p, l, tienda):
        return ""
    from . import menus_juego as mj
    try:
        ok = mj.escribir_ranura(p, mj.ranura_para(p, "auto", callar=True))
    except Exception:
        ok = False
    if not ok:
        return " " + tr("No se ha podido guardar la partida.")
    p.app.son("guardado")
    return " " + AJ.frase("frases_guardada")


def aviso():
    return AJ.frase("frases_aviso")
