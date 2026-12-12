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
    terminado: bool = False


def preparar(p, sesion=None):
    """Los contextos efímeros evitan repetir el final de una misma sesión."""
    if sesion is not None:
        if sesion.get("_alivio_terminado"):
            return None
        sesion["_alivio_terminado"] = True
        if "_alivio_inicio" in sesion:
            return sesion.pop("_alivio_inicio")
    recibo = _estres().preparar_alivio(p)
    if recibo is None:
        return None
    return Intento(recibo, p.mundo)


def terminar(p, intento, exito=True, viaje=False):
    if intento is None or intento.terminado:
        return 0.
    intento.terminado = True
    if not exito or (not viaje and p.mundo is not intento.mundo):
        return 0.
    return _estres().aliviar_actividad(p, intento.recibo)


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

