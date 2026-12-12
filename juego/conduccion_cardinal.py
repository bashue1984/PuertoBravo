"""Direcciones absolutas opcionales, usando la física normal de conducción."""
import math

import pygame

from .i18n import tr
from . import mundo as M

FLECHAS = frozenset((pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT))


def activo(p):
    return bool(p.j.veh is not None and p.cfg["movimiento_vehiculo"] == "brujula" and not p.chofer_conduce())


def libre(p):
    """Las manos eligen el rumbo; al soltarlas, el piloto conserva su ruta nativa."""
    if not activo(p):
        return False
    manos = bool(FLECHAS.intersection(p.crucero_teclas(p.app.teclas)))
    return manos or not (p.piloto_puesto() and p.gps)


def tecla(p, k):
    if not activo(p) or k not in FLECHAS:
        return False
    p.j.veh.giro = 0
    p._parar_intermitente()
    return True


def aplicar(p, v, teclas):
    """Convierte una dirección en acelerador; nunca cambia posiciones ni alturas."""
    if not activo(p):
        return teclas
    elegidas = FLECHAS.intersection(teclas)
    if not elegidas:
        return teclas
    dx = int(pygame.K_RIGHT in elegidas) - int(pygame.K_LEFT in elegidas)
    dy = int(pygame.K_UP in elegidas) - int(pygame.K_DOWN in elegidas)
    restantes = frozenset(teclas) - FLECHAS
    if not dx and not dy:
        return restantes | {pygame.K_SPACE}
    antes = M.cardinal(v.rumbo)
    v.rumbo = math.degrees(math.atan2(dx, dy)) % 360
    v.dir = M.dir_de_rumbo(v.rumbo)
    v.vel = abs(v.vel)
    if M.cardinal(v.rumbo) != antes:
        p.decir(M.cardinal(v.rumbo).capitalize(), True)
    return restantes | {pygame.K_UP}


def opcion(lista_p):
    return lista_p("movimiento_vehiculo", tr("Movimiento en vehículos"),
                   {"giro": tr("giros, controles habituales"), "brujula": tr("brújula, cada flecha va a un punto cardinal")},
                   tr("Con giros, que es lo de serie, se conservan los controles habituales de conducción asistida o libre. "
                      "Con brújula, arriba conduce al norte, abajo al sur, izquierda al oeste y derecha al este; dos flechas permiten ir en diagonal. "
                      "Cada dirección orienta el vehículo y acelera con su motor normal. Espacio frena. Se conservan los choques, el combustible y los límites del terreno o del agua. "
                      "El piloto del GPS vuelve a llevar los mandos cuando sueltas las flechas, si su modo de conducción lo permite; tu chófer conserva sus mandos. "
                      "D solicita el despegue. Con vuelo real, en el aire D sube y A baja; sin vuelo real, se mantiene la altura fija. Esta opción no cambia cómo caminas a pie."))
