"""Adaptadores reales de combate del núcleo, antes de crédito o efectos de daño."""
import copy
from functools import cache
from types import SimpleNamespace
import math
import random

from . import nucleo_estado as NE
from .trucos_ajustes import AJ, umbral_espiritu
from .entidades import Persona, Vehiculo
from .estado_infancia import activa as infancia_activa


@cache
def _dependencias():
    """Se resuelven al jugar: trucos importa este módulo antes de sistemas.Local."""
    from . import ciclo_vida as C, necesidades_npc as N, justicia_npc as J, inventario_npc as I, trucos_armas as A, trucos_robo as R
    return SimpleNamespace(C=C, N=N, J=J, I=I, A=A, R=R)


def ultima_decision(p, q, *, derribado=False):
    """Solo en una baja confirmada, antes de retirar al actor de los vivos."""
    decidir = getattr(getattr(getattr(p, "sis", None), "nucleo", None), "ultima_decision", None)
    if (not callable(decidir) or not isinstance(q, Persona) or q.muerto
            or getattr(q, "inofensivo", False) or getattr(q, "deportivo", False)
            or getattr(getattr(p, "app", None), "partida", None) is not p
            or not callable(getattr(p, "online_activo", None)) or not callable(getattr(p, "es_anfitrion", None))
            or not NE.local(p) or NE.estate(p, q)):
        return False
    c = getattr(q, "ciclo_vida", None)
    if not isinstance(c, dict) or not c.get("id"):
        if not infancia_activa(p):
            return False
        c = None
    elif (c.get("muerto") or c.get("desaparecido")
          or getattr(p, "_rn_lesion_en_curso", None) is q and isinstance(c.get("agonia"), dict)
          and c["agonia"].get("restante") == 0):
        return False  # El último minuto natural ya lo resolvió el reloj.
    d = _dependencias()
    # El primer golpe de un aliado no es mortal. Al segundo, aunque siga
    # vivo, sus cero puntos lo ocultan de la lista de actores del núcleo.
    salud = q.salud
    derribado = derribado or (salud == 0 and getattr(q, "noqueado", 0) > 0)
    if derribado and salud == 0:
        q.salud = 1.
    acepto = False
    try:
        if not d.N.humano(q) or not any(a is q for a in d.N.actores(p)):
            return False
        if c is None:
            c = d.C.cuerpo(p, q)
        acepto = decidir(c, q=q) is True
        if acepto and derribado:
            q.noqueado = 0.
        return acepto
    finally:
        if derribado and not acepto:
            q.salud = salud


def golpe(p, autor, victima, dano):
    if dano <= 0 or NE.unidos(p, autor, victima):
        return 0.0 if NE.unidos(p, autor, victima) else dano
    enemigo = hostil(p, autor, victima)
    if (enemigo and NE.compartido(p, autor, "espiritu_letal")
            and p.truco_espiritu() >= umbral_espiritu()):
        return max(dano, getattr(victima, "salud", 0) + 1)
    return dano


def vigente(p, q):
    d = _dependencias()
    return isinstance(q, Persona) and not q.muerto and any(a is q for a in d.N.actores(p))


def combatiente(p, q):
    d = _dependencias()
    return NE.miembro(p, q) and d.C.adulto(p, q) and vigente(p, q)


def blanco_protegido(p, q):
    """Conserva la selección para hablar o ayudar. Solo impide una acción hostil del jugador."""
    if isinstance(q, Vehiculo):
        return p.sis.rutinas_vehiculos.no_danar(q, p.j)
    return isinstance(q, Persona) and (NE.interlocutor(p, q) or NE.pareja_penal(p, q))


def hostil(p, defensor, q):
    d = _dependencias()
    return bool(vigente(p, q) and not NE.unidos(p, defensor, q)
                and d.C.adulto(p, q) and not getattr(q, "inofensivo", False) and not getattr(q, "deportivo", False)
                and (getattr(q, "hostil", False) or q.tipo in ("enemigo", "banda") or d.J.legal(p, defensor, q)))


def mapa(p, q):
    return combatiente(p, q) and NE.compartido(p, q, "alcance_mapa")


def robar(p, defensor, agresor):
    """Pertenencias finitas para el defensor; nunca ingresos del jugador."""
    d = _dependencias()
    if (not combatiente(p, defensor) or not vigente(p, agresor) or NE.estate(p, agresor)
            or not NE.compartido(p, defensor, "robar_agresores") or d.R.tomado(agresor)):
        return False
    origen, destino = d.I.preparar(p, agresor), d.I.preparar(p, defensor)
    objetos = origen.get("objetos", [])
    if not isinstance(objetos, list) or not isinstance(destino.get("objetos", []), list):
        return False
    copias = copy.deepcopy(objetos)
    arma = p.armas_d.get(agresor.arma or "")
    arma = arma if arma and arma["id"] not in ("punos", "pies") else None
    meta = origen.get("arma_metadatos", {})
    meta = {k: copy.deepcopy(v) for k, v in meta.items() if k not in ("cargador", "reserva", "municion")} if isinstance(meta, dict) else {}
    dinero, municion = d.I.entero(origen.get("dinero")), d.I.entero(origen.get("municion"))
    # Se vacía antes de cualquier daño, botín, audio o callback. La marca nativa
    # impide que el robo del jugador o la caída vuelva a generar esos bienes.
    origen["dinero"], origen["objetos"], origen["municion"] = 0, [], 0
    agresor.dinero = 0
    agresor.tr_robo_tomado = agresor.atracado = True
    if arma:
        agresor.arma = None
        origen.pop("arma_metadatos", None)
    destino["dinero"] = d.I.entero(destino.get("dinero")) + dinero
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


def proyectil_especial(p, agresor, defensor):
    """La carga ya gastada se devuelve una vez con el defensor como autor."""
    if not combatiente(p, defensor) or not vigente(p, agresor) or NE.unidos(p, agresor, defensor):
        return False
    robar(p, defensor, agresor)
    return NE.compartido(p, defensor, "devolver_disparos")


def antes_dano(p, autor, victima):
    d = _dependencias()
    if combatiente(p, autor) and d.J.legal(p, autor, victima):
        robar(p, autor, victima)


def contacto(p, defensor, q):
    """Un contacto real, con autor, botín y defensas del núcleo."""
    d = _dependencias()
    if (q is not defensor and not q.muerto
            and math.dist(d.A.posicion(p, defensor), d.A.posicion(p, q)) <= AJ("contacto_metros")
            and hostil(p, defensor, q)):
        # Un contacto letal puede resolver el combate antes de pasar por el
        # daño ordinario. Registrar primero, con el mismo evento que el impacto.
        if q.tipo == "policia":
            d.J.registrar(p, defensor, q, puntos=3., tipo="ataque")
        robar(p, defensor, q)
        p.herir_por_otro(q, max(1., q.salud + 1.), defensor)
        return True
    return False


def contactos(p, dt):
    d = _dependencias()
    if dt <= 0 or not NE.local(p):
        return
    actores = list(d.N.actores(p))
    for defensor in actores:
        # Estas escoltas solo intervienen por encargo y contra un agresor comprobado.
        if (getattr(defensor, "_aliado_alienigena", None) or not combatiente(p, defensor)
                or not NE.compartido(p, defensor, "eliminar_al_contacto")):
            continue
        for q in actores:
            contacto(p, defensor, q)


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
    d = _dependencias()
    if not combatiente(p, q) or not hostil(p, q, objetivo):
        return
    arma = d.I.arma(p, q)
    distancia = math.dist(d.A.posicion(p, q), d.A.posicion(p, objetivo))
    if not mapa(p, q) and distancia > float(arma.get("alcance", 0)):
        q.t_disparo = .3
        return
    q.t_disparo = max(.2, float(arma.get("cadencia", 1)) * 2.5)
    if not d.I.gastar(p, q, arma):
        return
    desgaste = p.sis.desgaste.disparo(arma.get("id"), q)
    d.J.registrar(p, q, objetivo, tipo="ataque")
    p.son(arma["sonido"], xy=(q.x, q.y), ref=4 if arma["tipo"] == "cuerpo" else 14)
    if ataque(p, q, objetivo, arma):
        return
    if arma["tipo"] == "fuego":
        p.susto_por_tiros(q.x, q.y)
    if random.random() < NE.punteria(p, q, acierto) * d.N.punteria_total(p, q) + desgaste:
        p.herir_por_otro(objetivo, max(0., float(arma.get("dano", 0))), q)
