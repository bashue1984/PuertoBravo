"""Expulsiones a pie. La puerta, el asiento y la detención son pasos distintos."""
import uuid

from . import delitos_peatones as D, justicia_npc as J, necesidades_npc as N
from . import posesion_estado as PE, trucos_conflictos as C, trucos_policia as TP
from . import vehiculos_delincuentes as VD, traje_sigilo_estado as sigilo
from .i18n import tr


def _calle(p):
    return (J.local(p) and not p.transicion and not p.interior
            and getattr(p, "_combate_interior", None) is None
            and not ((p.mision or {}).get("def") or {}).get("tutorial"))


def _accesible(p, v):
    return (not v.muerto and v.salud > 0 and v.ardiendo < 0 and abs(v.vel) < 1.5
            and abs(getattr(v, "alt", 0.)) < 1. and getattr(v, "profundidad", 0.) < 1.
            and not getattr(v, "remolcado_por", None) and not getattr(v, "red_dueno", False)
            and getattr(v, "mapa", p.mundo.id) == p.mundo.id
            and all(getattr(v, k, None) is None for k in ("po_id", "sv_id", "id_red", "tr_id"))
            and not getattr(v, "conductor_npc", None) and not PE.controlado(p, v)
            and not VD.chofer_npc(p, v))


def _amigo(p, q):
    return (C._propio(p, q) or D.protegido(p, q) or p._va_contigo(q)
            or getattr(q, "inofensivo", False) or getattr(q, "deportivo", False)
            or getattr(q, "prision_id", None) or PE.controlado(p, q))


def _a_pie(p, q, v):
    return (q.dist(v.x, v.y) < 3. and N.humano(q) and q in p.personas
            and getattr(q, "mapa", p.mundo.id) == p.mundo.id
            and not any(getattr(q, k, None) for k in ("veh", "rehen", "reducido", "ko", "puesto", "_visita_local"))
            and not _amigo(p, q) and J._despierto(p, q) and not J.sometido(p, q)
            and p.sis.salud_social.puede_combatir(q) and J.linea_visible(p, q, v))


def _reiniciar(p):
    for a in p.personas:
        if a.tipo == "policia":
            a.t_arresto = 0.


def _pos(p):
    return (p.mundo.id, *p.pos(), p.vuelo_alt())


def quieto(p):
    return getattr(p, "_quieto_tras_expulsion", 1.7) > 1.6


def arresto(p, q, distancia, dt):
    """Con una estrella, el plazo normal empieza de cero al abrir la puerta y al moverse."""
    if distancia >= 3. or (p.j.veh and abs(p.j.veh.vel) >= 1.5):
        q.t_arresto = 0.
    else:
        q.t_arresto += dt
        if q.t_arresto > 1.6 and quieto(p):
            p.detener()
            return True
    return False


def _vigilar(p, dt):
    anterior = getattr(p, "_pos_tras_expulsion", None)
    if anterior is None:
        return
    if not p.j.estrellas or p.j.veh or p.mundo.id != anterior[0]:
        p._pos_tras_expulsion, p._quieto_tras_expulsion = None, 1.7
    elif anterior != _pos(p):
        p._pos_tras_expulsion, p._quieto_tras_expulsion = _pos(p), 0.
        _reiniciar(p)
    else:
        p._quieto_tras_expulsion += dt


def jugador(p, q, dt, motivo="ataque"):
    """La salida nativa devuelve al inventario su unidad y conserva el resto de pasajeros."""
    v = p.j.veh
    if (dt <= 0 or v is None or not _calle(p) or p.rendido or p.j.salud <= 0
            or (q.tipo == "policia" and (not p.j.estrellas or p.cfg["sin_policia"] or p.truco_sin_busqueda()))
            or not _accesible(p, v) or not _a_pie(p, q, v)
            or sigilo.activo(p) or not J.linea_visible(p, q, p.j)):
        return False
    p.salir_vehiculo(forzado=True)
    p.son_puerta(v, xy=(v.x, v.y))
    _reiniciar(p)
    p._pos_tras_expulsion, p._quieto_tras_expulsion = _pos(p), 0.
    p.decir(tr("{nombre} te saca de {vehiculo}. Estás a pie.").format(
        nombre=q.nombre, vehiculo=v.nombre), canal="combate", prioridad="urgente")
    if motivo in ("robo", "recuperar"):
        _ocupar(p, q, v, p.j, motivo)
    return True


def _ocupable(p, v):
    return (not v.tag and not getattr(v, "vehiculo_inventario", None)
            and not getattr(v, "de_trabajo", False) and not getattr(v, "prestado", False)
            and not p.es_mio(v) and not p.es_patrulla(v) and not p.sis.rutinas_vehiculos.protegido(v)
            and not v.modelo.get("barco") and not v.modelo.get("vuela") and not v.modelo.get("ferroviario"))


def _ocupar(p, q, v, victima, motivo):
    if (v not in p.vehiculos or not _ocupable(p, v) or getattr(v, "pasajeros", ())
            or getattr(v, "conductor", None) or v.ocupado or q not in p.personas):
        return
    if motivo == "recuperar":
        # El título sigue siendo suyo. Su rutina volverá a utilizar el coche.
        v.propio = v.robado = False
        v.ia = "aparcado"
        q.estado, q.t_estado = "quieto", 0.
    else:
        J.registrar(p, q, victima, tipo="robo_vehiculo", justificable=False,
                    evento="expulsion:" + uuid.uuid4().hex, testigo=J.observado(p, q, victima))
        q._proximo_hurto = p.t + 90.
        p.personas.remove(q)
        v.conductor, v.pasajeros, q.veh = q, [q], v
        v.ocupado, v.motor_apagado, v.ia = True, False, "trafico"
        v.vel_obj = max(v.vel_obj, 8.)
        q.x, q.y = v.x, v.y
        v.propio = False
    if p.ultimo_veh is v:
        p.ultimo_veh = None


def _motivo(p, q, v, conductor):
    if q.tipo == "policia":
        if (conductor is not p.j and not p.cfg["sin_policia"] and not TP.rebelde(p, q)
                and (J.denunciado(p, conductor) or J.denunciado(p, v))):
            return "policia"
        return None
    if conductor is not p.j:
        if (J.legal(p, q, conductor) or getattr(q, "_tr_conflictos_objetivo", None) is conductor
                or (C.activo(p, "guerras_entre_bandas") and C._banda(p, q) and C._banda(p, conductor)
                    and C._banda(p, q) != C._banda(p, conductor)
                    and p.mundo.barrio(v.x, v.y)["id"] not in p.j.territorios)):
            return "ataque"
    if not _ocupable(p, v) or len(getattr(v, "pasajeros", ())) > (0 if conductor is p.j else 1):
        return None
    rutinas = p.sis.rutinas_vehiculos
    r = rutinas.propietario(v)
    if r and rutinas.actores.get(r["id"]) is q and getattr(v, "robado", False):
        return "recuperar"
    if q.tipo == "civil" and D._calle(p) and D._autor(p, q):
        return "robo"
    return None


def _otro(p, q, v, conductor, motivo):
    if v.ia == "rutina":
        s = p.sis.rutinas_vehiculos
        r = s.propietario(v)
        if not r or s.actores.get(r["id"]) is not conductor or not s.desembarcar(v):
            return False
    elif not D.desembarcar(p, v, otros=True):
        return False
    VD.detener(p, v)
    v.ocupado, v.vel, v.ia = False, 0., "aparcado"
    conductor.estado, conductor.t_estado = "huye", 12.
    p.son_puerta(v, xy=(v.x, v.y))
    if motivo == "ataque":
        J.registrar(p, q, conductor)
    elif motivo in ("robo", "recuperar"):
        _ocupar(p, q, v, conductor, motivo)
    if J._ve(p, p.j, v):
        p.decir(tr("{nombre} saca a {conductor} de {vehiculo}.").format(
            nombre=q.nombre, conductor=conductor.nombre, vehiculo=v.nombre))
    return True


def paso(p, dt, visible):
    """Busca oportunidades locales por celdas, sin multiplicar peatones por coches cada fotograma."""
    if dt <= 0:
        return
    _vigilar(p, dt)
    p._t_expulsiones = getattr(p, "_t_expulsiones", 0.) - dt
    if p._t_expulsiones > 0 or not _calle(p):
        return
    p._t_expulsiones = .25
    cercanos = {}
    for v in p.vehiculos:
        if v is p.j.veh:
            if not visible or not _accesible(p, v) or not _ocupable(p, v):
                continue
            conductor = p.j
        else:
            if (not v.ocupado or v.ia not in ("trafico", "huida", "rutina") or v.tag
                    or not getattr(v, "pasajeros", ()) or getattr(v, "vehiculo_inventario", None)
                    or not _accesible(p, v)):
                continue
            conductor = VD.conductor(p, v)
            if (not N.humano(conductor) or conductor.tag or _amigo(p, conductor)
                    or conductor in p.personas or getattr(v, "conductor", None) not in (None, conductor)
                    or (getattr(v, "conductor", None) is None and len(v.pasajeros) != 1)
                    or sigilo.activo(p, conductor) or getattr(conductor, "veh", None) not in (None, v)):
                continue
        x, y = int(v.x // 4), int(v.y // 4)
        for i in range(x - 1, x + 2):
            for h in range(y - 1, y + 2):
                cercanos.setdefault((i, h), []).append((v, conductor))
    if not cercanos:
        return
    for q in p.personas:
        if not N.humano(q):
            continue
        for v, conductor in cercanos.get((int(q.x // 4), int(q.y // 4)), ()):
            if q is conductor or q in getattr(v, "pasajeros", ()) or not _a_pie(p, q, v):
                continue
            motivo = _motivo(p, q, v, conductor)
            if not motivo:
                continue
            if conductor is p.j:
                if jugador(p, q, dt, motivo):
                    return q
            elif _otro(p, q, v, conductor, motivo):
                return q
