"""Amigos de la nave: un cuerpo por miembro del núcleo, en espera o de escolta."""
from functools import partial

from . import ciclo_epocas as CE, ciclo_vida as C, control_actor, equipo_especial
from . import estado_infancia, espiritu_estado, familia_cuidados, foro_183c as F
from . import inventario_npc, justicia_npc, necesidades_npc as N, noqueo
from . import nucleo_banda as NB, nucleo_combate as NC, nucleo_estado as NE, nucleo_espiritu as NS
from . import pacifismo, posesion_estado as PE, retransmisiones, trucos_conflictos, trucos_robo
from .entidades import Persona

TAG = "escolta_alienigena"


def conectar(p, eventos):
    eventos.escuchar("antes_guardar", partial(guardar, p))
    eventos.escuchar("antes_cambiar_mapa", partial(guardar, p, salir=True))
    eventos.escuchar("antes_cambiar_vista_actor", partial(guardar, p, salir=True))
    eventos.escuchar("nucleo_espiritu_cambia", partial(_cambio_cuerpo, p))


def _escena(p):
    return (NE.local(p) and not estado_infancia.en_curso(p) and not p.jus_preso()
            and p.mundo.tipo != "recinto" and not getattr(p, "_combate_interior", None)
            and not p.sis.posesion.vista_remota() and not retransmisiones.bajo_techo(p))


def _actores(p):
    # Solo referencias de la escena actual. Nunca se serializan objetos Persona.
    return p.__dict__.setdefault("_actores_alienigenas", {})


def _miembro(p, ident):
    if not isinstance(ident, str) or not NE.local(p):
        return None
    r = NE.miembros(p).get(ident)
    if (NS._actual(r) and r.get("id") == ident and isinstance(r.get(TAG), dict)
            and not r.get("banda") and r.get("necesidades_id")
            and not r["vida"].get("muerto") and not r["vida"].get("desaparecido")):
        return r
    return None


def _mismo(q, r):
    return (q.tag == TAG and getattr(q, "_aliado_alienigena", None) == r["id"]
            and getattr(q, "ciclo_vida", None) is r["vida"]
            and getattr(q, "necesidades_id", None) == r["necesidades_id"])


def _registrar(p, q, r):
    q.tag, q._aliado_alienigena = TAG, r["id"]
    # No pertenece a las patrullas, a la nómina de guardaespaldas ni a los
    # peatones que huyen al oír su propio disparo.
    q.bloque, q.estado = None, TAG
    q.hostil = q.agresor = q.provocado = False
    _actores(p)[r["id"]] = q
    return q


def _guardar(p, q, r):
    fila = NB._fila(p, q)
    fila["cuerpo"]["ciclo_vida"] = r["vida"]
    fila["t_disparo"] = q.t_disparo
    r[TAG] = fila


def guardar(p, salir=False, **_):
    if not NE.local(p):
        return
    for ident, q in tuple(_actores(p).items()):
        r = _miembro(p, ident)
        if r and _mismo(q, r):
            _guardar(p, q, r)
    if salir:
        _actores(p).clear()


def _cambio_cuerpo(p, miembro, cuerpo, recibo, forma):
    """La reencarnación autorizada cambia el cuerpo, nunca el miembro ni su equipo."""
    r = _miembro(p, miembro)
    if not r or r["cuerpo"] != cuerpo or r.get("espiritual", {}).get("recibo") != recibo:
        return
    q = _actores(p).get(miembro)
    if q and _mismo(q, r):
        _guardar(p, q, r)
    elif isinstance(r[TAG].get("cuerpo"), dict):
        NS._sanar_fila(r[TAG])
        r[TAG]["cuerpo"]["ciclo_vida"] = r["vida"]


def reclutar(p, q):
    """La alianza ya ha confirmado la confianza y el rescate de este visitante."""
    if (not _escena(p) or not N.humano(q) or q not in p.personas or q.tipo != "civil"
            or getattr(q, "prision_id", None) or getattr(q, "de_banda", False) or q.tag not in (None, TAG)
            or justicia_npc.sometido(p, q) or PE.controlado(p, q) or N._ocupado(p, q)
            or familia_cuidados.protegido(p, q) or not C.adulto(p, q)):
        return None
    anterior = NE.ficha(p, q)
    if anterior is not None:
        return anterior["id"] if _actores(p).get(anterior["id"]) is q and _mismo(q, anterior) else None
    ficha = getattr(q, "ficha", None)
    q.ficha = dict(ficha or {}, confianza=100)
    if not p.sis.nucleo.agregar(q):
        q.ficha = ficha
        return None
    r = NE.ficha(p, q)
    _registrar(p, q, r)
    inventario_npc.preparar(p, q)
    N.salud_referencia(p, q)
    _guardar(p, q, r)
    return r["id"]


def _disponible(p, q):
    return (N.humano(q) and not control_actor.inmovil(p, q) and not noqueo.indefenso(q)
            and not getattr(q, "prision_id", None) and not getattr(q, "rehen", False)
            and not getattr(q, "dormido", False) and not getattr(q, "inconsciente", False)
            and not getattr(q, "noqueado", False) and getattr(q, "atrop_suelo", 0) <= 0
            and not PE.dirigido(p, q) and not N._ocupado(p, q))


def _cerca(p):
    """En una fachada, el ancla de la calle puede quedar fuera del alcance para hablar."""
    x, y = p.pos()
    for dx, dy in ((-2, -2), (2, -2), (-2, 2), (2, 2), (0, 2), (0, -2), (2, 0), (-2, 0)):
        if p.mundo.transitable(x + dx, y + dy) and not any(
                a.dist(x + dx, y + dy) < 1 for a in _actores(p).values()):
            return x + dx, y + dy
    return p.mundo.punto_libre(x, y)


def llamar(p, miembro_id):
    """Recupera el actor existente o su última instantánea, sin rellenar el cargador."""
    r = _miembro(p, miembro_id)
    if not r or not _escena(p) or not CE.vigente(p, cuerpo=r["vida"]):
        return None
    presente = _actores(p).get(miembro_id)
    if presente is not None:
        if (_mismo(presente, r) and presente in p.personas and _disponible(p, presente)):
            return presente
        return None
    otros = NS._actores(p, r["cuerpo"])
    if otros:
        q = otros[0]
        if len(otros) != 1 or q not in p.personas or not _mismo(q, r) or not _disponible(p, q):
            return None
        return _registrar(p, q, r)
    fila = r[TAG]
    fisico = fila.get("cuerpo")
    if (fila.get("muerto") or N._num(fila.get("salud")) <= 0 or not isinstance(fisico, dict)
            or fisico.get("necesidades_id") != r["necesidades_id"]
            or NE.identidad(p, fisico.get("ciclo_vida")) != r["cuerpo"] or NS._filas(p, r)):
        return None
    q = Persona("civil", *_cerca(p), r.get("nombre"))
    N.cargar_persona(q, fisico)
    q.ciclo_vida = r["vida"]
    q.salud, q.arma = N._num(fila["salud"]), fila.get("arma")
    q.t_disparo = max(0., N._num(fila.get("t_disparo")))
    # Los aturdidos necesitan un cuerpo cargado para que transcurra el efecto.
    # Un detenido, en cambio, no puede cambiar de lugar por una llamada.
    if not N.humano(q) or justicia_npc.sometido(p, q) or N.oculto(p, q):
        return None
    p.personas.append(q)
    return _registrar(p, q, r)


def retirar(p, miembro_id):
    """El fin de la escolta no revoca la amistad, la bendición ni la lealtad."""
    r = _miembro(p, miembro_id)
    if not r:
        return False
    q = _actores(p).get(miembro_id)
    if q is None:
        return not NS._actores(p, r["cuerpo"])
    if (q not in p.personas or not _mismo(q, r) or PE.controlado(p, q)
            or N._ocupado(p, q) or getattr(q, "prision_id", None) or justicia_npc.sometido(p, q)):
        return False
    _guardar(p, q, r)
    if p.objetivo is q:
        p.objetivo = None
    p.personas.remove(q)
    del _actores(p)[miembro_id]
    return True


def _amenaza(p, q, e, radio):
    # El jugador pide protección frente a quien le esté disparando, aunque tenga
    # estrellas. Las órdenes a los aliados siguen decidiendo sobre la policía.
    responde = getattr(e, "ha_resistido", False) and e.estado == "ataca"
    if (not getattr(e, "hostil", False) or not e.activo or e.muerto or e.estado == "huye"
            or (getattr(e, "provocado", False) and not responde) or getattr(e, "prision_id", None)
            or getattr(e, "_tr_conflictos_objetivo", None) is not None
            or getattr(e, "_aliado_alienigena", None)
            or e.tag == "amistad_infancia" or trucos_conflictos._propio(p, e)
            or not trucos_robo.atacante(p, e) or not F.vale_como_blanco(p, q, e, radio)):
        return False
    return (_disponible(p, e) and not familia_cuidados.protegido(p, e)
            and (responde or not justicia_npc.legal(p, e, p.j)) and NC.hostil(p, q, e)
            and equipo_especial.vision(p, q, e))


def paso(p, miembro_id, dt):
    """La alianza solo llama aquí a los amigos solicitados como escoltas."""
    if dt <= 0 or not _escena(p):
        return None
    q = _actores(p).get(miembro_id) if isinstance(miembro_id, str) else None
    if q is None:
        q = llamar(p, miembro_id)
    r = _miembro(p, miembro_id)
    if (not q or not r or q not in p.personas or not _mismo(q, r)
            or not CE.vigente(p, cuerpo=r["vida"]) or not _disponible(p, q)):
        return None
    x, y = p.pos()
    d = q.dist(x, y)
    if p.j.veh:
        q.x, q.y = x, y
    elif d > 60:
        q.x, q.y = _cerca(p)
    elif d > 3.5:
        p._andar_hacia(q, x, y, 5.6 if d > 10 else 3., dt)
    q.t_disparo = max(0., q.t_disparo - dt)
    if (pacifismo.activo(p) or espiritu_estado.observador(p) or F.no_disparan(p)
            or not p.sis.salud_social.puede_combatir(q) or not NC.combatiente(p, q)):
        return q
    contacto = NE.compartido(p, q, "eliminar_al_contacto")
    if q.t_disparo > 0 and not contacto:
        return q
    radio, acierto = F.radio_y_acierto(p)
    objetivos = [e for e in p.personas if _amenaza(p, q, e, radio)]
    if contacto:
        objetivos = [e for e in objetivos if not NC.contacto(p, q, e)]
    if q.t_disparo <= 0:
        if objetivos:
            NC.aliado(p, q, min(objetivos, key=lambda e: e.dist(q.x, q.y)), acierto)
        else:
            q.t_disparo = .4
    return q
