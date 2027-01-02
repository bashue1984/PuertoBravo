"""Cuántos hijos puede haber como mucho, y que se diga por qué no se puede buscar otro. Opción «hijos_max» (Opciones, Vida,
reputación y consecuencias).

De serie vale el número de los datos (familia.json, max_hijos), que se cambia en el editor; con la opción, cualquier otro o
sin límite. El tope solo frena los hijos nuevos: los que ya tienes se quedan.

Aquí está también la opción «momentos_hijos»: todos los ratos con tus hijos, o solo los básicos, sin los que en los datos
(momentos_familia) llevan «extra», para tener un menú más corto."""
from .i18n import tr

GRADOS = ("datos", "1", "2", "3", "6", "8", "sin")


def maximo(p, de_serie):
    """El tope de ahora, o None si no hay."""
    v = p.cfg["hijos_max"]
    if v == "sin":
        return None
    return int(v) if v in GRADOS and v != "datos" else int(de_serie)


def motivo(p, de_serie):
    """Por qué no se puede buscar otro hijo por el número, o cadena vacía."""
    tope, n = maximo(p, de_serie), len(p.fam_hijos())
    if tope is None or n < tope:
        return ""
    cuantos = tr("Tenéis un hijo") if n == 1 else tr("Tenéis {n} hijos").format(n=n)
    return cuantos + ". " + tr("El máximo de esta partida es {max}: se cambia en Opciones, en Hijos como mucho.").format(max=tope)


def opciones(si_no, lista_p, D):
    return [lista_p("hijos_max", tr("Hijos como mucho"),
                    {"datos": tr("los de siempre"), "1": tr("uno"), "2": tr("dos"), "3": tr("tres"), "6": tr("seis"), "8": tr("ocho"), "sin": tr("sin límite")},
                    tr("Cuántos hijos puedes tener como mucho, por embarazo o por adopción. Con los de siempre, que es lo de serie, el número de los datos del juego: cuatro, si no lo "
                       "has cambiado en el editor. Si llegas al máximo, en la ficha de tu pareja se dice por qué no se puede buscar otro. Bajarlo no quita los hijos que ya tienes."),
                    depende=D("tener_hijos")),
            lista_p("momentos_hijos", tr("Cosas que hacer con tus hijos"),
                    {"todos": tr("todas"), "basicos": tr("solo las de cada día")},
                    tr("Con todas, que es lo de serie, en casa puedes además cocinar con tus hijos, hacer manualidades, montar una cabaña con cojines, ver una película, enseñarles a ir "
                       "en bicicleta o a conducir, y más, según su edad. Con solo las de cada día, el menú es más corto: comer, jugar, el cuento, los deberes y poco más."),
                    depende=D("tener_hijos"))]
