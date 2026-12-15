"""Preferencias por medio y pulsaciones ordenadas; la física sigue en cada motor."""
import math

import pygame

from .ajustes import Ajustes
from .i18n import tr
from . import espiritu_estado as espiritu

ORDEN = (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT)
FLECHAS = frozenset(ORDEN)
ACCIONES = frozenset((pygame.K_SPACE, pygame.K_LCTRL, pygame.K_RCTRL, pygame.K_a, pygame.K_d))
CONTROLES = FLECHAS | ACCIONES
RUMBOS = dict(zip(ORDEN, (0., 180., 270., 90.)))
CLAVES = {"pie": "movimiento", "tierra": "movimiento_vehiculo",
          "agua": "movimiento_agua", "aire": "movimiento_aire"}
AJ = Ajustes("ajuste_movimiento", {
    "nado_aceleracion": 1.7, "nado_freno": 3.4, "nado_inercia": .85,
    "vuelo_aceleracion": 6., "vuelo_freno": 12., "vuelo_inercia": 3.,
    "pulso_segundos": .05,
})


def modo(p):
    control = controlador(p)
    if control is not None and control is not p:
        return "tierra" if p.j.veh is not None else "pie"
    posesion = getattr(getattr(p, "sis", None), "posesion", None)
    cuerpo = posesion.actor() if posesion is not None else None
    v = getattr(cuerpo, "veh", None) if cuerpo is not None else p.j.veh
    if v is not None:
        alt = float(getattr(v, "alt", 0.) or 0.)
        if alt > 0:
            return "aire"
        modelo = getattr(v, "_truco_modelo", None) or v.modelo
        if (p.mundo.tipo == "mar" and p.mundo.superficie(v.x, v.y) == "agua"
                and getattr(v, "fase", None) != "despegue"
                and (getattr(v, "_agua_libre", False) or modelo.get("barco"))):
            return "agua"
        return "tierra"
    if cuerpo is not None and p.mundo.tipo == "mar" and not posesion.supervisando():
        if p.mundo.superficie(cuerpo.x, cuerpo.y) == "agua":
            return "agua"
    if espiritu.en_espiritu(p):
        return "pie"
    s = getattr(p, "_movilidad_personal", {})
    if (s.get("modo") and getattr(p, "_movilidad_jugador", None) is p.j
            and s.get("mapa") == p.mundo.id and not p.caida):
        return "aire"
    if p.nadando or p.mundo.tipo == "mar" and p.mundo.superficie(p.j.x, p.j.y) == "agua":
        return "agua"
    return "pie"


def preferencia(p, medio=None):
    return p.cfg[CLAVES[medio or modo(p)]]


def cardinal(p):
    return preferencia(p) == "brujula"


def limpiar(app):
    app._direcciones_bloqueadas = set(getattr(app, "_direcciones_bloqueadas", ())) | (app.teclas & CONTROLES)
    app.teclas.clear()
    app._movimiento_generacion = getattr(app, "_movimiento_generacion", 0) + 1
    mando = getattr(app, "mando", None)
    if mando is not None:
        mando._direccion_retenida = palanca(mando)
        mando._botones_retenidos = set(mando.pulsados)
        mando._altura_retenida = abs(mando.ejes.get("rx", 0.)) >= .5
        mando._combinar_pendiente = False
        mando.mis_teclas = set()
        mando._direcciones_notificadas = set()


def palanca(mando):
    x, y = mando.ejes["lx"], -mando.ejes["ly"]
    if max(abs(x), abs(y)) < mando.ZONA:
        return None
    return (pygame.K_UP if y > 0 else pygame.K_DOWN) if abs(y) >= abs(x) else (pygame.K_RIGHT if x > 0 else pygame.K_LEFT)


def pulsar(app, k):
    if k not in CONTROLES:
        return
    app._movimiento_secuencia = getattr(app, "_movimiento_secuencia", 0) + 1
    orden = getattr(app, "_movimiento_orden", None)
    if orden is None:
        app._movimiento_orden = orden = {}
    orden[k] = app._movimiento_secuencia
    duenos = getattr(app, "_movimiento_duenos", None)
    if duenos is None:
        app._movimiento_duenos = duenos = {}
    p = getattr(app, "partida", None)
    duenos[k] = dueno(p) if p is not None and controlador(p) is not None else None
    bloqueadas = getattr(app, "_direcciones_bloqueadas", None)
    if bloqueadas is not None:
        bloqueadas.discard(k)


def evento(app, ev):
    if getattr(ev, "nueva_pulsacion", False):
        pulsar(app, ev.key)


def controlador(p):
    if getattr(p.app, "partida", None) is not p or not p.app.pila:
        return None
    cima = p.app.pila[-1]
    if cima is p:
        return p
    escena = getattr(p, "_combate_interior", None)
    if (cima is escena and getattr(escena, "_recinto_control", False)
            and escena.p is p and not escena.terminada):
        return escena
    return None


def dueno(p):
    control = controlador(p)
    mapa = control.mundo if control is not None and control is not p else p.mundo
    posesion = getattr(getattr(p, "sis", None), "posesion", None)
    actor = posesion.actor() if posesion is not None else None
    actor = actor if actor is not None else p.j
    return actor, getattr(actor, "veh", None), mapa, getattr(p.app, "_movimiento_generacion", 0)


def contexto(p):
    return dueno(p) + (modo(p), preferencia(p))


def entrada(p, teclas):
    bloqueadas = getattr(p.app, "_direcciones_bloqueadas", set())
    bloqueadas.intersection_update(p.app.teclas)
    propietarios = getattr(p.app, "_movimiento_duenos", {})
    actual = dueno(p)
    return {k for k in teclas if k not in CONTROLES or
            k not in bloqueadas and (k not in propietarios or propietarios[k] == actual)}


def permitir_evento(app, ev):
    p = getattr(app, "partida", None)
    permitido = (ev.key not in CONTROLES or getattr(ev, "nueva_pulsacion", False)
                 or p is None or controlador(p) is None
                 or ev.key in entrada(p, {ev.key}))
    if not permitido and ev.key in ACCIONES:
        app.teclas.discard(ev.key)  # Los motores de ataque nativos leen las teclas mantenidas.
    return permitido


def direccion(p, teclas):
    """La última pulsación manda; una tecla antigua no revive al soltarla."""
    claves = entrada(p, teclas) & FLECHAS
    ctx = dueno(p)
    s = getattr(p, "_direccion_marcha", None)
    if s is None or s["contexto"] != ctx:
        previo = s
        s = dict(contexto=ctx, mantenidas=claves & previo["mantenidas"] if previo else set(), activa=None,
                 secuencia=previo["secuencia"] if previo else 0)
        p._direccion_marcha = s
    orden = getattr(p.app, "_movimiento_orden", {})
    nuevas = [k for k in ORDEN if k in claves and orden.get(k, 0) > s["secuencia"]]
    if nuevas:
        s["activa"] = max(nuevas, key=lambda k: orden[k])
    else:
        nuevas = [k for k in ORDEN if k in claves - s["mantenidas"]]
        if nuevas:
            s["activa"] = nuevas[-1]
    s["mantenidas"] = claves
    s["secuencia"] = getattr(p.app, "_movimiento_secuencia", 0)
    if s["activa"] not in claves:
        s["activa"] = None
    return s["activa"]


def opuesta(rumbo, destino):
    return abs((destino - rumbo + 180.) % 360. - 180.) > 179.999


def detener(p, *, vuelo_personal=False):
    marcha = getattr(p, "_marcha_fluida", None)
    credito = getattr(p, "_movimiento_credito", None)
    if not vuelo_personal or marcha and marcha["contexto"][-2] == "aire":
        p._marcha_fluida = None
    if not vuelo_personal or credito and credito.get("medio") == "aire" and credito["contexto"][1] is None:
        p._movimiento_credito = None


def tiempo(p, dt):
    """Descuenta una sola vez el tiempo ya procesado por una pulsación."""
    if getattr(p, "_movimiento_adelantando", False):
        return dt
    c = getattr(p, "_movimiento_credito", None)
    if c is not None:
        if c["contexto"] == dueno(p) and c["teclas"] == frozenset(p.app.teclas & FLECHAS):
            usado = min(dt, c["tiempo"])
            dt -= usado
            c["tiempo"] -= usado
            if c["tiempo"] <= 1e-9:
                p._movimiento_credito = None
        else:
            p._movimiento_credito = None
    return dt


def manual(p, ev, avanzar):
    if (ev.key not in FLECHAS or not p.truco("pasos_manuales_libres") or p.en_servidor
            or p.online_activo() or p.es_anfitrion() or getattr(p.app, "enlace", None) is not None
            or p.transicion or p.j.salud <= 0 or controlador(p) is None
            or p.j.veh is not None and controlador(p) is not p):
        return False
    if not getattr(ev, "nueva_pulsacion", False):
        return True
    if preferencia(p) == "giro" and ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
        return False
    dt = min(.1, max(.001, AJ("pulso_segundos")))
    ctx, medio = dueno(p), modo(p)
    credito = getattr(p, "_movimiento_credito", None)
    pendiente = credito["tiempo"] if credito and credito["contexto"] == ctx else 0.
    p._movimiento_credito = None
    p._movimiento_adelantando = True
    try:
        avanzar(dt)
    finally:
        p._movimiento_adelantando = False
    if dueno(p) == ctx and controlador(p) is not None:
        p._movimiento_credito = dict(contexto=ctx, medio=medio, teclas=frozenset(p.app.teclas & FLECHAS), tiempo=pendiente + dt)
    return True


def _integrar(vel, aceleracion, dt, tope):
    vel = min(tope, max(0., vel))
    limite = tope if aceleracion > 0 else 0.
    hasta = abs((limite - vel) / aceleracion) if aceleracion else dt
    tramo = min(dt, hasta)
    nueva = min(tope, max(0., vel + aceleracion * tramo))
    distancia = (vel + nueva) * .5 * tramo + nueva * (dt - tramo)
    return nueva, distancia, dt - tramo


def fluido(p, dt, tope, teclas):
    """Movimiento cardinal de nadadores y vuelo personal, con rapidez escalar."""
    medio = modo(p)
    ctx = contexto(p)
    s = getattr(p, "_marcha_fluida", None)
    if s is None or s["contexto"] != ctx:
        p._marcha_fluida = s = dict(contexto=ctx, velocidad=0.)
    clave = direccion(p, teclas)
    destino = RUMBOS.get(clave)
    prefijo = "nado" if medio == "agua" else "vuelo"
    acel, freno, inercia = (min(1000., max(.001, AJ(prefijo + "_" + k)))
                           for k in ("aceleracion", "freno", "inercia"))
    vel = min(tope, max(0., s["velocidad"]))
    rumbo = p.j.rumbo
    dx = dy = 0.
    if destino is not None and opuesta(rumbo, destino) and vel > 0:
        vel, distancia, restante = _integrar(vel, -freno, dt, tope)
        rad = math.radians(rumbo)
        dx, dy = math.sin(rad) * distancia, math.cos(rad) * distancia
        dt = restante
        if vel > 0:
            s["velocidad"] = vel
            return dx, dy
    if destino is not None:
        rumbo = p.j.rumbo = destino
    vel, distancia, _ = _integrar(vel, acel if destino is not None else -inercia, dt, tope)
    s["velocidad"] = vel
    rad = math.radians(rumbo)
    return dx + math.sin(rad) * distancia, dy + math.cos(rad) * distancia


def giro(p, ev):
    if (ev.key not in (pygame.K_LEFT, pygame.K_RIGHT) or preferencia(p) != "giro"
            or not getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False))):
        return False
    p.j.rumbo = (round(p.j.rumbo / 45.) * 45 + (45 if ev.key == pygame.K_RIGHT else -45)) % 360
    p.son("menu_mover")
    p.decir(p.rumbo_txt(), True)
    return True


def opciones(lista_p):
    valores = {"giro": tr("giros, controles habituales"), "brujula": tr("brújula, cada flecha va a un punto cardinal")}
    ayuda = tr("Cada medio conserva su propia elección. Con brújula, arriba va al norte, abajo al sur, izquierda al oeste y derecha al este. "
               "La última flecha pulsada elige la dirección: un giro perpendicular conserva la velocidad; la dirección opuesta frena antes de invertir la marcha. "
               "Al soltar, conservas el rumbo y pierdes velocidad. Con giros se conservan los controles habituales. "
               "Un vehículo en tierra usa conducción, en el agua usa natación y en el aire usa vuelo. D sigue siendo la tecla de despegue.")
    return [lista_p("movimiento_agua", tr("Movimiento al nadar y navegar"), valores, ayuda),
            lista_p("movimiento_aire", tr("Movimiento al volar"), valores, ayuda)]
