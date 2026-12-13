"""Los menús del contenido en línea por perfiles (issues 154 y 155).

- En Opciones, Jugar en línea: lo que quieres jugar en un servidor de lo que hay sin conexión, con «a tu medida» una opción
  de sí o no por capacidad (menu).
- En el móvil, En línea, Datos y reglas de este servidor: el nivel del servidor, cada capacidad con su estado y su ayuda,
  los topes y lo que nunca se juega en línea (opciones_info).
- En la lista de servidores: qué se juega en uno sin entrar (consulta).
"""
from .i18n import tr
from . import contenido, contenido_red
from .menus import Menu, Opcion
from .formato import euros

AYUDA_CAP = {
    "vida": tr("La salud con sus resfriados y medicinas, el móvil vivo, los carnés, las metas, los alquileres, el deporte, tu familia, la mente, "
               "la niñera, la ropa de los hijos y la vida en pareja."),
    "oficios": tr("Los oficios que se juegan por jornadas, los rituales, el detective y la seguridad privada, con su paga justificada."),
    "negocios": tr("Los negocios nuevos que solo existen en tu juego, el astillero, el antiguo dueño y tus inquilinos. Al comprar uno, el servidor "
                   "lo apunta en tu libro; lo que da se justifica y se audita."),
    "clientela": tr("Los clientes que entran en tus negocios, el género, el personal, las inspecciones y las reseñas."),
    "pesca": tr("La pesca de verdad, con su marea, su veda y su subasta en la lonja."),
    "delitos": tr("Robar en casas, los trabajos turbios, los bajos fondos, la joyería, los disfraces y la memoria del crimen. La búsqueda que suben tiene "
                  "un tope por hora, y los robos pueden ir en una escena privada en la que no entra nadie más."),
    "historias": tr("Las ocho Historias de la ciudad y las siete misiones de La urna. Cada recompensa se cobra una vez por cuenta."),
    "azar": tr("Las tragaperras, con la semilla del servidor: él repite cada tirada premiada antes de dar el premio por bueno. Y los caballos."),
    "ciudad": tr("Las noches, los apagones, la crónica, el periódico y la tertulia, la noche para adultos y los cruces entre sistemas."),
    "fiestas": tr("Las fiestas del calendario, la Nochevieja y las procesiones, por el día del servidor, que es el de todos."),
    "reglas": tr("Las reglas del mundo de los datos y los mods, con sus sucesos. En común, el servidor anuncia a la vez los de la hora y el tiempo."),
    "banda": tr("Tu banda de personajes: las sedes, las tareas, el romance, el chófer, sus negocios, los detenidos y los funerales."),
    "epocas": tr("Viajar a otras épocas, también a New Calder en 1929, como una escena privada. El presente no se para: el reloj es de todos."),
    "vehiculos": tr("Las marchas, la carga, el firme, las averías, el combustible y el desgaste de tus vehículos."),
    "heridas": tr("Las heridas por zonas, la hemorragia, la munición, la supresión y los rebotes contra la gente del juego; en común, también los "
                  "golpes entre jugadores que ya ha arbitrado el servidor."),
}


def menu(app):
    """Opciones, Jugar en línea, «Lo que juegas en línea, a tu medida»: un sí o no por capacidad."""
    cfg = app.cfg

    def cambiar(cap):
        def aj(d):
            cfg["en_linea_" + cap] = not cfg["en_linea_" + cap]
        return aj
    ops = [Opcion((lambda cap=cap: contenido.nombre_cap(cap).split(":")[0].capitalize() + ": " + (tr("sí") if cfg["en_linea_" + cap] else tr("no"))),
                  ajuste=cambiar(cap), ayuda=AYUDA_CAP[cap] + " " + tr("Con no, aunque el servidor lo tenga, en línea juegas sin ello. Solo cuenta con «a tu medida»."))
           for cap in contenido.CAPACIDADES]
    m = Menu(app, tr("Lo que juegas en línea, a tu medida"), ops + [Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve a las opciones. También sirve Escape."))],
             al_cerrar=cfg.guardar, intro=tr("Cambia cada una con las flechas izquierda y derecha. F1 explica qué es"))
    app.abrir(m)


def opciones_info(p):
    """Lo que se dice del contenido del servidor en Datos y reglas de este servidor."""
    c = contenido.perfil(p)
    if not contenido.sabe(p):
        return [Opcion(tr("Contenido en línea: el de siempre. Este servidor es de una versión anterior"),
                       ayuda=tr("Un servidor de antes de la 1.8.6 no reparte lo que se juega en línea de lo que hay sin conexión: juegas como siempre."))]
    out = [Opcion(tr("Contenido en línea: {r}").format(r=contenido.resumen(c)),
                  ayuda=tr("Lo que se juega aquí de lo que el juego tiene sin conexión. Básico es lo de siempre; mixto, cosas que lleva tu juego con el dinero "
                           "justificado; ampliado, además algunas que lleva el servidor para todos. Debajo, cada cosa con su estado."))]
    for cap in contenido.CAPACIDADES:
        out.append(Opcion((lambda cap=cap: contenido.nombre_cap(cap).capitalize() + ": " + contenido.nombre_modo(contenido.nivel(p, cap))),
                          ayuda=AYUDA_CAP[cap] + " " + (contenido.motivo(p, cap) or "")))
    lim = (c or {}).get("limites") or {}
    if lim:
        out.append(Opcion(tr("Lo privado: hasta el {pct} por ciento de lo que dan los datos, y {e} por hora en total").format(pct=lim.get("techo_pct", 100), e=euros(int(lim.get("privado_euros_hora", 0)))),
                          ayuda=tr("Lo que ganas con lo que lleva tu juego se justifica al momento y se repasa cada hora del juego. Lo que pase de estos topes no "
                                   "se reconoce. Si tus cuentas no cuadran a menudo, el servidor puede retener lo que ganes hasta que quien lo lleva lo mire.")))
    sis = p.sis.contenido
    if sis.retenido:
        out.append(Opcion(tr("Retenido: {e}").format(e=euros(sis.retenido)), ayuda=tr("Lo que el servidor te guarda hasta que quien lo lleva lo libere.")))
    if sis.fiestas:
        out.append(Opcion(tr("Hoy es fiesta en la ciudad: {f}").format(f=", ".join(sis.fiestas)), ayuda=tr("Lo dice el servidor, para todos.")))
    for x in (p.datos.get("nunca_en_linea") or []):
        out.append(Opcion(tr("Nunca en línea: {n}").format(n=x.get("nombre", "")), ayuda=str(x.get("motivo", ""))))
    return out


def consulta(app, s, conectar_con_espera):
    """Pregunta a un servidor de la lista qué se juega en él, sin entrar."""
    def hecho(r, _motivo):
        if not r:
            app.decir(tr("Ese servidor no lo dice sin entrar: es de una versión anterior, o no contesta. Se sabrá al entrar."), True)
            return
        s["contenido"] = contenido.resumen(r.get("contenido"))
        app.decir(tr("{nombre}: {r}. Hay {n} dentro.").format(nombre=str(r.get("nombre") or s.get("nombre") or ""), r=s["contenido"], n=int(r.get("jugadores") or 0)), True)
    conectar_con_espera(app, s.get("nombre") or tr("el servidor"), lambda: (contenido_red.consultar(s), ""), hecho)
