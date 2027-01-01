"""Un libro de Marli y un solo dominio por fórmula, también en la época actual."""
from . import ciclo_vida as C, espiritu_estado as E, magia, pacifismo, senderos
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


BASE = 25


def _permitidas(p):
    return [k for k in magia.IDS if (k not in magia.VIOLENTOS or not pacifismo.activo(p)) and magia.ficha(p, k)]


def _incorporar(d, k, minimo):
    magia.incorporar(d, k, minimo)
    if k not in d.setdefault("formulas_marli", []):
        d["formulas_marli"].append(k)


def pasar_libro(origen, destino):
    """El ejemplar anotado pasa por el baúl. No transfiere el resto del inventario ni las lecciones privadas."""
    a = magia._practica(origen.get("ciclo_vida", {}).get("jugador", {}))
    cuerpo = destino.get("ciclo_vida", {}).get("jugador", {})
    if not a.get("libro_marli") or not cuerpo.get("id"):
        return
    b = magia._practica(cuerpo)
    if not b:
        b = cuerpo["magia"] = dict(v=1, oficio=a["oficio"], hechizos=[], dominio={})
    b["libro_marli"] = True
    for k in magia.IDS:
        if k in a.get("formulas_marli", ()) and k in a["hechizos"]:
            _incorporar(b, k, magia._nivel(a, k))


def _disponible(p):
    return E.local(p) and p.cfg["epoca_magia"] and magia._libre(p)


def opcion(p, *, tienda=None, contexto=None, orbital=False):
    """En la mochila solo se abre el ejemplar comprado. El cobro pertenece a la cabaña."""
    if not _disponible(p) or tienda and magia._pasado(p):
        return []
    cuerpo = C.cuerpo(p)
    if not tienda and not magia._practica(cuerpo).get("libro_marli"):
        return []
    app = p.app
    permiso = senderos.permiso(p, "epoca_magia", libre=bool(tienda), prision_adulta=not tienda)
    titulo = tr("Grimorio y clases de Marli") if tienda else tr("Grimorio de Marli")
    ayuda = tr("Puedes probar los hechizos al 0% sin el libro. Leerlo asegura un mínimo del 5% y una clase, del {n}%. Conservas el progreso más alto.").format(n=BASE)
    menu = origen = None

    def vigente():
        return (permiso() and _disponible(p) and (not tienda or tienda[0]() and not magia._pasado(p))
                and (contexto is None or contexto()))

    def opcion_fila(texto, accion, pista):
        def ejecutar():
            if (vigente() and app.pila[-2:] == [origen, menu] and fila in menu.opciones
                    and entrada in origen.opciones):
                accion()
        fila = Opcion(texto, ejecutar, ayuda=pista)
        return fila

    def anunciar(texto):
        menu.refrescar(False)
        app.son("menu_ok")
        app.decir(texto, True)

    def comprar(precio):
        if not tienda or magia._practica(cuerpo).get("libro_marli") or not _permitidas(p):
            return
        if tienda[1]() == precio and tienda[2](p, precio):
            magia.registro(p, cuerpo)["libro_marli"] = True
            anunciar(tr("Ya tienes el grimorio de Marli. Léelo aquí o en Inventario, Armas, Hechizos."))

    def leer():
        d = magia._practica(cuerpo)
        if not d.get("libro_marli"):
            return
        antes = len(d["hechizos"])
        for k in _permitidas(p):
            _incorporar(d, k, 5)
        anunciar(tr("Lees el grimorio. Hechizos nuevos: {n}. El dominio de cada hechizo permitido sube al menos al 5%.").format(n=len(d["hechizos"]) - antes))

    def clase(a, precio):
        k = a["id"]
        d = magia._practica(cuerpo)
        if (not tienda or k not in _permitidas(p) or magia.ficha(p, k) != a or tienda[1]() != precio
                or k in d.get("formulas_marli", ()) and magia._nivel(d, k) >= BASE):
            return
        if tienda[2](p, precio):
            d = magia.registro(p, cuerpo)
            _incorporar(d, k, BASE)
            anunciar(tr("Marli te enseña {nombre}. Dominio: {n}%.").format(nombre=a["nombre"], n=magia._nivel(d, k)))

    def practicar(a):
        k = a["id"]
        d = magia._practica(cuerpo)
        if (not d.get("libro_marli") or k not in d.get("formulas_marli", ()) or k not in magia.aprendidos(p)
                or magia.ficha(p, k) != a or magia.dominio(p, k) >= 100):
            return
        gasto = magia.coste(p, a)
        if gasto is None:
            return
        p.j.foco -= gasto
        lance = magia.intento(p, k)
        p.son("teletransporte")
        anunciar(tr("Practicas {nombre} con una figura de luz.").format(nombre=a["nombre"]) + " " + magia.anotar(p, k, lance))

    def filas():
        d = magia._practica(cuerpo)
        precio = tienda[1]() if tienda else None
        if d.get("libro_marli"):
            yield opcion_fila(tr("Leer el grimorio de Marli"), leer, ayuda)
        elif tienda:
            yield opcion_fila(tr("Comprar el grimorio de Marli, {precio}").format(precio=euros(precio)),
                              lambda: comprar(precio), ayuda)
        for k in _permitidas(p):
            a = magia.ficha(p, k)
            propio = k in d.get("formulas_marli", ())
            grado = magia._nivel(d, k)
            if tienda and (not propio or grado < BASE):
                texto = tr("Aprender {nombre} con Marli, {precio}").format(nombre=a["nombre"], precio=euros(precio))
                yield opcion_fila(texto, lambda a=a: clase(a, precio), ayuda + " " + magia.ayuda(a))
            if propio:
                pista = magia.ayuda(a, p) + " " + magia.controles()
                if d.get("libro_marli") and magia.dominio(p, k) < 100:
                    texto = tr("Practicar {nombre}, {n}%").format(nombre=a["nombre"], n=grado)
                    yield opcion_fila(texto, lambda a=a: practicar(a),
                        tr("Gastas concentración y practicas sin herir a nadie.") + " " + pista)
                else:
                    yield Opcion(tr("{nombre}, dominio aprendido: {n}%").format(nombre=a["nombre"], n=grado), ayuda=pista)

    def abrir():
        nonlocal menu, origen
        if (vigente() and app.pila and isinstance(app.pila[-1], Menu) and entrada in app.pila[-1].opciones
                and (tienda or magia._practica(cuerpo).get("libro_marli"))):
            origen = app.pila[-1]
            menu = Menu(app, titulo, filas, intro=ayuda)
            app.abrir(menu)

    entrada = Opcion(tr("Hechizos") if orbital else titulo, abrir, ayuda=titulo + ". " + ayuda)
    return [entrada]
