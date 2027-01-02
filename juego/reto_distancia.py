"""Invitaciones del núcleo. El camino y el asalto reservan a una sola persona a la vez."""
from contextlib import nullcontext
from dataclasses import dataclass, field
import math
import random
from typing import Callable

from . import cita_nucleo as CN, ciclo_vida, contactos_vivos, encuentros, equipo_especial, espiritu_estado
from . import justicia_npc, necesidades_npc as N, nucleo_espiritu, nucleo_estado as NE
from . import pacifismo, posesion_estado, reloj_epocas, seleccion_robo
from .i18n import tr
from .menus import Menu, Opcion


@dataclass
class Camino:
    jugador: object
    mundo: object
    miembro: dict
    persona: object
    cuerpos: tuple
    acepta: Callable[[object], bool]
    ruta: list = field(default_factory=list)
    destino: tuple = ()
    atasco: float = 0.
    distancia: float = math.inf


def _permitido(p):
    return (NE.local(p) and p.cfg["entrenamiento_nucleo"] and not pacifismo.activo(p)
            and not p.transicion and not p.j.veh and p.j.salud > 0 and ciclo_vida.adulto(p)
            and not equipo_especial.incapacitado(p, p.j) and not posesion_estado.activa(p)
            and not espiritu_estado.en_espiritu(p))


def _libre(p, m, q):
    return (q in p.personas and NE.ficha(p, q) is m and N.disponible_para_servicio(p, q)
            and CN._apto(p, m, q) and q.estado in ("quieto", "pasea")
            and getattr(q, "mapa", None) in (None, p.mundo.id) and not NE.herida_grave(q)
            and not any(getattr(q, k, None) for k in ("mision", "de_mision", "servicio", "crisis_cotidiana"))
            and p.sis.salud_social.puede_combatir(q))


def _viajable(p, m):
    if not CN._valido(p, m) or not ciclo_vida.adulto(p, m["vida"]):
        return False
    pid = m.get("social")
    return not pid or not (CN._ocupado(p, pid) or encuentros._trabaja(p, p.persona_social(pid), encuentros.ahora(p)))


def _vigente(p, r):
    return (r.jugador is p.j and r.mundo is p.mundo and _permitido(p)
            and not getattr(p, "_combate_interior", None) and not p.jus_preso() and not p.en_el_aire()
            and not getattr(p.sis.nucleo, "asalto", None)
            and r.cuerpos == (NE.identidad(p, p.j), NE.identidad(p, r.persona))
            and _viajable(p, r.miembro) and _libre(p, r.miembro, r.persona)
            and r.acepta(r.persona))


def en_camino(p, m):
    r = getattr(p.sis.nucleo, "reto", None)
    if r and not _vigente(p, r):
        p.sis.nucleo.reto = None
    elif r and r.miembro is m:
        p.app.decir(CN._camino(m), True)
        return True
    return False


def _caminar(p, r, dt):
    q, destino = r.persona, p.pos()
    if not r.destino or math.dist(destino, r.destino) > 2:
        r.destino = destino
        r.ruta = [destino] if justicia_npc.linea_visible(p, q, p.j) else p.mundo.ruta(q.x, q.y, *destino)
        r.distancia = math.inf
    if not r.ruta:
        r.atasco += dt
        return
    while len(r.ruta) > 1 and q.dist(*r.ruta[0]) < 1:
        r.ruta.pop(0)
        r.distancia = math.inf
    punto = r.ruta[0]
    p._andar_hacia(q, *punto, 3.3, min(.1, dt))
    distancia = q.dist(*punto)
    if distancia < r.distancia:
        r.distancia, r.atasco = distancia, 0.
    else:
        r.atasco += dt
    q.t_paso -= dt
    if q.t_paso <= 0:
        q.t_paso = .45
        p.son("paso_npc", xy=(q.x, q.y), ref=3, maxd=28, vol=.6, tono=q.tono)


def paso(p, dt, iniciar):
    """El reloj es el del mundo. Solo la IA del caminante cede el paso al encuentro."""
    s = p.sis.nucleo
    r = s.reto
    if not _vigente(p, r):
        s.reto = None
        return
    q = r.persona
    if dt <= 0:
        return q
    if q.dist(*p.pos()) <= 3.5 and iniciar(p, q):
        s.reto = None
        seleccion_robo.anotar(p, q, "tab")
        return q
    _caminar(p, r, dt)
    if r.atasco >= 8:
        s.reto = None
        p.decir(tr("{n} no puede llegar. Se cancela el entrenamiento.").format(n=r.miembro["nombre"]), True)
        return
    return q


def _eleccion(p, m, perfil, a_pie):
    """La misma persona conserva su decisión durante una franja del día, incluso al repetir la llamada."""
    azar = random.Random(f"{p.j.semilla}:entrenar:{m['id']}:{p.dia}:{int(p.reloj // 120)}")
    if not perfil.get("acepta_entrenar") and azar.randrange(8) == 0:
        return "otro_dia"
    if a_pie and not p.truco("teletransporte_acompanantes") and azar.randrange(4):
        return "pie"
    return "teletransporte"


def _perfil_viaje(p, m, q):
    """Examinar la ficha en origen, sin sacar a nadie de su mapa antes de que acepte."""
    filas = nucleo_espiritu._filas(p, m)
    if len(filas) > 1 or not _viajable(p, m):
        return None
    if q is not None:
        if _libre(p, m, q) and (not filas or filas[0][0] == p.mundo.id):
            return getattr(q, "ficha", None) or {}
        return None
    if filas:
        mapa, f = filas[0]
        d = f["cuerpo"]
        if (mapa not in p.mapas or reloj_epocas.epoca(p, mapa) != reloj_epocas.epoca(p)
                or f.get("hostil") or f.get("muerto") or not f.get("activo") or f.get("tag") is not None
                or f.get("estado") not in ("quieto", "pasea") or N._num(f.get("salud")) <= NE.SALUD_GRAVE
                or d.get("necesidades_lugar") or (d.get("necesidades_npc") or {}).get("fase")
                or any(d.get(k) for k in ("crisis_cotidiana", "caida_cotidiana", "control_actor", "desaparecido"))):
            return None
        return d.get("ficha") or {}
    if m.get("perfil_llamada") and m.get("cuerpo_llamada") == m["cuerpo"]:
        return m["perfil_llamada"]
    return m.get("perfil_boda") or (p.persona_social(m["social"]) if m.get("social") else None)


def _preparar(p, m, sala, entrenamiento):
    """Devuelve el rival y el medio de viaje, o el motivo si no se puede celebrar."""
    impedimento = tr("Esa persona no está disponible.")
    negativa = tr("{nombre} prefiere no entrenar ahora.").format(nombre=m["nombre"])
    with sala.contexto() if sala else nullcontext():
        aqui = [a for a in p.personas if NE.identidad(p, a) == m["cuerpo"]]
        if len(aqui) > 1:
            return None, impedimento
        if aqui:
            q = aqui[0]
            if (q.tag == "mision" or getattr(q, "servicio", False) or p.sis.rutinas_vehiculos.reserva_trayecto(q)
                    or (getattr(q, "necesidades_npc", None) or {}).get("fase")):
                return None, impedimento
            if not entrenamiento.acepta(q):
                return None, negativa
            if entrenamiento.puede_iniciar(p, q):
                return q, "cerca"
            if sala is not None:
                return None, tr("Acércate para entrenar.")
    if (not CN._lugar(p, sala) or p.en_el_aire() or not p.sis.salud_social.puede_combatir()
            or not ciclo_vida.adulto(p, m["vida"]) or NE.espiritual(p, m["vida"])):
        return None, impedimento
    actores = [q for q in p.personas if CN._coincide(m, vars(q))]
    if len(actores) > 1:
        return None, impedimento
    q = actores[0] if actores else None
    perfil = _perfil_viaje(p, m, q)
    if not isinstance(perfil, dict) or N._num(perfil.get("edad", 18)) < 18:
        return None, impedimento
    if not entrenamiento.acepta(perfil):
        return None, negativa
    viaje = _eleccion(p, m, perfil, q is not None and sala is None)
    if viaje == "otro_dia":
        return None, negativa
    if viaje == "teletransporte":
        q = CN._reunir(p, m, sala, seleccionar=False)
        if q is None:
            return None, impedimento
    return q, viaje


def opciones(p, m, padre, vigente, entrenamiento):
    if not _permitido(p) or not contactos_vivos.disponible_nucleo(p, m) or NE.espiritual(p, m["vida"]):
        return []
    app, j, mundo, cuerpo = p.app, p.j, p.mundo, m["cuerpo"]
    sala = getattr(p, "_combate_interior", None)

    def proponer():
        if (not vigente() or not app.pila or padre() is not app.pila[-1] or app.partida is not p
                or p.j is not j or p.mundo is not mundo or m.get("cuerpo") != cuerpo
                or not _permitido(p) or not contactos_vivos.disponible_nucleo(p, m)
                or sala is not getattr(p, "_combate_interior", None)
                or sala and (sala.terminada or not sala.control_valido())):
            return
        if en_camino(p, m):
            return
        if getattr(p.sis.nucleo, "asalto", None) or getattr(p.sis.nucleo, "reto", None):
            return app.decir(tr("Ya hay un entrenamiento pendiente o en curso."), True)
        base = sala or p
        menus = app.pila[app.pila.index(base) + 1:] if base in app.pila else []
        if not menus or any(not isinstance(a, Menu) or not a.escapable or a.al_cerrar for a in menus):
            return app.decir(tr("Esa persona no está disponible."), True)
        q, viaje = _preparar(p, m, sala, entrenamiento)
        if q is None:
            return app.decir(viaje, True)
        for menu in reversed(menus):
            app.cerrar(menu)
        if viaje == "pie":
            q.bloque, q.estado = None, "quieto"
            p.sis.nucleo.reto = Camino(j, mundo, m, q, (NE.identidad(p, j), cuerpo), entrenamiento.acepta)
            return p.decir(tr("{n} acepta y viene a pie para entrenar.").format(n=m["nombre"]), True)
        if viaje == "teletransporte":
            p.son("teletransporte", cat="interfaz")
        with sala.contexto() if sala else nullcontext():
            if entrenamiento.iniciar(p, q):
                seleccion_robo.anotar(p, q, "tab")
            else:
                p.decir(tr("Esa persona no está disponible."), True)

    return [Opcion(tr("Proponer un combate amistoso a {nombre}").format(nombre=m["nombre"]), proponer,
                   ayuda=tr("Si acepta, puede acercarse a pie o teletransportarse. El combate empieza al reuniros."))]
