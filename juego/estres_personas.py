"""Estrés local por fuentes y actitud personal ante los propios delitos."""
import math
import random
import time
from functools import cache

from .ajustes import Ajustes
from .entidades import Persona
from .i18n import tr
from .menus import Menu, Opcion
from . import defensa_propia as DP, mente as MN
from . import trucos_supervivencia as TS

AJ = Ajustes("estres_personas", {"radio_peligro": 40, "radio_dolor": 1, "delito": 4}, {
    "actitudes_npc": ["rechaza", "rechaza", "indiferente", "disfruta"],
    "fuentes": ["disparo_=peligro", "explosion=peligro",
                "estrella_sube=policia", "esposas=policia", "celda=policia",
                "hospital_despertar=salud", "dolor=salud",
                "ruptura=relaciones", "toque_difuntos=relaciones",
                "recien_nacido=crianza", "factura=facturas", "mision_fallo=misiones"],
})
ACTITUDES = ("rechaza", "indiferente", "disfruta")


@cache
def _sistemas():
    # El mando puede importar mente antes de que trucos termine de inicializar AJ.
    # Estas dependencias solo hacen falta al consultar un cuerpo durante el juego.
    from . import ciclo_vida, realismo_npc, necesidades_npc
    return ciclo_vida, realismo_npc, necesidades_npc


def activo(p):
    return MN.estres_activo(p) and DP.local(p)


def _npc(p, q):
    _, RN, NN = _sistemas()
    return NN.humano(q) and RN._valido(p, q)


def _numero(n, defecto=0.):
    try:
        n = float(n)
        return n if math.isfinite(n) else defecto
    except (TypeError, ValueError, OverflowError):
        return defecto


def _ahora(p):
    return p.dia * 1440 + p.reloj


def estado(p, q):
    """El cuerpo canónico guarda la actitud y el reloj aunque cambie de escena."""
    if q is p.j:
        return p.mv()
    cuerpo = _sistemas()[0].cuerpo(p, q)
    d = cuerpo.get("estres_social")
    if not isinstance(d, dict):
        d = cuerpo["estres_social"] = {}
    d["estres"] = max(0., min(100., _numero(d.get("estres"))))
    if d.get("actitud_delito") not in ACTITUDES:
        ficha = getattr(q, "ficha", {}) or {}
        actitud = ficha.get("actitud_delito")
        opciones = [x for x in AJ.lista("actitudes_npc") if x in ACTITUDES] or ["rechaza"]
        d["actitud_delito"] = actitud if actitud in ACTITUDES else random.choice(opciones)
    ahora, anterior = _ahora(p), _numero(d.get("minuto"), _ahora(p))
    d["minuto"] = ahora
    if activo(p) and ahora > anterior:
        d["estres"] = max(0., d["estres"] - (ahora - anterior) / 60 * MN.AJE("baja_hora"))
    return d


def actitud(p, q=None):
    d = estado(p, p.j if q is None else q)
    if d.get("actitud_delito") not in ACTITUDES:
        d["actitud_delito"] = "rechaza"
    return d["actitud_delito"]


def fuente(nombre):
    for linea in AJ.lista("fuentes"):
        prefijo, _, categoria = linea.partition("=")
        if prefijo and nombre.startswith(prefijo):
            return categoria
    return None


def permite(p, n, categoria):
    """Los interruptores solo filtran aumentos propios: el alivio sigue pasando."""
    if n <= 0:
        return True
    if categoria == "delitos" and actitud(p) != "rechaza":
        return False
    return not categoria or not TS.activo(p, "sin_estres_" + categoria)


def sumar_npc(p, q, n):
    if not activo(p) or q is p.j or not isinstance(q, Persona) or not _npc(p, q):
        return
    d = estado(p, q)
    if n > 0:
        n *= p.mv_factor_estres()
    d["estres"] = max(0., min(100., d["estres"] + n))


def delito(p, autor, victima=None, cantidad=None):
    """Agrupa los avisos de la misma víctima durante el plazo nativo de sucesos."""
    if not activo(p) or (autor is not p.j and not _npc(p, autor)):
        return
    if victima is not None:
        if getattr(victima, "inofensivo", False) or getattr(victima, "deportivo", False):
            return
        autores = getattr(victima, "_estres_autores", None)
        if not isinstance(autores, dict):
            autores = victima._estres_autores = {}
        ident, ahora = str(_sistemas()[0].cuerpo(p, autor)["id"]), time.monotonic()
        if ahora - autores.get(ident, -1e9) < MN.AJE("cada_seg"):
            return
        autores[ident] = ahora
        while len(autores) > 32:
            del autores[next(iter(autores))]
    n = AJ("delito") if cantidad is None else cantidad
    if autor is p.j:
        p.mv_estres(n, callar=True, fuente="delitos")
    elif actitud(p, autor) == "rechaza":
        sumar_npc(p, autor, n)


def baja(p, q, causa_jugador, autor=None):
    autor = p.j if causa_jugador else autor
    if autor is not None:
        delito(p, autor, q)


def sonido(p, nombre, xy, n):
    """Solo ruido físico cercano; las facturas y avisos privados no se propagan."""
    if not activo(p) or n <= 0:
        return
    categoria = fuente(nombre)
    if categoria != "peligro" and not nombre.startswith("dolor"):
        return
    punto = p.pos() if xy is None else xy
    if not isinstance(punto, (tuple, list)) or len(punto) < 2:
        return
    radio = AJ("radio_dolor" if nombre.startswith("dolor") else "radio_peligro")
    ahora = time.monotonic()
    _, RN, NN = _sistemas()
    for q in RN.actores(p):
        if q is p.j or not NN.humano(q) or NN.oculto(p, q) or math.hypot(q.x - punto[0], q.y - punto[1]) > radio:
            continue
        tiempos = getattr(q, "_estres_sonidos", None)
        if not isinstance(tiempos, dict):
            tiempos = q._estres_sonidos = {}
        if ahora - tiempos.get(categoria, -1e9) >= MN.AJE("cada_seg"):
            tiempos[categoria] = ahora
            sumar_npc(p, q, n)


def factor_punteria(p, q):
    if not activo(p) or not _npc(p, q) or q is p.j:
        return 1.
    if estado(p, q)["estres"] >= MN.AJE("crisis"):
        return max(.05, 1. - MN.AJE("temblor_punteria"))
    return 1.


def descripcion(p, q):
    if not activo(p) or q is p.j or not _npc(p, q):
        return ""
    return tr("Estrés: {n} de 100.").format(n=int(estado(p, q)["estres"]))


def menu_actitud(p):
    def elegir(valor):
        p.mv()["actitud_delito"] = valor
        p.app.cerrar(menu)
        p.app.decir(tr("Actitud ante tus propios delitos: {actitud}.").format(actitud=nombres[valor]), True)
    nombres = {"rechaza": tr("te desagradan"), "indiferente": tr("te son indiferentes"),
               "disfruta": tr("los disfrutas")}
    menu = Menu(p.app, tr("Actitud ante tus propios delitos"), [
        Opcion(nombre, lambda valor=valor: elegir(valor),
               ayuda=tr("Solo cambia el estrés por tus propios delitos y muertes causadas. El peligro, el dolor y las demás fuentes siguen contando. Se guarda con este personaje."))
        for valor, nombre in nombres.items()])
    p.app.abrir(menu)
