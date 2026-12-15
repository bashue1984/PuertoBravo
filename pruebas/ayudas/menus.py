"""El menú de Opciones manejado como lo haría una persona: abrirlo, entrar en la sección, ir a la opción con las flechas y
cambiarla con la flecha derecha. Sirve para probar que una opción está de verdad en el menú y que cambia su ajuste, en vez
de buscar su nombre en el código fuente.

    from ayudas.menus import opciones_del_menu, cambiar_opcion

    ops = opciones_del_menu(robot)             # {clave: Opcion} de todo el menú, sin abrir nada
    r = cambiar_opcion(robot, "vida_iglesias") # abre Opciones, entra en la sección, pulsa la flecha derecha y vuelve
    assert r.antes is True and r.despues is False

Funciona desde el menú principal y desde una partida (Escape abre la pausa y de ahí se entra en Opciones)."""
import pygame

from juego.i18n import tr
from juego.menus import Menu


def _cima(robot):
    return robot.app.pila[-1]


def _ir_a(robot, menu, opcion, que):
    """Baja con la flecha hasta `opcion` en `menu`, como el jugador. Falla si no está entre las que se ven."""
    if opcion not in menu.opciones:
        d = getattr(opcion, "depende", None)
        madres = sorted(getattr(d, "madres", None) or []) if d is not None else []
        raise AssertionError(f"{que} no se ve en «{menu.titulo}»" + (f": depende de {madres}, pásalas en con=" if madres else ""))
    for _ in range(len(menu.opciones) + 1):
        if menu.opciones[menu.i] is opcion:
            return
        robot.tecla(pygame.K_DOWN)
    raise AssertionError(f"No se llega con las flechas a {que} en «{menu.titulo}»")


def abrir_opciones(robot):
    """Abre el menú de Opciones desde el menú principal o desde la partida (con Escape, en la pausa) y lo devuelve."""
    app = robot.app
    if robot.p is not None and _cima(robot) is robot.p:
        robot.tecla(pygame.K_ESCAPE)                          # la pausa
    m = _cima(robot)
    assert isinstance(m, Menu), f"No hay un menú en pantalla: {m!r}"
    o = next((o for o in m.opciones if o.texto == tr("Opciones")), None)
    assert o is not None, f"«{m.titulo}» no tiene la opción Opciones"
    _ir_a(robot, m, o, "Opciones")
    robot.tecla(pygame.K_RETURN)
    op = _cima(robot)
    assert isinstance(op, Menu) and op.titulo.startswith(tr("Opciones")) and getattr(op, "registro", None) is not None, op
    assert app.pila[-1] is op
    return op


def _camino(opciones, clave=None, cumple=None):
    """El camino de opciones desde la raíz hasta la que cambia `clave` (o la primera que `cumple`), entrando en las
    secciones (o.hijas)."""
    for o in opciones:
        if (cumple(o) if cumple else getattr(o, "clave", None) == clave and getattr(o, "ajuste", None)):
            return [o]
        hijas = getattr(o, "hijas", None)
        if hijas:
            resto = _camino(hijas, clave, cumple)
            if resto:
                return [o] + resto
    return None


def entrar_en_opciones(robot, empieza):
    """Abre Opciones y, con las flechas e Intro, entra en la opción cuyo texto empieza por `empieza` (en la sección que
    sea): para las que abren su propio menú, como Mando o Actualizaciones. Devuelve lo que queda abierto encima."""
    raiz = abrir_opciones(robot)
    camino = _camino(raiz.opciones, cumple=lambda o: o.texto.startswith(empieza))
    assert camino, f"No hay ninguna opción «{empieza}» en Opciones"
    m = raiz
    for o in camino:
        _ir_a(robot, m, o, f"«{o.texto}»")
        robot.tecla(pygame.K_RETURN)
        m = _cima(robot)
    return m


def elegir(robot, empieza, tecla=pygame.K_RETURN):
    """En el menú de arriba, baja con las flechas hasta la opción que empieza por `empieza` y pulsa `tecla`."""
    m = _cima(robot)
    assert isinstance(m, Menu), m
    o = next((o for o in m.opciones if o.texto.startswith(empieza)), None)
    assert o is not None, f"«{m.titulo}» no tiene «{empieza}»: {[x.texto for x in m.opciones]}"
    _ir_a(robot, m, o, f"«{empieza}»")
    robot.tecla(tecla)
    return o


def opciones_del_menu(robot):
    """{clave: opción} de todas las opciones del menú de Opciones que cambian un ajuste, con sus secciones, tal como
    las construye el juego para el jugador (sin abrir nada)."""
    from juego import menus_juego
    m = menus_juego.opciones(robot.app, abrir=False)
    vistas = {}

    def recorrer(ops):
        for o in ops:
            if getattr(o, "clave", None) and getattr(o, "ajuste", None):
                vistas.setdefault(o.clave, o)
            if getattr(o, "hijas", None):
                recorrer(o.hijas)
    recorrer(m.opciones)
    return vistas


def secciones_del_menu(robot):
    """[(título de la sección, [claves en el orden en que salen])] del menú de Opciones, con las subsecciones aparte."""
    from juego import menus_juego
    m = menus_juego.opciones(robot.app, abrir=False)
    secciones = []

    def recorrer(titulo, ops):
        claves = []
        for o in ops:
            if getattr(o, "hijas", None):
                recorrer(o.texto, o.hijas)
            elif getattr(o, "clave", None):
                claves.append(o.clave)
        if titulo is not None:
            secciones.append((titulo, claves))
    recorrer(None, m.opciones)
    return secciones


def textos_del_menu(robot):
    """Todo lo que dice el menú de Opciones: el texto y la ayuda F1 de cada opción y de cada sección, en un solo texto."""
    from juego import menus_juego
    m = menus_juego.opciones(robot.app, abrir=False)
    partes = []

    def recorrer(ops):
        for o in ops:
            partes.append(o.texto)
            ayuda = o.ayuda() if callable(o.ayuda) else o.ayuda
            partes.append(ayuda or "")
            if getattr(o, "hijas", None):
                recorrer(o.hijas)
    recorrer(m.opciones)
    return "\n".join(partes)


class Cambio:
    """Lo que ha pasado al cambiar una opción en el menú."""

    def __init__(self, clave, antes, despues, texto_antes, texto_despues, ayuda, seccion):
        self.clave, self.antes, self.despues = clave, antes, despues
        self.texto_antes, self.texto_despues, self.ayuda, self.seccion = texto_antes, texto_despues, ayuda, seccion

    def __repr__(self):
        return f"Cambio({self.clave}: {self.antes!r} -> {self.despues!r}, «{self.texto_despues}», sección «{self.seccion}»)"


def _cerrar_hasta(robot, altura):
    """Cierra con Escape lo que se haya abierto encima (la sección, Opciones y, en una partida, la pausa). Lo que no se
    deja cerrar con Escape (una pregunta sin salida) se cierra a mano, para que una prueba fallida no deje menús abiertos."""
    app = robot.app
    for _ in range(12):
        if len(app.pila) <= altura:
            return
        antes = len(app.pila)
        robot.tecla(pygame.K_ESCAPE)
        if len(app.pila) >= antes:
            app.cerrar(app.pila[-1])


def cambiar_opcion(robot, clave, veces=1, deshacer=True, con=None):
    """Con `con` ({clave: valor}), antes pone esas otras opciones, de las que depende que esta se vea; al acabar las deja
    como estaban. Abre Opciones, entra en la sección (y subsección) de `clave` con Intro, va a la opción con las flechas, pulsa
    la flecha derecha `veces` veces (la izquierda, si ya está al máximo) y comprueba que el ajuste ha cambiado y que la opción dice su valor nuevo. Con
    deshacer, lo vuelve a dejar como estaba con la flecha izquierda. Cierra los menús que ha abierto con Escape, también
    si algo falla. Devuelve un Cambio."""
    app = robot.app
    altura = len(app.pila)
    previas = {k: app.cfg[k] for k in (con or {})}
    for k, v in (con or {}).items():
        app.cfg[k] = v
    try:
        raiz = abrir_opciones(robot)
        camino = _camino(raiz.opciones, clave)
        assert camino, f"La opción {clave} no está en el menú de Opciones"
        m, seccion = raiz, raiz.titulo
        for o in camino[:-1]:
            _ir_a(robot, m, o, f"la sección «{o.texto}»")
            robot.tecla(pygame.K_RETURN)
            assert _cima(robot) is not m, f"Intro en «{o.texto}» no abre la sección"
            m, seccion = _cima(robot), o.texto
        o = camino[-1]
        _ir_a(robot, m, o, f"la opción {clave}")
        antes, texto_antes = app.cfg[clave], o.texto
        sube, baja = pygame.K_RIGHT, pygame.K_LEFT
        for n in range(veces):
            robot.tecla(sube)
            if n == 0 and app.cfg[clave] == antes:            # un volumen ya al máximo: se baja
                sube, baja = pygame.K_LEFT, pygame.K_RIGHT
                robot.tecla(sube)
        assert _cima(robot) is m, f"La flecha derecha en {clave} abre otra cosa: «{getattr(_cima(robot), 'titulo', '')}»"
        despues, texto_despues = app.cfg[clave], o.texto
        assert despues != antes, f"Las flechas en {clave} no cambian el ajuste ({antes!r})"
        assert texto_despues != texto_antes, f"La opción {clave} no dice su valor nuevo: «{texto_despues}»"
        if deshacer:
            for _ in range(veces):
                robot.tecla(baja)
            assert app.cfg[clave] == antes, f"La flecha contraria no devuelve {clave} a {antes!r}"
    finally:
        _cerrar_hasta(robot, altura)
        for k, v in previas.items():
            app.cfg[k] = v
    assert len(app.pila) == altura, f"Quedan menús abiertos: {[getattr(x, 'titulo', x) for x in app.pila]}"
    return Cambio(clave, antes, despues, texto_antes, texto_despues, o.ayuda, seccion)


def cambiar_opciones(robot, claves, con=None):
    """cambiar_opcion con cada una de `claves`, con las mismas opciones madre puestas. Devuelve {clave: Cambio}."""
    return {k: cambiar_opcion(robot, k, con=con) for k in claves}
