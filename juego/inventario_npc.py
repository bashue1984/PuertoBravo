"""Equipo finito del actor real, compartido por mando, IA, robo y botín."""
import copy
import math

from . import trucos_robo, ciclo_vida as C, mochila, equipo_especial as E, nucleo_estado as NE, motos as MT, inventario_lotes as L


def entero(v):
    return max(0, int(v)) if isinstance(v, (int, float)) and math.isfinite(v) else 0


def finito(q):
    bolsillo = getattr(q, "tr_bolsillo", None)
    return isinstance(bolsillo, dict) and bolsillo.get("control_finito") is True


def preparar(p, q):
    if trucos_robo.tomado(q) and not isinstance(getattr(q, "tr_bolsillo", None), dict):
        q.tr_bolsillo = {"dinero": 0, "objetos": [], "municion": 0}
    bolsillo = trucos_robo._bolsillo(p, q)
    if not finito(q):
        arma = p.armas_d.get(q.arma or "", {})
        # Es la misma cantidad que el robo nativo podía retirar de este arma.
        bolsillo.setdefault("municion", 0 if trucos_robo.tomado(q) else entero(arma.get("cargador")))
        bolsillo["control_finito"] = True
    bolsillo["municion"] = entero(bolsillo.get("municion"))
    if hasattr(q, "dinero"):
        bolsillo["dinero"] = entero(q.dinero)
    q.dinero = entero(bolsillo.get("dinero"))
    return bolsillo


def arma(p, q):
    a = p.armas_d.get(q.arma or "punos", p.armas_d["punos"])
    bolsillo = getattr(q, "tr_bolsillo", {})
    bolsillo = bolsillo if isinstance(bolsillo, dict) else {}
    if bolsillo.get("enfundada"):
        return p.armas_d["punos"]
    return a


def gastar(p, q, a):
    if (a["tipo"] in ("fuego", "explosivo") and NE.compartido(p, q,
            "explosivos_infinitos" if a["tipo"] == "explosivo" else "municion_infinita")):
        return True
    if not finito(q) or a["tipo"] not in ("fuego", "explosivo"):
        return True
    bolsillo = preparar(p, q)
    if bolsillo["municion"] <= 0:
        return False
    bolsillo["municion"] -= 1
    return True


def pagar(p, q, cantidad):
    bolsillo = preparar(p, q)
    cantidad = entero(cantidad)
    if bolsillo["dinero"] < cantidad:
        return False
    bolsillo["dinero"] -= cantidad
    q.dinero = bolsillo["dinero"]
    return True


def soltar(p, q):
    if not finito(q) or not q.muerto:
        return False
    C._botin(p, q, C.cuerpo(p, q))
    return True


def transferir(p, q):
    """Consume bienes reales antes de entregarlos; no genera un acto de robo."""
    if NE.estate(p, q) or getattr(p.app, "partida", None) is not p or not finito(q):
        return False
    b = preparar(p, q)
    dinero = b["dinero"]
    objetos = b.get("objetos", [])
    objetos = objetos if isinstance(objetos, list) else []
    validos, restantes = [], []
    for item in objetos:
        ident = item.get("id") if isinstance(item, dict) else item
        if isinstance(ident, str) and ident in mochila.CATALOGO:
            copia = copy.deepcopy(item) if isinstance(item, dict) else {"id": ident}
            copia.setdefault("robado", False)
            validos.append(copia)
        else:
            restantes.append(item)  # Un dato de mod desconocido no se destruye.
    a = p.armas_d.get(q.arma or "")
    a = a if a and a["id"] not in ("punos", "pies") else None
    metadatos = b.get("arma_metadatos", {})
    metadatos = {k: copy.deepcopy(v) for k, v in metadatos.items() if k not in ("cargador", "reserva")} if isinstance(metadatos, dict) else {}
    if a and a["id"] in p.j.armas:
        existente = p.j.armas[a["id"]]
        if any(k in existente and existente[k] != v for k, v in metadatos.items()):
            a = None  # Conserva el arma si un mod necesita resolver variantes incompatibles.
    municion = b["municion"] if a else 0
    equipo = E.estado(q)
    protecciones = [k for k in dict.fromkeys((*E.EQUIPO, MT.id_casco(), "hiperimpulsor")) if equipo.get(k) is True]
    custodia = equipo.get("comida_peligrosa", {})
    custodia = custodia if isinstance(custodia, dict) else {}
    comida = custodia.get("comida", {})
    porcion = comida.get("porcion") if isinstance(comida, dict) else None
    if not (isinstance(porcion, dict) and porcion.get("n") == 1
            and custodia.get("receptor") == C.cuerpo(p, q)["id"]):
        porcion = None
    lotes, lotes_restantes = L.separar(p, L.guardados(q))
    if not (dinero or validos or a or protecciones or porcion or lotes):
        return False
    # No callbacks entre vaciar el dueño y entregar: los dos ledgers cambian
    # juntos en el hilo del juego, antes de cualquier botín o sonido nativo.
    q.dinero = b["dinero"] = 0
    b["objetos"] = restantes
    if lotes:
        b[L.CLAVE] = lotes_restantes
    if a:
        q.arma = None
        b["municion"] = 0
        b.pop("arma_metadatos", None)
    for k in protecciones:
        equipo[k] = False
    if porcion is not None:
        custodia.pop("comida")
    b["transferencias_espiritu"] = entero(b.get("transferencias_espiritu")) + 1
    p.j.dinero += dinero
    p.j.mochila.extend(validos)
    p.j.encima.extend(lotes)
    if a:
        ident = a["id"]
        if ident not in p.j.armas:
            cargador = min(entero(a.get("cargador")), municion)
            p.j.armas[ident] = dict(metadatos, cargador=cargador, reserva=municion - cargador)
        else:
            p.j.armas[ident].update(metadatos)
            p.j.armas[ident]["reserva"] = entero(p.j.armas[ident].get("reserva")) + municion
    for k in protecciones:
        p.j.objetos[k] = entero(p.j.objetos.get(k)) + 1
    if porcion is not None:
        p.j.encima.append(copy.deepcopy(porcion))
    return True
