"""Permisos de observación en las superficies nativas de acciones y menús."""
from functools import wraps

from .i18n import tr


def observador(app):
    p = getattr(app, "partida", None)
    sistema = getattr(getattr(p, "sis", None), "espiritu", None)
    return bool(sistema is not None and sistema.observador())


def denegar(app):
    app.decir(tr("Como espíritu observador puedes mirar y viajar. Reencarna o activa los poderes del espíritu para actuar."), True)
    return False


def permitir(app, funcion, *args, **kw):
    """Ámbito explícito de menús informativos; nunca habilita acciones físicas."""
    previo = getattr(app, "_espiritu_menus_permitidos", 0)
    app._espiritu_menus_permitidos = previo + 1
    try:
        return funcion(*args, **kw)
    finally:
        app._espiritu_menus_permitidos = previo


def proteger(app, funcion, lectura=False):
    if funcion is None:
        return None
    if getattr(funcion, "_espiritu_app", None) is app:
        return funcion
    lectura = bool(lectura or getattr(app, "_espiritu_menus_permitidos", 0))
    p = getattr(app, "partida", None)
    jugador = getattr(p, "j", None)
    comunidad = getattr(jugador, "comunidad", None)
    ciclo = getattr(comunidad, "ciclo_vida", {})
    cuerpo = ciclo.get("jugador", {}).get("id")

    @wraps(funcion)
    def protegida(*args, **kw):
        if p is not None and (getattr(app, "partida", None) is not p or p.j is not jugador):
            return False
        actual = getattr(getattr(jugador, "comunidad", None), "ciclo_vida", {})
        if cuerpo is not None and actual.get("jugador", {}).get("id") != cuerpo:
            return False
        if observador(app) and not lectura:
            return denegar(app)
        if lectura:
            return permitir(app, funcion, *args, **kw)
        return funcion(*args, **kw)
    protegida._espiritu_app = app
    return protegida
