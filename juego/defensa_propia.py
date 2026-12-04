"""Legitimidad por agresor real; independiente del autor físico del daño."""


def local(p):
    return not (getattr(p, "en_servidor", False)
                or getattr(p, "online_activo", lambda: False)()
                or getattr(p, "es_anfitrion", lambda: False)()
                or getattr(getattr(p, "app", None), "enlace", None))


def recibir(p, q):
    """Se llama al atacar al jugador, antes del acierto o de devolver el tiro.

    No adivina el atacante por su profesión, hostilidad o cercanía. Una
    provocación previa del jugador no se convierte después en defensa propia.
    Los dos indicadores son datos del actor y sobreviven a sus guardados.
    """
    from . import justicia_npc
    justicia_npc.registrar(p, q, p.j, tipo="ataque")
    if not local(p) or not p.cfg["defensa_propia"] or q is None or q is p.j or getattr(q, "muerto", False):
        return False
    if getattr(q, "provocado", False) or getattr(q, "deportivo", False) or getattr(q, "inofensivo", False):
        return False
    q.agresor = True
    return True


def legitima(p, q):
    if q is None or not p.cfg["defensa_propia"]:
        return False
    # La red conserva sus reglas y mensajes anteriores.
    if not local(p):
        return bool(getattr(q, "agresor", False))
    return bool(getattr(q, "agresor", False) and not getattr(q, "provocado", False))


def iniciar(p, q):
    """Captura el motivo antes de herir/matar; también un tiro fallido inicia una pelea."""
    defensa = legitima(p, q) if q is not None and not getattr(q, "muerto", False) else False
    if local(p) and q is not None and q is not p.j and not getattr(q, "muerto", False) and not getattr(p, "_riesgo_sin_testigo", False):
        if not getattr(q, "agresor", False):
            q.provocado = True
    return defensa


def uso(p, dato):
    """Un lanzamiento conserva su motivo aunque el último agresor ya haya caído."""
    return bool(local(p) and p.cfg["defensa_propia"] and dato.get("defensa_uso") is True)
