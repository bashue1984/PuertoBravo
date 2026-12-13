"""Autorizaciones guardadas de encargos reales; no conceden acciones al observador."""
import math
import uuid
from dataclasses import dataclass

from . import empresa_temporal as ET, espiritu_estado as E, epocas, produccion_anexos as PA


def _cuerpo(p):
    from . import ciclo_vida as C
    return C.cuerpo(p)


def _entero(v):
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def _fila(p, x):
    return (E.local(p) and isinstance(x, dict)
            and any(x is f for f in p.j.taller_armas.cola)
            and _entero(x.get("n")) and x["n"] > 0
            and _entero(x.get("hechas", 0)) and x.get("hechas", 0) < x["n"]
            and ET.definicion(p, "arma", x.get("modelo")) is not None)


def autorizar(p, x):
    """Se llama después de insertar un pedido permitido, nunca por fabricarlo."""
    contexto = ET._contexto(p)
    if contexto is None or not _fila(p, x):
        return False
    a = x.get("empresa_encargo")
    if (not isinstance(a, dict) or a.get("modelo") != x["modelo"]
            or a.get("epoca") != ET.epoca(p)):
        a = {"id": uuid.uuid4().hex, "actor": str(contexto[1]["id"]),
             "modelo": x["modelo"], "epoca": ET.epoca(p)}
        x["empresa_encargo"] = a
    a["n"] = x["n"]
    return True


def _autorizacion(p, x):
    if not _fila(p, x):
        return None
    a = x.get("empresa_encargo")
    if (not isinstance(a, dict) or not a.get("id") or not a.get("actor")
            or a.get("modelo") != x["modelo"] or a.get("epoca") != ET.epoca(p)
            or a.get("n") != x["n"]):
        return None
    return a


def _local(p, l):
    if (l is None or p.lugares.get(getattr(l, "id", None)) is not l
            or not epocas.de_aqui(p, l) or not PA.propio(p, l)):
        return False
    return PA.anexo_armas(p, l) or any(l is f for f in p.imp_tuyos("taller_armas"))


def _modelo(p, x):
    from . import taller_modelos as TM
    return TM.modelo(x.get("modelo"), p)


def iniciar(p, x, l, material_antes):
    """Guarda el débito exacto de una unidad, después de consumir su material."""
    a = _autorizacion(p, x)
    mo = _modelo(p, x) if a else None
    if not a or not mo or not _local(p, l):
        return False
    material, horas = mo.get("material", 1), mo.get("horas", 1)
    despues = p.arm().get("material", 0)
    if (not _entero(material) or material <= 0 or not _entero(material_antes)
            or not _entero(despues) or material_antes - despues != material
            or isinstance(horas, bool) or not isinstance(horas, (int, float))
            or not math.isfinite(horas) or horas <= 0):
        return False
    x["empresa_unidad"] = {"encargo": a["id"], "numero": x.get("hechas", 0) + 1,
        "material": material, "horas": float(horas), "lugar": l.id}
    return True


def _cantidad(p, modelo, destino):
    d = p.j.arsenal.armas if destino == "banda" else p.j.taller_armas.stock
    return int(d.get(modelo, 0))


@dataclass(eq=False)
class ReciboEncargo:
    partida: object
    jugador: object
    mapa: object
    cuerpo: object
    cuerpo_id: str
    fila: object
    autorizacion: object
    unidad: object
    lugar: object
    destino: str
    existencias: int
    usado: bool = False


def preparar(p, x, l):
    """Captura la unidad terminada antes de incrementar existencias y hechas."""
    a = _autorizacion(p, x)
    u = x.get("empresa_unidad") if a else None
    mo = _modelo(p, x) if a else None
    if (not a or not mo or not isinstance(u, dict) or not _local(p, l)
            or u.get("encargo") != a["id"] or u.get("numero") != x.get("hechas", 0) + 1
            or not _entero(u.get("numero")) or not _entero(u.get("material")) or u["material"] <= 0
            or u["material"] != mo.get("material", 1)
            or isinstance(u.get("horas"), bool) or not isinstance(u.get("horas"), (int, float))
            or not math.isfinite(u["horas"]) or u["horas"] <= 0
            or u["horas"] != mo.get("horas", 1)):
        return None
    horas = x.get("horas", 0)
    if (isinstance(horas, bool) or not isinstance(horas, (int, float))
            or not math.isfinite(horas) or horas < u["horas"]):
        return None
    destino = "banda" if p.j.taller_armas.destino.get(x["modelo"]) == "banda" else "taller"
    cuerpo = _cuerpo(p)
    return ReciboEncargo(p, p.j, p.mundo, cuerpo, str(cuerpo["id"]), x, a, u, l, destino,
                        _cantidad(p, x["modelo"], destino))


def confirmar(p, r):
    """Registra solo una salida real; la autorización de encargar puede ser anterior."""
    if not isinstance(r, ReciboEncargo) or r.partida is not p or r.usado:
        return False
    r.usado = True
    x, a, u = r.fila, r.autorizacion, r.unidad
    # La fila puede haber terminado: por eso no se usa _fila, que exige trabajo pendiente.
    if (p.j is not r.jugador or p.mundo is not r.mapa or not E.local(p)
            or _cuerpo(p) is not r.cuerpo or str(_cuerpo(p).get("id")) != r.cuerpo_id
            or not any(x is f for f in p.j.taller_armas.cola)
            or x.get("empresa_encargo") is not a or x.get("empresa_unidad") is not u
            or not _local(p, r.lugar) or ET.epoca(p) != a["epoca"]
            or x.get("modelo") != a["modelo"] or x.get("n") != a["n"]
            or x.get("hechas") != u["numero"] or x["hechas"] > x["n"]
            or _cantidad(p, x["modelo"], r.destino) != r.existencias + 1):
        return False
    x.pop("empresa_unidad", None)
    if all(ET.conocido(p, "arma", x["modelo"], era) for era in ET.EPOCAS):
        return False
    ET.estado(p)["planos"].setdefault("arma", {})[x["modelo"]] = {
        "epocas": list(ET.EPOCAS), "origen": a["epoca"], "actor": a["actor"],
        "lugar": r.lugar.id, "dia": p.dia, "cantidad": 1,
        "evento": a["id"] + ":" + str(u["numero"]), "motivo": "encargo"}
    return True
