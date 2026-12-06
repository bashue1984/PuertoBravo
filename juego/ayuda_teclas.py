"""La ayuda de teclas y botones (F1 en el juego, y Ayuda de teclas en el menú), por categorías (1.8.5).

Antes era una sola lista con todas las teclas, larguísima. Ahora se abre un menú de categorías, las mismas de Opciones,
Teclado (moverse, saber dónde estás, destinos y GPS, armas, vehículos, gente y móvil...), cada una con sus teclas; las
de otras pantallas (la cabina del tren, los juegos del tiempo libre, el juicio, la consola, la iglesia, la mina, el
taller...) van en su propio submenú, y los botones del mando en otro. Intro entra; Escape o Volver sube un nivel, y
desde el primero se vuelve a donde se pulsó F1. Si has cambiado una tecla, cada línea dice la tuya. Sigue estando la
lista de siempre, entera, como una opción más.
"""
import re

import pygame

from .i18n import tr
from . import ayuda, teclado
from . import mando as mando_
from .menus import Menu, Opcion

TITULOS = {"general": tr("En cualquier momento"), "pie": tr("A pie"), "coche": tr("Al volante")}
GRUPOS = {"pie": ("pie", "general"), "coche": ("coche", "general"), "todo": ("general", "pie", "coche")}


def _solo():
    return tr("Solo informa: Intro lo vuelve a leer. Las teclas se cambian en Opciones, Teclado: cambiar las teclas.")


def _clave(etiqueta):
    """La tecla por la que se clasifica una línea de la ayuda: la que nombra, o la principal de una combinación
    («Mayúsculas R», la R; «Flechas», las flechas). None si no nombra ninguna conocida."""
    k = teclado._codigo(etiqueta)
    if k is not None:
        return k
    trozos = [t for t in re.split(r"[\s,+/]+", etiqueta.strip()) if t]
    if any(t.lower().startswith(("flecha", "arrow", "strzał", "seta", "mũi", "стрел", "方向")) for t in trozos):
        return pygame.K_UP
    for t in reversed(trozos):
        k = teclado._codigo(t)
        if k is not None:
            return k
    return None


def lineas(cfg, grupos):
    """[(código de la tecla o None, texto)] de las teclas de esos contextos, con la tecla que hayas puesto tú."""
    out = []
    for g in grupos:
        for tecla, que in ayuda.TECLAS[g]:
            k = teclado._codigo(tecla)
            if k is not None and teclado.tecla_de(cfg, k) != k:
                tecla = teclado.nombre(teclado.tecla_de(cfg, k)).capitalize()        # la ayuda dice la tecla que has puesto tú
            out.append((k if k is not None else _clave(tecla), f"{TITULOS[g]}. {tecla}: {que}."))
    return out


def por_categorias(cfg, grupos):
    """[(título, explicación, [textos])]: las teclas de esos contextos, en los bloques de Opciones, Teclado."""
    todas = lineas(cfg, grupos)
    usadas, bloques = set(), []
    for _cid, titulo, que, teclas in teclado.CATEGORIAS:
        dentro = [n for n, (k, _t) in enumerate(todas) if k in teclas and n not in usadas]
        usadas.update(dentro)
        if dentro:
            bloques.append((titulo, que, [todas[n][1] for n in dentro]))
    resto = [t for n, (_k, t) in enumerate(todas) if n not in usadas]
    if resto:
        bloques.append((tr("Otras teclas"), tr("Las que no encajan en ningún otro bloque."), resto))
    return bloques


def otras_pantallas():
    """[(título, explicación, [textos] o [(subtítulo, [textos])])]: las teclas de las pantallas aparte."""
    def f(lista):
        return [f"{tecla}: {que}." for tecla, que in lista]
    a, b = mando_.boton_txt("a"), mando_.boton_txt("b")
    ocio = [(ayuda.TITULOS_OCIO.get(g, g), f(lista)) for g, lista in ayuda.TECLAS_OCIO.items()]
    return [
        (tr("En la cabina de un tren o de un tranvía"), tr("Estas teclas valen dentro de la cabina y no se cambian."), f(ayuda.TECLAS_CABINA)),
        (tr("En los juegos del tiempo libre"), tr("Dentro de cada juego del tiempo libre, F1 dice sus teclas. Con el mando, la cruceta son las flechas, {a} es Intro y {b}, Escape.").format(a=a, b=b), ocio),
        (tr("En el juicio y en las escenas de la cárcel"), tr("El juez de guardia, el juicio, el ingreso, las peleas, las visitas y la fuga. Dentro, F1 dice estas teclas."), f(ayuda.TECLAS_JUSTICIA)),
        (tr("En un juego de la consola"), tr("La consola se compra desde el salón de casa. Dentro de cada juego, F1 dice estas teclas."), f(ayuda.TECLAS_CONSOLA)),
        (tr("En una ceremonia de la iglesia"), tr("La misa, la confesión, la boda, la procesión, el coro, los bautizos y los funerales. Dentro, F1 dice estas teclas. Con el mando, {a} es Intro y {b}, Escape.").format(a=a, b=b),
         f(ayuda.TECLAS_CEREMONIA)),
        (tr("En un partido, una clase, un examen o un audiolibro"), tr("El fútbol en el estadio o por la radio, las clases y los exámenes de la universidad y los libros de la biblioteca. Dentro, F1 dice estas teclas."),
         f(ayuda.TECLAS_ESCENA)),
        (tr("En la mina, el campo y el ferry"), tr("Los turnos de la mina, las faenas del campo y los trabajos del ferry. Dentro, F1 dice las teclas de cada uno."), f(ayuda.TECLAS_FAENA)),
        (tr("En un turno en el taller"), tr("El oficio de mecánico, tu propio taller, las mejoras que montas tú y las restauraciones. Dentro, F1 dice estas teclas."), f(ayuda.TECLAS_TALLER)),
    ]


def _lista(app, titulo, textos, explicacion):
    """Un submenú que solo informa: cada línea, una tecla; al final, Volver."""
    def abrir():
        ops = [Opcion(t, ayuda=explicacion) for t in textos]
        ops.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve a la lista de categorías. Escape hace lo mismo.")))
        m = Menu(app, titulo, ops, intro=tr("{n} teclas. Recorre la lista con las flechas. Escape o Volver, a las categorías").format(n=len(textos)))
        app.abrir(m)
    return abrir


def _grupos(app, titulo, bloques, intro):
    """Un menú de categorías: cada una abre su lista (o, si trae subgrupos, otro menú de categorías)."""
    def abrir():
        ops = []
        for t, explicacion, dentro in bloques:
            if dentro and isinstance(dentro[0], tuple):              # subgrupos: los juegos del tiempo libre
                sub = [(st, explicacion, textos) for st, textos in dentro]
                ops.append(Opcion(tr("{t}: {n}").format(t=t, n=len(sub)), _grupos(app, t, sub, tr("Elige un juego con Intro. Escape o Volver, atrás")), ayuda=explicacion))
            else:
                ops.append(Opcion(tr("{t}: {n} teclas").format(t=t, n=len(dentro)), _lista(app, t, dentro, explicacion), ayuda=explicacion))
        ops.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Sube un nivel. Escape hace lo mismo.")))
        m = Menu(app, titulo, ops, intro=intro)
        app.abrir(m)
    return abrir


def abrir(app, contexto):
    """La ayuda de teclas: contexto «pie» o «coche» (F1 jugando, con lo de ese momento primero) o «todo» (el menú)."""
    cfg = app.cfg
    grupos = GRUPOS.get(contexto, GRUPOS["todo"])
    ops = []
    cambios = teclado.cambios(cfg)
    if cambios:
        ops.append(Opcion(tr("Las teclas que has cambiado: {n}").format(n=len(cambios)),
                          _lista(app, tr("Las teclas que has cambiado"), [tr("Tecla cambiada. {c}.").format(c=c) for c in cambios],
                                 tr("Una tecla que has cambiado tú. Se cambia o se restablece en Opciones, Teclado: cambiar las teclas.")),
                          ayuda=tr("Las funciones que tienes con una tecla distinta de la original.")))
    md = app.mando
    botones = [t for t in md.lineas_ayuda({"pie": ("pie", "menu"), "coche": ("coche", "menu")}.get(contexto, ("pie", "coche", "menu")))] if (md.conectado or contexto == "todo") else []
    op_mando = Opcion(tr("Los botones del mando: {n}").format(n=len(botones)),
                      _lista(app, tr("Los botones del mando"), botones, tr("Lo que hace este botón del mando. Los botones se reasignan en Opciones, Mando.")),
                      ayuda=tr("Lo que hace cada botón del mando, con los nombres que hayas elegido en Opciones, Mando.")) if botones else None
    if op_mando is not None and md.conectado:
        ops.append(op_mando)                                     # con el mando conectado, sus botones primero
    for titulo, que, textos in por_categorias(cfg, grupos):
        ops.append(Opcion(tr("{t}: {n} teclas").format(t=titulo, n=len(textos)), _lista(app, titulo, textos, que),
                          ayuda=que + " " + tr("Intro abre la lista de sus teclas.")))
    if contexto in ("pie", "coche"):                             # lo del otro modo, por si lo quieres mirar
        otro = "coche" if contexto == "pie" else "pie"
        ops.append(Opcion(tr("Las teclas al volante") if otro == "coche" else tr("Las teclas a pie"),
                          _grupos(app, TITULOS[otro], por_categorias(cfg, (otro,)), tr("Las teclas por categorías. Intro entra en una; Escape o Volver, atrás")),
                          ayuda=tr("Las de cuando no estás en este modo, por las mismas categorías.")))
    ops.append(Opcion(tr("En otras pantallas"), _grupos(app, tr("En otras pantallas"), otras_pantallas(), tr("Las teclas de las pantallas aparte. Intro entra; Escape o Volver, atrás")),
                      ayuda=tr("La cabina del tren, los juegos del tiempo libre, el juicio, la consola, la iglesia, los partidos y las clases, la mina y el taller.")))
    if op_mando is not None and not md.conectado:
        ops.append(op_mando)
    ops.append(Opcion(tr("Todas las teclas, en una sola lista"), _lista(app, tr("Todas las teclas"), [t for _k, t in lineas(cfg, grupos)], _solo()),
                      ayuda=tr("Las mismas teclas de las categorías, todas seguidas, como antes.")))
    ops.append(Opcion(tr("Volver al juego") if contexto in ("pie", "coche") else tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Cierra la ayuda. Escape hace lo mismo.")))
    m = Menu(app, tr("Ayuda de teclas y botones"), ops,
             intro=tr("Las teclas van por categorías: Intro entra en una y Escape o Volver sale, hasta volver a donde estabas"))
    app.abrir(m)
