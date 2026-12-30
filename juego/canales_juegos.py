"""Boletines de resultados. Los receptores sólo leen noticias ya registradas."""
from . import espiritu_estado, ingresos_juegos, posesion_estado
from .i18n import tr
from .menus import Menu, Opcion


def _activo(p):
    return (p.cfg.v.get("patrocinios_juegos", "festival") in ("festival", "todos")
            and p.cfg.v.get("emisoras_locales", True) and p.app.partida is p
            and espiritu_estado.local(p))


def titular(p):
    """La noticia más reciente para el informativo general de radio y televisión."""
    if _activo(p):
        noticias = ingresos_juegos.boletines(p, "noticias")
        if noticias:
            return noticias[0]
    return ""


def _ayuda():
    return tr("Resultados de tu partida, del más reciente al más antiguo. Arriba y abajo cambian de boletín. Intro lo repite. Escape vuelve al dial.")


class Boletines(Menu):
    """Un archivo de voz a la carta. No sintoniza ni detiene la radio musical."""

    def __init__(self, p, nombre, canal, vigente):
        self.vigente = vigente
        textos = ingresos_juegos.boletines(p, canal) or [
            tr("Aún no hay resultados en este canal.")]
        super().__init__(p.app, nombre, [Opcion(t, ayuda=_ayuda()) for t in textos], espiritu=True)

    def _sigue(self):
        if not self.app.pila or self.app.pila[-1] is not self:
            return False
        if not self.vigente():
            self.app.cerrar(self)
            return False
        return True

    def actualizar(self, dt):
        if self._sigue():
            super().actualizar(dt)

    def tecla(self, ev):
        if self._sigue():
            super().tecla(ev)


def opciones(p, aparato="movil", casa=None, vigente=None):
    if not _activo(p):
        return []
    emisoras = p.sis.emisoras_locales

    def disponible():
        return (_activo(p) and (vigente is None or vigente())
                and emisoras.disponible(aparato, casa))

    if not disponible():
        return []
    contexto, actor = emisoras._contexto(), posesion_estado.actor(p)

    def sigue():
        return (disponible() and contexto == emisoras._contexto()
                and actor is posesion_estado.actor(p))

    def opcion(tv, canal, nombre):
        def abrir():
            if sigue() and p.app.pila and op in getattr(p.app.pila[-1], "opciones", ()):
                p.app.son("tele_encender" if tv else "radio_cambio", vol=.5)
                p.app.abrir(Boletines(p, nombre, canal, sigue))
        op = Opcion(nombre, abrir, callado=True, ayuda=_ayuda())
        return op

    lista = []
    if aparato != "televisor":
        lista.extend((opcion(False, "noticias", tr("Radio. Noticias de competición")),
                      opcion(False, "deportes", tr("Radio. Canal de deportes")),
                      opcion(False, "juegos", tr("Radio. Canal de juegos"))))
    if aparato != "radio":
        lista.extend((opcion(True, "noticias", tr("Televisión. Noticias de competición")),
                      opcion(True, "deportes", tr("Televisión. Canal de deportes")),
                      opcion(True, "juegos", tr("Televisión. Canal de juegos"))))
    return lista
