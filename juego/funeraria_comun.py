"""Lo común del trabajo en la funeraria (issue 168): las opciones de sus cuatro partes y lo que comparten.

Las cuatro partes, cada una en su módulo y con su subsistema:

- coche_funebre.py (p.sis.coche_funebre): conducir el coche fúnebre, con la J, de la funeraria o el hospital a la
  iglesia y al cementerio, con el cortejo detrás.
- sepulturero.py (p.sis.sepulturero): el turno de día y el de noche en el cementerio.
- carpinteria_ataudes.py (p.sis.carpinteria): el taller de ataúdes de la funeraria, paso a paso y con cada herramienta.
- funeraria_propia.py (p.sis.funeraria_propia): tu propia funeraria como negocio, con su lado turbio.

Cada parte tiene su opción en Opciones, Vida, reputación y consecuencias: hay quien no quiere contenido triste. Este
módulo solo importa i18n, para que el menú de Opciones lo pueda importar en su cabecera.
"""
from .i18n import tr

ESPECIAL = "funeraria"            # la marca «especial» de los lugares que son una funeraria (ciudad.json, tipos_negocio_mas)


def cfg(p, clave, serie):
    """El valor de una opción de la partida, o el de serie si no se puede leer (una partida de prueba sin opciones)."""
    try:
        return p.cfg[clave]
    except (KeyError, TypeError, AttributeError):
        return serie


def es_funeraria(l):
    return l is not None and hasattr(l, "get") and l.get("especial") == ESPECIAL


def funerarias(p, mapa=None):
    """Las funerarias del mapa (el de ahora, si no se dice otro)."""
    mid = p.mundo.id if mapa is None else mapa
    return [l for l in p.lugares.values() if es_funeraria(l) and l.mapa == mid]


def es_todos_santos(p):
    """¿Es hoy el día de Todos los Santos? La fiesta está en los datos (mundo_cuenta.json, todos_santos)."""
    fm = getattr(getattr(p, "sis", None), "fiestas_mas", None)
    return bool(fm is not None and fm.es_hoy("todos_santos"))


def opciones(si_no, lista_p):
    """Las opciones del trabajo en la funeraria, para Opciones, Vida, reputación y consecuencias."""
    return [
        lista_p("coche_funebre", tr("Conducir el coche fúnebre"),
                {"normal": tr("sí, normal"), "exigente": tr("sí, exigente con la calma"), "tranquilo": tr("sí, sin apurarte"), "no": tr("no")},
                tr("Con el coche fúnebre, la J empieza un turno: recoges el ataúd en la funeraria o en el hospital y lo llevas despacio a la iglesia, "
                   "donde esperas a que acabe el funeral, y al cementerio, con los coches de la familia detrás. Se cobra por llegar a tiempo y por "
                   "conducir con calma: con el ataúd dentro te dicen a qué velocidad no te pierde el cortejo, y el piloto del GPS en modo normal la respeta. Los frenazos, ir deprisa, el claxon y los golpes bajan la paga, y llegar tarde también. A veces el entierro es "
                   "en otro pueblo de la comarca, más largo y mejor pagado, y por el camino puede haber un atasco, una calle cortada por obras, lluvia "
                   "o un familiar que pide pasar por última vez por la casa del difunto. Normal, que es lo de serie; exigente, cada brusquedad "
                   "cuenta la mitad más; sin apurarte, la mitad, y con más tiempo para llegar. Con no, el coche fúnebre no tiene trabajo. Cámbialo con las flechas izquierda y derecha.")),
        si_no("sepulturero", tr("Trabajar de sepulturero o sepulturera"),
              tr("Con sí, que es lo de serie, en el cementerio puedes hacer un turno: cavar la fosa antes de un entierro, bajar el ataúd con cuerdas "
                 "entre todos, cubrirlo y dejar las flores, y entre entierro y entierro limpiar lápidas, cortar la hierba, cambiar flores y abrir "
                 "nichos; al acabar, cerrar la verja. El día de Todos los Santos hay más trabajo y se paga más. Con no, no sale.")),
        lista_p("sepulturero_noche", tr("El turno de noche en el cementerio"),
                {"normal": tr("con sus sucesos"), "tranquila": tr("tranquilo, sin sucesos"), "no": tr("no")},
                tr("De noche, con el cementerio cerrado, haces la ronda con la linterna: el silencio, el viento y la lechuza. Con sus sucesos, que es lo "
                   "de serie, puede haber ladrones de tumbas a los que espantar o denunciar, chavales haciendo ruido o alguien llorando ante una tumba "
                   "a medianoche. Tranquilo: solo la ronda. Con no, no hay turno de noche. Cámbialo con las flechas izquierda y derecha."),
                depende="sepulturero"),
        si_no("carpinteria_ataudes", tr("El taller de ataúdes"),
              tr("Con sí, que es lo de serie, en la trastienda de la funeraria se hacen ataúdes por encargo, con su plazo: eliges la madera (pino, "
                 "roble o nogal), coges cada herramienta de la estantería por su sonido y vas paso a paso: cortar, montar, lijar, barnizar, las asas y "
                 "el forro. Sencillos, de lujo y pequeños y blancos. Con unos cuantos bien hechos puedes montar tu propio taller y vender a las "
                 "funerarias de la comarca, o hacer muebles. Con no, no sale.")),
        si_no("funeraria_negocio", tr("Tu propia funeraria"),
              tr("Con sí, que es lo de serie, la funeraria se compra como cualquier negocio y además tiene lo suyo: el almacén de ataúdes y flores, "
                 "las familias que vienen cada día a organizar un entierro (las que no encuentran lo que necesitan se van a otra), atender tú a una "
                 "familia, los coches fúnebres y cómo se lleva, de precios justos a lo más caro. Como cualquier negocio, puede hacer de tapadera, "
                 "y lava más que otros. Con no, es un negocio como los demás.")),
        si_no("funeraria_turbia", tr("El lado turbio de tu funeraria"),
              tr("Con sí, que es lo de serie, de vez en cuando alguien de los bajos fondos te pide un ataúd con doble fondo para que alguien "
                 "desaparezca, a cambio de dinero negro. Cada encargo hace que la policía sepa algo más: cada noche puede abrir una investigación, "
                 "con búsqueda, antecedentes, una multa y la funeraria precintada unos días. Se puede pagar para que la gente calle. Con no, tu "
                 "funeraria es limpia."),
              depende="funeraria_negocio"),
    ]
