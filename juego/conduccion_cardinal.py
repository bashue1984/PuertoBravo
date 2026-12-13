"""Direcciones absolutas opcionales, usando la física normal de conducción."""
import pygame

from .i18n import tr
from . import mundo as M, movimiento_modos as MM

FLECHAS = MM.FLECHAS


def activo(p):
    return bool(p.j.veh is not None and MM.cardinal(p) and not p.chofer_conduce())


def libre(p):
    """Las manos eligen el rumbo; al soltarlas, el piloto conserva su ruta nativa."""
    if not activo(p):
        return False
    manos = MM.direccion(p, p.crucero_teclas(p.app.teclas)) is not None
    return manos or not (p.piloto_puesto() and p.gps)


def tecla(p, ev):
    if p.j.veh is None or p.chofer_conduce() or ev.key not in FLECHAS:
        return False
    if not activo(p):
        return MM.manual(p, ev, p.conducir) if ev.key in (pygame.K_UP, pygame.K_DOWN) else False
    p.j.veh.giro = 0
    p._parar_intermitente()
    if getattr(ev, "nueva_pulsacion", False):
        if getattr(p.j.veh, "fase", "tierra") in ("tierra", "vuelo"):
            aplicar(p, p.j.veh, p.crucero_teclas(p.app.teclas))
        MM.manual(p, ev, p.conducir)
    return True


def frenando(p, v):
    return bool(activo(p) and getattr(p, "_cardinal_frenando", None) is v and v.vel > 0)


def aplicar(p, v, teclas):
    """Interpreta rumbo y pedales sin inventar desplazamientos ni alturas."""
    p._cardinal_frenando = None
    if not activo(p):
        return teclas
    clave = MM.direccion(p, teclas)
    restantes = frozenset(teclas) - FLECHAS
    if clave is None:
        return restantes
    destino = MM.RUMBOS[clave]
    if v.vel < 0:
        v.rumbo = (v.rumbo + 180.) % 360.
        v.vel = -v.vel
    if MM.opuesta(v.rumbo, destino) and v.vel > 0:
        p._cardinal_frenando = v
        return restantes | {pygame.K_DOWN}
    antes = M.cardinal(v.rumbo)
    v.rumbo = destino
    v.dir = M.dir_de_rumbo(v.rumbo)
    if M.cardinal(v.rumbo) != antes:
        p.decir(M.cardinal(v.rumbo).capitalize(), True)
    return restantes | {pygame.K_UP}


def opcion(lista_p):
    return lista_p("movimiento_vehiculo", tr("Movimiento en vehículos"),
                   {"giro": tr("giros, controles habituales"), "brujula": tr("brújula, cada flecha va a un punto cardinal")},
                   tr("Esta elección controla los vehículos que están en tierra, incluidos los aviones antes de despegar. "
                      "Con giros se conserva la conducción habitual. Con brújula, arriba conduce al norte, abajo al sur, izquierda al oeste y derecha al este. "
                      "La última flecha pulsada cambia inmediatamente el rumbo perpendicular sin perder velocidad; la opuesta frena hasta parar antes de invertir la marcha. "
                      "Soltar conserva el rumbo y deja perder velocidad. Espacio frena. El motor, los choques, el combustible y los límites siguen funcionando. "
                      "El piloto del GPS retoma sus mandos al soltar y el chófer conserva los suyos. Natación y vuelo tienen elecciones independientes. D solicita el despegue."))
