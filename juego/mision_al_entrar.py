"""Las misiones al entrar en un sitio (1.8.4, foro): «cuando haya una misión en algún lugar, que te pregunte si quieres
hacerla o entrar, porque a veces no quiero hacer la misión, pero para entrar a ese edificio tengo que saltarme ese diálogo».

Opciones, Combate y dificultad, «Al entrar en un sitio con una misión»:
- preguntar (de serie): Intro en la puerta abre un menú pequeño: hacer la misión, solo entrar, o entrar y no volver a
  preguntar en ese sitio en lo que queda de día (hasta medianoche).
- directa: la misión empieza al pulsar Intro, como antes.
- marcada: al entrar no se ofrece ninguna; solo empieza la que marques en el móvil, en Misiones (Intro en la puerta la
  empieza sin preguntar).

Hay misiones que empiezan siempre: la primera del juego (el primer tutorial) y las que los datos marcan como obligatorias
(campo «obligatoria»). Las del buen camino ya preguntan a su manera (honrado.py). En las pruebas automáticas la misión
empieza directa, como antes, salvo que la prueba pida lo contrario (app.mision_al_entrar_en_pruebas).
"""
from .i18n import tr

MODOS = ("preguntar", "directa", "marcada")


def modo(p):
    app = p.app
    if getattr(app, "pruebas", False) and not getattr(app, "mision_al_entrar_en_pruebas", False):
        return "directa"
    m = p.cfg["mision_al_entrar"]
    return m if m in MODOS else "preguntar"


def obligatoria(m):
    """Las que empiezan siempre al pulsar Intro: el primer tutorial y las marcadas en los datos."""
    return bool(m.get("obligatoria")) or m.get("id") == "tut01"


def _sin_preguntar(p):
    d = p.mcj().setdefault("mision_sin_preguntar", {})
    for k in [k for k, v in d.items() if v != p.dia]:            # lo de otros días ya no vale
        d.pop(k, None)
    return d


def callado_hoy(p, l):
    return _sin_preguntar(p).get(l.id) == p.dia


def callar_hoy(p, l):
    _sin_preguntar(p)[l.id] = p.dia


def decidir(p, l, ms, marcada):
    """Intro en la puerta de un sitio con misiones. True si se ha ocupado (ha preguntado, ha empezado una o ha entrado)."""
    from . import menus_juego as mj
    if marcada is not None:                                      # la marcaste en el móvil: la quieres hacer
        p.empezar_mision_aqui(marcada, l)
        return True
    forzosa = next((m for m in ms if obligatoria(m)), None)
    if forzosa is not None:
        p.empezar_mision_aqui(forzosa, l)
        return True
    md = modo(p)
    if md == "marcada" or callado_hoy(p, l):
        mj.lugar(p, l)
        return True
    if len(ms) > 1:                                              # varias aquí: se elige cuál, o se entra sin ninguna
        p.elegir_mision_aqui(l, ms)
        return True
    m = ms[0]
    if md == "directa" or m.get("honrada"):                      # las del buen camino ya preguntan a su manera
        p.empezar_mision_aqui(m, l)
        return True
    preguntar(p, l, m)
    return True


def preguntar(p, l, m):
    """El menú pequeño: hacer la misión, solo entrar o entrar sin que se vuelva a preguntar hoy aquí."""
    from . import menus_juego as mj
    from .menus import Menu, Opcion
    app = p.app

    def hacer():
        app.cerrar(menu)
        p.empezar_mision_aqui(m, l)

    def entrar():
        app.cerrar(menu)
        mj.lugar(p, l)

    def entrar_callado():
        callar_hoy(p, l)
        app.cerrar(menu)
        mj.lugar(p, l)
    resumen = p.txt(m.get("resumen", "")) if m.get("resumen") else ""
    aviso = p.mision_vehiculo_txt(m)
    ops = [Opcion(tr("Hacer la misión: {titulo}").format(titulo=m["titulo"]), hacer,
                  ayuda=" ".join(x for x in (resumen, aviso, tr("Intro la empieza ahora.")) if x)),
           Opcion(tr("Solo entrar en {nombre}").format(nombre=l.nombre), entrar,
                  ayuda=tr("Entras como cualquier otro día. La misión sigue esperándote: la próxima vez que pulses Intro aquí, se vuelve a preguntar.")),
           Opcion(tr("Entrar y no volver a preguntar aquí hoy"), entrar_callado,
                  ayuda=tr("Entras, y hasta medianoche Intro en este sitio entra sin preguntar. La misión sigue en el móvil, en Misiones: si la marcas allí, empieza al llegar."))]
    menu = Menu(app, tr("Aquí te espera una misión: {titulo}. ¿Qué haces?").format(titulo=m["titulo"]), ops,
                intro=tr("Escape te deja en la puerta, sin entrar. Esto se cambia en Opciones, Combate y dificultad: al entrar en un sitio con una misión."))
    app.son("notificacion")
    app.abrir(menu)
    return menu


def anuncio_txt(p, m, aviso=""):
    """Lo que se dice al llegar a la puerta de un sitio con una misión, según la opción."""
    if m is None:
        return ""
    v = aviso + " " if aviso else ""
    md = modo(p)
    lugar = getattr(p, "lugar_act", None)
    if obligatoria(m) or m.get("id") == getattr(p, "mision_marcada", None):
        return tr(" Misión disponible: {titulo}. {v}Pulsa Intro para empezarla.").format(titulo=m["titulo"], v=v)
    if md == "marcada":
        return tr(" Aquí empieza una misión: {titulo}. Pulsa Intro para entrar; la misión se empieza marcándola en el móvil.").format(titulo=m["titulo"])
    if lugar is not None and callado_hoy(p, lugar):
        return tr(" Hoy no se pregunta aquí por la misión. Pulsa Intro para entrar.")
    if md == "directa":
        return tr(" Misión disponible: {titulo}. {v}Pulsa Intro para empezarla.").format(titulo=m["titulo"], v=v)
    return tr(" Misión disponible: {titulo}. {v}Pulsa Intro para elegir si la haces o solo entras.").format(titulo=m["titulo"], v=v)


def opciones(lista_p):
    """La opción, en Combate y dificultad, junto a las demás de las misiones (menus_juego.py)."""
    return [lista_p("mision_al_entrar", tr("Al entrar en un sitio con una misión"),
                    {"preguntar": tr("preguntar si la haces o solo entras"), "directa": tr("empezarla directamente, como antes"),
                     "marcada": tr("no ofrecerla: solo la que marques en el móvil")},
                    tr("Qué pasa al pulsar Intro en la puerta de un sitio donde empieza una misión. Con preguntar, que es lo de serie, sale un menú: hacer la misión, "
                       "solo entrar en el sitio, o entrar y no volver a preguntar allí en lo que queda de día, hasta medianoche. Con empezarla directamente, "
                       "la misión empieza al pulsar Intro, como antes. Con no ofrecerla, Intro siempre entra en el sitio, y una misión solo empieza si la marcas "
                       "en el móvil, en Misiones: al llegar, Intro la empieza sin preguntar. La primera misión del juego y las que no se pueden dejar empiezan siempre. "
                       "Cámbialo con las flechas izquierda y derecha."))]
