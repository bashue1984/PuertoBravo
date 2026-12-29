"""Continuidad de una persecución física entre las dos caras de una puerta."""
import math

from . import acceso_vehiculo, espiritu_estado, justicia_npc, necesidades_npc as N
from . import policia_mapa as PM, posesion_estado, seguimiento_remoto, traje_sigilo_estado, trucos_armas
from . import viajeros_peatones, vigilancia_bugs, policia_personal
from .calle_ausencia import TE_BUSCAN


def activa(p):
    return (p.cfg["calle_ausencia"] == "seguir" and N.local(p) and not p.transicion
            and not p.jus_preso() and not posesion_estado.activa(p) and not espiritu_estado.en_espiritu(p)
            and not traje_sigilo_estado.activo(p) and not getattr(p, "_directo_portatil", False)
            and seguimiento_remoto.oyente(p) is None)


def presente(p, l):
    radio = acceso_vehiculo.radio(p, l, 16) if p.j.veh is not None and activa(p) else 7
    return math.dist(trucos_armas.posicion(p), (l.x, l.y, 0)) <= radio


def busca(p):
    return p.pol_local() and p.j.estrellas > 0 and not p.truco_sin_busqueda()


def coches(p, l):
    """Solo se bajan las dotaciones que han visto el cruce desde la calle."""
    return [v for v in p.vehiculos if v.ia in ("policia", "enemigos") and v is not p.j.veh
            and not v.muerto and v.salud > 0 and not v.desplegado and v.ocupado
            and not getattr(v, "auxilio", None) and v.dist(l.x, l.y) <= 60
            and justicia_npc.linea_visible(p, v, p.j)]


def desplegar(visitas, vehiculos, policia):
    p, grupo = visitas.p, []
    for v in vehiculos:
        if (v not in p.vehiculos or v is p.j.veh or v.muerto or v.desplegado or not v.ocupado
                or v.salud <= 0 or getattr(v, "auxilio", None)):
            continue
        if v.ia == "policia" and policia and policia_personal.interviene(p, v):
            v.vel = v.vel_obj = 0.
            grupo.extend(p.agentes_a_pie(v.x, v.y, v))
        elif v.ia == "enemigos" and v.hostil:
            pasajeros = [q for q in v.pasajeros if N.humano(q)]
            if not pasajeros or any(q.tag not in (None, *TE_BUSCAN) or not q.hostil for q in pasajeros):
                continue
            p.bajar_enemigos(v)
            grupo.extend(q for q in pasajeros if q in p.personas and visitas._persigue(q, p.j)
                         and not vigilancia_bugs.conservar(p, q))
    return grupo


def salida_permitida(p, l):
    return (activa(p) and presente(p, l) and viajeros_peatones.enlace(p, l) is not None)


class Cruce:
    """Los viajeros salen antes de guardar la calle, y llegan tras el relevo de patrullas."""
    def __init__(self, p, destino, personas, interior):
        self.destino, self.personas, self.interior = destino, personas, interior
        self.puntos, self.nivel = p.j.puntos_busqueda, p.j.estrellas
        for q in personas:
            p.personas.remove(q)

    def llegar(self, p, busqueda):
        # Una planta sin patrullas propias no es una frontera policial.
        if self.nivel and (self.interior or not busqueda and any(q.tipo == "policia" for q in self.personas)):
            p.j.puntos_busqueda = self.puntos
            p.j.estrellas = min(self.nivel, PM.tope_nivel(p.mundo))
            p.t_evasion = 0.
            p.patrulla_enviada = True
        d = self.destino
        for i, q in enumerate(self.personas):
            q.x, q.y = p.mundo.punto_libre(d.x + i % 3 - 1, d.y + i // 3)
            q.mapa, q.bloque = d.mapa, None
            q.__dict__.pop("coche", None)
            if q not in p.personas:
                p.personas.append(q)
        if self.personas:
            p.son("puerta_entrar", xy=(d.x, d.y), vol=.5, maxd=32)


def salir_mapa(visitas, l, mapa_id):
    p = visitas.p
    if not activa(p) or not presente(p, l):
        return None
    d = viajeros_peatones.enlace(p, l)
    if d is None or d.mapa != mapa_id:
        return None
    interior = bool(l.get("puerta_interior"))
    destino = p.mapas[mapa_id]
    perfil = PM.de(destino)["persecucion"] or PM.de(p.mundo)["persecucion"]
    policia = busca(p) and (interior or PM.actua_en(destino) and perfil != "frontera")
    personas = [q for q in visitas._testigos(l, p.j) if q.tipo != "policia" or policia]
    personas.extend(desplegar(visitas, coches(p, l), policia))
    return Cruce(p, d, personas, interior) if personas or interior and policia else None


def refuerzo(visitas, s, dt):
    """Tras una fuga la propia prisión da la alarma. Llega una sola dotación a pie."""
    if getattr(s, "_aviso_fuga", None) is None:
        return
    p = visitas.p
    if (not activa(p) or not busca(p) or not p.jus().get("fugado")
            or any(q.tipo == "policia" and N.humano(q) and r["lugar"] is s.l
                   and r["persigue"] is p.j for q, r in visitas.rutas.items())):
        s._aviso_fuga = None
        return
    s._aviso_fuga -= dt
    if s._aviso_fuga > 0:
        return
    s._aviso_fuga = None
    for q in p.agentes_a_pie(s.l.x, s.l.y):
        visitas._programar(s.l, q, p.j)
