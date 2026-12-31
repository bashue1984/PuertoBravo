"""Notifica la causa del golpe letal, nunca una etiqueta de daño histórico."""
from . import estres_personas as EP
from . import defensa_propia, sucesion_laboral, karma_vidas
from . import reacciones_derrota, botin_vehiculos
from . import misiones_captura
from . import familia_cuidados
from . import ciclo_vida, posesion_estado as PE


def baja(p, q, causa_jugador, autor=None):
    if not getattr(q, "muerto", False):
        return
    if not defensa_propia.local(p):
        p.sis.doble_jugador.baja(q)
        return
    # Una llamada repetida no puede reclasificar la causa de una muerte.
    if getattr(q, "_causa_baja_notificada", False):
        return
    q._causa_baja_notificada = True
    karma_vidas.violencia(p, p.j if causa_jugador else autor, q, "muerte")
    botin_vehiculos.baja(p, q, causa_jugador, autor)
    p.sis.caidos.baja(q)
    if PE.controlado(p, q):
        PE.sistema(p).al_baja(q)
    q._causa_baja_jugador = causa_jugador
    EP.baja(p, q, causa_jugador, autor)
    reacciones_derrota.baja(p, q, causa_jugador, autor)
    misiones_captura.baja(p, q, causa_jugador)
    sucesion_laboral.baja(p, q, causa_jugador, autor=autor)
    familia_cuidados.baja(p, q, causa_jugador, autor=autor)
    ciclo_vida.baja(p, q, causa_jugador, autor=autor)
    p.sis.doble_jugador.baja(q)
