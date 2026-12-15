"""Consultas del controlador corporal sin importar sus adaptadores."""
def sistema(p):
    return getattr(getattr(p, "sis", None), "posesion", None)


def activa(p):
    s = sistema(p)
    return bool(s is not None and s.activa())


def actor(p):
    s = sistema(p)
    return s.actor() if s is not None else None


def firma(p):
    s = sistema(p)
    return s.generacion if s is not None else None


def controlado(p, q):
    return q is not None and actor(p) is q


def dirigido(p, q):
    s = sistema(p)
    return bool(q is not None and s is not None and s.actor() is q and not s.supervisando()
                and not getattr(s, "_retorno_forzoso", False))
