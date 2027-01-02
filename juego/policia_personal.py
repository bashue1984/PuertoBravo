"""Dotaciones pacíficas locales. Cada agente recuerda su propio encuentro."""
from . import defensa_propia, justicia_npc, nucleo_estado as NE, ventanillas
from . import expulsion_vehiculos as EV, cupo_vecinos, entidades, gente
from .i18n import tr

ESPERA = 20.
DISTANCIA = 5.


def _plazas(p):
    """Reservas de coches aún sin desplegar. Si desaparecen no gastan identidades."""
    en_camino = sum(getattr(v, "_reserva_pacifica", 0) for v in p.vehiculos
                    if v.ia == "policia" and v.ocupado and not v.desplegado and not v.muerto)
    return max(0, cupo_vecinos.disponibles(p, "agentes") - en_camino)


def marcar(p, q):
    """Una patrulla reserva plazas. Solo las personas ocupan el cupo de la partida."""
    if not defensa_propia.local(p):
        return
    if getattr(q, "tipo", None) == "policia":
        if (cupo_vecinos.inscrito(p, q, "agentes") or _plazas(p)) and cupo_vecinos.registrar(p, q, "agentes"):
            q.policia_pacifico = True
    elif getattr(q, "ia", None) == "policia" and not pacifico(p, q):
        libres = _plazas(p)
        if libres:
            e = getattr(q, "agentes", None) or gente.agentes_nivel(p.j.estrellas)
            q._reserva_pacifica = min(e["ocupantes"], libres)
            q.agentes = dict(e, ocupantes=q._reserva_pacifica)
            q.policia_pacifico = True


def dotacion(p, v, e):
    """Al volver a bajar conserva a los mismos agentes, incluso tras reducir el cupo."""
    if not pacifico(p, v):
        return e, ()
    v.__dict__.pop("_reserva_pacifica", None)
    anteriores = v.__dict__.pop("_agentes_pacificos", ())
    vuelven = [q for q in anteriores if not q.muerto and not leal(p, q) and q not in p.personas]
    n = len(vuelven) if anteriores else min(e["ocupantes"], _plazas(p))
    if n:
        v.agentes = e = dict(e, ocupantes=n)
    else:
        v.policia_pacifico = False
    return e, vuelven


def agente(e, vuelven, k, x, y):
    if vuelven:
        q = vuelven[k]
        q.x, q.y = x, y
        return q
    f = gente.enemigo({"clase": e["clase"]}) if k and e["clase"] else e
    return gente.vestir(entidades.Persona("policia", x, y, f["nombre"]), f)


def reembarcar(p, v, grupo):
    if not pacifico(p, v):
        return
    vivos = [q for q in grupo if not q.muerto and pacifico(p, q) and not leal(p, q)]
    if not vivos:
        v.policia_pacifico = False
        return
    for q in vivos:
        olvidar(p, q)
        q.coche = None
    v._agentes_pacificos = vivos
    v.agentes = dict(v.agentes, ocupantes=len(vivos))


def pacifico(p, q):
    return bool(getattr(q, "policia_pacifico", False) and defensa_propia.local(p))


def leal(p, q):
    return getattr(q, "tipo", None) == "policia" and pacifico(p, q) and NE.miembro(p, q)


def en_servicio(p, q):
    """Solo los agentes que pueden actuar contra el jugador cuentan en una búsqueda."""
    return q.tipo == "policia" and not q.muerto and not leal(p, q)


def desligar(p, q):
    """El recluta conserva su oficio y deja la dotación que iba a recogerlo."""
    if not leal(p, q):
        return
    olvidar(p, q)
    q.hostil = q.agresor = False
    if q.estado in ("ataca", "huye"):
        q.estado = "quieto"
    v = getattr(q, "coche", None)
    q.coche = None
    if getattr(v, "ia", None) != "policia" or not v.desplegado:
        return
    otros = sum(1 for a in p.personas if a.tipo == "policia" and not a.muerto
                and getattr(a, "coche", None) is v and not leal(p, a))
    if otros:
        if getattr(v, "agentes", None):
            v.agentes = dict(v.agentes, ocupantes=otros)
        return
    # Sin nadie al volante, el coche ya no puede mantener la búsqueda ni patrullar.
    v.ia, v.ocupado, v.hostil, v.auxilio, v.vel = "aparcado", False, False, None, 0.
    if v.sirena:
        v.sirena.parar()
        v.sirena = None


def asignar(p, v):
    """Una de cada dos patrullas ordinarias. No cambia el azar de las misiones."""
    if not defensa_propia.local(p) or p.mision or p.pd_en_golpe() or p.jus_preso():
        return
    p._turno_pacifico = not getattr(p, "_turno_pacifico", False)
    if not p._turno_pacifico:
        marcar(p, v)


def _a_bordo(q):
    return (getattr(q, "tipo", None) == "policia" and getattr(q, "policia_pacifico", False)
            and not getattr(q, "muerto", False))


def con_agentes(v):
    """Tanto la dotación antes de desplegarse como los ocupantes individuales reales."""
    if getattr(v, "muerto", False):
        return False
    if (getattr(v, "ia", None) == "policia" and getattr(v, "policia_pacifico", False)
            and v.ocupado and not v.desplegado):
        return True
    return (_a_bordo(getattr(v, "conductor", None))
            or any(_a_bordo(q) for q in (getattr(v, "pasajeros", None) or ())))


def nombre(q, texto):
    """Identifica en pantalla y en voz sin cambiar el nombre de su ficha."""
    if getattr(q, "tipo", None) == "policia" and getattr(q, "policia_pacifico", False):
        marca = tr("Agente pacífico")
    elif hasattr(q, "modelo") and con_agentes(q):
        marca = (tr("Vehículo policial con agentes pacíficos") if q.ia == "policia"
                 else tr("Con agentes pacíficos a bordo"))
    else:
        return texto
    return texto if marca in texto else tr("{nombre}, {marca}").format(nombre=texto, marca=marca)


def pendiente(p, q):
    return (pacifico(p, q) and getattr(q, "tipo", None) == "policia" and not q.muerto and p.j.estrellas > 0
            and not p.rendido and not provocado(p, q) and not NE.unidos(p, p.j, q)
            and not getattr(q, "pacifico_hablado", False))


def hablar(p, q):
    """La conversación J confirma una vez, sin interrumpir la lectura del menú."""
    if not pendiente(p, q):
        return ""
    q.pacifico_hablado = True
    q.pacifico_espera = 0.
    return tr("{nombre}: hemos hablado. No te detendré en este encuentro.").format(nombre=nombre(q, q.nombre))


def provocado(p, agente):
    """El mismo hecho individual que distingue agresión y defensa propia."""
    return bool(getattr(agente, "provocado", False) and defensa_propia.local(p)
                and not NE.unidos(p, p.j, agente))


def provocar(p, agente):
    """Una amenaza directa, sin extenderla a los compañeros del agente."""
    a_pie = getattr(agente, "tipo", None) == "policia"
    if not a_pie and getattr(agente, "ia", None) not in ("policia", "lancha_policia"):
        return
    if defensa_propia.local(p) and not agente.muerto and not NE.unidos(p, p.j, agente):
        agente.provocado = agente.hostil = True
        if a_pie:
            agente.estado = "ataca"


def interviene(p, agente):
    """Un agente normal conserva sus reglas de búsqueda y rendición."""
    return not pacifico(p, agente) or (not leal(p, agente) and (bool(p.rendido) or provocado(p, agente)))


def desplegar(p, agente, coche=None):
    """Al bajar solo heredan el ataque que sufrieron dentro del vehículo."""
    if pacifico(p, coche):
        marcar(p, agente)
        if provocado(p, coche):
            provocar(p, agente)
    agente.hostil = interviene(p, agente)
    agente.estado = "ataca" if agente.hostil else "quieto"


def actualizar(p, agente, visible):
    """Un estado de persecución anterior no prueba una agresión personal."""
    if not interviene(p, agente):
        agente.hostil = False
        agente.t_arresto = 0.
        if agente.estado == "ataca":
            agente.estado = "quieto"
    elif visible and p.j.estrellas and not agente.hostil and not NE.unidos(p, p.j, agente):
        agente.hostil, agente.estado = True, "ataca"


def olvidar(p, agente):
    if pacifico(p, agente):
        agente.provocado = False
        if getattr(agente, "tipo", None) == "policia":
            agente.t_arresto = 0.
            _separar(agente)


def _separar(q):
    q.pacifico_hablado = False
    q.pacifico_espera = 0.


def paso(p, q, d, dt):
    """El plazo solo corre cuando se puede responder. Hablar no borra estrellas."""
    if not p.j.estrellas or d >= 12:
        _separar(q)
    if dt <= 0 or p.transicion or not pendiente(p, q) or p.j.salud <= 0:
        return False
    v = p.j.veh
    if v and abs(v.vel) >= 1.5:
        return False
    if d > 1.8:
        p._andar_hacia(q, *p.pos(), 3.7, dt)
    if d >= DISTANCIA or not justicia_npc.linea_visible(p, q, p.j):
        return False
    if v and (not ventanillas.tiene(p) or not ventanillas.bajadas(v)
              or v.modelo.get("trabajo") or p.trabajo or p.de_servicio()):
        return False
    tiempo = getattr(q, "pacifico_espera", 0.)
    if not tiempo:
        p.decir(tr("{nombre}: pulsa J para hablar conmigo. Si no respondes en 20 segundos, te detendré.").format(
            nombre=nombre(q, q.nombre)), canal="policia", prioridad="urgente")
    q.pacifico_espera = tiempo + dt
    if tiempo and q.pacifico_espera >= ESPERA and d < 3. and not p.truco_no_detienen():
        if v and EV.jugador(p, q, dt):
            return True
        if not EV.quieto(p):
            return False
        q.t_arresto = q.pacifico_espera
        p.detener()
        return True
    return False
