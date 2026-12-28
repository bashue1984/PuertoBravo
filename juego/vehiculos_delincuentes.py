"""Vehículos locales que embisten físicamente; la culpa nunca se presta al jugador."""
from . import posesion_estado as PE
import math
import uuid

from .entidades import Persona, Vehiculo
from . import mundo as M, trucos_armas as A, realismo_vehiculos as RV

OPCION = "vehiculos_delincuentes"
MAX_ACTIVOS = 6
BUSQUEDA_VEHICULOS = 32
BUSQUEDA_BLANCOS = 48
RADIO = 90.


def local(p):
    return RV.local(p)


def activo(p):
    return local(p) and p.truco(OPCION)


def _propio(p, v):
    return (v is p.j.veh or getattr(v, "propio", False) or p.es_mio(v)
            or any(q.tipo in ("aliado", "perro", "familiar") or p._va_contigo(q)
                   for q in getattr(v, "pasajeros", ()) if isinstance(q, Persona)))


def elegible(p, v):
    return (not PE.dirigido(p, conductor(p, v)) and RV.actor(p, v) and not _propio(p, v)
            and not any(getattr(v, k, None) is not None for k in ("po_id", "sv_id", "id_red"))
            and not getattr(v, "red_dueno", None) and not getattr(v, "remolcado_por", None)
            and not v.modelo.get("vuela") and not v.modelo.get("ferroviario")
            and A.posicion(p, v)[2] <= 2.5 and not v.tag
            and v.modelo.get("id") not in ("ambulancia", "bomberos", "grua")
            and v.ia not in ("policia", "lancha_policia", "ambulancia", "bomberos", "chofer")
            and not p.es_patrulla(v)
            and (p.mundo.tipo == "mar" if v.modelo.get("barco") else
                 p.mundo.superficie(v.x, v.y) in ("calzada", "cruce", "asfalto", "acera")))


def chofer_npc(p, v):
    """Solo el vehículo ocupado que realmente lleva un chófer; no el piloto del jugador."""
    return bool(local(p) and v is p.j.veh and getattr(p, "chofer", None) and p.chofer_conduce())


def dano_del_chofer(p, v, otro, dano, patrulla):
    """Conserva el daño físico y registra la colisión a cargo de quien conduce."""
    pasajero = chofer_npc(p, v)
    if not pasajero:
        p.danar_vehiculo(otro, dano)
        return False
    antes = otro.salud
    autor = conductor(p, v)
    p.danar_vehiculo(otro, dano, responsable=False, autor=autor)
    if patrulla:
        impacto(p, v, otro, antes, autor, tipo="choque")
    return True


def conductor(p, v):
    """La tripulación real nativa pone al conductor primero; ocupado no crea persona."""
    pasajeros = [q for q in getattr(v, "pasajeros", ()) if isinstance(q, Persona)]
    q = getattr(v, "conductor", None)
    if q in pasajeros:
        return q if not q.muerto else None
    return pasajeros[0] if pasajeros and not pasajeros[0].muerto else None


def identidad(p, v):
    d = getattr(v, "delitos_vehiculo", None)
    if not isinstance(d, dict) or not isinstance(d.get("id"), str):
        d = v.delitos_vehiculo = {"id": uuid.uuid4().hex, "mapa": p.mundo.id,
                                 "delitos": 0, "impactos": 0, "muertes": 0,
                                 "denunciado": False, "activo": False}
    return d


def evento(p, v):
    if not local(p) or not RV.actor(p, v):
        return None
    d = identidad(p, v)
    return d["id"] + ":impacto:" + str(d["impactos"] + 1)


def protegido(p, v, q):
    if not (getattr(v, "delitos_vehiculo", {}) or {}).get("activo"):
        return False
    return (q is p.j or q is p.j.veh or q in getattr(v, "pasajeros", ())
            or isinstance(q, Vehiculo) and _propio(p, q)
            or isinstance(q, Persona) and (q.tipo in ("aliado", "perro", "familiar") or p._va_contigo(q)))


def impacto(p, v, q, antes, autor=None, *, tipo="atropello"):
    """Sólo un contacto que quitó salud registra un hecho, nunca una intención."""
    if (not local(p) or not RV.actor(p, v) or (v is p.j.veh and not chofer_npc(p, v)) or antes <= q.salud
            or protegido(p, v, q)):
        return False
    from .equipo_especial import fuente_id
    d = identidad(p, v)
    autor = conductor(p, v) if autor is None else autor
    d["impactos"] += 1
    d["muertes"] += int(bool(getattr(q, "muerto", False)) or q.salud <= 0)
    d["conductor_id"] = fuente_id(autor) if isinstance(autor, Persona) else None
    d["conductor_nombre"] = autor.nombre if isinstance(autor, Persona) else str(p.chofer.get("nombre", "")) if chofer_npc(p, v) else ""
    d["sin_conductor"] = autor is None and not v.ocupado and not chofer_npc(p, v)
    d["ultimo"] = {"victima_id": fuente_id(q) if isinstance(q, Persona) else str(getattr(q, "id", "jugador")),
                   "tipo": getattr(q, "tipo", "vehiculo"), "x": q.x, "y": q.y,
                   "z": A.posicion(p, q)[2], "tiempo": p.t, "mapa": p.mundo.id}
    from . import vehiculos_delincuentes_policia as P
    P.registrar(p, v, q, autor, tipo=tipo)
    if isinstance(q, Vehiculo):
        p.sis.socorro.golpe(v, q, abs(v.vel), autor)
    return True


def atropellar_jugador(p, v):
    """Conserva el golpe hasta el descuento real, antes de volver del hospital."""
    from . import justicia_npc as J
    anterior = getattr(p, "_vd_golpe_jugador", None)
    autor = conductor(p, v)
    p._vd_golpe_jugador = dict(vehiculo=v, autor=autor, salud=p.j.salud, consumido=False)
    try:
        visto = J.observado(p, autor if autor is not None else v, p.j)
        with J.con_evento(p, evento(p, v), testigo=visto):
            p.vc_atropello(v)
    finally:
        if anterior is None:
            p.__dict__.pop("_vd_golpe_jugador", None)
        else:
            p._vd_golpe_jugador = anterior


def dano_jugador(p, antes=None, despues=None):
    golpe = getattr(p, "_vd_golpe_jugador", None)
    if not isinstance(golpe, dict) or golpe["consumido"]:
        return
    antes = golpe["salud"] if antes is None else antes
    despues = p.j.salud if despues is None else despues
    if despues < antes:
        golpe["consumido"] = True
        impacto(p, golpe["vehiculo"], p.j, antes, golpe["autor"])


def detener(p, v, neutralizar=True):
    d = getattr(v, "delitos_vehiculo", None)
    if not isinstance(d, dict):
        return
    if neutralizar:
        d["neutralizado"] = True
        d.setdefault("original", {"ia": v.ia, "vel_obj": v.vel_obj,
                                  "ocupado": v.ocupado, "hostil": v.hostil})
    if d.get("activo"):
        original = d.get("original", {})
        if v.ia == "delincuente":
            v.ia = "aparcado" if neutralizar else original.get("ia", "aparcado")
            v.vel_obj = original.get("vel_obj", 11.)
            v.ocupado = original.get("ocupado", False)
            v.hostil = original.get("hostil", False)
            v.vel = 0.
            if v.canal:
                v.canal.parar()
                v.canal = None
        d["activo"] = False
    v.__dict__.pop("_vd_objetivo", None)
    if neutralizar:
        v.ia, v.vel, v.vel_obj = "aparcado", 0., 0.
        if v.canal:
            v.canal.parar()
            v.canal = None


def _blanco(p, v, q):
    if q is v or getattr(q, "muerto", True) or protegido(p, v, q):
        return False
    if isinstance(q, Vehiculo):
        return (RV.actor(p, q) and not _propio(p, q) and not q.modelo.get("vuela")
                and not q.modelo.get("ferroviario") and (p.es_patrulla(q) or q.hostil)
                and q.modelo.get("id") not in ("ambulancia", "bomberos", "grua"))
    from . import necesidades_npc as N
    return (isinstance(q, Persona) and q in p.personas and not N.oculto(p, q)
            and q.tipo not in ("aliado", "perro", "familiar")
            and not getattr(q, "inofensivo", False) and not getattr(q, "deportivo", False)
            and not any(getattr(q, k, None) is not None for k in ("po_id", "pe_id", "id_red"))
            and (q.tipo == "policia" or q.tipo in ("enemigo", "banda") and q.hostil
                 or getattr(q, "agresor", False) or getattr(q, "tr_atacante", False)))


def _buscar(p, v):
    personas, vehiculos = p.personas, p.vehiculos
    n = len(personas) + len(vehiculos)
    if not n:
        return None
    inicio = getattr(v, "_vd_cursor", 0) % n
    mejor, distancia = None, RADIO
    for k in range(min(BUSQUEDA_BLANCOS, n)):
        i = (inicio + k) % n
        q = personas[i] if i < len(personas) else vehiculos[i-len(personas)]
        if _blanco(p, v, q):
            d = math.dist(A.posicion(p, v), A.posicion(p, q))
            if d < distancia and abs(A.posicion(p, v)[2]-A.posicion(p, q)[2]) <= 2.5:
                mejor, distancia = q, d
    v._vd_cursor = (inicio + BUSQUEDA_BLANCOS) % n
    return mejor


def preparar(p, dt):
    actuales = getattr(p, "_vd_activos", [])
    vivos = []
    for v in actuales:
        if not (getattr(v, "delitos_vehiculo", {}) or {}).get("activo"):
            continue
        if dt <= 0 or not activo(p) or not elegible(p, v) or v.ardiendo >= 0:
            if dt > 0:
                detener(p, v, neutralizar=False)
            continue
        q = getattr(v, "_vd_objetivo", None)
        if not _blanco(p, v, q) or math.dist(A.posicion(p, v), A.posicion(p, q)) > RADIO:
            q = _buscar(p, v)
            v._vd_objetivo = q
        if q is None:
            detener(p, v, neutralizar=False)
        else:
            vivos.append(v)
    if dt <= 0:
        return
    p._vd_activos = vivos
    from . import vehiculos_delincuentes_policia as P
    if local(p):
        P.paso(p, dt)
    if not activo(p):
        return
    total = len(p.vehiculos)
    inicio = getattr(p, "_vd_cursor", 0) % max(1, total)
    for k in range(min(BUSQUEDA_VEHICULOS, total)):
        if len(vivos) >= MAX_ACTIVOS:
            break
        v = p.vehiculos[(inicio+k) % total]
        if v in vivos or not elegible(p, v) or v.ardiendo >= 0:
            continue
        if v.ia not in (None, "aparcado") or abs(v.vel) > .1:
            continue
        if v.ocupado and conductor(p, v) is None:
            continue  # el número anónimo de ocupantes no inventa un conductor
        q = _buscar(p, v)
        if q is None:
            continue
        d = identidad(p, v)
        if d.get("neutralizado"):
            continue
        d.update(activo=True, original={"ia": v.ia, "vel_obj": v.vel_obj,
                                       "ocupado": v.ocupado, "hostil": v.hostil})
        v.ia, v._vd_objetivo = "delincuente", q
        vivos.append(v)
    p._vd_cursor = (inicio + BUSQUEDA_VEHICULOS) % max(1, total)


def seguir(p, v, objetivo, dt, distancia_parar=18):
    """Par de mando nativo; la patrulla no se mueve dos veces en un fotograma."""
    if dt <= 0 or not local(p) or getattr(objetivo, "muerto", True):
        return None
    tx, ty, tz = A.posicion(p, objetivo)
    if abs(A.posicion(p, v)[2]-tz) > 2.5:
        return None
    d = math.hypot(tx-v.x, ty-v.y)
    velocidad = 0. if d <= distancia_parar else min(v.modelo["vel_max"] * .65, 18.)
    def decidir(o, i, j):
        opciones = p._validas(o, i, j)
        return min(opciones, key=lambda rumbo: abs((i+M.DIRS[rumbo][0])*M.B-tx) + abs((j+M.DIRS[rumbo][1])*M.B-ty))
    return velocidad, decidir


def conducir(p, v, dt):
    d = getattr(v, "delitos_vehiculo", None)
    if not isinstance(d, dict) or not d.get("activo"):
        return False
    if not activo(p) or not elegible(p, v):
        detener(p, v, neutralizar=False)
        return False
    if dt <= 0:
        return True
    q = getattr(v, "_vd_objetivo", None)
    if not _blanco(p, v, q) or RV.npc_motor(p, v, dt):
        v.vel = 0.
        return True
    from . import equipo_especial as E, realismo_npc as RN, trucos_obstaculos as O
    if E.electronica(p, v):
        v.vel = 0.
        return True
    x, y, z = A.posicion(p, v)
    # RV.antes precede a esta activación; anota sólo el primer paso recién activado.
    if RV.activo(p) and hasattr(p, "_rv_antes"):
        p._rv_antes.setdefault(id(v), (v, x, y, z))
    tx, ty, _ = A.posicion(p, q)
    mando = seguir(p, v, q, dt, distancia_parar=0)
    velocidad, decidir = mando if mando is not None else (0., p._decidir_trafico)
    if not v.modelo.get("barco") and p._obstaculo(v, ignorar=q):
        velocidad = 0.
    velocidad *= p.factor_averia_velocidad(v)
    v.vel += max(-v.modelo["freno"]*p.factor_averia_frenos(v)*dt,
                 min(v.modelo["acel"]*dt, velocidad-v.vel))
    antes = v.dir, v.rumbo
    if v.modelo.get("barco"):
        giro = M.norm180(M.rumbo_a(tx-x, ty-y)-v.rumbo)
        v.rumbo = (v.rumbo + max(-30*dt, min(30*dt, giro))) % 360
        r = math.radians(v.rumbo)
        nx, ny = x+math.sin(r)*v.vel*dt, y+math.cos(r)*v.vel*dt
        if p.mundo.tipo == "mar" and p.mundo.transitable(nx, ny):
            v.x, v.y = nx, ny
        else:
            v.vel = 0.
    elif v.vel > .05:
        p._mover_via(v, dt, 0., decidir)
    if O.vehiculo(p, v, (x, y)):
        v.dir, v.rumbo = antes
    RN.trayecto(p, v, x, y, dt)
    if isinstance(q, Vehiculo) and not q.muerto and not protegido(p, v, q):
        dx, dy = v.x-x, v.y-y
        largo2 = dx*dx+dy*dy
        u = max(0., min(1., ((q.x-x)*dx+(q.y-y)*dy)/largo2)) if largo2 else 0.
        if (v.vel > 3 and math.dist((x+u*dx, y+u*dy, z), A.posicion(p, q)) < 3.4
                and p.t >= getattr(v, "_vd_choque", -1)):
            v._vd_choque = p.t + 1.5
            salud = q.salud
            autor = conductor(p, v)
            from . import justicia_npc as JN
            visto = JN.observado(p, autor if isinstance(autor, Persona) else v, q)
            with JN.con_evento(p, evento(p, v), testigo=visto):
                p.danar_vehiculo(q, min(60., abs(v.vel)*2), responsable=False, autor=autor)
                impacto(p, v, q, salud, autor)
                p.danar_vehiculo(v, min(30., abs(v.vel)), responsable=False, autor=autor)
            v.vel *= .5
            p.son("choque_leve", xy=(v.x, v.y))
    if v.dist(*p.pos()) < 100 and not v.muerto:
        p._motor(v, False)
        v.canal.mover(v.x, v.y)
        v.canal.tono(v.modelo["tono"]*(.6+1.3*abs(v.vel)/v.modelo["vel_max"]))
    elif v.canal:
        v.canal.parar()
        v.canal = None
    return True
