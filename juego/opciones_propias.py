"""Las opciones propias de cada partida (propuesta del foro).

Con la opción «Opciones propias de cada partida» (Opciones, Partidas guardadas; apagada de serie), las opciones de juego
(las de opciones_dep.FOTO: dificultad, vida realista, policía, trucos...) son de cada partida: al empezar una partida
nueva toma las generales; al cargar una de una ranura, las que se guardaron con ella; y lo que cambies mientras juegas
vale solo para esa partida y se guarda con ella al guardarla. Las generales no se tocan: son las que se escriben en el
archivo de opciones y las que toma la partida nueva. Las de sonido, voz, teclas, idioma, accesibilidad y red siguen
siendo de todas las partidas.

Cómo se hace: mientras juegas una partida con sus opciones, `cfg.v` tiene las suyas, que es lo que lee todo el juego, y
`cfg.generales` guarda aparte las generales de esas claves; `Config.guardar` escribe las generales encima. Al volver al
menú principal, o al apagar la opción, `cfg.v` recupera las generales. En un servidor en línea no hay opciones propias:
manda el servidor, como siempre.
"""
from .config import OPCIONES, POR_DEFECTO
from .i18n import tr
from .menus import Menu, Opcion
from . import menus_partidas, opciones_dep


def activo(cfg):
    return bool(cfg["opciones_propias"])


def en_marcha(cfg):
    """¿Juegas ahora una partida con sus propias opciones (las generales están aparte)?"""
    return getattr(cfg, "generales", None) is not None


def de_partida(app):
    """¿Lo que cambies en las opciones de juego vale solo para la partida que juegas?"""
    return activo(app.cfg) and en_marcha(app.cfg) and getattr(app, "partida", None) is not None


def _copia(v):
    return list(v) if isinstance(v, list) else dict(v) if isinstance(v, dict) else v


def _claves():
    return [k for k in opciones_dep.FOTO if k in POR_DEFECTO]


def _valida(k, v):
    if k not in POR_DEFECTO or not isinstance(v, type(POR_DEFECTO[k])):
        return False
    return k not in OPCIONES or v in OPCIONES[k]


def _poner(cfg, valores):
    """Pone en la partida las opciones de juego válidas de `valores`. Devuelve las claves que han cambiado."""
    cambiadas = []
    if not isinstance(valores, dict):
        return cambiadas
    for k in _claves():
        if k in valores and _valida(k, valores[k]) and valores[k] != cfg.v[k]:
            cfg.v[k] = _copia(valores[k])
            cambiadas.append(k)
    return cambiadas


def quitar(app):
    """Vuelve a las opciones generales: al menú principal, al apagar la opción o al entrar en un servidor."""
    cfg = app.cfg
    if en_marcha(cfg):
        cfg.v.update({k: _copia(v) for k, v in cfg.generales.items()})
        cfg.generales = None


def al_empezar(app, guardado, sigue=False):
    """Antes de crear la partida (App.empezar_partida). Una partida nueva parte de las generales; una cargada, de las suyas
    (una guardada sin ellas, también de las generales). Con `sigue` (un sueño, el cambio de protagonista) es la misma
    partida: se queda con las que tiene."""
    cfg = app.cfg
    if getattr(app, "enlace", None) is not None or not activo(cfg):
        quitar(app)
        return
    if sigue and en_marcha(cfg):
        return
    quitar(app)
    cfg.generales = {k: _copia(cfg.v[k]) for k in _claves()}
    _poner(cfg, guardado.get("opciones_juego") if isinstance(guardado, dict) else None)


def distintas(cfg):
    """Las opciones de juego de la partida que son otras que las generales."""
    if not en_marcha(cfg):
        return []
    return [k for k, v in cfg.generales.items() if cfg.v.get(k) != v]


def aviso_al_cargar(app, guardado):
    """Lo que se dice al cargar una partida con la opción puesta, detrás de «Partida cargada»."""
    if not de_partida(app):
        return ""
    if not isinstance(guardado.get("opciones_juego") if isinstance(guardado, dict) else None, dict):
        return tr("Esta partida no tenía sus propias opciones de juego: empieza con las generales y desde ahora guarda las suyas.")
    n = len(distintas(app.cfg))
    if not n:
        return ""
    return (tr("Juegas con las opciones propias de esta partida: 1 es distinta de las generales.") if n == 1
            else tr("Juegas con las opciones propias de esta partida: {n} son distintas de las generales.").format(n=n))


def al_cambiar(app):
    """Al encender o apagar la opción. Encendida en mitad de una partida, sus opciones son las de ahora; apagada, la partida
    vuelve a las generales."""
    p = getattr(app, "partida", None)
    if not activo(app.cfg):
        quitar(app)
    elif p is not None and not en_marcha(app.cfg) and not getattr(p, "en_servidor", False) and getattr(app, "enlace", None) is None:
        app.cfg.generales = {k: _copia(app.cfg.v[k]) for k in _claves()}
    app.cfg.guardar()


# ====================================================================== lo que se ve en Opciones
def titulo(app):
    """El título del menú de Opciones: dice si lo que cambias es de esta partida o general."""
    if not activo(app.cfg):
        return tr("Opciones")
    if de_partida(app):
        return tr("Opciones de esta partida: las de juego que cambies valen solo para ella y se guardan con ella; "
                  "las de sonido, voz, teclas y las demás generales, para todas")
    if getattr(app, "partida", None) is not None:
        return tr("Opciones generales: en un servidor en línea no hay opciones propias de cada partida")
    return tr("Opciones generales: las de juego que cambies aquí son las que toma cada partida nueva")


def marcar_ayudas(app, registro):
    """Con la opción puesta, la ayuda F1 de cada opción dice si es de cada partida o de todas."""
    for o, _ in registro.todas():
        k = getattr(o, "clave", None)
        if not k or k not in POR_DEFECTO or k == "opciones_propias":
            continue
        base = o.ayuda or ""

        def ayuda(base=base, propia=(k in opciones_dep.FOTO)):
            if not activo(app.cfg):
                return base
            if not propia:
                extra = tr("Es una opción general: vale igual en todas tus partidas.")
            elif de_partida(app):
                extra = tr("Es una opción de cada partida: la cambias solo en la que juegas, y se guarda con ella.")
            else:
                extra = tr("Es una opción de cada partida: aquí cambias la general, la que toma cada partida nueva.")
            return (base + " " + extra).strip()
        o.ayuda = ayuda


def opciones(app, si_no, Depende):
    """Las de Opciones, Partidas guardadas: la opción y, jugando con ella, pasar las de la partida a generales, volver a
    las generales y copiar las de otra partida guardada."""
    EN_PARTIDA = Depende("opciones_propias", cuando=lambda c: de_partida(app))
    return [
        si_no("opciones_propias", tr("Opciones propias de cada partida"),
              tr("Con no, que es lo de serie, tus opciones valen para todas tus partidas. Con sí, cada partida tiene sus propias opciones de juego: "
                 "la dificultad, la vida realista, la policía, el combustible, los trucos y Permitir trucos, y las demás que cambian cómo se juega. "
                 "Una partida nueva empieza con las generales; al cargar una partida guardada se ponen las suyas; y lo que cambies mientras la juegas "
                 "vale solo para ella y se guarda con ella al guardarla. Así puedes tener una partida seria y otra con trucos sin que se mezclen. "
                 "Lo que cambies en el menú principal, sin partida, son las generales. Las de sonido, voz, teclas, mando, idioma, accesibilidad, "
                 "la pantalla, el contenido para adultos y jugar en línea son siempre de todas. Una partida guardada sin sus opciones carga con las generales. "
                 "En un servidor en línea no cuenta: manda el servidor. Si la apagas jugando, la partida vuelve a las generales. "
                 "Con esta opción puesta, el título de Opciones dice si cambias las de esta partida o las generales, y F1 en cada opción dice de cuáles es."),
              al_cambiar=lambda: al_cambiar(app)),
        opciones_dep.marcar(Opcion(lambda: tr("Volver a las opciones generales en esta partida: {n} distintas").format(n=len(distintas(app.cfg))),
                                   lambda: volver_a_las_generales(app),
                                   ayuda=tr("Pone en la partida que juegas las opciones de juego generales, y dice cuáles cambia. Se guardan con ella al guardarla.")),
                            None, tr("Volver a las opciones generales en esta partida"), EN_PARTIDA),
        opciones_dep.marcar(Opcion(tr("Hacer generales las opciones de esta partida"), lambda: hacer_generales(app),
                                   ayuda=tr("Las opciones de juego de la partida que juegas pasan a ser las generales: las que toma cada partida nueva y las que "
                                            "valen sin partida. Las otras partidas guardadas conservan las suyas.")),
                            None, tr("Hacer generales las opciones de esta partida"), EN_PARTIDA),
        opciones_dep.marcar(Opcion(tr("Copiar en esta partida las opciones de otra partida guardada"), lambda: menu_copiar(app),
                                   ayuda=tr("Eliges una ranura y la partida que juegas toma las opciones de juego que se guardaron con aquella. "
                                            "Sirve, por ejemplo, para empezar una partida nueva como otra que ya tienes.")),
                            None, tr("Copiar en esta partida las opciones de otra partida guardada"), EN_PARTIDA),
    ]


def _aplicar(app, valores):
    antes = {k: _copia(app.cfg.v[k]) for k in _claves()}
    cambiadas = _poner(app.cfg, valores)
    if not cambiadas:
        app.son("error")
        app.decir(tr("No cambia nada: esta partida ya tiene esas opciones de juego."), True)
        return
    texto = _describir_cambio(app, cambiadas, antes)
    app.son("guardado")
    app.decir(tr("Hecho, en esta partida: {texto}.").format(texto=texto) if texto else tr("Hecho."), True)


def _describir_cambio(app, claves, antes):
    """Cómo quedan las opciones cambiadas, «X: nuevo, en lugar de viejo»: describir pone por un momento lo viejo en cfg."""
    nuevas = {k: app.cfg.v[k] for k in claves}
    for k in claves:
        app.cfg.v[k] = antes[k]
    try:
        return opciones_dep.describir(app, nuevas, claves, puestas=True)
    finally:
        for k in claves:
            app.cfg.v[k] = nuevas[k]


def volver_a_las_generales(app):
    if not de_partida(app):
        return
    _aplicar(app, app.cfg.generales)


def hacer_generales(app):
    if not de_partida(app):
        return
    cfg = app.cfg
    n = len(distintas(cfg))
    cfg.generales = {k: _copia(cfg.v[k]) for k in _claves()}
    cfg.guardar()
    app.son("guardado")
    app.decir((tr("Hecho: las opciones de juego de esta partida son ahora las generales. No había ninguna distinta.") if not n else
               tr("Hecho: las opciones de juego de esta partida son ahora las generales; han cambiado {n}.").format(n=n)), True)


def menu_copiar(app):
    if not de_partida(app):
        return
    p = app.partida

    def copiar(d):
        def f():
            app.cerrar(m)
            _aplicar(app, d.get("opciones_juego"))
        return f
    ops = []
    for r in menus_partidas.NUMERADAS:
        d = menus_partidas.leer_ranura(r)
        if not d or not isinstance(d.get("opciones_juego"), dict):
            continue
        if d.get("id_partida") and d.get("id_partida") == getattr(p, "id_partida", None):
            continue                                       # la misma partida que juegas
        ops.append(Opcion(menus_partidas.texto_ranura(r, p), copiar(d),
                          ayuda=tr("La partida que juegas toma las opciones de juego con las que se guardó esta. Las de esta ranura no se tocan.")))
    if not ops:
        app.son("error")
        app.decir(tr("No hay otra partida guardada con sus opciones de juego. Las partidas guardan las suyas al guardarlas."), True)
        return
    m = Menu(app, tr("Copiar en esta partida las opciones de otra. Elige la partida"), ops)
    app.abrir(m)
