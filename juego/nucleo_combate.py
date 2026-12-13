"""Adaptadores reales de combate del núcleo, antes de crédito o efectos de daño."""
import copy
import math
import random

from . import nucleo_estado as NE, trucos as T
from . import ciclo_vida as C, necesidades_npc as N, justicia_npc as J
from . import inventario_npc as I, trucos_armas as A, trucos_robo as R
from .entidades import Persona


def golpe(p, autor, victima, dano):
    if dano <= 0 or NE.unidos(p, autor, victima):
        return 0.0 if NE.unidos(p, autor, victima) else dano
    enemigo = hostil(p, autor, victima)
    if (enemigo and NE.compartido(p, autor, "espiritu_letal")
            and p.truco_espiritu() >= T.AJ("espiritu_max")):
        return max(dano, getattr(victima, "salud", 0) + 1)
    return dano


def vigente(p, q):
    return isinstance(q, Persona) and not q.muerto and any(a is q for a in N.actores(p))


def combatiente(p, q):
    return vigente(p, q) and NE.miembro(p, q) and C.adulto(p, q)


def hostil(p, defensor, q):
    return bool(vigente(p, q) and not NE.unidos(p, defensor, q)
                and C.adulto(p, q) and not getattr(q, "inofensivo", False) and not getattr(q, "deportivo", False)
                and (getattr(q, "hostil", False) or q.tipo in ("enemigo", "banda") or J.legal(p, defensor, q)))


def mapa(p, q):
    return combatiente(p, q) and NE.compartido(p, q, "alcance_mapa")


def robar(p, defensor, agresor):
    """Pertenencias finitas para el defensor; nunca ingresos del jugador."""
    if (not combatiente(p, defensor) or not vigente(p, agresor) or NE.estate(p, agresor)
            or not NE.compartido(p, defensor, "robar_agresores") or R.tomado(agresor)):
        return False
    origen, destino = I.preparar(p, agresor), I.preparar(p, defensor)
    objetos = origen.get("objetos", [])
    if not isinstance(objetos, list) or not isinstance(destino.get("objetos", []), list):
        return False
    copias = copy.deepcopy(objetos)
    arma = p.armas_d.get(agresor.arma or "")
    arma = arma if arma and arma["id"] not in ("punos", "pies") else None
    meta = origen.get("arma_metadatos", {})
    meta = {k: copy.deepcopy(v) for k, v in meta.items() if k not in ("cargador", "reserva", "municion")} if isinstance(meta, dict) else {}
    dinero, municion = I.entero(origen.get("dinero")), I.entero(origen.get("municion"))
    # Se vacía antes de cualquier daño, botín, audio o callback. La marca nativa
    # impide que el robo del jugador o la caída vuelva a generar esos bienes.
    origen["dinero"], origen["objetos"], origen["municion"] = 0, [], 0
    agresor.dinero = 0
    agresor.tr_robo_tomado = agresor.atracado = True
    if arma:
        agresor.arma = None
        origen.pop("arma_metadatos", None)
    destino["dinero"] = I.entero(destino.get("dinero")) + dinero
    defensor.dinero = destino["dinero"]
    destino.setdefault("objetos", []).extend(copias)
    if arma:
        meta["robado"] = True
        if not defensor.arma or defensor.arma in ("punos", "pies"):
            defensor.arma = arma["id"]
            destino["municion"], destino["arma_metadatos"] = municion, meta
        else:
            destino["objetos"].append({"tipo": "arma", "id": arma["id"],
                                      "municion": municion, "metadatos": meta, "robado": True})
    return True


def ataque(p, agresor, defensor, arma):
    """Después de consumir y oír el disparo, antes de acertar o causar daño."""
    if not combatiente(p, defensor) or not vigente(p, agresor) or NE.unidos(p, agresor, defensor):
        return False
    robar(p, defensor, agresor)
    if arma.get("tipo") != "fuego" or not NE.compartido(p, defensor, "devolver_disparos"):
        return False
    p.son("bala_impacto", xy=(agresor.x, agresor.y), ref=10, maxd=150)
    # La devolución no vuelve al selector de proyectiles: una sola liquidación
    # con el defensor como autor y su defensa propia nativa ya registrada.
    p.herir_por_otro(agresor, max(0., float(arma.get("dano", 0))), defensor)
    return True


def antes_dano(p, autor, victima):
    if combatiente(p, autor) and J.legal(p, autor, victima):
        robar(p, autor, victima)


def contactos(p, dt):
    if dt <= 0 or not NE.local(p):
        return
    actores = list(N.actores(p))
    for defensor in actores:
        if not combatiente(p, defensor) or not NE.compartido(p, defensor, "eliminar_al_contacto"):
            continue
        for q in actores:
            if (q is not defensor and not q.muerto
                    and math.dist(A.posicion(p, defensor), A.posicion(p, q)) <= T.AJ("contacto_metros")
                    and hostil(p, defensor, q)):
                robar(p, defensor, q)
                p.herir_por_otro(q, max(1., q.salud + 1.), defensor)


def vehiculo(p, v, opcion="vehiculo_indestructible"):
    if not NE.local(p) or v is None or v.muerto or not any(x is v for x in p.vehiculos):
        return False
    ocupantes = list(getattr(v, "pasajeros", ()))
    conductor = getattr(v, "conductor", None)
    if isinstance(conductor, Persona) and not any(q is conductor for q in ocupantes):
        ocupantes.append(conductor)
    return any(vigente(p, q) and NE.compartido(p, q, opcion) for q in ocupantes)


def aliado(p, q, objetivo, acierto):
    """El aliado del núcleo dispara su arma y cobra sus propias consecuencias."""
    if not combatiente(p, q) or not hostil(p, q, objetivo):
        return
    arma = I.arma(p, q)
    distancia = math.dist(A.posicion(p, q), A.posicion(p, objetivo))
    if not mapa(p, q) and distancia > float(arma.get("alcance", 0)):
        q.t_disparo = .3
        return
    q.t_disparo = max(.2, float(arma.get("cadencia", 1)) * 2.5)
    if not I.gastar(p, q, arma):
        return
    J.registrar(p, q, objetivo, tipo="ataque")
    p.son(arma["sonido"], xy=(q.x, q.y), ref=4 if arma["tipo"] == "cuerpo" else 14)
    if ataque(p, q, objetivo, arma):
        return
    if arma["tipo"] == "fuego":
        p.susto_por_tiros(q.x, q.y)
    if random.random() < NE.punteria(p, q, acierto) * N.punteria_total(p, q):
        p.herir_por_otro(objetivo, max(0., float(arma.get("dano", 0))), q)
