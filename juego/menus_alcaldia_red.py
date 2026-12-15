"""Las pantallas de la alcaldía de un servidor en línea (alcaldia_red.py; la lleva servidor/alcaldia.py).

Tres puertas, con lo mismo: el ayuntamiento de Puerto Bravo (menus_alcaldia.menu_lugar), el móvil (menus_poder) y la
lista de lo que se juega en línea (menus_contenido). Con la alcaldía apagada en el servidor, las tres dicen la misma
explicación. Encendida, «La alcaldía del servidor»: cómo está, sus reglas, las elecciones (presentarse y votar) y, para quien
gobierna, el despacho (el impuesto, los proyectos y dejar el cargo). Antes de presentarse, votar o pagar un proyecto se leen
las reglas del servidor y se pide un sí.
"""
from .formato import euros
from .i18n import tr, tr_servidor
from .menus import Menu, Opcion
from .alcaldia_red import horas_txt


class _Menu(Menu):
    alcaldia_red = True                  # se refresca solo cuando llega el estado del servidor


def _sis(p):
    return p.sis.alcaldia_red


def _decir(p, texto):
    p.decir(texto, True)


def titulo_apagada():
    return tr("La alcaldía: en este servidor, solo sin conexión")


def opcion_apagada(p, Opcion_=Opcion):
    """La misma opción en cada puerta, con la alcaldía apagada: el texto y F1 dicen la explicación, e Intro la lee."""
    texto = _sis(p).explicacion()
    return Opcion_(titulo_apagada(), lambda: _decir(p, texto), ayuda=texto)


# ====================================================================== las puertas
def opciones_lugar(p):
    """Lo que hay en el ayuntamiento, en un servidor."""
    s = _sis(p)
    if not s.activa():
        return [opcion_apagada(p)]
    s.pedir()
    return [Opcion(lambda: tr("La alcaldía del servidor: {r}").format(r=s.resumen()), lambda: menu(p),
                   ayuda=tr("Quién gobierna, las elecciones, el presupuesto, las obras y las reglas de este servidor. Quien gobierna tiene aquí su despacho."))]


def opciones_movil(p, Opcion_):
    """La entrada del móvil, en un servidor."""
    s = _sis(p)
    if not s.activa():
        return [opcion_apagada(p, Opcion_)]
    return [Opcion_(lambda: tr("La alcaldía del servidor: {r}").format(r=s.resumen()), lambda: (s.pedir(), menu(p)),
                    ayuda=tr("La alcaldía de este servidor: quién gobierna, las elecciones, el presupuesto, las obras y sus reglas. Desde el móvil también "
                             "se vota, y quien gobierna lleva su despacho."))]


def opcion_info(p):
    """En la lista de lo que se juega en línea (menus_contenido)."""
    s = _sis(p)
    if not s.activa():
        return opcion_apagada(p)
    return Opcion(lambda: tr("La alcaldía: encendida en este servidor, con sus reglas"), lambda: _decir(p, s.reglas_txt()), ayuda=s.reglas_txt())


# ====================================================================== la alcaldía del servidor
def _confirmar(p, titulo, que, hacer):
    """Las reglas del servidor, y luego sí o no."""
    app = p.app
    reglas = _sis(p).reglas_txt()
    m = [None]

    def si():
        app.cerrar(m[0])
        hacer()
    m[0] = Menu(app, titulo, [Opcion(tr("Las reglas de este servidor"), lambda: _decir(p, reglas), ayuda=reglas),
                              Opcion(que, si, ayuda=tr("Se lo pide al servidor, que lo comprueba con sus reglas.")),
                              Opcion(tr("No, volver"), lambda: app.cerrar(m[0]))], intro=reglas)
    app.abrir(m[0])


def menu(p):
    app = p.app
    s = _sis(p)

    def ops():
        i = s.info() or {}
        if not s.activa():
            return [opcion_apagada(p)]
        out = [Opcion(lambda: tr("La alcaldía del servidor: {r}").format(r=s.resumen()), ayuda=tr("Lo dice el servidor, igual para todos.")),
               Opcion(tr("Las reglas de este servidor"), lambda: _decir(p, s.reglas_txt()), ayuda=s.reglas_txt())]
        a = i.get("alcalde")
        if a:
            out.append(Opcion(tr("Mandato: {n}, {q} más").format(n=tr("tú") if a.get("tu") else a.get("nombre", ""), q=horas_txt(a.get("quedan", 0))),
                              ayuda=tr("Elegido en las urnas.") if a.get("como") == "eleccion" else tr("Nombrado por quien administra el servidor.")))
        out.append(Opcion(tr("Las arcas: {p}; el impuesto de las nóminas, {i} por ciento").format(p=euros(int(i.get("presupuesto", 0))), i=int(i.get("impuesto", 0))),
                          ayuda=tr("El presupuesto de la ciudad. Solo se gasta en proyectos, y cada gasto queda apuntado en el libro del servidor.")))
        e = i.get("eleccion")
        if e and not i.get("suspendida"):
            out.append(Opcion(tr("Elecciones: {n} candidatos, cierran dentro de {q}").format(n=len(e.get("candidatos") or []), q=horas_txt(e.get("quedan", 0))),
                              lambda: menu_elecciones(p), ayuda=tr("Presentarte y votar. Un voto por cuenta, y no se cambia.")))
        for b in i.get("bonos") or []:
            out.append(Opcion(tr("En la ciudad: {n}, {q} más").format(n=tr_servidor(b.get("nombre", "")), q=horas_txt(b.get("quedan", 0))),
                              ayuda=tr("Un proyecto que salió bien: su efecto es para todos mientras dure.")))
        obras = [o for o in i.get("obras") or [] if o.get("estado") == "obra"]
        for o in obras:
            out.append(Opcion(tr("En obras: {n}, acaba dentro de {q}").format(n=tr_servidor(o.get("nombre", "")), q=horas_txt(o.get("quedan", 0))),
                              ayuda=tr("Al acabar sale bien o mal, según el proyecto.")))
        out.append(Opcion(tr("Los proyectos que tiene este servidor"), lambda: menu_proyectos(p),
                          ayuda=tr("Lo que cuesta cada uno, lo que tarda, lo fácil que sale y su efecto. Solo quien gobierna los propone.")))
        if a and a.get("tu") and not i.get("suspendida"):
            out.append(Opcion(tr("Tu despacho"), lambda: menu_despacho(p), ayuda=tr("El impuesto, los proyectos y dejar el cargo.")))
        if i.get("suspendida"):
            out.append(Opcion(tr("La alcaldía está suspendida"), ayuda=tr("Quien administra el servidor la ha parado: nadie puede presentarse, votar ni proponer nada.")))
        return out
    app.abrir(_Menu(app, tr("La alcaldía del servidor"), ops, intro=tr("F1 explica cada opción")))


def menu_elecciones(p):
    app = p.app
    s = _sis(p)

    def ops():
        e = (s.info() or {}).get("eleccion")
        if not e:
            return [Opcion(tr("Ahora no hay elecciones"), ayuda=tr("Se convocan cuando no gobierna nadie, o cuando lo decide quien administra el servidor."))]
        out = []
        if (s.info() or {}).get("puedes"):
            out.append(Opcion(tr_servidor(s.info()["puedes"]), ayuda=tr("Lo pide este servidor para votar y presentarse.")))
        elif not e.get("candidato"):
            out.append(Opcion(tr("Presentarte a la alcaldía"),
                              lambda: _confirmar(p, tr("Presentarte a la alcaldía"), tr("Sí, presentarme"), lambda: s.enviar("presentarse")),
                              ayuda=tr("Antes se leen las reglas de este servidor.")))
        else:
            out.append(Opcion(tr("Te has presentado"), ayuda=tr("Al cerrar las elecciones se cuenta cuántos votos tienes.")))
        for c in e.get("candidatos") or []:
            if e.get("votado"):
                out.append(Opcion(tr("Candidatura: {n}").format(n=c.get("nombre", "")), ayuda=tr("Ya has votado en estas elecciones.")))
            else:
                out.append(Opcion(tr("Votar a {n}").format(n=c.get("nombre", "")),
                                  (lambda c=c: _confirmar(p, tr("Votar a {n}").format(n=c.get("nombre", "")), tr("Sí, votar a {n}").format(n=c.get("nombre", "")),
                                                          lambda: s.enviar("votar", k=c.get("k")))),
                                  ayuda=tr("Un voto por cuenta, y no se cambia.")))
        if not e.get("candidatos"):
            out.append(Opcion(tr("Todavía no se ha presentado nadie"), ayuda=tr("Si nadie se presenta, la alcaldía sigue como está.")))
        return out
    app.abrir(_Menu(app, tr("Las elecciones a la alcaldía"), ops))


def menu_proyectos(p, proponer=False):
    app = p.app
    s = _sis(p)

    def ops():
        out = []
        for pr in (s.info() or {}).get("proyectos") or []:
            texto = s.proyecto_txt(pr)
            if proponer:
                motivo = tr_servidor(pr.get("motivo") or "")
                out.append(Opcion(tr("Proponer: {t}").format(t=texto) + ((" " + tr("No se puede: {m}").format(m=motivo)) if motivo else ""),
                                  (lambda pr=pr: _confirmar(p, tr_servidor(pr.get("nombre", "")),
                                                            tr("Sí, pagar {c} de las arcas y empezar las obras").format(c=euros(int(pr.get("coste", 0)))),
                                                            lambda: s.proyecto(pr.get("id")))),
                                  ayuda=tr_servidor(pr.get("desc", "")) + " " + tr("Se paga una sola vez, del presupuesto, y queda en el libro del servidor.")))
            else:
                out.append(Opcion(texto, ayuda=tr_servidor(pr.get("desc", ""))))
        return out or [Opcion(tr("Este servidor no tiene proyectos"), ayuda=tr("Los pone quien lo administra."))]
    app.abrir(_Menu(app, tr("Proponer un proyecto") if proponer else tr("Los proyectos de este servidor"), ops))


def menu_despacho(p):
    app = p.app
    s = _sis(p)

    def impuesto():
        r = (s.info() or {}).get("reglas") or {}
        lista = [Opcion(tr("{n} por ciento").format(n=v), (lambda v=v: _confirmar(p, tr("El impuesto"), tr("Sí, ponerlo en el {n} por ciento").format(n=v),
                                                                                    lambda: s.enviar("impuesto", v=v))),
                        ayuda=tr("Lo que el ayuntamiento retiene de las nóminas que paga el servidor. Se puede cambiar una vez cada hora."))
                 for v in range(int(r.get("impuesto_min", 0)), int(r.get("impuesto_max", 0)) + 1)]
        app.abrir(_Menu(app, tr("El impuesto de las nóminas"), lista))

    def ops():
        i = s.info() or {}
        if not s.eres_alcalde():
            return [Opcion(tr("Ya no gobiernas la ciudad"), ayuda=tr("Se ha acabado tu mandato, o lo ha decidido quien administra el servidor."))]
        return [Opcion(tr("El impuesto: {n} por ciento").format(n=int(i.get("impuesto", 0))), impuesto,
                       ayuda=tr("Entre el mínimo y el máximo de este servidor. Más impuesto llena las arcas y deja nóminas más flacas para todos.")),
                Opcion(tr("Proponer un proyecto. Gastado hoy: {g}").format(g=euros(int(i.get("gastado_hoy", 0)))), lambda: menu_proyectos(p, True),
                       ayuda=tr("El servidor comprueba cada uno con el presupuesto y sus topes, y lo paga una sola vez.")),
                Opcion(tr("Dejar la alcaldía"), lambda: _confirmar(p, tr("Dejar la alcaldía"), tr("Sí, dejar el cargo"), lambda: s.enviar("dimitir")),
                       ayuda=tr("La ciudad se queda sin alcalde ni alcaldesa hasta las próximas elecciones o el próximo nombramiento."))]
    app.abrir(_Menu(app, tr("Tu despacho"), ops))
