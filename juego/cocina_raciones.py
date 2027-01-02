"""Qué se hace con el plato recién hecho: comerlo o guardarlo todo, y quién se sienta a la mesa.

Al elegir una receta, el juego pregunta si vas a comer o lo guardas todo en la nevera (opción «cocinar_comer»: preguntar,
comer siempre o guardar siempre). Si se come, quien vive contigo come también, pero solo si está en casa en ese momento y
con la opción «cocinar_pareja». Guardándolo todo, nadie prueba nada: las raciones enteras van a la nevera."""
from .i18n import tr
from .menus import Menu, Opcion

MODOS = ("preguntar", "comer", "guardar")


def modo(p):
    v = p.cfg["cocinar_comer"]
    return v if v in MODOS else MODOS[0]


def se_come(p, elegido=None):
    """¿Se come al acabar? Lo que hayas elegido al empezar; si no se te preguntó, lo que diga la opción."""
    return modo(p) != "guardar" if elegido is None else bool(elegido)


def quien_come(p, casa):
    """La persona que vive contigo, si está en esa casa para comer de lo que has hecho; None si no."""
    if not p.cfg["cocinar_pareja"] or casa.id != p.j.convive_casa or not p.pareja_en_casa():
        return None
    return p.conviviente()


def al_empezar(p, casa, r, empezar):
    """Pregunta qué harás con el plato, si toca, y llama a empezar(comer)."""
    if modo(p) != "preguntar":
        empezar(None)
        return
    app = p.app

    def elegir(comer):
        def f():
            app.cerrar(m)
            empezar(comer)
        return f
    pers = quien_come(p, casa)
    comer = (Opcion(tr("Comer con {n} y guardar lo que sobre").format(n=pers["nombre"]), elegir(True), callado=True,
                    ayuda=tr("Una ración para cada uno, si tienes hambre y sigue en casa cuando esté hecho. Lo demás, a la nevera."))
             if pers is not None else
             Opcion(tr("Comer y guardar lo que sobre"), elegir(True), callado=True, ayuda=tr("Una ración para ti, si tienes hambre. Lo demás, a la nevera.")))
    m = Menu(app, tr("{plato}: cuando esté hecho").format(plato=r["nombre"]), [
        comer,
        Opcion(tr("Guardarlo todo en la nevera"), elegir(False), callado=True, ayuda=tr("No come nadie: todas las raciones se guardan para después, hasta donde quepan.")),
        Opcion(tr("No cocinar ahora"), lambda: app.cerrar(m))])
    app.abrir(m)


def opciones(si_no, lista_p, D):
    return [lista_p("cocinar_comer", tr("Al cocinar en casa"),
                    {"preguntar": tr("preguntar si se come o se guarda"), "comer": tr("comer siempre"), "guardar": tr("guardarlo todo")},
                    tr("Lo que haces con el plato cuando está hecho. Con preguntar, que es lo de serie, al elegir la receta dices si vas a comer o lo guardas todo en la "
                       "nevera. Con comer siempre, te comes una ración si tienes hambre y se guarda lo demás. Con guardarlo todo, no come nadie.")),
            si_no("cocinar_pareja", tr("Tu pareja come de lo que cocinas"),
                  tr("Con sí, que es lo de serie, si quien vive contigo está en casa cuando el plato está hecho, se sienta a comer una ración contigo y os acerca. "
                     "Si está fuera, no la gasta. Con no, las raciones son solo tuyas."))]
