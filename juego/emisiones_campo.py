"""Documentales a la carta. La narración usa el avance de escenas que eligió el jugador."""
from . import cuaderno_campo as C
from .i18n import tr
from .menus import Dialogo, Menu, Opcion


def obras(p, publicas=True):
    fichas = C.archivo(p).get("fichas", {})
    return [f for f in reversed(fichas.values()) if f["clase"] == "documental"
            and (not publicas or f.get("editor")) and f["tomas"] and all(k in fichas for k in f["tomas"])]


class Programa(Dialogo):
    def __init__(self, p, obra, tv):
        self.p = p
        medio = tr("Televisión") if tv else tr("Radio")
        lineas = [(medio, obra["nombre"])]
        self.efectos = [None]
        for indice, k in enumerate(obra["tomas"], 1):
            f = C.registros(p)[k]
            if tv:
                texto = tr("Plano {n}. {lugar}, {fecha}. {tema}. {detalle}")
            else:
                texto = tr("Desde {lugar}, año {fecha}. {tema}. {detalle}")
            lineas.append((tr("Narrador"), texto.format(n=indice, lugar=f["zona"], fecha=C.fecha(f["anio"]),
                                                       tema=f["nombre"], detalle=f["detalle"])))
            self.efectos.append(f["sonido"])
        lineas.append((medio, tr("Fin del documental. Edición de {autor}.").format(
            autor=obra.get("editor", tr("la redacción de campo")))))
        self.efectos.append(None)
        super().__init__(p.app, lineas, escena=True)

    def _decir(self):
        super()._decir()
        if self.efectos[self.i]:
            self.p.son(self.efectos[self.i], vol=.38, cat="interfaz")


def canales(p, aparato="movil", vigente=None):
    if not C.disponible(p) or not obras(p):
        return []
    app, j, mundo = p.app, p.j, p.mundo

    def valido():
        return (app.partida is p and p.j is j and p.mundo is mundo and C.disponible(p)
                and not p.transicion and (vigente is None or vigente()))

    def canal(tv):
        nombre = tr("Televisión. Documentales de campo") if tv else tr("Radio. Documentales de campo")

        def abrir():
            if not valido() or not app.pila or entrada not in getattr(app.pila[-1], "opciones", ()):
                return

            def emitir(f):
                if valido() and app.pila and app.pila[-1] is menu and any(x is f for x in obras(p)):
                    app.abrir(Programa(p, f, tv))

            def filas():
                for f in obras(p):
                    yield Opcion(f["nombre"], lambda f=f: emitir(f), ayuda=tr("Publicado por {editor}. {detalle}").format(
                        editor=f["editor"], detalle=f["detalle"]))

            menu = Menu(app, nombre, filas, espiritu=True)
            app.abrir(menu)

        entrada = Opcion(nombre, abrir, ayuda=tr("Programas publicados. Intro avanza, arriba repite la escena y Escape termina."))
        return entrada

    return [canal(tv) for tv in (False, True) if aparato == "movil" or tv == (aparato == "televisor")]
