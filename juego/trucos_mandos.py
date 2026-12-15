"""Pulsaciones deliberadas y repetición a la cadencia del arma, solo en local."""


from . import puesto_fijo


def ataque(p, ev):
    """Una pulsación nueva puede saltarse la espera de un arma manual."""
    a = p.arma()
    nueva = getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False))
    if puesto_fijo.techo(p) or puesto_fijo.quieto(p):
        if nueva:
            p.atacar()
        return
    if nueva and not a.get("automatica") and p.truco("ataques_manuales_libres"):
        p.j.t_ataque = 0.0
    if nueva:
        p.pulsar_disparo()
    elif not (p.cfg["disparo_alterno"] and a.get("automatica")):
        p.atacar()


def repetir(p):
    """Mantener nunca anula una espera; las automáticas conservan su ritmo."""
    return bool(p.arma().get("automatica") or p.truco("ataques_manuales_libres"))
