"""Acceso local desde el móvil o el portátil. Las decisiones se revalidan en cada módulo."""
from . import menus_religiosos, cabildos, comunidades, testamento, espiritu_estado as E, sobrenatural, sanatorios, peregrinaciones
from .i18n import tr
from .menus import Menu, Opcion


def opcion(p):
    jugador, mapa = p.j, p.mundo

    def entrar():
        if E.local(p) and jugador is p.j and mapa is p.mundo and not p.transicion:
            return abrir(p)

    o = Opcion(tr("Comunidades, creencias y política"), entrar,
               ayuda=tr("Consulta la crónica, escucha a los grupos de tu localidad y elige las historias en las que participar."))
    o.app_aparatos = "comunidades_y_politica"
    o.grupo_movil = "ciudad"
    return o


def abrir(p):
    if not E.local(p) or p.transicion:
        return
    jugador, mapa = p.j, p.mundo

    def abrir_si(funcion):
        def ejecutar():
            if (E.local(p) and p.j is jugador and p.mundo is mapa and not p.transicion
                    and p.app.pila and p.app.pila[-1] is menu):
                return funcion(p)
        return ejecutar

    filas = []
    if p.cfg["vida_comunidades"] and not E.observador(p):
        filas.append(Opcion(tr("Lugares de encuentro y lecturas"), abrir_si(comunidades.menu_comunidades),
                            ayuda=tr("Busca las sedes de esta época y sus horarios. Elige si quieres abrir un texto externo.")))
        filas.append(Opcion(tr("Mapas de peregrinación"), abrir_si(peregrinaciones.abrir),
                            ayuda=tr("Elige un paseo sin combate. Tu posición y tu GPS se conservan al volver.")))
    filas.extend(sanatorios.rutas(p, abrir_si))
    if p.cfg["politica_municipal"] != "no" or E.local(p) and not E.observador(p):
        filas.append(Opcion(tr("Asamblea y crónica local"), abrir_si(cabildos.menu),
                            ayuda=tr("Consulta las peticiones de esta época, toma partido o media sin represalias.")))
    filas.append(Opcion(tr("Crónicas sobrenaturales"), abrir_si(sobrenatural.menu_sobrenatural),
                        ayuda=tr("Activa los misterios de esta época o repasa sus noticias.")))
    if not E.observador(p):
        filas.append(Opcion(lambda: testamento.titulo(p), abrir_si(testamento.menu_testamento),
                            ayuda=tr("La visita cuenta como lectura de todo el sitio. La colección de textos y grabaciones es opcional.")))
        componente = menus_religiosos.opcion(p.app)
        componente.accion = abrir_si(lambda partida: menus_religiosos.abrir(partida.app))
        filas.append(componente)
    menu = Menu(p.app, tr("Comunidades, creencias y política"), filas, espiritu=E.observador(p))
    p.app.abrir(menu)
    return menu
