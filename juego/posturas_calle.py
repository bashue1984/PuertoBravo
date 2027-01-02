"""Conducta de las rondas de calle. La postura es personal, no la fe de los vecinos."""
import random

from . import delitos_peatones, justicia_npc as J, nucleo_estado as N, pacifismo, predicacion, traje_sigilo_estado
from . import trucos_conflictos as T
from .charla import AL_LADO_HABLAR
from .i18n import tr


AZAR = random.Random()


def rotulo(postura):
    return {"extrema": tr("Extremista"), "moderada": tr("De postura moderada"),
            "defensa": tr("Solo se defiende"), "pacifista": tr("Pacifista")}[postura]


def preparar(q):
    q.postura_ronda = AZAR.choice(("extrema", "moderada", "defensa", "pacifista"))
    q.nombre_ronda = q.nombre
    q.ronda_respuesta = False
    q.ronda_defensa = q.ronda_aviso = q.ronda_rival = None
    q.ronda_hostil = False
    q.rotulo_ronda = None


def _calmar(q):
    if q.ronda_hostil:
        q.hostil, q.agresor = False, False
        if q.estado == "ataca":
            q.estado = "quieto"
        q.ronda_hostil = False
    if q.ronda_rival is not None and getattr(q, "_tr_conflictos_objetivo", None) is q.ronda_rival:
        q._tr_conflictos_objetivo = None
        q._tr_conflictos_hasta = 0.
    q.ronda_rival = None


def _retirar(q):
    _calmar(q)
    q.ronda_aviso = q.ronda_defensa = None
    if q.tag == "ronda_cabildo":
        q.nombre = q.nombre_ronda
        q.rotulo_ronda = None


def detener(p):
    for q in getattr(p, "_rondas_calle", ()):
        _retirar(q)
    p._rondas_calle = ()


def responder(p, q):
    # Hablar ya rompe el silencio. No hace falta aceptar la afiliación.
    for a in getattr(p, "_rondas_calle", ()):
        if a.ronda_cabildo == q.ronda_cabildo:
            a.ronda_respuesta = True
            if a.ronda_aviso and a.ronda_aviso[0] is p.j:
                a.ronda_aviso = None


def herida(p, q, autor):
    """Solo el herido y quienes ven caer a un compañero conocen al verdadero autor."""
    grupo = getattr(p, "_rondas_calle", ())
    if not grupo or q not in grupo or not autor or (autor is not p.j and autor not in p.personas):
        return
    if (getattr(autor, "ronda_cabildo", None) == q.ronda_cabildo or pacifismo.activo(p)
            or not p.j.comunidad.nucleo.get("guerra_religiosa")):
        return
    for a in grupo:
        if a.ronda_cabildo != q.ronda_cabildo or a.muerto or a.salud <= 0 or a.postura_ronda == "pacifista":
            continue
        if a is not q and (q.salud > 0 or a.postura_ronda == "defensa"
                           or T._dist(a, q) > 26. or not J.linea_visible(p, a, q)):
            continue
        if T._dist(a, autor) > 26. or not J.linea_visible(p, a, autor) or N.unidos(p, a, autor):
            continue
        if a is not q and a.postura_ronda == "moderada" and a.dist(*p.pos()) < 30.:
            p.decir(tr("{nombre} ha visto caer a un compañero y acude en su defensa.").format(nombre=a.nombre))
        if a is not q and autor is p.j and not getattr(a, "agresor", False):
            a.provocado = True
        a.ronda_defensa = (autor, 18.)


def _jugador(p, q):
    return (not p.j.veh and not p.rendido and not p.mision and not p.jus_preso()
            and not traje_sigilo_estado.activo(p) and not N.unidos(p, q, p.j)
            and T._dist(q, p.j) < 26. and J.linea_visible(p, q, p.j))


def _vecino(p, q, e):
    predica = p.sis.cabildos.rondas.predica
    return (predica.t >= predica.oyentes.get(e, 0.) and e.tipo == "civil" and not e.tag and not e.hostil and e.estado in ("quieto", "pasea")
            and T._dist(q, e) < 8. and predicacion._oyente(p, e) and not delitos_peatones.protegido(p, e)
            and not p._va_contigo(e) and J.linea_visible(p, q, e))


def _elegir(p, q, grupo, dt, libre):
    if q.postura_ronda == "pacifista":
        return
    if q.ronda_defensa:
        e, tiempo = q.ronda_defensa
        tiempo -= dt
        if tiempo > 0 and (_jugador(p, q) if e is p.j else
                           libre(p, e) and T._dist(q, e) <= 26. and J.linea_visible(p, q, e)):
            q.ronda_defensa = (e, tiempo)
            q.ronda_aviso = None
            return e
        q.ronda_defensa = None
    if q.postura_ronda != "extrema":
        return
    if q.estado == "huye":
        q.ronda_aviso = None
        return
    hablar = (q.estado == "quieto" and not q.hostil and not q.ronda_respuesta and q.dist(*p.pos()) < AL_LADO_HABLAR and _jugador(p, q)
              and predicacion.afiliacion(p, p.j) != q.ronda_cabildo)
    if q.ronda_aviso:
        e, tiempo = q.ronda_aviso
        presente = hablar if e is p.j else e in p.personas and _vecino(p, q, e) and libre(p, e)
        if presente:
            q.ronda_aviso = (e, tiempo - dt)
            if tiempo <= dt:
                q.ronda_aviso = None
                q.ronda_defensa = (e, 18.)
                if e is p.j:
                    q.ronda_respuesta = True
                    # Ya ha decidido atacar. No hace falta esperar a que alcance al jugador.
                    if p.cfg["defensa_propia"] and not getattr(q, "provocado", False):
                        q.agresor = True
                    p.decir(tr("{nombre} te ataca por no responder.").format(nombre=q.nombre), True)
                return e
            return
        q.ronda_aviso = None
    if hablar:
        q.ronda_aviso = (p.j, 8.)
        p.decir(tr("{nombre} interpreta tu silencio como herejía. Pulsa J para responder o aléjate.").format(nombre=q.nombre), True)
        return
    rivales = [e for e in grupo if not e.muerto and e.salud > 0 and e.ronda_cabildo != q.ronda_cabildo and T._dist(q, e) <= 26.
               and not N.unidos(p, q, e) and J.linea_visible(p, q, e)]
    if rivales:
        return min(rivales, key=lambda e: T._dist(q, e))
    # No recorrer el mapa a cada fotograma en busca de otro interlocutor.
    q.ronda_consulta = getattr(q, "ronda_consulta", 1.) - dt
    if q.ronda_consulta <= 0:
        q.ronda_consulta = 2.
        e = next((e for e in p.personas if e.dist(q.x, q.y) < 8. and _vecino(p, q, e) and libre(p, e)), None)
        if e:
            q.ronda_aviso = (e, 8.)
            if q.dist(*p.pos()) < 26.:
                p.decir(tr("{nombre} acusa a {persona} de herejía por guardar silencio.").format(nombre=q.nombre, persona=e.nombre))


def paso(p, agentes, dt, libre):
    """No hay expediente ni guerra municipal. El reloj se detiene con el mundo y los menús."""
    if dt <= 0 or not p.app.pila or p.app.pila[-1] is not p:
        return set()
    grupo = tuple(q for q in agentes if hasattr(q, "postura_ronda") and q.dist(*p.pos()) < 100. and libre(p, q))
    for q in getattr(p, "_rondas_calle", ()):
        if q not in grupo:
            _retirar(q)
    p._rondas_calle = grupo
    ocupados = set()
    for q in grupo:
        if q.rotulo_ronda != q.postura_ronda:
            q.rotulo_ronda = q.postura_ronda
            q.nombre = q.nombre_ronda + ". " + rotulo(q.postura_ronda)
        if q.muerto or q.salud <= 0:
            continue
        e = _elegir(p, q, grupo, dt, libre)
        if e is not q.ronda_rival:
            _calmar(q)
        if e is not None:
            ocupados.add(q)
            q.ronda_rival = e
            if e is p.j:
                q.ronda_hostil = q.hostil = q.activo = True
                q.estado = "ataca"
            elif libre(p, e) and not N.unidos(p, q, e):
                if q.estado == "huye":
                    q.estado = "quieto"
                T.combatir(p, q, e, dt)
        elif q.ronda_aviso:
            ocupados.add(q)
    return ocupados
