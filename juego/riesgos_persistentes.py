"""Adaptadores de daño, testigos y guardado de minas e incendios locales.

El autor físico de un daño no depende de quién vio colocar la mina. Una causa
sin testigo conserva botín, crecimiento y sucesión, sin inventar una denuncia.
"""
import copy
import math
import uuid

from .i18n import tr


def altitude(p, v=None):
    from .trucos_armas import posicion
    return posicion(p, p.j if v is None else v)[2]


def con_causa(p, culpable, funcion, *args, **kw):
    anterior = getattr(p, "_riesgo_sin_testigo", False)
    p._riesgo_sin_testigo = anterior or culpable is False
    try:
        return funcion(*args, **kw)
    finally:
        p._riesgo_sin_testigo = anterior


def jugador(owner):
    return owner == "player" or isinstance(owner, dict) and owner.get("jugador") is True


def fuente(p, owner, proteccion=None):
    from .trucos_armas import alcance_impacto
    from . import justicia_npc
    from .equipo_especial import fuente_id
    from .guerras_persistentes import causa as causa_letal
    if isinstance(owner, dict):
        return {"jugador": owner.get("jugador") is True,
                "autor": owner.get("autor") if isinstance(owner.get("autor"), str) else None,
                "proteger": owner.get("proteger") is True, "causa": causa_letal(p, owner.get("causa")),
                "alcance": owner.get("jugador") is True and owner.get("alcance") is True,
                "jn_evento": owner.get("jn_evento") if isinstance(owner.get("jn_evento"), str) and len(owner["jn_evento"]) <= 160 else None}
    causa = proteccion or getattr(p, "_tr_contacto_explosion", None)
    return {"jugador": owner == "player", "autor": owner if isinstance(owner, str) and owner != "player" else fuente_id(owner),
            "proteger": bool(causa and causa.get("proteger_jugador")), "causa": causa_letal(p, owner),
            "alcance": alcance_impacto(p, jugador=owner == "player"),
            "jn_evento": (justicia_npc.evento_actual(p) or "incendio:" + uuid.uuid4().hex) if owner is not None else None}


def autor(p, owner):
    from .equipo_especial import resolver_fuente
    return resolver_fuente(p, owner.get("autor") if isinstance(owner, dict) else owner)


def con_fuente(p, owner, culpable, funcion, *args, **kw):
    from .trucos_armas import con_area
    from . import justicia_npc
    from .trucos_contacto import _tripulacion
    anterior = getattr(p, "_tr_contacto_explosion", None)
    if isinstance(owner, dict) and owner.get("proteger"):
        vehiculo = p.j.veh if p.truco_veh_intacto(p.j.veh) else None
        p._tr_contacto_explosion = {"vehiculo": vehiculo, "tripulacion": _tripulacion(p, vehiculo) if vehiculo else (),
                                    "proteger_jugador": True, "origen": (*p.pos(), altitude(p)), "solo_identidades": True}
    try:
        alcance = owner.get("alcance", False) if isinstance(owner, dict) else None
        evento = owner.get("jn_evento") if isinstance(owner, dict) else None
        testigo = False if culpable is False else justicia_npc.testigo_actual(p)
        with justicia_npc.con_evento(p, evento or justicia_npc.evento_actual(p), testigo=testigo):
            return con_area(p, jugador(owner), alcance, con_causa, p, culpable, funcion, *args, **kw)
    finally:
        p._tr_contacto_explosion = anterior


def npc_threat(p, q):
    from . import necesidades_npc, trucos_robo
    if q.muerto or necesidades_npc.oculto(p, q) or q.tipo in ("aliado", "perro"):
        return False
    return trucos_robo.atacante(p, q) or (q.hostil and q.tipo in ("enemigo", "banda"))


def vehicle_threat(p, v):
    from . import air_services
    if air_services.role(v) in ("heli_noticias", "heli_medico"):
        return False
    return (not v.muerto and v is not p.j.veh and
            (getattr(v, "agresor", False) or getattr(v, "tr_atacante", False)
             or p.es_patrulla(v) and p.j.estrellas > 0
             or any(npc_threat(p, q) for q in getattr(v, "pasajeros", ()))))


def mine_observed(p, x, y, alt=None):
    from . import equipo_especial as E, necesidades_npc
    from .trucos_armas import posicion
    player = posicion(p)
    target = (x, y, player[2] if alt is None else alt)

    def clear(a, b):
        d = math.dist(a[:2], b[:2])
        steps = max(1, math.ceil(d / .5))
        return all(p.mundo.superficie(a[0] + (b[0]-a[0])*i/steps,
                                      a[1] + (b[1]-a[1])*i/steps) not in ("pared", "fuera")
                   for i in range(steps+1))

    for q in list(p.personas) + list(p.vehiculos):
        if q is p.j.veh or q.muerto or getattr(q, "inofensivo", False) or getattr(q, "deportivo", False):
            continue
        vehicle = hasattr(q, "modelo")
        if vehicle:
            if not p.es_patrulla(q) or not (q.ocupado or getattr(q, "pasajeros", ())):
                continue
        elif q.tipo in ("perro", "perro_policia") or necesidades_npc.oculto(p, q):
            continue
        limit = 80 if vehicle or q.tipo == "policia" else 35
        a = posicion(p, q)
        if (max(math.dist(a, player), math.dist(a, target)) <= limit
                and E.observa(p, q, p.j) and clear(a, player) and clear(a, target)):
            return True
    return False


def record(p, ident, es, en, key=None):
    if not p.truco("noticias_mundo"):
        return
    d = p.tru()
    seen = d.setdefault("riesgos_noticias", [])
    if key and key in seen:
        return
    if key:
        seen.append(key)
        del seen[:-100]
    rows = d.setdefault("noticias", [])
    rows.append({"dia": p.dia, "texto": tr(es)})
    from .trucos import AJ
    del rows[:-max(1, AJ.entero("noticias_max"))]


def explosion_mina(p, punto, culpable, defensa=False, crossed=None, alcance=None, carrier=None):
    from . import incendios_persistentes as F, defensa_propia, trucos_robo
    from .trucos_armas import posicion, distancia_area, altura_libre, con_area
    from .trucos import AJ
    radio, dano = AJ("mina_explosion"), AJ("mina_dano")
    dano += p.truco_bonus()[0]
    x, y, z = punto
    escena = p.mundo
    carrier_ardiendo = carrier is not None and (carrier.ardiendo >= 0 or carrier.salud <= 0)
    p.son("explosion", xy=(x, y), ref=30, maxd=400)

    def estallar():
        if not defensa:
            p.delito(3, tr("uso de explosivos"))
        for q in list(p.personas):
            if q.muerto or p._va_contigo(q) or (q.tipo in ("aliado", "perro") and not p.cfg["fuego_amigo"]):
                continue
            d = 0. if q is crossed else distancia_area(p, posicion(p, q), punto, jugador=True, alcance=alcance)
            if d < radio:
                p.danar_persona(q, dano * (1 - .6*d/radio), crecimiento_aplicado=True)
        for v in list(p.vehiculos):
            d = 0. if v is crossed else distancia_area(p, posicion(p, v), punto, jugador=True, alcance=alcance)
            if not v.muerto and d < radio + 2:
                before, burning = v.salud, v.ardiendo >= 0
                p.danar_vehiculo(v, dano * 1.3 * (1 - .5*d/(radio+2)),
                                arma_jugador=True, crecimiento_aplicado=True)
                if not burning and before > 0 and v.salud <= 0:
                    v._world_fire_owner, v._world_fire_blame = "player", culpable
                F.burn_vehicle(p, v, owner="player", culpable=culpable)
        # Una bomba adherida ya ha esperado su fusible. La explosión física
        # termina aquí, sin añadir el segundo fusible del daño convencional.
        if carrier is not None and carrier in p.vehiculos and not carrier.muerto and not p.truco_veh_intacto(carrier):
            if not carrier_ardiendo:
                causa = fuente(p, "player")
                carrier._rn_causa_jugador, carrier._rn_autor = True, None
                carrier._world_fire_owner, carrier._world_fire_blame = causa, culpable
                carrier._tr_alcance_area, carrier._gp_causa = causa["alcance"], causa["causa"]
            if (getattr(p, "heli", None) or {}).get("veh") is carrier:
                # El controlador nativo debe pasar a «cae» antes de retirar
                # su helicóptero; una explosión genérica dejaría ese control vivo.
                p.danar_vehiculo(carrier, max(10000., carrier.salud + carrier.salud_max),
                                responsable=True, crecimiento_aplicado=True)
                if not carrier_ardiendo:
                    carrier._world_fire_owner, carrier._world_fire_blame = causa, culpable
            else:
                p.explotar(carrier)
            if p.transicion or p.mundo is not escena:
                return                         # no aplicar el resto de la bomba en el hospital de la reaparición
        d = distancia_area(p, posicion(p), punto, jugador=True, alcance=alcance)
        if not p.j.veh and d < radio:
            p.danar_jugador(dano * .5 * (1-d/radio), (x, y), causa={"tipo": "otro"})
        if z <= F.FLAME_HEIGHT or altura_libre(p, jugador=True, alcance=alcance):
            from .trucos_mundo import prender
            prender(p, x, y, tr("el fuego de una mina"))
    con_area(p, True, alcance, con_causa, p, culpable, estallar)
    record(p, "mina", "Ha explotado una mina incendiaria en la localidad.", "")


def guardar_vehiculo(v, d):
    """La identidad viaja con la ficha real, nunca con el modelo ni su id temporal."""
    source = v if isinstance(v, dict) else vars(v)
    token = source.get("player_mine_carrier", source.get("_player_mine_carrier"))
    from .minas_persistentes import _stored_token
    token = _stored_token({"player_mine_carrier": token})
    if token:
        d["player_mine_carrier"] = token
    for saved, attr in (("world_fire", "_world_fire_attached"),):
        row = source.get(saved, source.get(attr))
        if isinstance(row, dict):
            d[saved] = copy.deepcopy(row)
    if not isinstance(v, dict) and v.ardiendo >= 0 and v.salud <= 0:
        owner = getattr(v, "_world_fire_owner", "player" if getattr(v, "_rn_causa_jugador", None) is not False else getattr(v, "_rn_autor", None))
        if not isinstance(owner, (dict, str, type(None))):
            from .equipo_especial import fuente_id
            owner = fuente_id(owner)
        d["world_burn"] = {"remaining": v.ardiendo, "owner": owner,
                           "culpable": getattr(v, "_world_fire_blame", True), "causa": getattr(v, "_gp_causa", None),
                           "alcance": getattr(v, "_tr_alcance_area", False) is True}
    elif isinstance(source.get("world_burn"), dict):
        d["world_burn"] = copy.deepcopy(source["world_burn"])
    return d


def cargar_vehiculo(v, d):
    from .minas_persistentes import _stored_token
    token = _stored_token(d)
    if token:
        v._player_mine_carrier = token
    else:
        v.__dict__.pop("_player_mine_carrier", None)
    # Validated by the fire loader when the real map exists; reused carriers do
    # not retain equipment or fire from a previous incarnation.
    v.__dict__.pop("_world_fire_attached", None)
    v.__dict__.pop("_world_fire_blame", None)
    v.__dict__.pop("_world_fire_owner", None)
    v.__dict__.pop("_world_fire_exploded", None)
    v.__dict__.pop("_tr_alcance_area", None)
    v._riesgos_por_cargar = {k: copy.deepcopy(d[k]) for k in ("world_fire", "world_burn", "player_mine_carrier") if k in d}


def sincronizar(p):
    from . import incendios_persistentes as F
    for v in p.vehiculos:
        row = v.__dict__.pop("_riesgos_por_cargar", None)
        if row is not None:
            F.restore_vehicle(p, v, row)
            if p.truco_veh_intacto(v):
                from . import realismo_vehiculos
                realismo_vehiculos.al_subir(p, v)


def guardar(p):
    from . import minas_persistentes as M, incendios_persistentes as F
    sincronizar(p)
    M.guardar(p)
    F.guardar(p)


def cargar(p):
    from . import minas_persistentes as M, incendios_persistentes as F
    sincronizar(p)
    M.cargar(p)
    F.cargar(p)


def cargar_estado(p):
    """Carga lógica reutilizable antes de materializar los vehículos guardados."""
    from . import minas_persistentes as M, incendios_persistentes as F
    F.stop_audio(p)
    p._player_mine_carriers = {}
    p._player_mine_repositioned = set()
    M.load(p, (getattr(p.j, "trucos", None) or {}).get("minas_estado", {}))
    F.cargar(p)


def antes(p):
    from . import minas_persistentes as M
    sincronizar(p)
    M.begin(p)


def mapa(p, ident):
    """Incluye únicamente recintos de edificios reales al recuperar un guardado."""
    if ident in p.mapas:
        return p.mapas[ident]
    from .combate_interiores import Recinto, _clave, es_edificio
    for m in p.mapas.values():
        for l in m.lugares.values():
            if es_edificio(l) and _clave(l) == ident:
                return Recinto(m, l)
    return None


def herramienta(p, a, extintor=False):
    from . import incendios_persistentes as F, trucos_armas as A, trucos_mundo as T
    from .trucos import AJ
    if extintor:
        m = p.j.armas[a["id"]]
        if m["cargador"] <= 0:
            p.decir(tr("El extintor está vacío. En una armería venden otro."), True)
            p.j.t_ataque = .4
            return
        m["cargador"] -= 1
    elif not T._gastar(p, a, tr("El lanzallamas está vacío. Pulsa R para recargar.")):
        return
    p.j.t_ataque = a.get("cadencia", .6)
    p.son("extintor" if extintor else "lanzallamas", vol=.8)
    x, y, z = A.posicion(p)
    rango = AJ("extintor_metros" if extintor else "llama_metros")
    target = p.objetivo
    if not A.valido(p, target) or not (A.fijado(p, target) or A.distancia(p, target) <= rango):
        target = None
    tx, ty, tz = A.posicion(p, target) if target is not None else (*T._frente(p, rango*.7), z)
    if extintor:
        count = 0
        if tz <= F.FLAME_HEIGHT or A.altura_libre(p, jugador=True):
            count += F.extinguish(p, tx, ty, radius=rango, power=AJ("extintor_fuerza"))
            for f in list(getattr(p, "vc_fuegos", [])):
                if A.distancia_area(p, (f["x"], f["y"], 0.), (tx, ty, tz), jugador=True) <= rango:
                    f["fuerza"] -= AJ("extintor_fuerza")
                    if f["fuerza"] <= 0 or f.get("persistente") and not F.proxy_viva(p, f):
                        p.vc_apagar(f, por_ti=True)
                    count += 1
        for v in p.vehiculos:
            if A.distancia_area(p, A.posicion(p, v), (tx, ty, tz), jugador=True) <= rango:
                count += F.extinguish_vehicle(p, v, AJ("extintor_fuerza"))
        if not count:
            p.decir(tr("No hay nada ardiendo a tu alcance."))
        return
    from . import defensa_propia
    p._ruido_disparo(x, y, defensa=defensa_propia.iniciar(p, target))
    dano = AJ("llama_dano")
    for q in list(p.personas):
        if q.muerto or q.tipo in ("aliado", "perro") or p._va_contigo(q):
            continue
        if A.distancia_area(p, A.posicion(p, q), (tx, ty, tz), jugador=True) < 2.5:
            p.danar_persona(q, dano)
    for v in list(p.vehiculos):
        if v is p.j.veh or v.muerto:
            continue
        if A.distancia_area(p, A.posicion(p, v), (tx, ty, tz), jugador=True) < 3.:
            p.danar_vehiculo(v, dano*2, arma_jugador=True)
            F.burn_vehicle(p, v, damage=dano, owner="player")
    if tz <= F.FLAME_HEIGHT or A.altura_libre(p, jugador=True):
        T.prender(p, tx, ty, tr("las llamas del lanzallamas"))


# Claves literales para la extracción nativa de traducciones.
from .i18n import tr
_TEXTOS = (
    tr('Ha explotado una mina incendiaria en la localidad.'),
)
