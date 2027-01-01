"""Una invitación entre adultos del núcleo nunca pasa al sistema de acoso."""
import math
import random

from . import ayuda_bano, bano, ciclo_vida, encuentros_bano, estres_personas as EP
from . import justicia_npc, noches, nucleo_estado as NE, posesion_estado, risa_personaje, trato_privado
from .i18n import tr
from .menus import Opcion


def _cerca(p, q):
    f = getattr(q, "ficha", None)
    return (q is not None and NE.interlocutor(p, q) and NE.local(p) and ciclo_vida.adulto(p)
            and not p.transicion and not p.j.veh and not p.rendido and not p.caida
            and not posesion_estado.activa(p) and not getattr(q, "veh", None)
            and not getattr(q, "prision_id", None) and trato_privado._libre(p, q)
            and isinstance(f, dict) and isinstance(f.get("edad"), (float, int)) and f["edad"] >= 18
            and not f.get("ofendido") and not justicia_npc.sometido(p, q)
            and math.dist(p.pos(), (q.x, q.y)) <= 3 and justicia_npc.linea_visible(p, p.j, q))


def _privado(p, q):
    return (encuentros_bano._puede(p) and trato_privado._mutuo(p, q)
            and "juegos_agua" not in (q.ficha.get("no_quiere") or ())
            and noches.gusto_base(p, q.ficha, "juegos_agua") == "encanta")


def _pendiente(p, q):
    aviso = getattr(q, "_reto_aseo", None)
    return (aviso and aviso[:3] == (id(p.j), id(p.mundo), p.dia)
            and 0 <= p.reloj - aviso[3] < 30 and getattr(q, "ganas_bano", 0) >= 1)


def invitar(p, q):
    if (not _cerca(p, q) or not bano.activo(p) or _pendiente(p, q)
            or "concurso_bano" in (q.ficha.get("no_quiere") or ()) and not _privado(p, q)):
        return False
    q._reto_aseo = (id(p.j), id(p.mundo), p.dia, p.reloj)
    p.decir(tr("{n} te propone un juego. Puedes responder en Baños, en el inventario.").format(n=q.nombre))
    return True


def _reto(p, q):
    ayuda_bano.aliviar(p, q)
    if not risa_personaje.efecto(p, lambda: p.son("risa", vol=.65), escena=getattr(p, "_combate_interior", None)):
        EP.aliviar_actividad(p, EP.preparar_alivio(p))
    p.cambiar_animo(8)
    p.son("risa", xy=(q.x, q.y), tono=q.tono, vol=.5)
    EP.aliviar_actividad(p, EP.preparar_alivio(p, q))
    estado = EP.estado(p, q)
    estado["animo"] = min(100, estado.get("animo", 50) + 8)
    ganador = random.choice((p.j.nombre, q.nombre))
    p.decir(tr("«¡Mira, llego más lejos que tú!» Gana {n}. Acabáis riéndoos a carcajadas.").format(n=ganador), True)


def opciones(p, elegido, vigente, visita, cerrar):
    if not bano.activo(p):
        return []

    s = getattr(p, "_combate_interior", None)
    def responder(q, privado, pendiente, aceptar=True):
        if not vigente() or not visita.vigente():
            return
        if s:
            with s.contexto():
                return jugar(q, privado, pendiente, aceptar)
        return jugar(q, privado, pendiente, aceptar)

    def jugar(q, privado, pendiente, aceptar):
        if not _cerca(p, q) or not bano.activo(p):
            return
        if not (_pendiente(p, q) if pendiente else elegido() is q and p.j.bano.ganas >= 1):
            return
        q.__dict__.pop("_reto_aseo", None)
        if not aceptar:
            p.app.pila[-1].refrescar(False)
            return p.decir(tr("Declinas la invitación. Cada cual sigue su camino."), True)
        if privado and not _privado(p, q):
            return p.decir(tr("Esa persona ya no está disponible."), True)
        if not privado and ("concurso_bano" in (q.ficha.get("no_quiere") or ())
                            or not pendiente and random.random() < .1):
            return p.decir(tr("{n} prefiere no competir esta vez.").format(n=q.nombre), True)
        visita.atender()
        if privado:
            visita.agua = True
            cerrar()
            return p.proponer_aventura(q, aqui=True, cita_bano=visita)
        _reto(p, q)
        if vigente():
            p.app.pila[-1].refrescar(False)

    if s:
        with s.contexto():
            return _filas(p, elegido, responder)
    return _filas(p, elegido, responder)


def _filas(p, elegido, responder):
    filas = []
    objetivo = elegido() if p.j.bano.ganas >= 1 else None
    for q in p.personas:
        pendiente = bool(_pendiente(p, q))
        if (q is not objetivo and not pendiente) or not _cerca(p, q):
            continue
        privado = _privado(p, q)
        if not privado and "concurso_bano" in (q.ficha.get("no_quiere") or ()):
            continue
        texto = tr("Proponer juegos de agua en privado a {n}") if privado else tr("Reto de distancia con {n}")
        if pendiente:
            texto = tr("Aceptar juegos de agua en privado con {n}") if privado else tr("Aceptar el reto de distancia de {n}")
        filas.append(Opcion(texto.format(n=q.nombre), lambda q=q, a=privado, b=pendiente: responder(q, a, b),
                            ayuda=tr("Solo de mutuo acuerdo. El concurso amistoso es una broma sin romance ni agresión.")))
        if pendiente:
            filas.append(Opcion(tr("Rechazar la invitación de {n}").format(n=q.nombre),
                                lambda q=q: responder(q, False, True, False), ayuda=tr("Sin coste ni consecuencias.")))
    return filas
