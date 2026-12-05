"""One finite own-character reaction to this frame's defeated enemies.

The caller owns hostility/causation decisions. Cache completion cannot replay
an old defeat. This module does not change damage, rewards, saves or controls.
"""
from . import sonidos_personaje as S, voces_dialogo, vozgen

SONIDO = '_voz_risa_personaje'


def _estado(app):
    s = getattr(app, '_risa_personaje', None)
    if s is None:
        s = dict(canal=None, contexto=None, partida=None, solicitudes={}, cuantos=0)
        app._risa_personaje = s
    return s


def _contexto(p):
    j = p.j
    return (p, j, j.personaje, j.nombre, j.apellido, j.genero,
            getattr(j, 'voz', 'dani'), getattr(j, 'nombre_dicho', ''),
            bool(p.cfg['voces_propias']), S.idiomas())


def _permitido(p):
    app = p.app
    return (getattr(app, 'partida', None) is p and p.j.salud > 0
            and not getattr(p, 'en_servidor', False) and p.cfg['voces_grabadas']
            and (getattr(app, 'con_foco', True) or not p.cfg['callar_sin_foco']))


def _ocupado(s):
    # parar() begins a fade; activo is already false before audio has finished.
    return s['canal'] is not None and not s['canal'].fin


def _voz_prioritaria(app):
    canal = getattr(app, '_canal_prueba_personaje', None)
    return getattr(app, '_sonido_prueba', None) is not None or (canal is not None and not canal.fin)


def _ceder(s):
    s['cuantos'] = 0
    if _ocupado(s) and s['canal'].activo:
        s['canal'].parar()


def _pantalla_juego(p):
    """Only the current player or that player's actual live indoor scene."""
    if not p.app.pila:
        return False
    cima = p.app.pila[-1]
    if cima is p:
        return True
    from .combate_interiores import Escena
    return (isinstance(cima, Escena) and cima is getattr(p, '_combate_interior', None)
            and cima.p is p and not cima.terminada and cima._recinto_control)


def _invalidar(s):
    _ceder(s)
    s['contexto'] = s['partida'] = None
    s['solicitudes'] = {}


def cerrar(p):
    s = getattr(p.app, '_risa_personaje', None)
    if s is not None and s['partida'] is p:
        _invalidar(s)


def recuperado(q):
    """The combat owner calls this only after the defeat episode truly ends."""
    q._risa_derrota_consumida = False


def _preparar(p, s):
    contexto = _contexto(p)
    if s['contexto'] == contexto:
        return
    _invalidar(s)
    s['contexto'], s['partida'] = contexto, p
    pj, rep = vozgen.Personaje.de_jugador(p.j), vozgen.reparto()
    if p.j.personaje not in (*vozgen.VOCES_PROTA, 'propio'):
        return
    voz = voces_dialogo._voz(p, vozgen.PROTA, rep)
    cod = contexto[-1][2]
    # Vocalizations only; audible quality must be accepted using native Phonon.
    textos = ('¡Ja, ja, ja!', '¡Ja, ja, ja! ¡Ja, ja, ja, ja!') if cod == 'es' else (
        'Ha, ha, ha!', 'Ha, ha, ha! Ha, ha, ha, ha!')
    valido = lambda: (_permitido(p) and s['contexto'] == contexto and _contexto(p) == contexto)
    generar = lambda: bool(p.cfg['voces_propias'] and not getattr(p.app, 'pruebas', False))
    for estilo, texto in zip(('corta', 'grupo'), textos):
        f = S.frase(pj, voz, texto, tipo='risa', estilo=estilo, idioma=cod)
        if f is not None:
            s['solicitudes'][estilo] = S.Peticion(f, valido, generar)


def enemigo_derrotado(p, q):
    """Called once a hostile really becomes downed by this player's action."""
    if getattr(q, '_risa_derrota_consumida', False):
        return False
    q._risa_derrota_consumida = True
    s = _estado(p.app)
    if (not _permitido(p) or not _pantalla_juego(p) or _voz_prioritaria(p.app)
            or _ocupado(s) or s['contexto'] != _contexto(p)):
        return False
    # Unready events are discarded, not held until generation finishes.
    if not any(r.datos is not None for r in s['solicitudes'].values()):
        return False
    s['cuantos'] = min(1000, s['cuantos'] + 1)
    return True


def paso(app):
    """Call after the top screen update; independent of world dt and pausing."""
    S.paso_prueba(app)
    s = _estado(app)
    p = getattr(app, 'partida', None)
    if p is None or not _permitido(p):
        _invalidar(s)
        return
    _preparar(p, s)
    if not _pantalla_juego(p) or _voz_prioritaria(app):
        _ceder(s)
        return
    cuantos, s['cuantos'] = s['cuantos'], 0
    if not cuantos or _ocupado(s) or not _pantalla_juego(p):
        return
    estilo = 'corta' if cuantos == 1 else 'grupo'
    solicitud = s['solicitudes'].get(estilo)
    if solicitud is None or solicitud.datos is None:
        return
    app.mez.registrar(SONIDO, solicitud.datos)
    s['canal'] = app.mez.sonar(SONIDO, cat='interfaz', tono=1.0, bucle=False)
