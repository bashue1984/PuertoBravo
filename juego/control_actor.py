"""Acciones físicas sobre una Persona canónica, sin perfil Jugador prestado."""
import math
import random

import pygame

from . import pacifismo, placas_recuperadas
from . import equipo_especial, necesidades_npc as N, justicia_npc as J, nucleo_combate as NC
from . import inventario_npc as I, movimiento_modos as MM, trucos_armas as TA, posesion_estado as PE, nucleo_estado as NE
from .ajustes import Ajustes
from .entidades import Persona, Vehiculo
from .i18n import tr

AJ = Ajustes("posesion", {"factor_correr": 2.0, "gasto_correr": 8.0, "recuperar_aliento": 6.0,
                         "giro": 45.0, "alcance_seleccion": 40.0})
FLECHAS = {pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT}


def numero(v, defecto=0.0):
    return float(v) if isinstance(v, (int, float)) and math.isfinite(v) else defecto


def estado(q):
    if not isinstance(getattr(q, "control_actor", None), dict):
        q.control_actor = {"rumbo": 0.0, "aliento": 100.0, "ataque": 0.0}
    return q.control_actor


def inmovil(p, q):
    return (q.muerto or q.salud <= 0 or equipo_especial.incapacitado(p, q)
            or J.sometido(p, q) or N.oculto(p, q) or getattr(q, "ko", 0) > 0
            or getattr(q, "reducido", False) or getattr(q, "t_gas", 0) > 0)


def mover(p, q, dt):
    if PE.controlado(p, q) and not PE.dirigido(p, q):
        return
    e = estado(q)
    dt = max(0.0, min(.05, numero(dt)))
    e["ataque"] = max(0.0, numero(e.get("ataque")) - dt)
    teclas = MM.entrada(p, p.app.teclas)
    correr = pygame.K_LSHIFT in teclas and numero(e.get("aliento")) > 0
    dx = dy = 0
    if p.cfg["movimiento"] == "brujula":
        k = MM.direccion(p, teclas)
        if k is not None:
            e["rumbo"] = MM.RUMBOS[k]
            rad = math.radians(e["rumbo"])
            dx, dy = math.sin(rad), math.cos(rad)
    else:
        rad = math.radians(numero(e.get("rumbo")))
        avance = int(pygame.K_UP in teclas) - int(pygame.K_DOWN in teclas)
        dx, dy = math.sin(rad) * avance, math.cos(rad) * avance
    largo = math.hypot(dx, dy)
    if largo and not inmovil(p, q):
        dx, dy = dx / largo, dy / largo
        if p.cfg["movimiento"] == "brujula":
            e["rumbo"] = math.degrees(math.atan2(dx, dy)) % 360
        velocidad = max(.1, numero(q.vel, 1.3)) * (AJ("factor_correr") if correr else 1)
        antes = q.x, q.y
        p._andar_hacia(q, q.x + dx, q.y + dy, velocidad, dt)
        if (q.x, q.y) != antes:
            q.bloque = None
        e["aliento"] = max(0., numero(e.get("aliento"), 100) - AJ("gasto_correr") * dt) if correr else min(100., numero(e.get("aliento"), 100) + AJ("recuperar_aliento") * dt)
    else:
        e["aliento"] = min(100., numero(e.get("aliento"), 100) + AJ("recuperar_aliento") * dt)


def seleccionar(p, q):
    candidatos = [o for o in N.actores(p) if o is not q and not o.muerto and not N.oculto(p, o)
                  and o.dist(q.x, q.y) <= AJ("alcance_seleccion")]
    candidatos += [v for v in p.vehiculos if v is not getattr(q, "veh", None) and not v.muerto and v.dist(q.x, q.y) <= AJ("alcance_seleccion")]
    candidatos.sort(key=lambda o: (o.dist(q.x, q.y), o.id))
    if not candidatos:
        p.objetivo = None
        p.decir(tr("No hay un objetivo al alcance del cuerpo."), True)
        return
    indice = candidatos.index(p.objetivo) + 1 if p.objetivo in candidatos else 0
    p.objetivo = candidatos[indice % len(candidatos)]
    p.decir(p.objetivo.nombre, True)


def atacar(p, q, objetivo=None, automatico=False):
    if pacifismo.activo(p) and (not automatico or PE.dirigido(p, q)):
        if not automatico:
            pacifismo.avisar(p)
        return False
    if PE.controlado(p, q) and not PE.dirigido(p, q) and not automatico:
        return False
    e = estado(q)
    if PE.controlado(p, q) and p.truco_tiempo(1.) <= 0:
        return False
    if inmovil(p, q) or e["ataque"] > 0 or not p.sis.salud_social.puede_combatir(q):
        return False
    a = I.arma(p, q)
    if a["tipo"] not in ("cuerpo", "fuego"):
        if not automatico:
            p.decir(tr("Este cuerpo todavía no puede manejar ese tipo de arma durante la posesión."), True)
        return False
    o = p.objetivo if objetivo is None else objetivo
    if not isinstance(o, (Persona, Vehiculo)) or o is q or o.muerto:
        return False
    if NE.unidos(p, q, o) or (PE.dirigido(p, q) and NC.blanco_protegido(p, o)):
        return False
    if isinstance(o, Persona) and (o not in list(N.actores(p)) or N.oculto(p, o)):
        return False
    if isinstance(o, Vehiculo) and o not in p.vehiculos:
        return False
    alcance = max(0., numero(a.get("alcance")))
    if ((not NC.mapa(p, q) and (math.dist(TA.posicion(p, q), TA.posicion(p, o)) > alcance
            or not p._linea_libre(q.x, q.y, o.x, o.y))) or not equipo_especial.vision(p, q, o)):
        if not automatico:
            p.decir(tr("El objetivo está fuera del alcance físico del arma."), True)
        return False
    if not I.gastar(p, q, a):
        e["ataque"] = max(.05, numero(a.get("cadencia"), 1))
        if not automatico:
            p.son("amartillar", xy=(q.x, q.y), ref=2)
        return False
    e["ataque"] = max(.05, numero(a.get("cadencia"), 1))
    desgaste = p.sis.desgaste.disparo(a.get("id"), q)
    J.registrar(p, q, o, tipo="ataque")
    p.son(a["sonido"], xy=(q.x, q.y), ref=4 if a["tipo"] == "cuerpo" else 14)
    if NC.ataque(p, q, o, a):
        return True
    if a["tipo"] == "fuego":
        p.susto_por_tiros(q.x, q.y)
    punteria = max(0., min(1., numero(getattr(q, "punteria", 1), 1) * N.punteria_total(p, q) + desgaste))
    if a["tipo"] == "fuego" and random.random() > punteria:
        return True
    dano = max(0., numero(a.get("dano")))
    if isinstance(o, Persona):
        p.herir_por_otro(o, dano, q)
    else:
        p.danar_vehiculo(o, dano, responsable=False, autor=q)
    return True


def recoger(p, q):
    if PE.controlado(p, q) and not PE.dirigido(p, q):
        return False
    if placas_recuperadas.devolver_npc(p, q):
        return True
    cerca = [o for o in p.objetos if not getattr(o, "recogido", False) and o.dist(q.x, q.y) < 3]
    if not cerca or inmovil(p, q):
        return False
    o = min(cerca, key=lambda o: o.dist(q.x, q.y))
    b = I.preparar(p, q)
    if o.tipo == "dinero":
        b["dinero"] += I.entero(getattr(o, "valor", 0))
        q.dinero = b["dinero"]
    elif o.tipo == "municion" and getattr(o, "arma", None) == q.arma:
        b["municion"] += I.entero(getattr(o, "valor", 0))
    elif o.tipo == "arma" and not q.arma:
        q.arma = o.arma
        b["municion"] = I.entero(getattr(o, "valor", 0))
    elif o.tipo != "placa_policia" or not placas_recuperadas.recoger_npc(p, q, o, b):
        p.decir(tr("Ese objeto requiere un inventario que este cuerpo todavía no puede usar."), True)
        return False
    o.recogido = True
    p.objetos.remove(o)
    if getattr(o, "canal", None):
        o.canal.parar()
    p.son("recoger_municion", cat="interfaz")
    return True
