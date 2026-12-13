"""Identidad de cada cruce real; repetir una llegada no crea otro viaje."""
import copy
import uuid

from . import empresa_temporal as ET


def _vidas(p):
    from . import vidas_epocas
    return vidas_epocas.actual(p)


def _cuerpo(p):
    from . import ciclo_vida
    return ciclo_vida.cuerpo(p)["id"]


def preparar(p, linea, origen, destino):
    from . import espiritu_estado as E
    if (not E.local(p) or origen not in ET.EPOCAS or destino not in ET.EPOCAS
            or origen == destino or ET.epoca(p) != origen
            or _vidas(p) is not linea):
        return None
    d = ET.estado(p).setdefault("viajes", {})
    anterior = d.get("pendiente")
    cuerpo = _cuerpo(p)
    if (isinstance(anterior, dict) and anterior.get("linea") == linea["id"]
            and anterior.get("cuerpo_id") == cuerpo and anterior.get("origen") == origen
            and anterior.get("destino") == destino):
        # La intención persiste, pero el calendario corresponde a la salida real.
        anterior["dia"] = p.dia
        return anterior
    numero = max(0, int(d.get("contador", 0))) + 1
    viaje = {"id": uuid.uuid4().hex, "numero": numero, "linea": linea["id"],
             "origen": origen, "destino": destino, "cuerpo_id": cuerpo, "dia": p.dia}
    d.update(contador=numero, pendiente=viaje)
    return viaje


def vigente(p, viaje, completado=False):
    """Valida contra el registro guardado, no contra una copia recibida por evento."""
    from . import espiritu_estado as E
    if not E.local(p) or not isinstance(viaje, dict):
        return False
    viajes = ET.consultar(p).get("viajes", {})
    registrado = viajes.get("ultimo" if completado else "pendiente")
    linea = _vidas(p)
    claves = ("id", "numero", "linea", "origen", "destino", "cuerpo_id", "cuerpo_destino", "dia")
    return (isinstance(registrado, dict) and all(registrado.get(k) == viaje.get(k) for k in claves)
            and bool(viaje.get("id")) and viaje.get("origen") != viaje.get("destino")
            and linea is not None and linea["id"] == viaje.get("linea")
            and ET.epoca(p) == viaje.get("destino")
            and _cuerpo(p) == viaje.get("cuerpo_destino")
            and viaje.get("cuerpo_destino") != viaje.get("cuerpo_id"))


def _salida_vigente(p, viaje, en_destino):
    """El mismo registro, comprobado antes de sustituir el perfil de origen."""
    from . import espiritu_estado as E
    if not E.local(p) or not isinstance(viaje, dict):
        return False
    registrado = ET.consultar(p).get("viajes", {}).get("pendiente")
    linea = _vidas(p)
    claves = ("id", "numero", "linea", "origen", "destino", "cuerpo_id", "dia")
    return (isinstance(registrado, dict) and all(registrado.get(k) == viaje.get(k) for k in claves)
            and bool(viaje.get("id")) and not registrado.get("cuerpo_destino")
            and not viaje.get("cuerpo_destino") and viaje.get("origen") != viaje.get("destino")
            and linea is not None and linea["id"] == viaje.get("linea")
            and ET.epoca(p) == viaje.get("destino" if en_destino else "origen")
            and _cuerpo(p) == viaje.get("cuerpo_id"))


def salida_vigente(p, viaje):
    return _salida_vigente(p, viaje, False)


def traslado_vigente(p, viaje):
    """El mapa de destino ya está cargado, pero aún controla el cuerpo de origen."""
    return _salida_vigente(p, viaje, True)


def llegar(p, viaje=None):
    from . import espiritu_estado as E
    if not E.local(p) or getattr(p, "_llegada_temporal_en_curso", False):
        return False
    d = ET.consultar(p).get("viajes", {})
    pendiente = d.get("pendiente")
    if not isinstance(pendiente, dict):
        return False
    if viaje is not None and pendiente.get("id") != viaje.get("id"):
        return False
    linea = _vidas(p)
    if (linea is None or linea["id"] != pendiente.get("linea")
            or ET.epoca(p) != pendiente.get("destino") or _cuerpo(p) == pendiente.get("cuerpo_id")):
        return False
    pendiente["cuerpo_destino"] = _cuerpo(p)
    if not vigente(p, pendiente):
        return False
    from . import carga_epocas
    p._llegada_temporal_en_curso = True
    try:
        carga_epocas.recibir(p, pendiente)
        p.eventos.emitir("viaje_temporal_completado", viaje=copy.deepcopy(pendiente))
        d["ultimo"] = copy.deepcopy(pendiente)
        d["pendiente"] = None
        return True
    finally:
        p._llegada_temporal_en_curso = False
