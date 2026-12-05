"""Clasifica una derrota para la voz: no cambia daño, delito, botín ni IA."""
import math

from .entidades import Persona
from . import defensa_propia, risa_personaje

MARCA = "_risa_derrota_consumida"


def _tiempo(valor):
    if isinstance(valor, bool):
        return 0.0
    try:
        n = float(valor)
        return max(0.0, n) if math.isfinite(n) else 0.0
    except (ValueError, TypeError, OverflowError):
        return 0.0


def incapacitado(q):
    e = getattr(q, "equipo_especial", None)
    e = e if isinstance(e, dict) else {}
    return max(_tiempo(getattr(q, "t_gas", 0)), _tiempo(e.get("aturdido")), _tiempo(e.get("dormido"))) > 0


def enemigo(p, q):
    """Relación real que sigue siendo consultable después del golpe mortal."""
    if (not isinstance(q, Persona) or q is p.j
            or q.tipo in ("jugador", "aliado", "perro") or getattr(q, "de_banda", False)
            or getattr(q, "inofensivo", False) or getattr(q, "deportivo", False)
            or any(getattr(q, k, None) is not None for k in ("id_red", "po_id", "pe_id"))):
        return False
    # La intención actual de atacar a otro NPC no se convierte en hostilidad
    # hacia el jugador por llevar uniforme o pertenecer a una banda.
    objetivo = getattr(q, "_tr_conflictos_objetivo", None)
    if objetivo is not None and objetivo is not p.j:
        return False
    if getattr(q, "_tr_rebelde_activo", False) and not (getattr(q, "tr_atacante", False) or getattr(q, "agresor", False)):
        return False
    return bool(getattr(q, "tr_atacante", False) or getattr(q, "agresor", False) or getattr(q, "hostil", False))


def _propio(p, jugador, autor=None, cm_autor=None, devuelto=False):
    if (jugador is not True or not defensa_propia.local(p)
            or getattr(p, "_cm_autor_npc", None) is not None
            or getattr(p, "_dano_aliado", None) is not None or cm_autor is not None
            or getattr(p, "_risa_autor_ajeno", False) is True):
        return False
    # Un disparo devuelto conserva el tirador en sus datos. Solo la rama nativa
    # de devolución puede distinguirlo del autor físico actual del efecto.
    if autor is not None and autor is not p.j and not devuelto:
        return False
    if getattr(p, "_tr_area_vehiculo", None) is not None:
        contexto = getattr(p, "_tr_area_contexto", None)
        if not isinstance(contexto, dict) or contexto.get("jugador") is not True:
            return False
    return True


def _notificar(p, q):
    if getattr(q, MARCA, False) is True:
        return False
    # El módulo de audio consume antes de comprobar preparación, cola o fundido.
    # El mismo atributo viaja en el cuerpo nativo guardado del NPC.
    return risa_personaje.enemigo_derrotado(p, q)


def baja(p, q, causa_jugador, autor=None):
    if (not getattr(q, "muerto", False) or not _propio(p, causa_jugador, autor)
            or not enemigo(p, q)):
        return False
    return _notificar(p, q)


def no_letal(p, q, *, antes, jugador, autor=None, cm_autor=None, devuelto=False, ajeno=False, hostil=None):
    if (ajeno or antes or not incapacitado(q) or getattr(q, "muerto", False) or _tiempo(getattr(q, "salud", 0)) <= 0
            or not _propio(p, jugador, autor, cm_autor, devuelto)
            or not (enemigo(p, q) if hostil is None else hostil is True)):
        return False
    return _notificar(p, q)


def recuperar(p, q):
    if (getattr(q, MARCA, False) is not True or not isinstance(q, Persona)
            or getattr(q, "muerto", False) or getattr(q, "desaparecido", False)
            or _tiempo(getattr(q, "salud", 0)) <= 0 or incapacitado(q)):
        return False
    risa_personaje.recuperado(q)
    return True


def guardar_persona(q):
    d = {}
    if getattr(q, MARCA, False) is True:
        d[MARCA] = True
    gas = _tiempo(getattr(q, "t_gas", 0))
    if gas > 0:
        d["t_gas"] = gas
    return d


def cargar_persona(q, datos):
    # Una ficha anterior o malformada nunca hereda marcas de otra instancia.
    q.__dict__.pop(MARCA, None)
    q.__dict__.pop("t_gas", None)
    if not isinstance(datos, dict):
        return
    if datos.get(MARCA) is True:
        setattr(q, MARCA, True)
    gas = _tiempo(datos.get("t_gas"))
    if gas > 0:
        q.t_gas = gas


def paso(app):
    """Recuperación al FINAL del fotograma: las nubes ya se han reaplicado."""
    p = getattr(app, "partida", None)
    if p is not None and defensa_propia.local(p) and risa_personaje._pantalla_juego(p):
        personas = list(p.personas)
        personas += [q for v in p.vehiculos for q in getattr(v, "pasajeros", ())]
        escena = getattr(p, "_combate_interior", None)
        if escena is not None and getattr(escena, "p", None) is p and not getattr(escena, "terminada", True):
            personas += list(escena.gente)
        vistos = set()
        for q in personas:
            if id(q) not in vistos:
                vistos.add(id(q))
                recuperar(p, q)
    risa_personaje.paso(app)
