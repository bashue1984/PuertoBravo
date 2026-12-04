"""Lo que tienen en común el estadio, la universidad y la biblioteca (versión 1.8.1): qué lugares abren su menú, qué se
oye dentro, la escena por partes (un partido, una clase, un examen, un capítulo de un audiolibro) y lo que se ve en el
móvil. Cada uno tiene su módulo: estadio.py y menus_estadio.py, universidad.py y biblioteca.py.
"""
from .i18n import tr

from .menus_iglesia import Ceremonia


class Escena(Ceremonia):
    """Una escena de oído con tiempo, como las ceremonias de la iglesia: los momentos van pasando solos y en algunos se
    elige. Las mismas teclas: Intro adelanta, N repite, Tabulador dice dónde estás, F1 las teclas y Escape sale."""

    def ayuda(self):
        import pygame
        from . import ayuda as A
        mando = getattr(self.app, "mando", None)
        if mando is not None:                                    # con mando, cada tecla dicha con su botón (1.8.4)
            return mando.lineas_teclas(A.TECLAS_ESCENA, __import__("juego.mando", fromlist=["x"]).PANTALLA)
        return ". ".join(f"{tecla}: {que}" for tecla, que in A.TECLAS_ESCENA) + "."


def es_suyo(p, l):
    """¿Abre este lugar el menú del estadio, de la universidad o de la biblioteca?"""
    if l is None:
        return False
    from . import biblioteca, estadio, universidad
    return estadio.es_estadio(p, l) or universidad.es_universidad(p, l) or biblioteca.es_biblioteca(p, l)


def menu_lugar(p, l):
    from . import biblioteca, estadio, universidad
    if estadio.es_estadio(p, l):
        from . import menus_estadio
        return menus_estadio.menu_lugar(p, l)
    if universidad.es_universidad(p, l):
        return universidad.menu_lugar(p, l)
    if biblioteca.es_biblioteca(p, l):
        return biblioteca.menu_lugar(p, l)
    return None


def interior_de(p, l):
    """(sonido de fondo, entorno) de un lugar de estos al entrar, o None si no es de estos."""
    if not es_suyo(p, l):
        return None
    from . import biblioteca, estadio
    if estadio.es_estadio(p, l):
        return "estadio_publico", "abierto"
    if biblioteca.es_biblioteca(p, l):
        return "biblioteca_sala", "interior"
    return "aula_clase", "interior"


def opciones_movil(p, Opcion):
    """Las líneas del móvil: el Atlético Bravo, tus estudios en la universidad y tus libros de la biblioteca."""
    from . import biblioteca, estadio, universidad
    ops = []
    if estadio.activo(p):
        from . import menus_estadio
        ops.append(Opcion(lambda: tr("El Atlético Bravo. ") + p.est_resumen(), lambda: menus_estadio.menu_movil(p),
                          ayuda=tr("La temporada del equipo de la ciudad: la clasificación, los partidos y tus apuestas. Las entradas se compran en el Estadio Municipal.")))
    if universidad.activo(p) and (p.uni()["carrera"] or p.uni()["graduados"]):
        ops.append(Opcion(lambda: tr("Universidad. ") + p.uni_resumen(), lambda: universidad.menu_movil(p),
                          ayuda=tr("Tu carrera: la asignatura que llevas, cuánto te has preparado, tus notas y tus títulos. A clase se va en la Universidad de San Lucero.")))
    if biblioteca.activo(p) and (p.bib()["prestados"] or p.bib()["multa"]):
        ops.append(Opcion(lambda: tr("Biblioteca. ") + p.bib_resumen(), lambda: biblioteca.menu_movil(p),
                          ayuda=tr("Los libros que tienes prestados: escucharlos o estudiarlos donde quieras, y cuándo hay que devolverlos.")))
    return ops
