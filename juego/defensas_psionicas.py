"""Defensas psiónicas locales. Las cargas pertenecen al objetivo real de esta partida."""
import math
from weakref import WeakKeyDictionary

from . import ciclo_vida as C, espiritu_estado as E, estado_infancia, posesion_estado, trucos_armas
from .entidades import Persona, Vehiculo
from .subsistemas import Subsistema, registrar


@registrar
class Defensas(Subsistema):
    nombre = "defensas_psionicas"

    def __init__(self, p):
        super().__init__(p)
        self.cargas = WeakKeyDictionary()

    def conectar(self, eventos):
        for nombre in ("antes_cambiar_mapa", "antes_cambiar_vista_actor", "espiritu_entrando", "viaje_temporal_preparar"):
            eventos.escuchar(nombre, self.limpiar)

    def limpiar(self, **datos):
        self.cargas.clear()


def sala_vigente(p, sala):
    """Las cubiertas pertenecen a un vehículo o billete, sin una puerta en el mapa de locales."""
    if (not getattr(sala, "_recinto_control", False) or getattr(p, "_combate_interior", None) is not sala
            or sala.p is not p or sala.control.host is not None):
        return False
    if estado_infancia.prision(p) and (not estado_infancia.prision_jugable(p) or not C.adulto(p)):
        return False
    if not getattr(sala, "a_bordo", False):
        return p.sis.interiores_fisicos.vigente(sala)
    if (sala not in p.app.pila or not sala.control_valido() or p.transicion
            or p.mundo not in (sala.mundo, sala.mundo.origen) or getattr(sala.viaje, "hecho", False)):
        return False
    calle = sala._contexto[0]["vehiculos"] if sala._contexto is not None else p.vehiculos
    return sala.vehiculo is None or sala.vehiculo in calle


def _disponible(p, q):
    if (not E.local(p) or p.transicion
            or E.en_espiritu(p) or posesion_estado.activa(p) or estado_infancia.activa(p)
            or p.j.salud <= 0 or getattr(q, "muerto", False) or not getattr(q, "salud", 0) > 0):
        return False
    sala = getattr(p, "_combate_interior", None)
    if sala is not None:
        if not sala_vigente(p, sala) or sala._contexto is None or p.mundo is not sala.mundo:
            return False
        if q is not p.j and q not in p.personas and q not in p.vehiculos:
            return False
    elif p.interior or estado_infancia.prision(p):
        return False
    if q is p.j:
        return True
    if (getattr(q, "mapa", p.mundo.id) != p.mundo.id or getattr(q, "red_dueno", False)
            or any(getattr(q, k, None) is not None for k in ("id_red", "sv_id", "po_id", "pe_id"))):
        return False
    if isinstance(q, Vehiculo):
        return q in p.vehiculos and q.ardiendo < 0 and q.ia != "servidor"
    return (isinstance(q, Persona) and q.tipo not in ("jugador", "animal", "perro", "perro_policia")
            and not getattr(q, "desaparecido", False) and trucos_armas.valido(p, q))


def _estado(p, q, crear=False):
    sistema = getattr(getattr(p, "sis", None), "defensas_psionicas", None)
    if sistema is None or not (crear or sistema.cargas):
        return None
    if not _disponible(p, q):
        return None
    # cargar_dict puede reutilizar al jugador. Su registro de vida se reemplaza incluso en partidas antiguas.
    vida = p.j.ciclo_vida
    actual = sistema.cargas.get(q)
    if actual is not None:
        mundo, jugador, registro, efectos = actual
        if mundo is p.mundo and jugador is p.j and registro is vida:
            return efectos
        del sistema.cargas[q]
    if crear:
        efectos = {}
        sistema.cargas[q] = p.mundo, p.j, vida, efectos
        return efectos


def aplicar(p, q, k, fuerza, duracion):
    if (k not in ("pantalla", "senda") or type(fuerza) is not int or not 1 <= fuerza <= 100
            or type(duracion) is not int or not 1 <= duracion <= 100):
        return False
    d = _estado(p, q, crear=True)
    if d is None or k in d:
        return False
    d[k] = fuerza, duracion
    return True


def restantes(p, q, k):
    d = _estado(p, q)
    return d[k][1] if d and k in d else 0


def absorber(p, q, dano):
    """Se llama después de los vetos de daño. Una evasión no gasta también el escudo."""
    if not isinstance(dano, (int, float)) or dano <= 0 or not math.isfinite(dano):
        return dano
    d = _estado(p, q)
    if not d or q is p.j and q.salud <= 1 and p.truco("inmortal"):
        return dano
    k = "senda" if "senda" in d else "pantalla"
    fuerza, n = d[k]
    if n > 1:
        d[k] = fuerza, n - 1
    else:
        del d[k]
        if not d:
            del p.sis.defensas_psionicas.cargas[q]
    return 0. if k == "senda" else max(0., dano - fuerza)
