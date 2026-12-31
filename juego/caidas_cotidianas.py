"""Tropiezos durante desplazamientos a pie y atención de lesiones ajenas al combate."""
import math
import random

from . import nucleo_estado as NE, posesion_estado, realismo_npc as RN
from .i18n import tr
from .partida_local import local

_AZAR = random.Random()
_INTERVALO = 30.
_DURACION = {"caida": 120., "torcedura": 90.}


def _activo(p, q):
    return (p.cfg["vida_realista"] and local(p) and q is not p.j and q.salud > 0 and not q.muerto
            and not getattr(q, "desaparecido", False) and q.tipo not in ("perro", "perro_policia", "jugador")
            and not any(getattr(q, k, None) is not None for k in ("po_id", "pe_id", "id_red")))


def _lesion(q):
    e = getattr(q, "caida_cotidiana", None)
    if isinstance(e, dict) and e.get("tipo") in ("caida", "torcedura") and RN._numero(e.get("resta")) > 0:
        return e


def necesita(p, q):
    # Las heridas de tráfico y de moto conservan su reloj y su causa original.
    return bool(_activo(p, q) and (_lesion(q) or RN._lesion(p, q)))


def descripcion(p, q):
    if not _activo(p, q):
        return ""
    e = _lesion(q)
    if e:
        if e["tipo"] == "caida":
            return tr("Ha sufrido una caída y pide ayuda para volver a moverse.")
        return tr("Se ha torcido un tobillo y pide ayuda para descansar.")
    if RN._lesion(p, q):
        return tr("Necesita asistencia por una lesión de tráfico.")
    return ""


def factor_paso(p, q):
    e = _lesion(q)
    if e and _activo(p, q):
        return .55 if e["tipo"] == "caida" else .75
    return 1.


def ayudar(p, q):
    """La petición vigente ya ha comprobado distancia e identidad. No restaura otros daños."""
    if not necesita(p, q):
        return False
    e = _lesion(q)
    if e:
        e["resta"] = 0.
    if RN._lesion(p, q):
        q.lesion_npc = {}
        q.__dict__.pop("_rn_lesion_autor", None)
    return True


def _a_pie(p, q):
    if (not q.activo or q.hostil or q.estado not in ("pasea", "sigue")
            or any(getattr(q, k, None) for k in ("veh", "rehen", "reducido", "dormido", "inconsciente", "ko",
                                                "t_gas", "paseo_agua", "_cuidados_compartidos"))
            or q.necesidades_npc.get("fase") == "cuidado" or getattr(q, "mapa", p.mundo.id) != p.mundo.id
            or q not in p.personas or posesion_estado.controlado(p, q)
            or NE.protegido_en_prision(p, q) or NE.compartido(p, q, "invencible")
            or NE.ilimitado(p, q) or NE.retorno(p, q) or NE.espiritual(p, q) or RN._lesion(p, q)):
        return False
    return not any(q in getattr(v, "pasajeros", ()) or q is getattr(v, "conductor", None) for v in p.vehiculos)


def _riesgo(p, q):
    apoyos = p.sis.apoyos_movilidad
    ayuda, _ = apoyos.actual(q) if p.cfg.v.get("ayudas_movilidad", True) else (None, None)
    if ayuda and ayuda["tipo"] in ("motor", "manual"):
        return None, 0.
    vulnerable = apoyos.elegible(q)
    prob = .018 if vulnerable else .002
    if getattr(q, "sueno", 0) >= 80:
        prob *= 1.5
    if ayuda and ayuda["tipo"] == "baston":
        prob *= .5
    return ("caida" if vulnerable else "torcedura"), prob


def avanzar(p, q, minutos):
    """Un sorteo por tramo andado, no por fotograma. Los saltos de reloj no inventan paseos."""
    if minutos <= 0 or not _activo(p, q):
        return
    e = getattr(q, "caida_cotidiana", None)
    if isinstance(e, dict):
        for campo in ("resta", "espera"):
            e[campo] = max(0., RN._numero(e.get(campo)) - minutos)
        if not e["espera"] and not e["resta"]:
            q.__dict__.pop("caida_cotidiana", None)
        return
    if not p.cfg["caidas_cotidianas"]:
        q.__dict__.pop("_trayecto_caida", None)
        return
    # La posición usada para medir el desplazamiento solo vale en la escena actual.
    mapa = id(p.mundo)
    marca = getattr(q, "_trayecto_caida", None)
    if not marca or marca[0] != mapa:
        q._trayecto_caida = [mapa, q.x, q.y, 0.]
        return
    marca[3] += minutos
    if marca[3] < _INTERVALO:
        return
    metros = math.hypot(q.x - marca[1], q.y - marca[2])
    marca[1:] = [q.x, q.y, marca[3] % _INTERVALO]
    if not .5 <= metros <= 200 or not _a_pie(p, q):
        return
    tipo, prob = _riesgo(p, q)
    if not tipo or _AZAR.random() >= prob:
        return
    q.caida_cotidiana = {"tipo": tipo, "resta": _DURACION[tipo], "espera": 1440.}
    q.__dict__.pop("_trayecto_caida", None)
    if q.dist(*p.pos()) <= 15:
        p.son("dolor", xy=(q.x, q.y), ref=6, tono=q.tono)
