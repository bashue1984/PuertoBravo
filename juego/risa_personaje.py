"""Finite own-character reactions and explicitly requested voice actions.

The combat caller owns hostility/causation decisions. Cache completion cannot
replay an old event. Voice actions do not fabricate a defeat or combat reward.
"""
from . import sonidos_personaje as S, voces_dialogo, vozgen, estres_personas as EP
from .i18n import tr

SONIDO = '_voz_risa_personaje'


def _estado(app):
    s = getattr(app, '_risa_personaje', None)
    if s is None:
        s = dict(canal=None, contexto=None, partida=None, solicitudes={}, cuantos=0, grito=None, generico=False)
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
    s['grito'] = None
    s['generico'] = False
    s['escena_risa'] = s['contexto_risa'] = None


def _actor(p):
    from .reacciones_derrota import incapacitado
    return (getattr(p.app, 'partida', None) is p and p.j.salud > 0
            and not getattr(p.j, 'muerto', False) and not incapacitado(p.j)
            and not getattr(p, 'transicion', False) and _pantalla_juego(p)
            and (getattr(p.app, 'con_foco', True) or not p.cfg['callar_sin_foco']))


def _sonar(p, s, solicitud, *, tipo='risa'):
    if solicitud is None or solicitud.datos is None or _ocupado(s):
        return False
    recibo = EP.preparar_alivio(p) if tipo == 'risa' else None
    p.app.mez.registrar(SONIDO, solicitud.datos)
    s['canal'] = p.app.mez.sonar(SONIDO, cat='interfaz', tono=1.0, bucle=False)
    s['generico'] = False
    sono = s['canal'] is not None and s['canal'].activo
    if sono and recibo is not None:
        EP.aliviar_actividad(p, recibo)
    return sono


def _escena_risa_valida(p, escena):
    if (getattr(p.app, 'partida', None) is not p or p.j.salud <= 0
            or getattr(p.j, 'muerto', False)
            or not (getattr(p.app, 'con_foco', True) or not p.cfg['callar_sin_foco'])):
        return False
    if escena is p:
        return _actor(p)
    return (getattr(escena, 'p', None) is p and not getattr(escena, 'acabado', True)
            and bool(p.app.pila) and p.app.pila[-1] is escena)


def efecto(p, reproducir, *, escena=None):
    """Risa real del protagonista en una acción nativa, con su sonido existente."""
    escena = p if escena is None else escena
    s = _estado(p.app)
    if not _escena_risa_valida(p, escena) or _ocupado(s) or _voz_prioritaria(p.app):
        return False
    recibo = EP.preparar_alivio(p)
    contexto = _contexto(p)
    canal = reproducir()
    if canal is None or not canal.activo:
        return False
    s['canal'], s['partida'], s['generico'] = canal, p, True
    s['escena_risa'], s['contexto_risa'] = escena, contexto
    s['cuantos'] = 0
    EP.aliviar_actividad(p, recibo)
    return True


def accion(p, tipo):
    """An explicit live player action, never a synthetic defeat or deferred replay."""
    if tipo not in ('risa', 'grito') or not _actor(p):
        return False
    s = _estado(p.app)
    if _ocupado(s) or _voz_prioritaria(p.app):
        return _gritar(p) if tipo == 'grito' else False
    disponible = _permitido(p)
    if disponible:
        _preparar(p, s)
    solicitud = s['solicitudes'].get('corta') if tipo == 'risa' else s.get('grito')
    if disponible and tipo == 'grito' and solicitud is None:
        contexto = _contexto(p)
        pj = vozgen.Personaje.de_jugador(p.j)
        voz = voces_dialogo._voz(p, vozgen.PROTA, vozgen.reparto())
        texto = '¡Eh! ¡Aparta!' if contexto[-1][2] == 'es' else 'Hey! Move aside!'
        f = S.frase(pj, voz, texto, tipo='grito', estilo='llamada', idioma=contexto[-1][2])
        if f is not None:
            valido = lambda: (_permitido(p) and s['contexto'] == contexto and _contexto(p) == contexto)
            generar = lambda: bool(p.cfg['voces_propias'] and not getattr(p.app, 'pruebas', False))
            solicitud = s['grito'] = S.Peticion(f, valido, generar)
    sono = disponible and _sonar(p, s, solicitud, tipo=tipo)
    if tipo == 'risa':
        if not sono:
            p.decir(tr('La risa del personaje todavía no está disponible. Vuelve a pulsar cuando esté preparada.'), True)
        return bool(sono)
    if not sono:
        # The existing generic shout remains a truthful fallback, not generated speech.
        s['canal'] = p.son('grito', vol=0.5)
        s['partida'], s['generico'] = p, True
        s['cuantos'] = 0
    return _gritar(p)


def _gritar(p):
    """Audio never blocks the existing shout/stop-order gameplay or its cooldown."""
    p.sv_ruido('grito')
    if not (p.dar_alto() or p.caza_alto()):
        x, y = p.pos()
        for q in p.personas:
            if q.tipo == 'civil' and not q.muerto and q.dist(x, y) < 15:
                p.asustar(q, 6, grito=0.25)
    return True


def opciones_menu(p, cerrar, vehiculo=None):
    """A captured current vehicle cannot voice-act after a load or vehicle change."""
    from .menus import Opcion
    def hacer(tipo):
        def ejecutar():
            if p.app.partida is not p or (vehiculo is not None and p.j.veh is not vehiculo):
                return
            cerrar()
            if _pantalla_juego(p) and p.app.pila[-1] is not p:
                with p.app.pila[-1].contexto():
                    accion(p, tipo)
            else:
                accion(p, tipo)
        return ejecutar
    return [Opcion(tr('Reír con la voz del personaje'), hacer('risa'),
                   ayuda=tr('Una risa breve; espera a que termine antes de repetir.')),
            Opcion(tr('Gritar con la voz del personaje'), hacer('grito'),
                   ayuda=tr('Si la voz todavía no está preparada, suena el grito genérico. No se acumulan repeticiones.'))]


def volver_al_juego(p):
    """Close only menus; never discard an owned indoor scene or an unrelated screen."""
    from .menus import Menu
    if p.app.partida is not p:
        return
    while p.app.pila and isinstance(p.app.pila[-1], Menu):
        p.app.cerrar(p.app.pila[-1])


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
    escena = s.get('escena_risa')
    if escena is not None:
        if (p is s['partida'] and p is not None and _escena_risa_valida(p, escena)
                and s.get('contexto_risa') == _contexto(p) and not _voz_prioritaria(app) and _ocupado(s)):
            return
        _ceder(s)
        s['escena_risa'] = s['contexto_risa'] = None
    if p is None or not _permitido(p):
        if p is not None and s['partida'] is p and s.get('generico') and _actor(p):
            return  # Generic fallback respects the actor/focus/scene, not the TTS preference.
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
    _sonar(p, s, solicitud)
