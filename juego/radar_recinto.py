"""Radar de la sala activa. Cada fila conserva la identidad de su ocupante o punto."""
import math

from . import control_actor, equipo_especial, navegacion_partida, seleccion_robo, traje_sigilo_estado
from .entidades import Objeto, Persona
from .i18n import tr


def ayuda():
    return tr("Tabulador y Mayúsculas Tabulador recorren las personas, los objetos y los puntos del recinto. C anuncia tu posición.")


def categoria(s, delta):
    """El filtro del recinto no cambia el de la calle al volver a salir."""
    nombres = {"todo": tr("todo"), "lugares": tr("solo lugares"), "personas": tr("solo personas"), "objetos": tr("solo objetos")}
    orden = tuple(nombres)
    i = orden.index(getattr(s, "filtro_recinto", "todo"))
    s.filtro_recinto = orden[(i + delta) % len(orden)]
    s._radar, s._indice = [], -1
    s.p.decir(tr("Radar: ") + nombres[s.filtro_recinto], True)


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
    filtro = getattr(s, "filtro_recinto", "todo")
    if filtro != "todo":
        clase = {"lugares": dict, "personas": Persona, "objetos": Objeto}[filtro]
        filas = [fila for fila in filas if isinstance(fila[3], clase)]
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
    if (getattr(p, "_seleccion_explicita", None) or {}).get("origen") not in ("tab", "b"):
        return False, None
    q = seleccion_robo.obtener_seleccion(p)
    if (not isinstance(q, Persona) or q not in p.personas or getattr(q, "desaparecido", False)
            or control_actor.inmovil(p, q)):
        return True, None
    return True, q


def placa(eleccion):
    """La placa es un objeto real, no una persona para el combate ni un punto del plano."""
    o = (eleccion or {}).get("objetivo")
    if isinstance(o, Objeto) and o.tipo == "placa_policia":
        return o


def comprobar_placa(s, o):
    """Dentro del contexto del recinto. Una placa homónima nunca sustituye a la elegida."""
    p = s.p
    if (seleccion_robo.obtener_seleccion(p) is o and not getattr(o, "_placa_recogida", False)
            and not getattr(o, "_recogido_por_vecino", False)):
        return True
    if placa(getattr(p, "_seleccion_explicita", None)) is o:
        seleccion_robo.anotar(p, None, "tab")
    if (s.destino or {}).get("placa") is o:
        s.cancelar_destino()
    if any(f[3] is o for f in p.radar_lista):
        p.radar_lista = [f for f in p.radar_lista if f[3] is not o]
        p.radar_idx = -1
    return False


def posicion(s, o):
    """Posición en la sala, incluso fuera de contexto cuando el actor tiene coordenadas de calle."""
    if isinstance(o, Persona):
        if (o in s.gente or o in s.visitantes or o in s.perseguidores) and not (
                o is s.control.host or o.muerto or getattr(o, "desaparecido", False)
                or traje_sigilo_estado.activo(s.p, o)):
            return (o.x, o.y) if s._contexto is not None else s.posiciones.get(o)
    elif isinstance(o, Objeto):
        if o in s.objetos and not getattr(o, "recogido", False):
            return o.x, o.y
    elif isinstance(o, dict) and any(o is z for z in getattr(s.mundo.plano, "puntos", ())):
        return o["x"], o["y"]


def marcar(s):
    """B señala la selección actual sin programar un desvío en el GPS de la calle."""
    p = s.p
    with s.contexto():
        o = seleccion_robo.obtener_seleccion(p)
        if o is None and not s._eleccion:
            o = s.destino
        xy = posicion(s, o)
        if xy is None:
            return p.decir(tr("Primero elige algo con el radar, pulsando Tabulador."), True)
        if isinstance(o, dict):
            s.destino = o
            nombre = tr(o["nombre"])
        else:
            nombre = _persona(o) if isinstance(o, Persona) else o.nombre
        if o is not s.destino or any(f[3] is o for f in p.radar_lista):
            seleccion_robo.anotar(p, o, "b")
        s.paseo.baliza, s.paseo.intervalo = o, 0.
        p.app.son("menu_ok")
        p.decir(p.situar(*xy, nombre), True)
