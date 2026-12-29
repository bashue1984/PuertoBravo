"""Radar de la sala activa. Cada fila conserva la identidad de su ocupante o punto."""
import math

from . import control_actor, equipo_especial, navegacion_partida, seleccion_robo, traje_sigilo_estado
from .entidades import Persona
from .i18n import tr


def ayuda():
    return tr("Tabulador y Mayúsculas Tabulador recorren las personas, los objetos y los puntos del recinto. C anuncia tu posición.")


def _persona(q):
    nombre = navegacion_partida._opis_radar(q)
    if hasattr(q, "prision_guardia"):
        rol = tr("Guardia del módulo") if q.prision_guardia else tr("Persona presa")
        nombre = tr("{rol}, {nombre}").format(rol=rol, nombre=nombre)
    if q.muerto:
        return nombre + tr(", cadáver")
    if getattr(q, "atrop_suelo", 0.) > 0:
        return nombre + tr(", herido en el suelo")
    return nombre + tr(" hostil") if q.hostil else nombre


def _filas(s):
    p = s.p
    if equipo_especial.electronica(p):
        return []
    filas = [(tr(z["nombre"]), z["x"], z["y"], z) for z in getattr(s.mundo.plano, "puntos", ())]
    filas.extend((_persona(q), q.x, q.y, q) for q in p.personas
                 if q is not s.control.host and not getattr(q, "desaparecido", False)
                 and (not q.muerto or getattr(q, "queda", False)) and not traje_sigilo_estado.activo(p, q))
    filas.extend((o.nombre, o.x, o.y, o) for o in p.objetos if not getattr(o, "recogido", False))
    # Recalcular distancias sin cambiar el turno de quien se cruza con otro en el pasillo.
    orden = {id(f[3]): i for i, f in enumerate(p.radar_lista)}
    filas.sort(key=lambda f: (orden.get(id(f[3]), len(orden)), math.dist(s.xy, f[1:3])))
    return filas


def recorrer(s, delta):
    p = s.p
    cosa = navegacion_partida.recorrer_radar(p, delta, _filas(s), s.destino)
    if cosa is None:
        return
    if cosa is not s.destino:
        s.cancelar_destino()
        if isinstance(cosa, dict) and s.control.host is None:
            s.destino = cosa
    p.objetivo = cosa if isinstance(cosa, Persona) and not control_actor.inmovil(p, cosa) else None


def objetivo(s):
    """J distingue un punto o una selección caducada de no haber elegido nada."""
    p = s.p
    if (getattr(p, "_seleccion_explicita", None) or {}).get("origen") != "tab":
        return False, None
    q = seleccion_robo.obtener_seleccion(p)
    if (not isinstance(q, Persona) or q not in p.personas or getattr(q, "desaparecido", False)
            or control_actor.inmovil(p, q)):
        return True, None
    return True, q
