"""Un conductor NPC real y su vehículo: identidad, mandos y guardado propios."""
import copy
import math
import random
import uuid

import pygame

from . import ciclo_vida as C, necesidades_npc as N, nucleo_espiritu as NS
from . import posesion_estado as PE, control_actor as A, movimiento_modos as MM
from . import nucleo_estado as NE, justicia_npc as J, sistemas, mundo as M
from . import fisica_conduccion as F, agua_actor as AA, moto_actor as MA
from . import vuelo_libre as VL, vuelo_actor_estado as VE
from .entidades import Persona
from .i18n import tr


def presentes(p):
    vistos = set()
    for q in list(p.personas) + [a for v in p.vehiculos for a in getattr(v, "pasajeros", ())]:
        if isinstance(q, Persona) and id(q) not in vistos:
            vistos.add(id(q))
            yield q


def historial(datos):
    return {s for s in datos if isinstance(s, str) and len(s) == 32
            and all(c in "0123456789abcdef" for c in s)} if isinstance(datos, (list, tuple, set)) else set()


def bicicleta(v):
    """Solo el modelo de pedales terrestre; no habilita otros medios sin motor."""
    return (v.modelo.get("motor") == "motor_bici"
            and not any(v.modelo.get(k) for k in ("vuela", "ferroviario", "barco")))


def _sin_motor(v):
    v.motor_apagado, v.en_marcha, v.puente = True, False, False
    v.arranque_npc, v.arranque_hasta = 0., None


def soportado(v):
    mo = v.modelo
    return (not mo.get("ferroviario")
            and not getattr(v, "volando", False) and getattr(v, "_truco_modelo", None) is None
            and (not mo.get("sin_motor") or bicicleta(v)) and mo.get("motor") != "tranvia"
            and (mo.get("motor") != "motor_bici" or bicicleta(v))
            and not v.tag and v.ia in (None, "aparcado") and not getattr(v, "propio", False)
            and not (getattr(v, "delitos_vehiculo", {}) or {}).get("activo")
            and not any(getattr(v, k, None) for k in ("po_id", "sv_id", "id_red", "red_dueno", "remolcado_por")))


def vehiculo(p, q=None):
    q = PE.actor(p) if q is None else q
    v = getattr(q, "veh", None)
    d = getattr(v, "conductor_npc", None)
    if (q is None or v is None or v not in p.vehiculos or not isinstance(d, dict) or d.get("v") != 1 or not historial([d.get("recibo")])
            or getattr(v, "conductor", None) is not q or q not in getattr(v, "pasajeros", ())
            or d.get("cuerpo") != getattr(q, "ciclo_vida", {}).get("id")
            or d.get("necesidades_id") != getattr(q, "necesidades_id", None)):
        return None
    return v


def controlado(p, v):
    q = PE.actor(p)
    return q is not None and PE.dirigido(p, q) and vehiculo(p, q) is v


def restaurable(p, q, datos):
    v = vehiculo(p, q)
    d = getattr(v, "conductor_npc", {})
    return (v is not None and not v.muerto and d.get("alma") == C.cuerpo(p)["id"]
            and datos.get("vehiculo") == getattr(v, "_rv_id", None)
            and datos.get("viaje") == d.get("recibo"))


def entrar(p, q, v):
    rutinas = getattr(p.sis, "rutinas_vehiculos", None)
    if (p.truco_tiempo(1.) <= 0 or not PE.dirigido(p, q) or NE.miembro(p, q) or vehiculo(p, q) is not None
            or getattr(p, "_combate_interior", None) is not None or p.mundo.tipo in ("recinto", "interior")
            or p.mundo.tipo == "mar" and not v.modelo.get("barco")
            or v not in p.vehiculos or not soportado(v) or v.muerto or v.salud <= 0
            or rutinas is not None and rutinas.protegido(v)
            or v.cerrado or v.ocupado or getattr(v, "pasajeros", ()) or abs(v.vel) > .5
            or float(getattr(v, "alt", 0.) or 0.) > 0 or getattr(v, "fase", "tierra") not in (None, "tierra")
            or q.dist(v.x, v.y) > 4 or A.inmovil(p, q)):
        p.decir(tr("Este cuerpo necesita un vehículo libre, abierto y detenido junto a él. Las aeronaves deben estar posadas; no admite trenes ni vehículos de otro servicio."), True)
        return False
    N._preparar(p, q)
    if v.modelo.get("vuela"):
        p.vuelo_prep(v)
    if not getattr(v, "_rv_id", None):
        v._rv_id = uuid.uuid4().hex
    v.conductor_npc = {"v": 1, "cuerpo": C.cuerpo(p, q)["id"], "necesidades_id": q.necesidades_id,
                       "alma": C.cuerpo(p)["id"], "recibo": uuid.uuid4().hex}
    en_marcha = bool(getattr(v, "en_marcha", False))
    apagado = bool(getattr(v, "motor_apagado", False)) and not en_marcha
    if not bicicleta(v) and v.ia == "aparcado" and not en_marcha and not getattr(v, "prestado", False):
        v.puente = True
    v.conductor, v.pasajeros, q.veh = q, [q], v
    v._parquimetro = None
    v.viaje_npc = True
    v.ia, v.ocupado, v.vel = None, True, 0.
    if q in p.personas:
        p.personas.remove(q)
    q.x, q.y = v.x, v.y
    if v.plaza is not None:
        p.plazas_usadas.add(v.plaza)
        p.plazas_activas.pop(v.plaza, None)
        v.plaza = None
    v.arranque_npc, v.arranque_hasta = 0., None
    if bicicleta(v):
        _sin_motor(v)
    else:
        sin_llave = not en_marcha and bool(getattr(v, "puente", False)) and F.ajustes_motor(p.datos)["puente"] > 0
        v.motor_apagado = not (en_marcha or p.cfg["motor_al_subir"] and not apagado and not sin_llave)
        v.en_marcha = not v.motor_apagado
        if sin_llave and p.cfg["motor_al_subir"] and not apagado:
            _puente(p, v)
    p.sis.posesion.cambiar_contexto()
    MA.subir(p, q, v)
    p.son_puerta(v)
    J.registrar(p, q, v, puntos=2, tipo="robo_vehiculo", justificable=False)
    p.sis.posesion.antes_guardar()
    frase = (tr("{nombre} pedalea con los recursos y las consecuencias de ese cuerpo. La bicicleta no necesita motor ni combustible.")
             if bicicleta(v) else tr("{nombre} conduce con el combustible, la mecánica y las consecuencias de ese vehículo."))
    p.decir(frase.format(nombre=q.nombre), True)
    return True


def cercano(p, q):
    candidatos = [v for v in p.vehiculos if not v.muerto and q.dist(v.x, v.y) <= 4]
    return entrar(p, q, min(candidatos, key=lambda v: q.dist(v.x, v.y))) if candidatos else False


def salir(p, q, *, forzado=False):
    v = getattr(q, "veh", None)
    d = getattr(v, "conductor_npc", {})
    if (v is None or not isinstance(d, dict) or not historial([d.get("recibo")]) or d.get("cuerpo") != getattr(q, "ciclo_vida", {}).get("id")
            or getattr(v, "conductor", None) is not q):
        return False
    if v.modelo.get("vuela") and float(getattr(v, "alt", 0.) or 0.) > 0 and not v.muerto:
        if forzado:
            return p.sis.vuelos_npc.soltar_control(q)
        if p.truco_tiempo(1.) > 0:
            return p.vuelo_aterrizar(v, actor=q)
        return False
    if not forzado and (p.truco_tiempo(1.) <= 0 or abs(v.vel) > 3):
        p.decir(tr("Detén el vehículo antes de salir del cuerpo conductor."), True)
        return False
    q.x, q.y = p.mundo.punto_libre(v.x + 3., v.y)
    if p.mundo.tipo == "mar":
        AA.entrar(p, q)
    A.estado(q)["rumbo"] = v.rumbo
    if q in getattr(v, "pasajeros", ()):
        v.pasajeros.remove(q)
    cerrados = historial(getattr(v, "viajes_npc_cerrados", []))
    cerrados.add(d["recibo"])
    v.viajes_npc_cerrados = sorted(cerrados)
    v.conductor = None
    v.__dict__.pop("conductor_npc", None)
    q.__dict__.pop("veh", None)
    if q not in p.personas:
        p.personas.append(q)
    v.vel, v.ocupado = 0., bool(getattr(v, "pasajeros", ()))
    if getattr(v, "arranque_npc", 0.) > 0:
        v.puente = True
    v.motor_apagado, v.en_marcha, v.arranque_npc = True, False, 0.
    if v.canal:
        v.canal.parar()
        v.canal = None
    p.j.posesion.datos.pop("vehiculo", None)
    p.j.posesion.datos.pop("viaje", None)
    p.sis.posesion.cambiar_contexto()
    p.son_puerta(v)
    return True


def _puente(p, v):
    v.puente = False
    v.arranque_npc = F.ajustes_motor(p.datos)["puente"]
    p.son("ganzua", xy=(v.x, v.y), vol=.5)
    p.decir(tr("No hay llave: le haces el puente. Tarda un momento."), True)


def _encender(p, v):
    v.arranque_npc, v.puente = 0., False
    v.motor_apagado, v.en_marcha = False, True
    p.son("arranque", xy=(v.x, v.y), vol=.6)
    p._motor(v, False)
    p.decir(tr("Motor en marcha."), True)


def motor(p, q):
    v = vehiculo(p, q)
    if v is None or v.muerto or q.muerto or p.truco_tiempo(1.) <= 0:
        return False
    if bicicleta(v):
        p.son("error", cat="interfaz")
        p.decir(tr("No tiene motor."), True)
        return False
    aj = F.ajustes_motor(p.datos)
    if not getattr(v, "motor_apagado", False):
        if abs(v.vel) > aj["parado"]:
            p.decir(tr("Para el vehículo antes de apagar el motor."), True)
            return False
        v.motor_apagado, v.en_marcha, v.arranque_npc, v.vel = True, False, 0., 0.
        if v.canal:
            v.canal.parar()
            v.canal = None
        p.son("motor_apagar", xy=(v.x, v.y), vol=.6)
        p.decir(tr("Motor apagado."), True)
        return True
    if (p.gasta(v) and p.litros(v) <= 0
            or v.modelo.get("vuela") and p.cfg["vuelo_combustible"] and getattr(v, "queroseno", 100.) <= 0):
        p.son("motor_seco", cat="interfaz")
        p.decir(tr("No arranca: no queda combustible."), True)
        return False
    if getattr(v, "arranque_npc", 0.) > 0:
        p.decir(tr("Ya lo estás arrancando: un momento."), True)
        return False
    if v.salud / max(1., v.salud_max) < aj["danado"] / 100. and random.random() * 100 < aj["fallo_pct"]:
        p.son("motor_seco", cat="interfaz")
        p.decir(tr("El motor tose y no arranca: está muy dañado. Prueba otra vez, o llévalo al taller."), True)
        return False
    if getattr(v, "puente", False) and aj["puente"] > 0:
        _puente(p, v)
        return True
    _encender(p, v)
    return True

def guardar(p, v):
    q = getattr(v, "conductor", None)
    d = getattr(v, "conductor_npc", None)
    if not isinstance(d, dict) or q is None or vehiculo(p, q) is not v or q.muerto:
        return None
    r = {k: copy.deepcopy(getattr(q, k)) for k in N._BASE if hasattr(q, k)}
    r.update(x=v.x, y=v.y, cuerpo=N.guardar_persona(q), ficha=copy.deepcopy(getattr(q, "ficha", None)))
    return {"v": 1, "vehiculo": getattr(v, "_rv_id", None), "vinculo": copy.deepcopy(d), "persona": r,
            "motor_apagado": bool(getattr(v, "motor_apagado", False)), "en_marcha": bool(getattr(v, "en_marcha", False)),
            "puente": bool(getattr(v, "puente", False)), "arranque": max(0., A.numero(getattr(v, "arranque_npc", 0.)))}


def datos_validos(p, d, ident, cerrados=()):
    if not N.local(p) or not isinstance(d, dict) or d.get("v") != 1:
        return False
    vinculo, fila = d.get("vinculo"), d.get("persona")
    if (not isinstance(vinculo, dict) or vinculo.get("v") != 1 or not historial([vinculo.get("recibo")])
            or not isinstance(vinculo.get("alma"), str) or not vinculo["alma"]
            or not isinstance(fila, dict) or not NS.instantanea(p, fila)):
        return False
    f = fila.get("cuerpo")
    vida = f.get("ciclo_vida") if isinstance(f, dict) else None
    if not isinstance(vida, dict):
        return False
    referencia = p.j.posesion.datos
    if (not isinstance(referencia, dict) or referencia.get("fase") != "activa"
            or referencia.get("modo") != "control" or referencia.get("mapa") != p.mundo.id
            or vinculo.get("alma") != C.cuerpo(p)["id"]
            or referencia.get("alma_cuerpo") != vinculo["alma"]
            or referencia.get("cuerpo") != vinculo.get("cuerpo")
            or referencia.get("necesidades_id") != vinculo.get("necesidades_id")
            or referencia.get("vehiculo") != ident or referencia.get("viaje") != vinculo["recibo"]):
        return False
    if (d.get("vehiculo") != ident or not ident
            or vida.get("id") != vinculo.get("cuerpo") or not vida.get("id")
            or vida.get("id") == C.cuerpo(p)["id"] or vida.get("muerto") or vida.get("desaparecido")
            or f.get("necesidades_id") != vinculo.get("necesidades_id") or not vinculo.get("recibo")
            or fila.get("tipo") not in ("civil", "banda", "enemigo", "policia")
            or fila.get("tag") is not None or A.numero(fila.get("salud")) <= 0):
        return False
    archivos = historial(cerrados)
    for v in p.vehiculos:
        if getattr(v, "_rv_id", None) == ident:
            archivos.update(historial(getattr(v, "viajes_npc_cerrados", [])))
    if vinculo["recibo"] in archivos:
        return False
    actuales = [q for q in presentes(p) if getattr(q, "ciclo_vida", {}).get("id") == vida["id"]
                or getattr(q, "necesidades_id", None) == vinculo["necesidades_id"]]
    return len(actuales) <= 1 and all(
        not q.muerto and q.salud > 0 and getattr(q, "ciclo_vida", {}).get("id") == vida["id"]
        and getattr(q, "necesidades_id", None) == vinculo["necesidades_id"]
        and (getattr(q, "veh", None) is None or getattr(q.veh, "_rv_id", None) == ident)
        for q in actuales)


def fila_valida(p, fila):
    if p.modelos.get(fila.get("modelo"), {}).get("vuela"):
        fisica = fila.get("vuelo_fisico")
        if (fisica is not None or "conductor_npc" in fila or "vuelo_npc" in fila) and not VE.valido(fisica, fila["modelo"]):
            return False
    if not all(isinstance(fila.get(k), (int, float)) and math.isfinite(fila[k])
               for k in ("x", "y", "rumbo", "dir", "salud", "vel", "vel_obj", "ardiendo")):
        return False
    return (fila["salud"] >= 0 and 0 <= fila["x"] <= p.mundo.ancho and 0 <= fila["y"] <= p.mundo.alto
            and p.mundo.superficie(fila["x"], fila["y"]) != "fuera")


def cargar(p, v, d):
    if (v not in p.vehiculos or v.muerto or not soportado(v)
            or not datos_validos(p, d, getattr(v, "_rv_id", None), getattr(v, "viajes_npc_cerrados", []))):
        return False
    vinculo, fila = d["vinculo"], d["persona"]
    f, vida = fila["cuerpo"], fila["cuerpo"]["ciclo_vida"]
    actuales = [q for q in presentes(p) if getattr(q, "ciclo_vida", {}).get("id") == vida["id"]
                 or getattr(q, "necesidades_id", None) == vinculo["necesidades_id"]]
    if len(actuales) > 1:
        return False
    conductor = getattr(v, "conductor", None)
    pasajeros = getattr(v, "pasajeros", ())
    anterior = getattr(v, "conductor_npc", None)
    if conductor is not None or pasajeros or v.ocupado or anterior is not None:
        # Un estado guardado no desplaza a ocupantes ni retrocede un viaje vivo.
        return (len(actuales) == 1 and conductor is actuales[0]
                and list(pasajeros) == [conductor] and getattr(conductor, "veh", None) is v
                and anterior == vinculo)
    if actuales:
        q = actuales[0]
        if (getattr(q, "ciclo_vida", {}).get("id") != vida["id"]
                or getattr(q, "necesidades_id", None) != vinculo["necesidades_id"]
                or getattr(q, "veh", None) not in (None, v)):
            return False
    else:
        q = Persona(fila["tipo"], v.x, v.y, fila["nombre"])
        for k in N._BASE:
            if k in fila:
                setattr(q, k, copy.deepcopy(fila[k]))
        N.cargar_persona(q, f)
        q.ficha = copy.deepcopy(fila.get("ficha"))
        C.cuerpo(p, q)
    if q in p.personas:
        p.personas.remove(q)
    v.conductor, v.pasajeros = q, [q]
    v.conductor_npc = copy.deepcopy(vinculo)
    q.veh, q.x, q.y = v, v.x, v.y
    v.ocupado = True
    v.motor_apagado, v.en_marcha = d.get("motor_apagado") is True, d.get("en_marcha") is True
    v.puente = d.get("puente") is True
    v.arranque_npc = max(0., min(F.ajustes_motor(p.datos)["puente"], A.numero(d.get("arranque"))))
    if bicicleta(v):
        _sin_motor(v)
    return True


def _cardinal(p, v, teclas):
    v._npc_frenando = False
    medio = "aire" if float(getattr(v, "alt", 0.) or 0.) > 0 else "agua" if v.modelo.get("barco") and p.mundo.tipo == "mar" else "tierra"
    if MM.preferencia(p, medio) != "brujula":
        return teclas
    clave = MM.direccion(p, teclas)
    otras = set(teclas) - MM.FLECHAS
    if clave is None:
        return otras
    destino = MM.RUMBOS[clave]
    if v.vel < 0:
        v.rumbo, v.vel = (v.rumbo + 180.) % 360., -v.vel
    if MM.opuesta(v.rumbo, destino) and v.vel > 0:
        v._npc_frenando = True
        return otras | {pygame.K_DOWN}
    v.rumbo, v.dir = destino, M.dir_de_rumbo(destino)
    return otras | {pygame.K_UP}


def mover(p, q, dt):
    v = vehiculo(p, q)
    if v is None:
        return False
    return conducir(p, q, v, dt)


def conducir(p, q, v, dt, teclas=None):
    """Una sola física para el mando vivo y la continuación aérea sin entradas."""
    if not VE.pertenece(p, v, q):
        return False
    dt = max(0., min(.05, A.numero(dt)))
    if dt <= 0 or v.muerto:
        return True
    t = (set() if A.inmovil(p, q) else MM.entrada(p, p.app.teclas)) if teclas is None else set(teclas)
    if v.modelo.get("vuela"):
        if getattr(v, "fase", None) == VL.FASE and VL.paso(p, v, dt, actor=q):
            return True
        t = p.vuelo_controles(v, dt, t, actor=q)
        if not VE.pertenece(p, v, q):
            return True
    if teclas is None:
        t = _cardinal(p, v, t)
    mo = v.modelo
    en_seco = mo.get("barco") and p.mundo.tipo != "mar"
    if en_seco:
        v.vel = 0.
        t = set(t) - MM.FLECHAS
    freno = mo["freno"] * (sistemas.factor_lluvia(v) if p.lluvia else 1.) * sistemas.factor_frenada(v) * p.factor_averia_frenos(v)
    if not bicicleta(v) and getattr(v, "arranque_npc", 0.) > 0:
        v.arranque_npc = max(0., v.arranque_npc - dt)
        if v.arranque_npc == 0:
            _encender(p, v)
    con_motor = (bicicleta(v) or not getattr(v, "motor_apagado", False)) and p.gastar_combustible(v, dt)
    p.rodar(v, dt)
    if v.ardiendo >= 0 or not con_motor:
        F.soltar(v, dt, 6 if v.ardiendo >= 0 else 3.5)
    elif pygame.K_UP in t:
        F.acelerar(v, dt, sistemas.factor_aceleracion(v))
    elif pygame.K_DOWN in t:
        F.frenar(v, dt, freno, v._npc_frenando)
    else:
        F.soltar(v, dt)
    if pygame.K_SPACE in t:
        F.soltar(v, dt, freno * 1.7)
    maxima = mo["vel_max"] * p.factor_averia_velocidad(v) * sistemas.factor_velocidad(v)
    maxima *= (.55 + .45 * min(1., v.salud / (.5 * v.salud_max))) * p.sis.desgaste.factor_vel(v)
    v.vel = min(v.vel, maxima)
    def caida(veh, imp):
        return MA.caer(p, q, veh, imp, lambda: salir(p, q, forzado=True))
    if not en_seco:
        F.mover(p, v, dt, t, actor=q, caida=caida)
    if not VE.pertenece(p, v, q):
        return True  # Una caída o muerte ya soltó el cuerpo; no lo devolvemos al asiento.
    q.x, q.y = v.x, v.y
    A.estado(q)["rumbo"] = v.rumbo
    F.choques(p, v, actor=q, caida=caida)
    if not VE.pertenece(p, v, q):
        return True
    q.x, q.y = v.x, v.y
    rodando = abs(v.vel) > .01 if bicicleta(v) else not getattr(v, "motor_apagado", False)
    if rodando and con_motor and not v.muerto:
        if v.canal is None:
            v.canal = p.son(mo["motor"], bucle=True, xy=(v.x, v.y), ref=10, maxd=220, vol=.8)
        v.canal.mover(v.x, v.y)
        v.canal.alto = max(0., float(getattr(v, "alt", 0.) or 0.))
        v.canal.tono(mo["tono"] * sistemas.factor_tono(v) * (.7 + abs(v.vel) / 20.))
    elif v.canal:
        v.canal.parar()
        v.canal = None
    A.estado(q)["ataque"] = max(0., A.numero(A.estado(q).get("ataque")) - dt)
    if pygame.K_LCTRL in t or pygame.K_RCTRL in t:
        A.atacar(p, q, automatico=True)
    return True
