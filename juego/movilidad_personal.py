"""Local, physical on-foot flight; the jetpack is equipment, free flight a cheat.

Partida owns the player and clock. This module never creates a carrier vehicle,
changes a shared model. Equipped hyperdrives land at the exact safe XY;
ordinary descent and freefall use real height. Explicit routes use its clock.
"""
import math

import pygame

from .i18n import tr
from .menus import Opcion
from . import equipo_especial, movimiento_modos as MM
from . import agua_libre
from . import vuelo
from . import hiperimpulso
from . import infancia_pertenencias as IP
from .estado_infancia import activa as infancia_activa

CHEAT = "vuelo_personal"
JETPACK = "jetpack"
PRICE = 150000
REFUEL_PRICE = 1200
MAX_ALT = 300.0
MAX_SALTO = 100000.0  # No limitar a la altura de la mochila una caída desde una aeronave.
CLEARANCE = 12.0
SPEED = 12.0
ASCENT = 6.0
DESCENT = 4.0
FUEL_RATE = .05
FREEFALL = "caida_libre"


def _numero(value, default=0.0, maximum=MAX_ALT):
    try:
        value = float(value) if not isinstance(value, bool) else default
    except (TypeError, ValueError, OverflowError):
        return default
    return min(maximum, max(0.0, value)) if math.isfinite(value) else default


def _nuevo(p):
    return dict(modo="", fase="tierra", alt=0.0, vz=0.0, combustible=0.0,
                mapa=p.mundo.id, x=p.j.x, y=p.j.y)


def iniciar(p):
    _silencio(p)
    p._movilidad_personal = _nuevo(p)
    p._movilidad_jugador = p.j
    MM.detener(p, vuelo_personal=True)


def _estado(p):
    if not isinstance(getattr(p, "_movilidad_personal", None), dict):
        iniciar(p)
    return p._movilidad_personal


def _local(p):
    return (not p.en_servidor and not p.online_activo() and not p.es_anfitrion()
            and getattr(p.app, "enlace", None) is None)


def _interior(p):
    escena = getattr(p, "_combate_interior", None)
    return bool(p.interior or escena and getattr(escena, "_contexto", None) is not None)


def activo(p):
    s = getattr(p, "_movilidad_personal", {})
    return bool(s.get("modo") and getattr(p, "_movilidad_jugador", None) is p.j
                and not p.j.veh and p.j.salud > 0 and not p.caida
                and not _interior(p) and s.get("mapa") == p.mundo.id)


def altura(p):
    if not activo(p):
        return 0.0
    s = p._movilidad_personal
    return _numero(s.get("alt"), maximum=MAX_SALTO if s.get("fase") == FREEFALL else MAX_ALT)


def _silencio(p):
    canal = getattr(p, "_movilidad_canal", None)
    if canal is not None:
        canal.parar()
    p._movilidad_canal = None


def _terminar(p):
    s = _estado(p)
    s.update(modo="", fase="tierra", alt=0.0, vz=0.0, mapa=p.mundo.id, x=p.j.x, y=p.j.y)
    MM.detener(p, vuelo_personal=True)
    _silencio(p)


def silenciar(p):
    """Release only our loop; preserve the flight state while a menu is open."""
    _silencio(p)


def guardar(p):
    s = _estado(p)
    if (getattr(p, "_movilidad_jugador", None) is not p.j or p.j.veh
            or p.j.salud <= 0 or p.caida or _interior(p) or s["mapa"] != p.mundo.id):
        _terminar(p)
    # La misma posición que guarda Partida: el vehículo ocupado manda.
    x, y = p.pos()
    return dict(s, x=x, y=y, mapa=p.mundo.id)


def cargar(p, data, *, original_jugador=None):
    iniciar(p)
    if not isinstance(data, dict):
        return
    s = p._movilidad_personal
    s["combustible"] = _numero(data.get("combustible"), maximum=100.0)
    modo = data.get("modo")
    restaurar_punto = False
    try:
        x, y = float(data.get("x")), float(data.get("y"))
        finito = math.isfinite(x) and math.isfinite(y)
        dentro = finito and 0 <= x <= p.mundo.ancho and 0 <= y <= p.mundo.alto
        mismo_punto = dentro and math.hypot(x - p.j.x, y - p.j.y) < .1
        if isinstance(original_jugador, dict):
            # The native loader moves a walker out of a building footprint.
            # Airborne saves may restore that exact point only when both saved
            # records bind the same finite actor/map coordinates.
            ox, oy = float(original_jugador.get("x")), float(original_jugador.get("y"))
            restaurar_punto = bool(dentro and original_jugador.get("mapa") == p.mundo.id
                                  and math.isfinite(ox) and math.isfinite(oy)
                                  and x == ox and y == oy
                                  and (_numero(data.get("alt")) > 0 or _abierto(p, x, y)))
            mismo_punto = restaurar_punto
    except (TypeError, ValueError, OverflowError):
        mismo_punto = False
    if (infancia_activa(p) or IP.menor(p) or not _local(p) or modo not in ("jetpack", "libre") or data.get("mapa") != p.mundo.id
            or not mismo_punto or p.j.veh or p.j.salud <= 0 or p.caida or _interior(p)):
        return
    if modo == "jetpack" and not p.j.objetos.get(JETPACK, 0) and data.get("fase") != FREEFALL:
        return
    if restaurar_punto:
        p.j.x, p.j.y = x, y
    fase = data.get("fase")
    from .acrobacias import AJP
    s.update(modo=modo, alt=_numero(data.get("alt"), maximum=MAX_SALTO if fase == FREEFALL else MAX_ALT),
             vz=_numero(data.get("vz"), maximum=AJP("terminal")) if fase == FREEFALL else 0.0,
             fase=fase if fase in ("despegue", "vuelo", "aterrizando", FREEFALL) else "aterrizando")
    if s["fase"] != FREEFALL and (modo == "libre" and not p.truco(CHEAT)
                                  or modo == "jetpack" and s["combustible"] <= 0):
        s["fase"] = "aterrizando"
    if s["alt"] <= 0 and s["fase"] != "despegue":
        _terminar(p)


def _aviso(p, texto):
    p.decir(texto, True)
    return False


def requiere_aterrizar(p):
    """Gate actual ground entry, without affecting phone/inventory menus."""
    if not activo(p):
        return False
    _aviso(p, tr("Land first with F before entering a building or using a ground service."))
    return True


def despegar(p, modo="jetpack"):
    if IP.bloquear(p) or IP.bloquear(p, "objetos", JETPACK):
        return False
    s = _estado(p)
    if not _local(p):
        return _aviso(p, tr("Personal flight is available only in a local game."))
    if activo(p):
        return _aviso(p, tr("You are already flying. F uses your selected descent mode."))
    if p.j.veh or p.j.salud <= 0 or p.caida or p.transicion or _interior(p):
        return _aviso(p, tr("Take off on foot, outside, with no vehicle or parachute in use."))
    if equipo_especial.incapacitado(p, p.j):
        return _aviso(p, tr("You cannot take off while incapacitated."))
    if modo == "libre":
        if not p.truco(CHEAT):
            return _aviso(p, tr("Enable the separate personal flight cheat first."))
    elif modo != "jetpack" or not p.j.objetos.get(JETPACK, 0):
        return _aviso(p, tr("You do not own a jetpack."))
    elif s["combustible"] <= 0 and not p.truco("combustible_infinito"):
        return _aviso(p, tr("The jetpack is empty. Refill it at a shop or use a fuel can."))
    p.parar_paseo()
    p._fin_agua()
    p.j.agachado = False
    p._paso_manual_credito = None
    p._movilidad_jugador = p.j
    s.update(modo=modo, fase="despegue", alt=0.0, vz=0.0, mapa=p.mundo.id, x=p.j.x, y=p.j.y)
    # A menu action must return control to the real simulation before takeoff.
    if p in p.app.pila:
        while p.app.pila and p.app.pila[-1] is not p:
            p.app.cerrar(p.app.pila[-1])
    if modo == "libre":
        p.decir(tr("Despegas sin equipo.") + " " + ayuda_libre(), True)
    else:
        p.decir(tr("Taking off. Arrows move, D climbs, A descends, F uses your selected descent mode. W reports height and fuel."), True)
    return True


def aterrizar(p):
    """Forced safe descent never arrests a fall that the player chose."""
    if not activo(p) or _estado(p)["fase"] == FREEFALL:
        return False
    _estado(p).update(fase="aterrizando", vz=0.0)
    p.decir(tr("Descending to land. You can steer towards open ground or water."), True)
    return True


def descender(p, *, caida_libre=False):
    """F and inventory share the saved descent preference, with real gear."""
    if (not activo(p) or not _local(p) or p.transicion
            or getattr(p.app, "partida", p) is not p):
        return False
    if equipo_especial.incapacitado(p, p.j):
        return aterrizar(p)
    s = _estado(p)
    modo = "caida" if caida_libre else p.cfg["vuelo_descenso"]
    if modo == "caida":
        if s["fase"] != FREEFALL:
            s.update(fase=FREEFALL, vz=0.0)
            _silencio(p)
        p.decir(tr("Freefall. Impact can injure or kill you. Arrows steer; S opens one parachute if you carry one."), True)
        return True
    if modo == "hiperimpulso":
        if (s["modo"] != "jetpack" or not p.j.objetos.get(JETPACK, 0)
                or not hiperimpulso.disponible(p)):
            razon = tr("Hyperdrive descent requires your jetpack and a portable hyperdrive.")
        elif not _abierto(p, p.j.x, p.j.y):
            razon = tr("There is no safe touchdown at your exact position for the hyperdrive.")
        else:
            _tocar(p)
            return True
        if s["fase"] == FREEFALL:
            p.decir(razon + " " + tr("Freefall continues."), True)
            return False
        aterrizar(p)
        p.decir(razon + " " + tr("Descending physically to safe ground or water."), True)
        return True
    if s["fase"] == FREEFALL:
        # Selecting safe descent cannot conjure a working engine in mid-fall.
        motor = (s["modo"] == "libre" and p.truco(CHEAT)
                 or s["modo"] == "jetpack" and p.j.objetos.get(JETPACK, 0)
                 and (s["combustible"] > 0 or p.truco("combustible_infinito")))
        if not motor:
            return _aviso(p, tr("You cannot arrest freefall without working flight equipment. S opens a parachute if you carry one."))
        s["fase"] = "vuelo"
        _silencio(p)
    return aterrizar(p)


def paracaidas(p):
    """Use one owned parachute through the native fall and opening methods."""
    if IP.bloquear(p) or IP.bloquear(p, "equipo", "paracaidas"):
        return False
    if (not activo(p) or _estado(p)["fase"] != FREEFALL or p.transicion
            or not _local(p) or getattr(p.app, "partida", p) is not p):
        return False
    if equipo_especial.incapacitado(p, p.j):
        return False
    if p.j.paracaidas <= 0:
        return _aviso(p, tr("You do not have a parachute. Freefall continues."))
    alt = altura(p)
    _terminar(p)
    p.empezar_caida(alt, "vuelo_personal")
    p._abrir_paracaidas()
    return True


def _agua(p, x, y):
    return p.mundo.superficie(x, y) == "agua"


def _abierto(p, x, y):
    return (0 <= x <= p.mundo.ancho and 0 <= y <= p.mundo.alto
            and agua_libre.transitable_pie(p, x, y))


def _velocidad(p):
    if _estado(p)["fase"] == FREEFALL:
        from .acrobacias import AJP
        return AJP("caida_lateral") * p.mod_necesidades()
    return SPEED * p.mod_necesidades()


def _mover(p, dt, teclas):
    j = p.j
    if MM.cardinal(p):
        dx, dy = MM.fluido(p, dt, _velocidad(p), teclas)
    else:
        # Native key events turn the character; Up/Down retain their old rate.
        av = int(pygame.K_UP in teclas) - .6 * int(pygame.K_DOWN in teclas)
        rad = math.radians(j.rumbo)
        dx, dy = math.sin(rad) * av * _velocidad(p) * dt, math.cos(rad) * av * _velocidad(p) * dt
    ox, oy = j.x, j.y
    nx = min(p.mundo.ancho, max(0.0, ox + dx))
    ny = min(p.mundo.alto, max(0.0, oy + dy))
    if altura(p) >= CLEARANCE or _abierto(p, nx, ny):
        j.x, j.y = nx, ny
    distancia = math.hypot(j.x - ox, j.y - oy)
    j.stats["metros_vuelo_personal"] = j.stats.get("metros_vuelo_personal", 0.0) + distancia
    return distancia


def _tocar(p):
    x, y = p.j.x, p.j.y
    agua = _agua(p, x, y)
    _terminar(p)
    if agua:
        agua_libre.caer_al_agua(p, x, y, tr("You land in the water."))
    else:
        p.son("aterrizaje", vol=.6)
        p.decir(tr("You have landed. Normal walking controls are restored."), True)


def _impactar(p, velocidad):
    """Use the native player damage path, including its existing protection."""
    jugador, mundo, punto, estado = p.j, p.mundo, p.pos(), _estado(p)
    _terminar(p)
    p.son("paracaidas_toma", vol=.9)
    # Impact energy grows with the actual vertical speed. Unlike a parachute
    # landing, an unprotected freefall has no artificial five-health floor.
    dano = max(0.0, (velocidad * velocidad - DESCENT * DESCENT) / 10.0)
    if dano:
        p.danar_jugador(dano, None)
    if (p.j is not jugador or p.mundo is not mundo or p.pos() != punto
            or jugador.salud <= 0 or p.transicion or jugador.veh
            or p.caida or _interior(p) or _estado(p) is not estado or estado["modo"]
            or getattr(p.app, "partida", p) is not p):
        return
    if not _abierto(p, jugador.x, jugador.y):
        # Native parachute landings descend from a roof by its fire escape.
        # Only the surviving original actor may use that ground recovery.
        jugador.x, jugador.y = mundo.punto_libre(jugador.x, jugador.y)
        p.decir(tr("You hit a roof and make your way down to open ground."), True)
    _tocar(p)


def _costes(p, dt):
    s = _estado(p)
    if s["modo"] != "jetpack":
        return
    if p.truco("combustible_infinito"):
        s["combustible"] = 100.0
    elif s["fase"] != FREEFALL:
        s["combustible"] = max(0.0, s["combustible"] - FUEL_RATE * dt)
    # Physical exertion uses player time, so freezing the world does not remove
    # equipment/survival costs. Existing independent survival choices still win.
    if p.vida_realista() and not p.truco("sin_necesidades"):
        p.j.hambre = min(100.0, p.j.hambre + dt * .015)
        p.j.sed = min(100.0, p.j.sed + dt * .035)
        p.j.sueno = min(100.0, p.j.sueno + dt * .01)


def paso(p, dt):
    s = _estado(p)
    if not s["modo"]:
        return False
    if (getattr(p, "_movilidad_jugador", None) is not p.j or p.j.veh or p.j.salud <= 0
            or p.caida or _interior(p) or s["mapa"] != p.mundo.id or not _local(p)):
        _terminar(p)
        return False
    if p.transicion:
        return True
    dt = MM.tiempo(p, _numero(dt, maximum=.25))
    if not dt:
        return True
    incapacitado = equipo_especial.incapacitado(p, p.j)
    sin_motor = (s["modo"] == "libre" and not p.truco(CHEAT)
                 or s["modo"] == "jetpack" and (not p.j.objetos.get(JETPACK, 0)
                    or s["combustible"] <= 0 and not p.truco("combustible_infinito")))
    if (sin_motor or incapacitado) and s["fase"] not in ("aterrizando", FREEFALL):
        aterrizar(p)
    t = set() if incapacitado else MM.entrada(p, p.app.teclas)
    if incapacitado:
        p._marcha_fluida = None
    else:
        _mover(p, dt, t)
    if s["fase"] == FREEFALL:
        from .acrobacias import AJP
        s["vz"] = min(AJP("terminal"), s.get("vz", 0.0) + AJP("gravedad") * dt)
        s["alt"] = max(0.0, s["alt"] - s["vz"] * dt)
        if s["alt"] <= 0:
            _impactar(p, s["vz"])
            return True
    elif s["fase"] == "despegue":
        s["alt"] = min(CLEARANCE, s["alt"] + ASCENT * dt)
        if s["alt"] >= CLEARANCE:
            s["fase"] = "vuelo"
    elif s["fase"] == "aterrizando":
        # Drift physically to the closest walkable point when above a roof.
        # No snap to punto_libre and no crossing walls at ground height.
        if not _abierto(p, p.j.x, p.j.y):
            tx, ty = p.mundo.punto_libre(p.j.x, p.j.y)
            dx, dy = tx - p.j.x, ty - p.j.y
            d = math.hypot(dx, dy)
            if d:
                av = min(d, SPEED * dt)
                p.j.x += dx / d * av
                p.j.y += dy / d * av
            s["alt"] = max(CLEARANCE, s["alt"] - DESCENT * dt)
        else:
            s["alt"] = max(0.0, s["alt"] - DESCENT * dt)
            if s["alt"] <= 0:
                _tocar(p)
                return True
    elif pygame.K_d in t:
        s["alt"] = min(MAX_ALT, s["alt"] + ASCENT * dt)
    elif pygame.K_a in t:
        s["alt"] = max(CLEARANCE, s["alt"] - ASCENT * dt)
    _costes(p, dt)
    if getattr(p, "_movilidad_canal", None) is None and s["alt"] > 0:
        p._movilidad_canal = p.son("propulsor" if s["modo"] == "jetpack" and s["fase"] != FREEFALL else "viento_caida", bucle=True, vol=.25)
    return True


def descripcion(p):
    s = _estado(p)
    if s["modo"] == "libre":
        return (tr("Freefall.") + " " if s["fase"] == FREEFALL else "") + tr("Altura {height} metros.").format(height=int(altura(p)))
    return (tr("Freefall.") + " " if s["fase"] == FREEFALL else "") + tr("Height {height} metres. Jetpack fuel {fuel} percent.").format(
        height=int(altura(p)), fuel=int(s["combustible"]))


def ayuda_libre():
    return tr("Mayúsculas D despega sin equipo. En vuelo, pulsa o mantén D para subir y A para bajar, con o sin Mayúsculas. "
              "En la altura mínima, otra pulsación de A aterriza. W sin mochila o Mayúsculas W sube a 300 metros y Mayúsculas S inicia la caída libre. "
              "F usa el descenso elegido y S abre un paracaídas durante la caída.")


def _tecla_libre(p, ev):
    """Una pulsación breve también cuenta si se suelta entre fotogramas."""
    k = ev.key
    mod = getattr(ev, "mod", 0)
    mayus = bool(mod & pygame.KMOD_SHIFT)
    if (k not in (pygame.K_a, pygame.K_d, pygame.K_w) and not (mayus and k == pygame.K_s)
            or mod & (pygame.KMOD_CTRL | pygame.KMOD_ALT)):
        return False
    en_vuelo = activo(p)
    if en_vuelo:
        if _estado(p)["modo"] != "libre":
            return False
    elif ((not mayus and (k != pygame.K_w or p.j.objetos.get(JETPACK)))
            or k not in (pygame.K_d, pygame.K_w) or p.j.veh or p.nadando
            or p.caida or p.transicion or _interior(p)):
        return False
    if not _local(p) or MM.controlador(p) is not p or not p.truco(CHEAT):
        return False
    if not getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False)):
        return True
    if not en_vuelo:
        if not despegar(p, "libre") or k == pygame.K_d:
            return True
    s = _estado(p)
    if s["fase"] == FREEFALL or equipo_especial.incapacitado(p, p.j):
        return True
    if k == pygame.K_s:
        descender(p, caida_libre=True)
    elif k == pygame.K_w:
        s.update(fase="vuelo", alt=MAX_ALT, vz=0.0)
        p.decir(descripcion(p), True)
    elif k == pygame.K_a and s["alt"] <= CLEARANCE:
        if s["fase"] != "aterrizando":
            aterrizar(p)
    elif s["fase"] == "vuelo":
        s["alt"] = min(MAX_ALT, max(CLEARANCE, s["alt"] + (1 if k == pygame.K_d else -1)))
        p.decir(descripcion(p), True)
    return True


def _saltar_en_caida(p, ev):
    """La segunda F abandona el asiento sin consumir un paracaídas ni reiniciar la caída."""
    v = p.j.veh
    if (v is None or ev.key != pygame.K_f or ev.mod & (pygame.KMOD_SHIFT | pygame.KMOD_CTRL | pygame.KMOD_ALT)
            or getattr(v, "fase", "") != FREEFALL or v.alt <= 0 or not _local(p)
            or p.cfg["vuelo_descenso"] == "hiperimpulso"):
        return False
    if (not getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False)) or p.transicion
            or p.caida or _interior(p) or p.j.salud <= 0 or v.muerto or v not in p.vehiculos
            or p.sis.posesion.vista_remota() or equipo_especial.incapacitado(p, p.j)):
        return True
    x, y, rumbo, alt = v.x, v.y, v.rumbo, v.alt
    vz = max(0.0, float(getattr(v, "_vl_vel_caida", 0.0)))
    if p.secuestro and p.secuestro.get("veh") is v:
        p.secuestro = None
    if p.vuelo_trabajo and p.vuelo_trabajo.get("veh") is v:
        p.piloto_dejar(tr("Has saltado del aparato: el vuelo comercial se pierde."))
    p.salir_vehiculo(forzado=True)
    if p.j.veh is not None or p.transicion or p.j.salud <= 0:
        return True
    if p.tr_volador is v:
        p.tr_volador = None
    if not getattr(v, "vehiculo_inventario", None) and v in p.vehiculos:
        p._aparato_cae = {"v": v, "t": (math.sqrt(vz * vz + 19.62 * alt) - vz) / 9.81}
    p.parar_paseo()
    p._fin_agua()
    p.j.x, p.j.y, p.j.rumbo, p.j.agachado = x, y, rumbo, False
    p._movilidad_jugador = p.j
    _estado(p).update(modo="libre", fase=FREEFALL, alt=alt, vz=vz, mapa=p.mundo.id, x=x, y=y)
    p.decir(tr("Saltas del vehículo en caída libre. Pulsa S para abrir un paracaídas si llevas uno."), True)
    return True


def tecla(p, ev):
    if _saltar_en_caida(p, ev) or _tecla_libre(p, ev):
        return True
    if not activo(p):
        return False
    k = ev.key
    if k in (pygame.K_a, pygame.K_d):
        return True  # Held state is consumed by paso; no scanner/aim side effect.
    if k == pygame.K_f and not (getattr(ev, "mod", 0) & pygame.KMOD_SHIFT):
        if not getattr(ev, "repeat", False):
            descender(p)
        return True
    if k == pygame.K_s and _estado(p)["fase"] == FREEFALL:
        if not getattr(ev, "repeat", False):
            paracaidas(p)
        return True
    if k == pygame.K_w:
        p.decir(descripcion(p), True)
        return True
    if k not in MM.FLECHAS:
        return False
    if equipo_especial.incapacitado(p, p.j):
        return True
    if MM.giro(p, ev):
        return True
    if MM.cardinal(p) and getattr(ev, "nueva_pulsacion", False):
        MM.fluido(p, 0., _velocidad(p), p.app.teclas)
    return MM.manual(p, ev, lambda dt: paso(p, dt))


def comprar(p):
    if not _local(p) or p.j.salud <= 0 or activo(p) or p.j.objetos.get(JETPACK, 0):
        return False
    if not p.pagar(PRICE):
        return False
    p.j.objetos[JETPACK] = 1
    _estado(p)["combustible"] = 100.0
    p.decir(tr("Jetpack purchased with a full tank. Use I, Tools and equipment to take off."), True)
    return True


def repostar(p, tienda=False):
    if IP.bloquear(p) or IP.bloquear(p, "objetos", JETPACK) or (not tienda and IP.bloquear(p, "objetos", "bidon")):
        return False
    if not _local(p) or p.j.salud <= 0 or activo(p) or not p.j.objetos.get(JETPACK, 0):
        return False
    s = _estado(p)
    if s["combustible"] >= 100:
        return _aviso(p, tr("The jetpack tank is already full."))
    if tienda:
        precio = max(1, math.ceil(REFUEL_PRICE * (100 - s["combustible"]) / 100))
        if not p.pagar(precio):
            return False
    else:
        if p.j.objetos.get("bidon", 0) <= 0:
            return _aviso(p, tr("You need a fuel can, or you can refill the jetpack at a shop."))
        if not p.truco("consumibles_infinitos"):
            p.j.objetos["bidon"] -= 1
    s["combustible"] = 100.0
    p.son("repostar", vol=.5)
    p.decir(tr("Jetpack fuel: 100 percent."), True)
    return True


def opciones_inventario(p):
    if not _local(p):
        return []
    ops = []
    if activo(p):
        jugador, estado, origen = p.j, _estado(p), p.mundo
        def bajar():
            if (p.j is not jugador or _estado(p) is not estado or p.mundo is not origen
                    or getattr(p.app, "partida", p) is not p or p not in p.app.pila or not _local(p)):
                return False
            if not descender(p):
                return False
            while p.app.pila and p.app.pila[-1] is not p:
                p.app.cerrar(p.app.pila[-1])
            return True
        nombre = {"caida": tr("Start freefall"), "hiperimpulso": tr("Land with hyperdrive")}.get(p.cfg["vuelo_descenso"], tr("Land safely"))
        ayuda = tr("Uses your selected descent mode. Safe descent is physical; freefall can injure or kill. Hyperdrive needs a jetpack, your portable unit and safe ground or water at your exact position. Missing equipment or blocked ground falls back to safe descent, except an existing freefall continues. S uses one parachute during freefall.")
        controles = ayuda_libre() if estado["modo"] == "libre" else tr("Arrows move, D climbs, A descends, W reports height and F uses your selected descent mode. Your weapons remain available.")
        return [Opcion(lambda: descripcion(p), ayuda=controles),
                Opcion(nombre, bajar, ayuda=ayuda)]
    if p.j.objetos.get(JETPACK, 0):
        ops += [Opcion(lambda: tr("Take off with jetpack: {fuel} percent fuel").format(fuel=int(_estado(p)["combustible"])),
                       lambda: despegar(p, "jetpack"), ayuda=tr("Uses jetpack fuel and your normal realistic-life needs. It grants no protection from weapons.") + " " + autonomia()),
                Opcion(tr("Refill jetpack using one fuel can"), lambda: repostar(p),
                       ayuda=tr("Consumes one fuel can from your inventory, on the ground. A full tank consumes nothing."))]
    if p.truco(CHEAT):
        ops.append(Opcion(tr("Take off without equipment"), lambda: despegar(p, "libre"),
                          ayuda=tr("Uses the separate saved personal flight cheat. Turning it off starts a safe descent.") + " " + ayuda_libre()))
    return ops


def opciones_tienda(p):
    if not _local(p):
        return []
    if not p.j.objetos.get(JETPACK, 0):
        return [Opcion(tr("Buy jetpack: {price} euros").format(price=PRICE), lambda: comprar(p),
                       ayuda=tr("Personal flying equipment with a full fuel tank. Use it from the inventory in a local game.") + " " + autonomia())]
    return [Opcion(lambda: tr("Refill jetpack: {price} euros").format(
        price=max(0, math.ceil(REFUEL_PRICE * (100 - _estado(p)["combustible"]) / 100))),
        lambda: repostar(p, tienda=True), ayuda=tr("Pay only for missing fuel. Land before refuelling."))]


def puede_viajar(p):
    return bool(not infancia_activa(p) and not IP.menor(p)
                and _local(p) and not p.j.veh and p.j.salud > 0 and not p.caida and not _interior(p)
                and not p.transicion and not (activo(p) and _estado(p)["fase"] == FREEFALL))


def autonomia():
    return tr("A full tank lasts {seconds} seconds, about {km} km at normal speed. Climbing, hovering and landing also use fuel.").format(
        seconds=round(100.0 / FUEL_RATE), km=round(SPEED * 100.0 / FUEL_RATE / 1000.0, 1))


def ayuda_viaje(p, horas):
    return tr("Jetpack fuel required: {needed} percent; available: {available} percent, with a 100 percent tank. Insufficient fuel leaves time and fuel unchanged. Unassisted flight and infinite fuel ignore this cost.").format(
        needed=round(float(horas) * 3600.0 * FUEL_RATE, 1),
        available=round(_estado(p)["combustible"], 1))


def _contexto_viaje(p, jugador, origen):
    return (p.j is jugador and p.mundo is origen and puede_viajar(p)
            and getattr(p.app, "partida", p) is p)


def viajar(p, mapa, x, y, rumbo=None, *, horas=0.0, jugador=None, origen=None,
           modo=None, alt=None, salida=None):
    """A timed road/air connection, charged only to its original live actor."""
    jugador = p.j if jugador is None else jugador
    origen = p.mundo if origen is None else origen
    if (not _contexto_viaje(p, jugador, origen) or mapa not in p.mapas
            or not p.mapa_jugable(mapa)):
        return False
    destino = p.mapas[mapa]
    try:
        horas = float(horas)
    except (TypeError, ValueError, OverflowError):
        return False
    if not math.isfinite(horas) or horas < 0:
        return False
    estado = _estado(p)
    # A superseded flight must never become an ordinary foot journey instead.
    if estado["modo"] and not activo(p):
        return False
    s = dict(estado)
    modo = s["modo"] if modo is None else modo
    if modo not in ("", "jetpack", "libre"):
        return False
    combustible = horas * 3600.0 * FUEL_RATE if modo == "jetpack" else 0.0

    def equipo_valido():
        return ((modo != "libre" or p.truco(CHEAT))
                and (modo != "jetpack" or jugador.objetos.get(JETPACK, 0)
                     and (p.truco("combustible_infinito") or estado["combustible"] >= combustible)))

    if not equipo_valido():
        return _aviso(p, tr("You need your flight equipment and enough jetpack fuel for this journey."))
    # No menu, clock, flight or fuel mutation occurs before these checks.
    if horas:
        p.pasar_horas(horas)
    # Natural death, succession, hospitalisation or a map transition can happen
    # while time passes. Never move or charge the resulting actor/context.
    if (not _contexto_viaje(p, jugador, origen)
            or p._movilidad_personal is not estado or not equipo_valido()
            or p.mapas.get(mapa) is not destino or not p.mapa_jugable(mapa)):
        return False
    if s["modo"] and not activo(p):
        return False
    if p in p.app.pila:
        while p.app.pila and p.app.pila[-1] is not p:
            p.app.cerrar(p.app.pila[-1])
    p.cambiar_mapa(mapa, x, y, rumbo, salida=salida)
    if (p.j is not jugador or p.j.salud <= 0 or p.mundo is not destino
            or p.j.veh or getattr(p.app, "partida", p) is not p):
        return False
    if modo:
        p.parar_paseo()
        p._fin_agua()
        s.update(modo=modo, mapa=mapa, x=p.j.x, y=p.j.y)
        if alt is not None:
            s.update(alt=_numero(alt), fase="vuelo")
        if modo == "jetpack":
            s["combustible"] = (100.0 if p.truco("combustible_infinito")
                                else max(0.0, estado["combustible"] - combustible))
        cargar(p, s)
    return True


def destinos_vuelo(p):
    """The author's actual regional map and airfields, with no invented carrier."""
    origen = vuelo.punto_aire(p.mundo.id)
    destinos = []
    for mapa in p.mapas.values():
        if (mapa.id == p.mundo.id or mapa.tipo in ("mar", "recinto")
                or getattr(mapa, "epoca", None) or not p.mapa_jugable(mapa.id)):
            continue
        campos = sorted((l for l in mapa.lugares.values() if l.tipo in vuelo.CAMPOS), key=lambda l: l.id)
        if campos:
            km = vuelo.distancia(origen, vuelo.punto_aire(mapa.id))
            destinos.append(dict(mapa=mapa.id, campo=campos[0].id, km=km,
                                 horas=km / (SPEED * 3.6), nombre=mapa.nombre))
    return sorted(destinos, key=lambda d: (d["km"], d["mapa"]))


def vuelo_regional(p, destino, *, jugador=None, origen=None):
    """Explicit timed travel like native simplified routes, with real costs/maps."""
    jugador = p.j if jugador is None else jugador
    origen = p.mundo if origen is None else origen
    if not _contexto_viaje(p, jugador, origen):
        return False
    # Re-resolve the selected actual field at activation; stale menus cannot
    # invent a destination, modify its duration or enter an unavailable mod.
    ruta = next((d for d in destinos_vuelo(p) if d["mapa"] == destino), None)
    if ruta is None:
        return False
    s = _estado(p)
    modo = s["modo"] if activo(p) else "libre" if p.truco(CHEAT) else "jetpack"
    if modo == "jetpack" and not p.j.objetos.get(JETPACK, 0):
        return _aviso(p, tr("You need your jetpack or the personal flight cheat."))
    destino_mapa = p.mapas[ruta["mapa"]]
    campo = destino_mapa.lugares.get(ruta["campo"])
    if campo is None:
        return False
    alt = max(CLEARANCE, altura(p))
    x, y = destino_mapa.punto_libre(campo.x, campo.y)
    if not viajar(p, destino_mapa.id, x, y, horas=ruta["horas"],
                  jugador=jugador, origen=origen, modo=modo, alt=alt):
        return False
    p.decir(tr("After {minutes} minutes of personal flight, you arrive above {place}. F uses your selected descent mode.").format(
        minutes=max(1, round(ruta["horas"] * 60)), place=campo.nombre), True)
    return True


def opciones_vuelo(p, lugar=None):
    if not puede_viajar(p) or not (p.j.objetos.get(JETPACK, 0) or p.truco(CHEAT)):
        return []
    if lugar is not None:
        if lugar.tipo not in vuelo.CAMPOS or lugar.mapa != p.mundo.id:
            return []
    jugador, origen = p.j, p.mundo
    return [Opcion(tr("Personal flight to {place}: {km} km, {minutes} minutes").format(
        place=d["nombre"], km=round(d["km"], 1), minutes=max(1, round(d["horas"] * 60))),
        lambda mapa=d["mapa"]: vuelo_regional(p, mapa, jugador=jugador, origen=origen),
        ayuda=tr("A timed regional journey between real airfields. It uses normal game time and jetpack fuel; you arrive airborne without a vehicle. Local movement and landing use your normal flight controls.") + " " + ayuda_viaje(p, d["horas"]))
        for d in destinos_vuelo(p)]
