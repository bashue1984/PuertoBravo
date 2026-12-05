"""Notifica la causa del golpe letal, nunca una etiqueta de daño histórico."""


def baja(p, q, causa_jugador, autor=None):
    if not getattr(q, "muerto", False):
        return
    from . import defensa_propia, sucesion_laboral
    if not defensa_propia.local(p):
        return
    # Una llamada repetida no puede reclasificar la causa de una muerte.
    if getattr(q, "_causa_baja_notificada", False):
        return
    q._causa_baja_notificada = True
    q._causa_baja_jugador = causa_jugador
    from . import reacciones_derrota
    reacciones_derrota.baja(p, q, causa_jugador, autor)
    from . import misiones_captura
    misiones_captura.baja(p, q, causa_jugador)
    sucesion_laboral.baja(p, q, causa_jugador, autor=autor)
    from . import familia_cuidados
    familia_cuidados.baja(p, q, causa_jugador, autor=autor)
    from . import ciclo_vida
    ciclo_vida.baja(p, q, causa_jugador, autor=autor)
