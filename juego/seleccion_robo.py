"""La última elección expresa de Q, Tabulador o B, ligada a su cuerpo y mapa."""
from . import traje_sigilo_estado as TS
from . import espiritu_estado as E, misiones_seguimiento as seguimiento
from .entidades import Objeto, Persona, Vehiculo


def _cuerpo(p):
    return p.j.comunidad.ciclo_vida.get("jugador", {})


def invalidar(p, **kw):
    e = getattr(p, "_seleccion_explicita", None)
    if isinstance(e, dict):
        e["mapa"] = None
        e.pop("ruta", None)


def _misma_eleccion(p, ruta):
    cuerpo = _cuerpo(p)
    return (ruta["token"] is (getattr(p, "_seleccion_explicita", None) or {}).get("token")
            and ruta["jugador"] is p.j and ruta["cuerpo"] is cuerpo
            and ruta["id"] == cuerpo.get("id") and E.local(p))


def marcar_ruta(p, gps, eleccion=True):
    """Un destino elegido en un menú prima solo para viajar. Q, Tab o B lo sustituyen."""
    e = getattr(p, "_seleccion_explicita", None)
    if not e or not gps or p.gps is not gps or not E.local(p):
        return
    if eleccion is not True and not _misma_eleccion(p, eleccion):
        return
    cuerpo = _cuerpo(p)
    e["ruta"] = {"gps": gps, "mapa": p.mundo, "jugador": p.j, "cuerpo": cuerpo,
                 "id": cuerpo.get("id"), "token": e.setdefault("token", object())}


def ruta_elegida(p):
    e = getattr(p, "_seleccion_explicita", None)
    ruta = e.get("ruta") if e else None
    if ruta and ruta["gps"] is p.gps and ruta["mapa"] is p.mundo and _misma_eleccion(p, ruta):
        return ruta
    return None


def anotar(p, objetivo, origen):
    if objetivo is None or not E.local(p):
        p.__dict__.pop("_seleccion_explicita", None)
        return
    if not getattr(p, "_seleccion_vigilada", False):
        p.eventos.escuchar("antes_cambiar_mapa", lambda: invalidar(p))
        p.eventos.escuchar("espiritu_cambia", lambda **kw: invalidar(p))
        p._seleccion_vigilada = True
    from . import ciclo_vida
    cuerpo = ciclo_vida.cuerpo(p)
    p._seleccion_explicita = {"objetivo": objetivo, "origen": origen,
        "jugador": p.j, "cuerpo": cuerpo, "id": cuerpo.get("id"), "mapa": p.mundo}


def registrada(p, objetivo):
    """Una referencia real de esta escena; los marcadores no se vuelven botín."""
    if isinstance(objetivo, Persona):
        return (not objetivo.muerto and objetivo.tipo != "jugador" and not TS.activo(p, objetivo)
            and getattr(objetivo, "mapa", p.mundo.id) == p.mundo.id
            and (objetivo in p.personas or any(not v.muerto and objetivo in getattr(v, "pasajeros", ())
                                             for v in p.vehiculos)))
    if isinstance(objetivo, Vehiculo):
        return (not objetivo.muerto and objetivo in p.vehiculos
            and getattr(objetivo, "mapa", p.mundo.id) == p.mundo.id
            and getattr(objetivo, "id_red", None) is None)
    if isinstance(objetivo, Objeto):
        return (objetivo in p.objetos and not getattr(objetivo, "recogido", False)
            and getattr(objetivo, "mapa", p.mundo.id) == p.mundo.id)
    if seguimiento.valido(p, objetivo):
        return True
    lid = getattr(objetivo, "id", None)
    if lid is not None and p.lugares.get(lid) is objetivo:
        return getattr(objetivo, "mapa", None) == p.mundo.id
    return any(len(fila) > 3 and fila[3] is objetivo for fila in p.radar_lista)


def estado(p):
    """Distingue no haber elegido nada de una elección que ya no está disponible."""
    e = getattr(p, "_seleccion_explicita", None)
    if not isinstance(e, dict) or e.get("objetivo") is None:
        return False, None
    cuerpo = _cuerpo(p)
    if (not E.local(p) or e.get("jugador") is not p.j or e.get("cuerpo") is not cuerpo
            or e.get("id") != cuerpo.get("id") or e.get("mapa") is not p.mundo):
        return True, None
    objetivo = e["objetivo"]
    return True, objetivo if registrada(p, objetivo) else None


def obtener_seleccion(p):
    """Consulta pura para acciones explícitas: nunca deduce un destino automático."""
    return estado(p)[1]
