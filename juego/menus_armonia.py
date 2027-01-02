"""Invocación en dos pasos. La oración y el regreso nunca exigen practicar el hechizo."""
from . import armonia_espiritus as A, ciclo_vida as C, espiritu_estado as E, magia, ultratumba as U, visitantes_cielo as V
from .i18n import tr
from .menus import Menu, Opcion


def _ayuda():
    return tr("Puedes rezar antes de dejar entrar al espíritu. Si rechaza las oraciones, el Poder Soberano Oscuro se hará cargo de él.")


def _visita():
    return tr("Un espíritu del Cielo puede acompañarte, ayudar a los demás, encarnarse o volver por voluntad propia.")


def _acceso(p):
    return E.local(p) and (A.activa(p) or A.atacantes(p) or A.disponible(p) or V.visita(p) or V.disponible(p))


def hechizo(p, valido):
    if not _acceso(p):
        return []
    return [Opcion(lambda: tr("Invocar espíritus") + ". " + tr("Dominio, {n} por ciento.").format(
        n=magia.dominio(p, magia.INVOCAR)), lambda: valido() and abrir(p), ayuda=_visita() + " " + _ayuda())]


def opciones(p, valido):
    if not _acceso(p):
        return []
    return [Opcion(tr("Invocar y armonizar espíritus"), lambda: valido() and abrir(p), ayuda=_visita() + " " + _ayuda())]


def abrir(p):
    if not _acceso(p):
        return
    app, j, mundo = p.app, p.j, p.mundo
    cuerpo, forma = C.cuerpo(p)["id"], E.en_espiritu(p)
    if A.disponible(p):
        A.preparar(p)
    V.preparar(p)

    def vigente():
        return (E.local(p) and p.j is j and p.mundo is mundo and C.cuerpo(p)["id"] == cuerpo
                and E.en_espiritu(p) == forma and app.pila and app.pila[-1] is menu)

    def anunciar(texto):
        menu.i = 0
        menu.refrescar(False)
        app.son("teletransporte" if texto else "rechazo")
        app.decir(texto or tr("Este vínculo ya no está disponible."), True)

    def actuar(clave, alma, accion, persona=None):
        if not vigente():
            return
        if U.consultar(p).get("almas", {}).get(clave) is not alma:
            return anunciar("")
        nombre = alma["nombre"]
        if accion == "rezar":
            return anunciar(A.rezar(p, clave))
        elif accion == "invocar" and A.enlazar(p, clave):
            nivel = magia.dominio(p, magia.INVOCAR)
            avance = magia.anotar(p, magia.INVOCAR, magia.Lance(nivel, False), uso_real=True)
            return anunciar(tr("{n} se acerca. Todavía puedes rezar antes de que entre.").format(n=nombre) + " " + avance)
        elif accion == "volver" and A.devolver(p, clave):
            return anunciar(tr("Se ha cortado el vínculo con {n}.").format(n=nombre))
        elif accion == "entrar" and A.soltar(p, clave):
            return anunciar(tr("{n} ha entrado en el mundo mortal.").format(n=nombre))
        elif accion == "poseer" and A.poseer(p, clave, persona):
            return anunciar(tr("{n} ha tomado el control de {persona}.").format(n=nombre, persona=persona.nombre))
        anunciar("")

    def cielo(a, accion, k=None):
        if not vigente():
            return
        texto = V.invitar(p, k, a) if accion == "invitar" else V.hablar(p, a, accion)
        anunciar(texto)

    def celestes():
        a = V.visita(p)
        if a:
            if V.disponible(p):
                for texto, accion in ((tr("Pedir noticias del Cielo a {n}"), "noticias"),
                                      (tr("Pedir consejo a {n}"), "consejo"),
                                      (tr("Pedir a {n} que rece las oraciones de la Estrella"), "rezar"),
                                      (tr("Preguntar a {n} qué desea hacer"), "decidir")):
                    yield Opcion(texto.format(n=a["nombre"]), lambda a=a, x=accion: cielo(a, x), ayuda=_visita())
            yield Opcion(tr("Despedirse de {n} y abrir el camino al Cielo").format(n=a["nombre"]),
                         lambda a=a: cielo(a, "volver"), ayuda=_visita())
        else:
            for k, a in V.opciones(p):
                yield Opcion(tr("Invitar a {n} desde el Cielo").format(n=a["nombre"]),
                             lambda k=k, a=a: cielo(a, "invitar", k), ayuda=_visita())

    def filas():
        ops = []
        ligada = A.activa(p)
        atendidos = dict(A.atacantes(p))
        if ligada:
            atendidos[ligada] = U.consultar(p)["almas"][ligada]
        for k, a in atendidos.items():
            nombre = a["nombre"]
            ops.append(Opcion(tr("Armonizar a {n} con las oraciones de la Estrella").format(n=nombre),
                               lambda k=k, a=a: actuar(k, a, "rezar"), ayuda=_ayuda()))
            if k != ligada:
                continue
            ops.append(Opcion(tr("Devolver a {n} y cortar el vínculo").format(n=nombre),
                               lambda k=k, a=a: actuar(k, a, "volver")))
            if a.get("enlace") != "vinculo":
                ops.append(Opcion(tr("{n} ya está en el mundo mortal.").format(n=nombre)))
            elif A.disponible(p):
                aviso = (tr("{n} es hostil y puede atacarte. Puedes volver a este menú para cortar el vínculo.").format(n=nombre)
                         if A.enemiga(p, k) else _ayuda())
                ops.append(Opcion(tr("Dejar que {n} entre en el mundo mortal").format(n=nombre),
                                   lambda k=k, a=a: actuar(k, a, "entrar"), ayuda=aviso))
                for q in A.candidatos(p, k):
                    ops.append(Opcion(tr("Dejar que {n} posea a {persona}").format(n=nombre, persona=q.nombre),
                                       lambda k=k, a=a, q=q: actuar(k, a, "poseer", q), ayuda=aviso))
        ops.extend(celestes())
        if not ligada and A.disponible(p):
            for k, a in A.opciones(p):
                if k not in atendidos:
                    ops.append(Opcion(tr("Establecer un vínculo con {n}").format(n=a["nombre"]),
                                       lambda k=k, a=a: actuar(k, a, "invocar"), ayuda=_ayuda()))
        return ops or [Opcion(tr("No quedan espíritus disponibles para invocar."))]

    menu = Menu(app, tr("Invocar y armonizar espíritus"), filas, espiritu=True)
    app.abrir(menu)
