"""Takeoff and voluntary ballistic drops, using the existing combat consequences.

Flight capability belongs to the vehicle model; actual altitude belongs to the
physical vehicle. No model, option, or damage immunity is changed for a drop.
"""
import math
import uuid

from .i18n import tr
from . import agua_libre
from . import necesidades_npc
from . import trucos_armas, trucos_contacto
from . import vuelo_actor_estado as VE

GRAVEDAD = 9.81
FASE = "caida_libre"
ATERRIZAJE = "aterrizar_donde_sea"


def _finito(valor):
    try:
        return type(valor) in (int, float) and math.isfinite(valor)
    except OverflowError:
        return False


def puede_aterrizar_aqui(p, v):
    """The saved cheat permits an occupied landing on land, never flotation."""
    return (v is p.j.veh and v in p.vehiculos and not v.muerto
            and p.truco(ATERRIZAJE) and 0 <= v.x <= p.mundo.ancho and 0 <= v.y <= p.mundo.alto
            and p.mundo.superficie(v.x, v.y) not in ("agua", "fuera"))


def aterrizado_aqui(p, v):
    """Keep an accepted vertical landing still until explicit takeoff or exit."""
    return bool(v is not None and v is p.j.veh and not v.muerto
                and getattr(v, "_vl_aterrizar_aqui", False)
                and getattr(v, "fase", None) in ("aterrizando", "tierra"))


def _estado_guardable(p, v):
    from .defensa_propia import local
    return (local(p) and v is not None and v in p.vehiculos and not v.muerto
            and v.salud > 0 and p.j.salud > 0 and not v.tag
            and (v.modelo.get("vuela") or aterrizado_aqui(p, v) and v.fase == "tierra" and v.alt == 0)
            and getattr(v, "fase", None) in ("tierra", "despegue", "vuelo", "aterrizando", "sin_motor", FASE)
            and _finito(getattr(v, "alt", None))
            and (v.alt > 0 or v.alt == 0 and (v.fase == "despegue" or aterrizado_aqui(p, v))))


def guardar(p, d):
    """Bind the occupied flight to its saved actor, vehicle and exact world point."""
    v, ficha, jugador = p.j.veh, d.get("veh"), d.get("jugador")
    if not _estado_guardable(p, v) or not isinstance(ficha, dict) or not isinstance(jugador, dict):
        return
    if (ficha.get("modelo") != v.modelo.get("id") or jugador.get("mapa") != p.mundo.id
            or jugador.get("x") != v.x or jugador.get("y") != v.y):
        return
    numeros = dict(x=v.x, y=v.y, alt=v.alt, vel=v.vel, rumbo=v.rumbo,
                   caida=getattr(v, "_vl_vel_caida", 0.0))
    if not all(_finito(n) for n in numeros.values()):
        return
    ident = getattr(v, "_rv_id", None)
    if not isinstance(ident, str) or not ident:
        ident = v._rv_id = uuid.uuid4().hex
    ficha.setdefault("realismo_vehiculo", {})["_rv_id"] = ident
    d["vuelo_ocupado"] = dict(numeros, v=1, id=ident, modelo=v.modelo["id"], mapa=p.mundo.id,
                              momento=d.get("momento"), fase=v.fase,
                              convertido=bool(v.modelo.get("vuela") and getattr(v, "_truco_modelo", None) is not None),
                              directo=bool(getattr(v, "_vl_despegue_directo", False)),
                              bajar=bool(getattr(v, "bajar_al_tocar", False)),
                              forzoso=bool(getattr(v, "forzoso", False)),
                              aqui=aterrizado_aqui(p, v))


def cargar(p, d):
    """Restore only after native boarding and water restoration have completed."""
    from .defensa_propia import local
    v, e, ficha, jugador = p.j.veh, d.get("vuelo_ocupado"), d.get("veh"), d.get("jugador")
    if (not local(p) or v is None or v not in p.vehiculos or v.muerto or v.salud <= 0
            or p.j.salud <= 0 or v.tag or not all(isinstance(x, dict) for x in (e, ficha, jugador))):
        return False
    identidad = ficha.get("realismo_vehiculo")
    ident = e.get("id")
    if (type(e.get("v")) is not int or e["v"] != 1 or not isinstance(ident, str) or not ident
            or not isinstance(identidad, dict) or identidad.get("_rv_id") != ident
            or getattr(v, "_rv_id", None) != ident
            or e.get("modelo") != ficha.get("modelo") or e.get("modelo") != v.modelo.get("id")
            or e.get("mapa") != p.mundo.id or jugador.get("mapa") != p.mundo.id
            or not _finito(e.get("momento")) or e["momento"] != d.get("momento")):
        return False
    if (not all(_finito(e.get(k)) for k in ("x", "y", "alt", "vel", "rumbo", "caida"))
            or not all(_finito(jugador.get(k)) for k in ("x", "y"))
            or not all(type(e.get(k)) is bool for k in ("convertido", "directo", "bajar", "forzoso"))
            or type(e.get("aqui", False)) is not bool):
        return False
    aqui = e.get("aqui", False)
    if (e["x"] != jugador["x"] or e["y"] != jugador["y"]
            or not 0 <= e["x"] <= p.mundo.ancho or not 0 <= e["y"] <= p.mundo.alto
            or not 0 <= e["alt"] <= 100000 or abs(e["vel"]) > 10000
            or not 0 <= e["caida"] <= 10000 or not 0 <= e["rumbo"] < 360
            or e.get("fase") not in ("tierra", "despegue", "vuelo", "aterrizando", "sin_motor", FASE)
            or e["alt"] == 0 and e["fase"] != "despegue" and not (aqui and e["fase"] == "tierra")
            or e["fase"] == "tierra" and (not aqui or e["alt"] != 0)
            or aqui and (e["fase"] not in ("aterrizando", "tierra") or e["bajar"] or e["forzoso"]
                        or p.mundo.superficie(e["x"], e["y"]) in ("agua", "fuera"))):
        return False
    original = p.modelos.get(e["modelo"])
    if (original is None or e["convertido"] and original.get("vuela")
            or not e["convertido"] and not original.get("vuela") and not (aqui and e["fase"] == "tierra")):
        return False
    if e["convertido"]:
        from . import trucos_mundo
        if not p.truco("volar_con_cualquiera"):
            # A disabled conversion may already be completing its descent.
            # Recreate that same local physical vehicle, without enabling the
            # saved option or admitting a new powered takeoff.
            if aqui and e["fase"] == "tierra":
                pass  # only restore a grounded native vehicle, never grant disabled flight
            elif e["fase"] not in ("aterrizando", "sin_motor", FASE):
                return False
            else:
                v._truco_modelo = v.modelo
                v.modelo = dict(v.modelo, vuela=True)
                p.tr_volador = v
        else:
            trucos_mundo.volar_sincronizar(p)
    if not v.modelo.get("vuela") and not (aqui and e["fase"] == "tierra"):
        return False
    p.vuelo_prep(v)
    agua_libre.al_despegar(p, v)
    p.j.x = v.x = float(e["x"])
    p.j.y = v.y = float(e["y"])
    v.alt, v.fase, v.vel, v.rumbo = float(e["alt"]), e["fase"], float(e["vel"]), float(e["rumbo"])
    v._vl_vel_caida, v._vl_despegue_directo = float(e["caida"]), e["directo"]
    v._vl_tocados = set()  # live contacts cannot retain object references across a reload
    v.bajar_al_tocar, v.forzoso = e["bajar"], e["forzoso"]
    v._vl_aterrizar_aqui = aqui
    p.preparar_conduccion()
    return True


def motor_disponible(p, v, avisar=False):
    """The same occupied vehicle must have an engine, fuel and usable machinery."""
    motivo = None
    if v.muerto or v.salud <= 0 or v.ardiendo >= 0:
        motivo = tr("El aparato está destruido o ardiendo: no puede despegar.")
    elif getattr(v, "motor_apagado", False) or getattr(v, "arranque_hasta", None) is not None:
        motivo = tr("El motor está apagado o todavía está arrancando: no puedes despegar.")
    elif p._con_averias(v) and getattr(v, "rv_averiado", False) and not p.truco_veh_intacto(v):
        motivo = tr("El motor está averiado: repara el vehículo antes de despegar.")
    elif not p.truco_sin_gasto(v):
        if p.cfg["vuelo_combustible"] and getattr(v, "queroseno", 100.0) <= 0:
            motivo = tr("El motor no arranca: no queda combustible.")
        # A converted car cannot evade its empty real tank just by gaining wings.
        original = getattr(v, "_truco_modelo", None)
        if original is not None and p.combustible_activo():
            from .combustible import deposito
            if deposito(original) > 0 and getattr(v, "litros", None) is not None and v.litros <= 0:
                motivo = tr("El motor no arranca: no queda combustible.")
    if motivo and avisar and p.t - getattr(v, "_vl_aviso_motor", -99.0) > 1:
        v._vl_aviso_motor = p.t
        p.son("motor_seco", cat="interfaz")
        p.decir(motivo, True)
    return motivo is None


def despegar(p, v, *, actor=None):
    """D starts powered lift immediately; altitude changes in the next real frame."""
    if not VE.pertenece(p, v, actor) or not v.modelo.get("vuela"):
        return False
    p.vuelo_prep(v)
    if v.fase not in ("tierra", "despegue"):
        return False
    if not motor_disponible(p, v, avisar=True):
        return True
    if v.fase == "despegue" and getattr(v, "_vl_despegue_directo", False):
        return True
    agua_libre.al_despegar(p, v)
    VE.anclar(p, actor)
    v.fase = "despegue"
    v.alt = max(0.0, float(getattr(v, "alt", 0.0)))
    v._vl_despegue_directo = True
    v._vl_aterrizar_aqui = False
    v.bajar_al_tocar = False
    p.decir(tr("Despegas con D. El vehículo sigue en tierra hasta que gana altura."), True)
    p._tono_alt(10)
    return True


def soltar(p, v, *, actor=None):
    """Start the fall. A new F press by the player can then leave the seat."""
    if not VE.pertenece(p, v, actor) or float(getattr(v, "alt", 0.0)) <= 0:
        return False
    if v.fase == FASE:
        p.decir(tr("Ya estás en caída libre."), True)
        return True
    from .defensa_propia import local
    if not local(p):
        p.decir(tr("La caída libre de vehículos solo está disponible en una partida local."), True)
        return True
    v.fase = FASE
    v._vl_aterrizar_aqui = False
    v._vl_vel_caida = 0.0
    v._vl_tocados = set()
    v.bajar_al_tocar = False
    p.decir(tr("Caída libre. Pulsa F otra vez para saltar del vehículo.") if actor is None else
            tr("Caída libre. El vehículo conserva su movimiento hasta el impacto."), True)
    return True


def _cruce(a, b, centro, radio):
    """First sphere intersection along a physical segment, including a long frame."""
    d = tuple(y - x for x, y in zip(a, b))
    q = tuple(x - y for x, y in zip(a, centro))
    aa = sum(x * x for x in d)
    cc = sum(x * x for x in q) - radio * radio
    if cc <= 0:
        return 0.0
    if aa <= 1e-12:
        return None
    bb = 2 * sum(x * y for x, y in zip(q, d))
    disc = bb * bb - 4 * aa * cc
    if disc < 0:
        return None
    t = (-bb - math.sqrt(disc)) / (2 * aa)
    return t if 0 <= t <= 1 else None


def _contactos(p, v, a, b):
    from .trucos_armas import posicion
    tripulantes = tuple(getattr(v, "pasajeros", ()))
    filas = []
    for o in p.vehiculos:
        if o is v or o.muerto or o in v._vl_tocados or getattr(o, "remolcado_por", None) is v:
            continue
        t = _cruce(a, b, posicion(p, o), 3.4)
        if t is not None:
            filas.append((t, o, True))
    for q in p.personas:
        if (q.muerto or q in v._vl_tocados or q in tripulantes or p._va_contigo(q)
                or necesidades_npc.oculto(p, q)
                or any(q in getattr(o, "pasajeros", ()) for o in p.vehiculos if not o.muerto)):
            continue
        t = _cruce(a, b, posicion(p, q), 2.0)
        if t is not None:
            filas.append((t, q, False))
    return sorted(filas, key=lambda f: f[0])


def _destruir(p, v, *, actor=None):
    """The native explosion owns insurance, passengers, mission, crime and fire."""
    if v.muerto:
        return
    v._vl_siniestro = True
    v._vl_impacto = (v.x, v.y, float(getattr(v, "alt", 0.0)))
    v._rn_causa_jugador = actor is None
    v._rn_autor = actor
    # A physical collision is local even when the weapon range cheat is enabled.
    v._tr_alcance_area = False
    p.explotar(v)
    if actor is not None:
        p.sis.vuelos_npc.terminar(v)


def _golpear(p, v, o, vehiculo, velocidad, *, actor=None):
    protegido = p.truco_veh_intacto(v)
    previo = getattr(p, "_tr_contacto_explosion", None)
    if protegido:
        p._tr_contacto_explosion = {
            "vehiculo": v, "tripulacion": trucos_contacto._tripulacion(p, v),
            "origen": (v.x, v.y, v.alt), "proteger_jugador": False,
            "solo_identidades": True,
        }
    try:
        if vehiculo:
            trucos_armas.con_area(p, actor is None, False, p.danar_vehiculo, o,
                                  max(10.0, velocidad * 12.0), responsable=actor is None, autor=actor)
            o._tr_alcance_area = False
            if o.salud <= 0 and not o.muerto:
                _destruir(p, o, actor=actor)
        else:
            # Apply the ordinary hit/loot/self-defence/witness path to this actor.
            if actor is None:
                trucos_armas.con_area(p, True, False, p.danar_persona, o,
                                      max(5.0, velocidad * 8.0), atropello=True)
            else:
                p.herir_por_otro(o, max(5.0, velocidad * 8.0), actor)
    finally:
        p._tr_contacto_explosion = previo
    if not protegido and not v.muerto:
        _destruir(p, v, actor=actor)


def _suelo(p, v, *, actor=None):
    v.alt, v.fase, v.vel = 0.0, "tierra", 0.0
    v._vl_vel_caida = 0.0
    v._vl_tocados = set()
    if not p.truco_veh_intacto(v):
        _destruir(p, v, actor=actor)
        return
    p.son("choque", xy=(v.x, v.y), vol=1.0)
    p.app.vibrar(1.0, .8, 600)
    p.decir(tr("Impacto. La protección del vehículo que ocupas ha resistido la caída."), True)
    v._toca_forzoso = True
    agua_libre.al_posarse(p, v)
    # A crash is not a successful runway arrival or a commercial flight reward.
    p.vuelo_al_posarse(v, None, actor=actor)


def paso(p, v, dt, *, actor=None):
    """Consume one player frame while falling; collision uses swept 3-D positions."""
    if v.fase != FASE:
        return False
    if not math.isfinite(dt) or dt <= 0:
        return True
    restante = dt
    while restante > 1e-9 and VE.pertenece(p, v, actor) and v.fase == FASE:
        z = max(0.0, float(v.alt))
        w = max(0.0, float(getattr(v, "_vl_vel_caida", 0.0)))
        if z <= 0:
            _suelo(p, v, actor=actor)
            break
        hasta_suelo = (math.sqrt(w * w + 2 * GRAVEDAD * z) - w) / GRAVEDAD
        h = min(restante, .05, hasta_suelo)
        rad = math.radians(v.rumbo)
        a = (v.x, v.y, z)
        b = (max(0.0, min(p.mundo.ancho, v.x + math.sin(rad) * v.vel * h)),
             max(0.0, min(p.mundo.alto, v.y + math.cos(rad) * v.vel * h)),
             max(0.0, z - w * h - .5 * GRAVEDAD * h * h))
        for t, o, vehiculo in _contactos(p, v, a, b):
            if o.muerto or not VE.pertenece(p, v, actor):
                continue
            v.x, v.y, v.alt = tuple(x + (y - x) * t for x, y in zip(a, b))
            VE.sincronizar(v, actor)
            v._vl_tocados.add(o)
            _golpear(p, v, o, vehiculo, math.hypot(v.vel, w + GRAVEDAD * h * t), actor=actor)
        if not VE.pertenece(p, v, actor):
            break
        v.x, v.y, v.alt = b
        VE.sincronizar(v, actor)
        v._vl_vel_caida = w + GRAVEDAD * h
        VE.metros(p, math.hypot(b[0] - a[0], b[1] - a[1]), actor)
        # An occupied engine remains listener-relative; only world sources move.
        if v.canal and v.canal.xy is not None:
            v.canal.mover(v.x, v.y)
        restante -= h
        if h >= hasta_suelo - 1e-9:
            _suelo(p, v, actor=actor)
            break
    return True
