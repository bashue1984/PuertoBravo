"""Recibos de resultados reales: una sesión, su tiempo transcurrido y su cuerpo."""
from dataclasses import dataclass
from functools import cache


@cache
def _estres():
    from . import estres_personas
    return estres_personas


@dataclass
class Intento:
    recibo: object
    mundo: object
    clave: str = ""
    dia: int = 0
    terminado: bool = False


def preparar(p, sesion=None, clave=""):
    """Los contextos efímeros evitan repetir un final; las charlas guardan su día."""
    if sesion is not None:
        if sesion.get("_alivio_terminado"):
            return None
        sesion["_alivio_terminado"] = True
    recibo = _estres().preparar_alivio(p)
    if recibo is None:
        return None
    if clave and recibo.origen.get("alivio_social", {}).get(clave) == p.dia:
        return None
    return Intento(recibo, p.mundo, clave, p.dia)


def terminar(p, intento, exito=True):
    if intento is None or intento.terminado:
        return 0.
    intento.terminado = True
    if not exito or p.mundo is not intento.mundo:
        return 0.
    alivio = _estres().aliviar_actividad(p, intento.recibo)
    if intento.clave and intento.recibo.usado and intento.recibo.origen is _estres()._sistemas()[0].cuerpo(p):
        dias = intento.recibo.origen.setdefault("alivio_social", {})
        dias[intento.clave] = intento.dia
        # Solo conserva el día presente: no crece con todas las personas conocidas.
        intento.recibo.origen["alivio_social"] = {k: v for k, v in dias.items() if v == p.dia}
    return alivio


_NUEVO = object()


def pasar(p, horas, intento=_NUEVO):
    """Observa el tiempo nativo real; no premia un salto interrumpido por muerte."""
    intento = preparar(p) if intento is _NUEVO else intento
    transcurrido = 0.

    def tiempo(horas=0., dormir=False):
        nonlocal transcurrido
        transcurrido += max(0., horas)

    p.eventos.escuchar("pasar_horas", tiempo)
    try:
        p.pasar_horas(horas)
    finally:
        p.eventos.dejar("pasar_horas", tiempo)
    return intento if transcurrido + 1e-7 >= max(0., horas) else None


def social(p, q, accion, intento):
    """Una respuesta aceptada por persona y día, nunca una mera opción de menú."""
    if intento is None:
        return 0.
    ident = _estres()._sistemas()[0].cuerpo(p, q).get("id")
    intento.clave = "charla:" + str(ident) + ":" + accion
    if intento.recibo.origen.get("alivio_social", {}).get(intento.clave) == p.dia:
        return 0.
    return terminar(p, intento)
