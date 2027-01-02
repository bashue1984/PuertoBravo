"""En qué apartado del móvil va cada cosa, a elección (1.8.11, lo pide el foro): el móvil en dos partes, lo tuyo y lo demás, y
dónde salen tus negocios.

- «El móvil, por categorías», en dos partes: un apartado con lo que tienes o estás haciendo (el objetivo, la agenda, tus cosas,
  tu gente, tus negocios, tu banda o tu grupo) y otro con todo lo demás. Es una forma más: las otras siguen igual.
- «Tus negocios en el móvil»: en La ciudad, como siempre, o en Trabajo y calle.

Lo usa menus_movil.py: negocios() y mias() marcan las aplicaciones al hacer la lista, y parte() dice en cuál de las dos va
cada una. El atajo a tu banda o tu grupo (Alt B) está en menus_grupo.py."""
from .i18n import tr

PARTES = ("tuyo", "demas")


def nombres():
    return {"tuyo": tr("Lo tuyo: lo que tienes y lo que estás haciendo"), "demas": tr("Lo demás: lo que hay por la ciudad y lo que puedes hacer")}


def negocios(p, ops):
    """Las aplicaciones de tus negocios: son tuyas, y van en el apartado que se haya elegido."""
    for o in ops:
        o.es_mia = True
        if p.cfg["movil_negocios"] == "calle":
            o.grupo_movil = "calle"
    return ops


def mias(ops):
    for o in ops:
        o.es_mia = True
    return ops


def parte(p, o):
    """«tuyo» o «demas», para una aplicación que ya tiene su tema (menus_movil.ordenar_movil)."""
    tema, t = getattr(o, "tema_movil", "ciudad"), str(o.texto)
    if getattr(o, "es_mia", False) or tema in ("tu", "gente"):
        return "tuyo"
    if tema == "ahora":                                          # lo que tienes entre manos; lo que podrías empezar, en lo demás
        return "demas" if t.startswith((tr("Llamar al 112, emergencias"), tr("Misiones disponibles"))) else "tuyo"
    if t.startswith((tr("Dónde está mi vehículo"), tr("Mis vehículos"), tr("Marcadores personales"), tr("Tu carrera: vida honrada y vida delictiva"), tr("Vida, reputación y consecuencias"),
                     tr("Tus aficiones"), tr("Estadísticas"))):
        return "tuyo"
    if p.j.territorios and t.startswith(tr("Territorios: guerras de barrio")):
        return "tuyo"
    return "demas"


def opciones(si_no, lista_p, D):
    """La opción, en El móvil y el portátil (opciones_mas.py)."""
    return [lista_p("movil_negocios", tr("Tus negocios en el móvil"), {"ciudad": tr("en La ciudad"), "calle": tr("en Trabajo y calle")},
                    tr("En qué apartado salen la gestión de stock, llamar a tus encargados, las reseñas y lo demás de tus negocios, en el móvil y en el portátil. De serie, en La ciudad, como siempre. "
                       "Con Trabajo y calle, al lado de tu carrera, los encargos y tu banda. Se nota en la lista, que va por temas, y en las categorías. Propiedades sigue en Tú."))]
