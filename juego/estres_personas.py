"""Estrés local por fuentes y actitud personal ante los propios delitos."""
import math
import random
import time
from functools import cache
from dataclasses import dataclass

from .ajustes import Ajustes
from .entidades import Persona
from .i18n import tr
from .menus import Menu, Opcion
from . import defensa_propia as DP, mente as MN, discapacidad
from . import trucos_supervivencia as TS, espiritu_estado as ES, nucleo_estado as NE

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
    # Los cuerpos y PNJ cargan mundo, que consulta mente.huecos al inicializarse.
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


def sumar_npc(p, q, n, *, fuente=None):
    if not activo(p) or q is p.j or not isinstance(q, Persona) or not _npc(p, q):
        return
    if n > 0 and (NE.ilimitado(p, q) or NE.retorno(p, q) or fuente and NE.compartido(p, q, "sin_estres_" + fuente)):
        return
    d = estado(p, q)
    if n > 0:
        n *= p.mv_factor_estres() * discapacidad.factor_estres(p, q)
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
        sumar_npc(p, autor, n, fuente="delitos")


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
            sumar_npc(p, q, n, fuente=categoria or "salud")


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


@dataclass(eq=False)
class ReciboAlivio:
    partida: object
    jugador: object
    origen: object
    objetivo: object
    persona: object
    origen_id: str
    objetivo_id: str
    usado: bool = False
    confirmado: bool = False


def _contexto_alivio(p, q=None):
    if not DP.local(p) or p.app.partida is not p:
        return None
    C, _, N = _sistemas()
    origen = C.cuerpo(p)
    if q is None or q is p.j:
        if not ES.puede_actuar(p) or _numero(p.j.salud) <= 0:
            return None
        objetivo = origen
    elif isinstance(q, dict):
        solicitado = C.cuerpo(p, q)
        objetivo = next((c for _, c, r in C._registros(p) if c is solicitado
                         and not (r and (r.get("muerto") or r.get("desaparecido") or r.get("pendiente")))), None)
        if objetivo is None or objetivo is origen:
            return None
    else:
        if not _npc(p, q) or not N.humano(q):
            return None
        objetivo = C.cuerpo(p, q)
    if (not objetivo.get("id") or objetivo.get("muerto") or objetivo.get("desaparecido")
            or objetivo.get("pendiente")):
        return None
    return origen, objetivo


def preparar_alivio(p, q=None):
    """Recibo de un intento real, creado dentro de la acción, no al abrir su menú."""
    contexto = _contexto_alivio(p, q)
    if contexto is None:
        return None
    origen, objetivo = contexto
    return ReciboAlivio(p, p.j, origen, objetivo, q, str(origen["id"]), str(objetivo["id"]))


def _rebajar(p, recibo, cantidad):
    if not isinstance(recibo, ReciboAlivio) or recibo.usado or recibo.partida is not p:
        return 0.
    recibo.usado = True
    contexto = _contexto_alivio(p, recibo.persona)
    if (contexto is None or p.j is not recibo.jugador
            or contexto[0] is not recibo.origen or contexto[1] is not recibo.objetivo
            or str(contexto[0].get("id")) != recibo.origen_id
            or str(contexto[1].get("id")) != recibo.objetivo_id):
        return 0.
    recibo.confirmado = True
    cantidad = max(0., _numero(cantidad))
    d = estado(p, p.j if recibo.persona is None else recibo.persona)
    antes = max(0., _numero(d.get("estres")))
    d["estres"] = max(0., antes - cantidad)
    return antes - d["estres"]


def aliviar_actividad(p, recibo):
    """Un éxito confirmado alivia una sesión; no cura lesiones ni otros efectos."""
    return _rebajar(p, recibo, MN.AJE("terapia_alivio"))


def aliviar_continuo(p, segundos, actividad="nadar"):
    """Alivio proporcional al movimiento real, con el ritmo base del día elegido."""
    if (actividad != "nadar" or isinstance(segundos, bool) or not isinstance(segundos, (int, float))
            or not math.isfinite(segundos) or segundos <= 0 or p.j.veh is not None
            or ES.en_espiritu(p) or not getattr(p, "nadando", False)):
        return 0.
    recibo = preparar_alivio(p)
    horas = _numero(MN.AJE("terapia_horas"))
    ritmo = _numero(p.ritmo_reloj())
    if recibo is None or horas <= 0 or ritmo <= 0:
        return 0.
    minutos = segundos * ritmo
    if not math.isfinite(minutos):
        return 0.
    cantidad = max(0., _numero(MN.AJE("terapia_alivio"))) * minutos / (horas * 60.)
    if not math.isfinite(cantidad):
        return 0.
    alivio = _rebajar(p, recibo, cantidad)
    if not recibo.confirmado:
        return 0.
    datos = recibo.objetivo.get("alivio_actividad")
    if not isinstance(datos, dict):
        datos = recibo.objetivo["alivio_actividad"] = {}
    previo = datos.get(actividad, {})
    previo = previo if isinstance(previo, dict) else {}
    datos[actividad] = {
        "minutos": min(1e12, max(0., _numero(previo.get("minutos"))) + minutos),
        "alivio": min(1e12, max(0., _numero(previo.get("alivio"))) + alivio),
    }
    return alivio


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
