"""Expulsiones a pie. La puerta, el asiento y la detención son pasos distintos."""
import uuid

from . import nucleo_estado as NE
from . import delitos_peatones as D, justicia_npc as J, necesidades_npc as N
from . import posesion_estado as PE, trucos_conflictos as C, trucos_policia as TP
from . import vehiculos_delincuentes as VD, traje_sigilo_estado as sigilo
from . import realismo_vehiculos as RV, mundo as M, estacionamiento
from . import equipo_especial as E, justicia_npc_custodia as custodia
from .i18n import tr


def _calle(p):
    return (J.local(p) and not p.transicion and not p.interior
            and getattr(p, "_combate_interior", None) is None
            and not ((p.mision or {}).get("def") or {}).get("tutorial"))


def _accesible(p, v):
    return (not v.muerto and v.salud > 0 and v.ardiendo < 0 and abs(v.vel) < 1.5
            and not getattr(v, "alt", 0.) and not getattr(v, "profundidad", 0.)
            and not getattr(v, "volando", False) and getattr(v, "fase", None) in (None, "tierra")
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


def _ocupable(p, v, *, registrado=False):
    return (not v.tag and not getattr(v, "vehiculo_inventario", None)
            and not getattr(v, "de_trabajo", False) and not getattr(v, "prestado", False)
            and (registrado or not p.es_mio(v)) and not p.es_patrulla(v) and not p.sis.rutinas_vehiculos.protegido(v)
            and not v.modelo.get("ferroviario"))


def _sin_conductor(p, v):
    """Ni un semáforo ni la parada del trabajador dejan un vehículo a disposición de la calle."""
    if (v is p.j.veh or v.ia not in ("aparcado", None) or v.ocupado or v.tag or abs(v.vel) >= .1
            or getattr(v, "pasajeros", ()) or getattr(v, "conductor", None) or not _accesible(p, v)
            or any(getattr(v, k, False) for k in ("vehiculo_inventario", "de_trabajo", "prestado", "alquilado",
                                                  "desplegado", "viaje_npc", "vista_npc", "remolque"))
            or (getattr(v, "traido", False) and not v.modelo.get("montura"))
            or p.es_patrulla(v) or (getattr(v, "_rv_id", None) and p.sis.rutinas_vehiculos.protegido(v))
            or p.sis.vehiculo_puerta.lugar_de(v) is not None
            or v.modelo.get("ferroviario") or v.modelo["id"] in ("ambulancia", "bomberos", "grua")):
        return False
    for tarea in (p.mision, p.trabajo, p.forzando, p.chofer):
        if isinstance(tarea, dict) and any(a is v for a in tarea.values()):
            return False
    return True


def _liberar_plaza(p, v):
    if v.plaza is not None:
        p.plazas_usadas.add(v.plaza)
        if p.plazas_activas.get(v.plaza) is v:
            p.plazas_activas.pop(v.plaza)
        v.plaza = None


def denunciado(p, v):
    """Solo una infracción observada en este mapa, nunca una avería o una multa de aparcamiento."""
    d = getattr(v, "delitos_vehiculo", None)
    return bool(isinstance(d, dict) and d.get("denunciado") is True and d.get("mapa") == p.mundo.id
                and d.get("eventos") and J.denunciado(p, v))


def _autor(p, v, q):
    """La matrícula no identifica al responsable. Hace falta la misma denuncia en su expediente."""
    d = v.delitos_vehiculo
    if d.get("conductor_id") != E.fuente_id(q) or not J.denunciado(p, q):
        return False
    claves = J._estado(q).get("eventos", ())
    return any(k == "infraccion:" + e or k.startswith(e + ":") for e in d["eventos"] for k in claves
               if isinstance(k, str) and isinstance(e, str))


def _incautar(p, agente, v):
    if not denunciado(p, v) or abs(v.vel) >= .5 or not custodia._leal(p, agente):
        return False
    VD.detener(p, v)
    return _sin_conductor(p, v) and estacionamiento.delito(p, agente, v)


def retirar(p, agente, vehiculo):
    """El depósito retiene la única ficha. El motor se aleja sin dejar otro coche en el radar."""
    v = vehiculo
    if (not _calle(p) or p.cfg["sin_policia"] or not custodia._leal(p, agente)
            or v not in p.vehiculos or not _sin_conductor(p, v) or not _a_pie(p, agente, v)):
        return False
    p.son_puerta(v, xy=(v.x, v.y))
    _liberar_plaza(p, v)
    v._parquimetro = None
    p.quitar_vehiculo(v)
    canal = p.son(v.modelo["motor"], xy=(v.x, v.y), ref=6, maxd=90)
    if canal:
        p.__dict__.setdefault("_salidas_deposito", []).append((p.mundo, v, canal, 0.))
    return True


def _salidas(p, dt):
    pendientes = getattr(p, "_salidas_deposito", None)
    if not pendientes:
        return
    p._salidas_deposito = []
    for mundo, v, canal, t in pendientes:
        t += dt
        if mundo is not p.mundo or t >= 3.:
            canal.parar()
            continue
        dx, dy = M.DIRS[v.dir]
        recorrido = min(12., v.modelo["acel"] * t) * t
        canal.mover(v.x + dx * recorrido, v.y + dy * recorrido)
        p._salidas_deposito.append((mundo, v, canal, t))


def _aparcado(p, q, v):
    """Una orden de retirada no es un robo. Ningún delito del conductor se atribuye al jugador."""
    if (q.estado == "sigue" or getattr(q, "acecha", False) or getattr(q, "_cuidados_compartidos", False)
            or N._ocupado(p, q) or p.sis.rutinas_vehiculos.reserva_trayecto(q)):
        return False
    if denunciado(p, v):
        return q.tipo == "policia" and not p.cfg["sin_policia"] and _incautar(p, q, v)
    if q.tipo == "policia":
        if not TP.rebelde(p, q):
            return estacionamiento.incautar(p, q, v)
    elif q.tipo in ("banda", "enemigo") and q.hostil:
        if q.tag or not q.activo or q.estado == "huye":
            return False
    elif not (D._calle(p) and D._autor(p, q)):
        return False
    if (not _ocupable(p, v, registrado=q.tipo == "policia") or p.t < getattr(q, "_proximo_hurto", 0.) or RV.danado(p, v)
            or p.mundo.tipo in ("recinto", "interior") or (p.mundo.tipo == "mar" and not v.modelo.get("barco"))
            or (getattr(v, "delitos_vehiculo", None) or {}).get("activo")
            or (p.gasta(v) and p.litros(v) <= 0) or p.sis.rutinas_vehiculos.propietario(v)):
        return False
    if v.cerrado:
        p.son("cristal", xy=(v.x, v.y))
        if v.con_alarma and v.alarma is None:
            v.alarma = p.son("alarma", bucle=True, xy=(v.x, v.y), ref=8, maxd=110, vol=.8)
            v.t_alarma = 18.
        v.cerrado = False
    _liberar_plaza(p, v)
    p.son_puerta(v, xy=(v.x, v.y))
    if J._ve(p, p.j, q):
        p.decir(tr("{nombre} se lleva {vehiculo} sin permiso.").format(nombre=q.nombre, vehiculo=v.nombre))
    _ocupar(p, q, v, v, "robo_rebelde" if q.tipo == "policia" else "robo")
    return True


def _ocupar(p, q, v, victima, motivo):
    if (v not in p.vehiculos or not _ocupable(p, v, registrado=motivo == "robo_rebelde") or getattr(v, "pasajeros", ())
            or getattr(v, "conductor", None) or v.ocupado or q not in p.personas):
        return
    v._parquimetro = None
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
        v._conductor_robo = q
        v.ocupado, v.motor_apagado, v.ia = True, False, "trafico"
        if v.modelo.get("barco") and p.mundo.tipo == "mar":
            v.ia, v.destino = "barco", (v.x, v.y)
        v.en_marcha, v.puente = True, False
        v.vel_obj = min(v.modelo["vel_max"], max(v.vel_obj, 8.))
        q.x, q.y = v.x, v.y
        v.propio = p.es_mio(v) or bool(v.modelo.get("montura") and getattr(v, "traido", False))
        if v.propio:
            v._devolver_en = p.t + 45.
    if p.ultimo_veh is v:
        p.ultimo_veh = None


def _motivo(p, q, v, conductor):
    if q.tipo == "policia":
        if (conductor is not p.j and not p.cfg["sin_policia"] and custodia._leal(p, q)
                and (J.denunciado(p, conductor) or denunciado(p, v))):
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
    delito = motivo == "policia" and denunciado(p, v)
    autor = delito and _autor(p, v, conductor)
    viajeros = [a for a in v.pasajeros if a is not conductor] if delito else []
    if any(not N.humano(a) or a.tag or _amigo(p, a) or a in p.personas
           or getattr(a, "veh", None) not in (None, v) for a in viajeros):
        return False
    if v.ia in ("delincuente", "aparcado", None) and not delito:
        return False
    if v.ia == "rutina":
        s = p.sis.rutinas_vehiculos
        r = s.propietario(v)
        if not r or s.actores.get(r["id"]) is not conductor or not s.desembarcar(v):
            return False
    elif not D.desembarcar(p, v, otros=True):
        return False
    VD.detener(p, v)
    v.ocupado, v.vel, v.ia = False, 0., "aparcado"
    if not NE.mantiene_calma(p, conductor):
        conductor.estado, conductor.t_estado = "huye", 12.
    p.son_puerta(v, xy=(v.x, v.y))
    if delito:
        for a in viajeros:
            D.bajar_pasajero(p, v, a)
        if autor:
            custodia.detener_conductor(p, conductor, q)
        _incautar(p, q, v)
    elif motivo == "ataque":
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
    _salidas(p, dt)
    if not _calle(p):
        return
    estacionamiento.paso(p)
    p._t_expulsiones = getattr(p, "_t_expulsiones", 0.) - dt
    if p._t_expulsiones > 0:
        return
    p._t_expulsiones = .25
    cercanos = {}
    for v in p.vehiculos:
        if (getattr(v, "_devolver_en", None) is not None and p.t >= v._devolver_en
                and v is not p.j.veh and not v.muerto and getattr(v, "propio", False) and getattr(v, "_conductor_robo", None)
                and D.desembarcar(p, v, otros=True)):
            v.ia, v.ocupado, v.vel = None, False, 0.
            if v.canal:
                v.canal.parar()
                v.canal = None
            p.son_puerta(v, xy=(v.x, v.y))
        if v is p.j.veh:
            if not visible or not _accesible(p, v) or not _ocupable(p, v):
                continue
            conductor = p.j
        elif not v.ocupado:
            if not _sin_conductor(p, v):
                continue
            conductor = None
        else:
            if (v.ia not in ("trafico", "huida", "rutina", "barco", "aparcado", "delincuente", None) or v.tag
                    or not getattr(v, "pasajeros", ()) or getattr(v, "vehiculo_inventario", None)
                    or not _accesible(p, v)):
                continue
            conductor = VD.conductor(p, v)
            if (not N.humano(conductor) or (conductor.tag and getattr(v, "_conductor_robo", None) is not conductor)
                    or _amigo(p, conductor)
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
            if conductor is None:
                if _aparcado(p, q, v):
                    return q
                continue
            motivo = _motivo(p, q, v, conductor)
            if not motivo:
                continue
            if conductor is p.j:
                if jugador(p, q, dt, motivo):
                    return q
            elif _otro(p, q, v, conductor, motivo):
                return q
