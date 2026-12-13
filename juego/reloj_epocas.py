"""Calendarios de cada época y minutos realmente vividos, compartidos por todos los cuerpos."""
import copy
import math

from . import empresa_temporal as ET, espiritu_estado as E


def epoca(p, mapa=None):
    """Acepta mapas, sus identificadores y los recintos de una localidad."""
    m = getattr(p, "mundo", None) if mapa is None else mapa
    if isinstance(m, str):
        m = p.mapas.get(m.split("::interior::", 1)[0])
    vistos = set()
    while m is not None and id(m) not in vistos:
        vistos.add(id(m))
        if getattr(m, "epoca", None) == 1929:
            return "1929"
        origen = getattr(m, "localidad", None)
        siguiente = p.mapas.get(origen) if isinstance(origen, str) else None
        if siguiente is None or siguiente is m:
            break
        m = siguiente
    return "presente"


def activo(p):
    return E.local(p) and p.cfg["epoca_presente"] == "pausa"


def _numero(n):
    return isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n)


def _fecha(p):
    return {"dia": int(p.dia), "reloj": float(p.reloj)}


def _valida(f):
    return (isinstance(f, dict) and isinstance(f.get("dia"), int) and not isinstance(f["dia"], bool)
            and _numero(f.get("reloj")) and 0 <= f["reloj"] <= 1440
            and _numero(f.get("minutos")) and f["minutos"] >= 0)


def consultar(p):
    e = ET.consultar(p).get("relojes", {})
    return e if isinstance(e, dict) and e.get("v") == 1 else {}


def _estado(p):
    e = ET.estado(p).get("relojes")
    if (not isinstance(e, dict) or e.get("v") != 1 or not isinstance(e.get("epocas"), dict)
            or not _numero(e.get("total")) or e["total"] < 0):
        e = {"v": 1, "actual": epoca(p), "pausa": activo(p), "total": 0., "epocas": {}}
        ET.estado(p)["relojes"] = e
    for era in ET.EPOCAS:
        if era in e["epocas"] and not _valida(e["epocas"][era]):
            del e["epocas"][era]
    return e


def _modo(p, e):
    pausa = activo(p)
    if e.get("pausa") != pausa:
        anterior = e.get("politica", {})
        revision = anterior.get("revision", 0) if isinstance(anterior, dict) else 0
        revision = revision if isinstance(revision, int) and not isinstance(revision, bool) and revision >= 0 else 0
        e["politica"] = {"revision": revision + 1, "total": e["total"],
                        "epocas": {era: e["epocas"].get(era, {}).get("minutos", 0.) for era in ET.EPOCAS}}
    if e.get("pausa") != pausa or not pausa:
        # Cambiar de política no restaura una fecha anterior a su activación.
        for f in e["epocas"].values():
            f.update(_fecha(p))
    e["pausa"] = pausa


def guardar(p):
    """Captura el reloj activo sin adelantar días ni avisar a los sistemas diarios."""
    if not E.local(p):
        return False
    e = _estado(p)
    _modo(p, e)
    era = epoca(p)
    f = e["epocas"].setdefault(era, dict(_fecha(p), minutos=0.))
    f.update(_fecha(p))
    e["actual"] = era
    return True


def avanzar(p, minutos):
    """Solo suma tiempo efectivamente transcurrido; no se deduce de fechas reiniciadas."""
    if not E.local(p) or not _numero(minutos) or minutos <= 0:
        return False
    e = _estado(p)
    _modo(p, e)
    era = epoca(p)
    f = e["epocas"].setdefault(era, dict(_fecha(p), minutos=0.))
    total, transcurrido = e["total"] + minutos, f["minutos"] + minutos
    if not math.isfinite(total) or not math.isfinite(transcurrido):
        return False
    e["total"], f["minutos"] = total, transcurrido
    f.update(_fecha(p))
    e["actual"] = era
    return True


def entrar(p, destino):
    """Restaura antes de activar el cuerpo; la primera visita conserva la fecha de entrada nativa."""
    if not E.local(p) or destino not in ET.EPOCAS or epoca(p) != destino:
        return False
    e = _estado(p)
    _modo(p, e)
    f = e["epocas"].setdefault(destino, dict(_fecha(p), minutos=0.))
    if activo(p):
        p.dia, p.reloj = f["dia"], f["reloj"]
    else:
        f.update(_fecha(p))
    e["actual"] = destino
    return True


def reloj(p, era=None):
    """Una copia de la fecha activa o guardada; una época sin visitar no tiene fecha."""
    era = epoca(p) if era is None else str(era)
    if era not in ET.EPOCAS:
        return None
    if era == epoca(p):
        return _fecha(p)
    f = consultar(p).get("epocas", {}).get(era)
    return copy.deepcopy({k: f[k] for k in ("dia", "reloj")}) if _valida(f) else None


def transcurrido(p, era=None):
    """Minutos activos en una época, o minutos totales reales entre todas ellas."""
    e = consultar(p)
    n = e.get("total", 0.) if era is None else e.get("epocas", {}).get(str(era), {}).get("minutos", 0.)
    return float(n) if _numero(n) and n >= 0 else 0.


def politica(p):
    """Frontera de la última política, antes de sumar su primer intervalo real."""
    marca = consultar(p).get("politica", {})
    if (not isinstance(marca, dict) or not isinstance(marca.get("revision"), int)
            or isinstance(marca["revision"], bool) or marca["revision"] < 0
            or not _numero(marca.get("total")) or marca["total"] < 0
            or not isinstance(marca.get("epocas"), dict)
            or any(not _numero(marca["epocas"].get(era)) or marca["epocas"][era] < 0 for era in ET.EPOCAS)):
        return {"revision": 0, "total": 0., "epocas": {era: 0. for era in ET.EPOCAS}}
    return copy.deepcopy(marca)


def restaurar_provisional(p, fecha, libro):
    """Deshace solo el reloj si el llamador conserva el contexto de salida."""
    p.dia, p.reloj = fecha["dia"], fecha["reloj"]
    if libro:
        ET.estado(p)["relojes"] = copy.deepcopy(libro)
    else:
        ET.estado(p).pop("relojes", None)
