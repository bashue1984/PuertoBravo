"""Menús de las mejoras del foro de la 1.8.2: ceder un negocio (ceder.py) y la separación y el divorcio (divorcio.py).

- En el menú de cada negocio tuyo, «Ceder el negocio y devolverlo a como estaba», con lo que pierdes, a quién va y lo
  que ganas dicho antes de confirmar. En un local que cediste, su gente te saluda al entrar, una vez al día.
- En la ficha de la persona con la que te casaste: el régimen económico, y, si estáis separados, reconciliarse, pedir el
  divorcio y cómo van los trámites. En los juzgados (aunque el juicio y la cárcel estén apagados), firmarlo: una escena
  por partes como la misa (Intro adelanta, N repite, Tabulador dice el momento, Escape sale sin firmar).
"""
from .i18n import tr

from . import ceder as C
from . import contrato_boda, divorcio as D, menus_contrato
from .menus import Menu, Opcion, _fin_actividades


def _volver_al_juego(p):
    app = p.app
    while len(app.pila) > 1 and app.pila[-1] is not p:
        app.pila.pop()


# ====================================================================== ceder un negocio
def texto_ceder(p, l):
    tipo = p.ced_tipo(l)
    if tipo == "tomado":
        from . import locales
        return tr("Ceder el local y devolvérselo a {dueno} como estaba").format(dueno=(locales.estado(p, l) or {}).get("dueno") or tr("su dueño"))
    if tipo == "crimen":
        return tr("Ceder el negocio a {banda} y dejarlo como está").format(banda=C.banda_crimen(p, l.tipo))
    return tr("Ceder el negocio y devolverlo a como estaba")


def opcion_ceder(p, l, al_ceder=None):
    """La opción de ceder, con su confirmación."""
    app = p.app

    def confirmar():
        motivo = p.ced_motivo(l)
        if motivo:
            app.son("error")
            app.decir(motivo, True)
            return

        def si():
            app.cerrar(m)
            ok, texto = p.ced_ceder(l)
            if not ok:
                app.son("error")
                if texto:
                    app.decir(texto, True)
                return
            if al_ceder:
                al_ceder()
            _volver_al_juego(p)
            if texto:
                app.decir(texto, True)
        m = Menu(app, p.ced_resumen(l), [
            Opcion(tr("No, me lo quedo"), lambda: app.cerrar(m), ayuda=tr("Sigue siendo tuyo, como hasta ahora.")),
            Opcion(tr("Sí, cederlo"), si, callado=True, ayuda=tr("Se hace al momento y no se puede deshacer. Lo que tengas en marcha en ese negocio, dicho en el título, se cancela a la vez."))],
            intro=tr("Lo que pasa si lo cedes está en el título. F1 explica cada opción"))
        app.abrir(m)
    return Opcion(lambda: texto_ceder(p, l), confirmar,
                  ayuda=tr("Renuncias a él sin desmantelarlo: su gente sigue en sus puestos, lo que da sigue igual y tus mejoras se quedan. Tú dejas de cobrarlo y de pagar impuestos por él, "
                           "y vuelves a entrar como un cliente más. A cambio, el barrio te lo agradece, en la calle te respetan más, la gente lo recuerda y, si lo llevaste el tiempo "
                           "suficiente, te pagan por la marca que dejaste. Lo que tengas en marcha en ese negocio (un encargo o un pedido suyo, la extorsión de una banda, "
                           "los coches de tu taller) no lo impide: se cancela al momento al cederlo. Antes de confirmar se dice todo, también qué se cancela."))


def _insertar(menu, extra, cambiantes=None):
    """Añade opciones a un menú de lugar antes de la de salir, y que se queden aunque el menú se vuelva a leer.
    cambiantes, si se da, es una función que da otras opciones que se vuelven a calcular cada vez que se lee el menú (las
    del juzgado: tras firmar el divorcio la de firmar ya no está, foro 1111)."""
    if not extra and cambiantes is None:
        return
    fuente = menu._fuente

    def ops():
        lista = list(fuente() if callable(fuente) else fuente)
        # Dos acciones distintas pueden tener el mismo nombre.
        mas = []
        for o in list(extra) + (list(cambiantes()) if cambiantes else []):
            if o not in lista and o not in mas:
                mas.append(o)
        pos = _fin_actividades(lista)
        lista[pos:pos] = mas
        return lista
    menu._fuente = ops
    menu.refrescar(False)


def opciones_lugar(p, l, menu):
    """Lo que añade esto al menú de un lugar: ceder un negocio tuyo, el saludo de la gente de uno que cediste y, en los
    juzgados, el divorcio."""
    if not isinstance(menu, Menu) or menu is p:
        return
    extra = []
    if C.activo(p) and p.ced_tipo(l) in ("comprado", "crimen", "servidor"):
        extra.append(opcion_ceder(p, l))
    saludo = p.ced_saludo(l)
    if saludo:
        p.decir(saludo)
    _insertar(menu, extra, (lambda: opciones_juzgado(p, l)) if p.sep_es_juzgado(l) else None)


def tiene_menu(p, l):
    """¿Abre esto un menú en un lugar que si no no lo tendría? Los juzgados con un divorcio pendiente, con el juicio y la
    cárcel apagados."""
    return p.sep_es_juzgado(l) and D.activo(p) and p.sep_rel()[0] is not None


def menu_lugar(p, l):
    from .menus_juego import _menu_lugar
    _menu_lugar(p, l, [Opcion(l.desc or l.nombre, ayuda=tr("Cómo es este sitio. Intro lo vuelve a leer."))])


# ====================================================================== el matrimonio, la separación y el divorcio
def opciones_casados(p, pers, refrescar):
    """En la ficha de tu pareja, casados y juntos: el régimen económico, que se cambia ante notario."""
    if not D.activo(p):
        return []
    pid = pers["id"]
    app = p.app

    def menu_regimen():
        def poner(reg):
            def f():
                ok, texto = p.sep_cambiar_regimen(pid, reg["id"])
                app.cerrar(m)
                if not ok and texto:
                    app.son("error")
                if texto:
                    app.decir(texto, True)
                refrescar()
            return f
        m = Menu(app, tr("Régimen económico del matrimonio. Cambiarlo ante notario cuesta {euros} euros").format(euros=D.AJ.entero("capitulaciones_coste")),
                 [Opcion(tr("{nombre}. {desc}").format(nombre=reg["nombre"][:1].upper() + reg["nombre"][1:], desc=reg["desc"]).strip(), poner(reg),
                         ayuda=tr("Al divorciaros, a tu pareja le tocaría un {r} por ciento de lo ganado desde la boda y un {c} por ciento del valor de la casa en la que vivís{pension}.").format(
                             r=int(reg["reparto_pct"]), c=int(reg["casa_pct"]), pension=tr(", y puede haber pensión") if reg["pension"] else tr(", sin pensión")))
                  for reg in D.REGIMENES])
        app.abrir(m)
    r = p.relacion(pid)
    return menus_contrato.opcion_casados(p, pers) + [Opcion(lambda: tr("Régimen económico: {regimen}").format(regimen=D.regimen(p.relacion(pid).get("regimen") or D.regimen_serie())["nombre"]), menu_regimen,
                   ayuda=tr("Cómo se repartiría lo vuestro si un día os divorciáis. Se elige ante notario, con lo que cuesta. "
                            "Si rompéis, no se borra la boda: os separáis y seguís casados hasta que se firme el divorcio, y mientras tanto podéis reconciliaros."))] if r.get("compromiso") == "casados" else []


def opciones_separados(p, pers, refrescar):
    """En la ficha de la persona de la que estás separado: reconciliarse, el divorcio y cómo va."""
    pid = pers["id"]
    r = p.j.relaciones.get(pid) or {}
    s = r.get("sep")
    app = p.app
    if not isinstance(s, dict):
        return []
    if not D.activo(p):
        return [Opcion(tr("Estáis separados, pero la separación y el divorcio están desactivados en Opciones"),
                       ayuda=tr("Se activan en Opciones, Vida, reputación y consecuencias. Mientras tanto, todo sigue como está."))]

    def reconciliar():
        ok, texto = p.sep_reconciliar(pid)
        if not ok and texto and not texto.startswith(tuple(D.AJ.lista("frases_reconcilia_mal"))):
            app.son("error")
        app.decir(texto, True)
        refrescar()
    ops = [Opcion(tr("Intentar la reconciliación"), reconciliar,
                  ayuda=tr("En persona o por teléfono, una vez al día y pasados unos días desde la separación. Sale mejor cuanto más os hayáis vuelto a acercar: las charlas, los regalos y pedir perdón ayudan. "
                           "Si sale bien, volvéis a estar juntos, casados como antes, y se acaban los trámites."))]
    if s.get("fase") == "separados":
        ops.append(Opcion(tr("Pedir el divorcio"), lambda: menu_divorcio(p, pers, refrescar),
                          ayuda=tr("Eliges abogado y si es de mutuo acuerdo, más barato y rápido, si aún os lleváis bien, o contencioso. Cuando esté listo, se firma en los juzgados. "
                                   "Si pasan unas semanas sin que nadie haga nada, lo pedirá tu pareja.")))
    else:
        nombre_z, lz = p.sep_juzgado()

        def gps():
            if lz is not None:
                _volver_al_juego(p)
                p.gps_a_lugar(lz)
        ops.append(Opcion(lambda: p.sep_estado_txt(p.j.relaciones.get(pid) or {}) + ". " + tr("Se firma en {juzgado}").format(juzgado=nombre_z), gps,
                          ayuda=tr("Intro marca los juzgados en el GPS. Si no vas a firmar en el plazo, se firma sin ti y el reparto sale peor.")))
    return ops


def menu_divorcio(p, pers, refrescar):
    pid = pers["id"]
    r = p.relacion(pid)
    app = p.app

    def pedir(tipo, ab):
        def f():
            ok, texto = p.sep_pedir_divorcio(pid, tipo, ab["id"])
            app.cerrar(m)
            if not ok and texto:
                app.son("error")
            if texto:
                app.decir(texto, True)
            refrescar()
        return f
    ops = []
    for tipo in ("mutuo", "contencioso"):
        if tipo == "mutuo" and not p.sep_mutuo_posible(r):
            ops.append(Opcion(tr("De mutuo acuerdo: {n} no quiere").format(n=pers["nombre"]),
                              ayuda=tr("Para ponerse de acuerdo hace falta que aún os llevéis algo. Acercaos un poco o pedidlo contencioso.")))
            continue
        for ab in D.ABOGADOS:
            ops.append(Opcion(tr("{tipo}, con {abogado}: {euros} euros, unos {dias} días. {desc}").format(
                tipo=tr("De mutuo acuerdo") if tipo == "mutuo" else tr("Contencioso"), abogado=ab["nombre"], euros=p.sep_coste(tipo, ab), dias=p.sep_dias(tipo, ab), desc=ab["desc"]).strip(),
                pedir(tipo, ab), callado=True,
                ayuda=(tr("Os ponéis de acuerdo en todo: es más barato y rápido, a tu pareja le toca algo menos y no suele haber pensión.") if tipo == "mutuo"
                       else tr("Cada uno con su abogado: cuesta más, tarda más y puede haber pensión.")) + " " +
                      tr("Un buen abogado defiende mejor tu parte del reparto. Con tu abogado de confianza de la vida honrada, te sale más barato.")))
    reg = D.regimen(r.get("regimen") or D.regimen_serie())
    m = Menu(app, tr("Pedir el divorcio. Régimen de {regimen}").format(regimen=reg["nombre"]), ops,
             intro=tr("Se paga al abogado ahora. F1 explica cada opción"))
    app.abrir(m)


def opciones_juzgado(p, l):
    """En los juzgados: firmar el divorcio cuando está listo, o empezar los trámites."""
    if not D.activo(p):
        return []
    pid, r = p.sep_rel()
    if pid is None:
        return []
    pers = p.persona_social(pid) or {"id": pid, "nombre": tr("tu pareja")}
    s = r["sep"]
    if s.get("fase") == "firma" and contrato_boda.necesita_juicio(p, r):          # contencioso sin contrato, o impugnado: antes, el juicio (foro 1112)
        return [Opcion(tr("Ir al juicio de tu divorcio con {n}").format(n=pers["nombre"]), lambda: menus_contrato.juicio(p, pid, pers), callado=True,
                       ayuda=tr("Una escena por partes: la acusación, tu declaración, las pruebas, la oferta de última hora de la otra parte y la sentencia. "
                                "Lo que elijas, con algo de suerte, sube o baja lo que se lleva tu pareja. Escape sale antes de la sentencia, y puedes volver mientras dure el plazo."))]
    if s.get("fase") == "firma":
        return [Opcion(tr("Firmar el divorcio con {n}").format(n=pers["nombre"]), lambda: firma(p, pid, pers), callado=True,
                       ayuda=tr("Una escena por partes: el convenio, el reparto y la firma. Escape sale antes de firmar, y puedes volver mientras dure el plazo."))]
    if s.get("fase") == "tramite":
        return [Opcion(tr("Tu divorcio con {n}: aún en trámite").format(n=pers["nombre"]), ayuda=p.sep_estado_txt(r))]
    return [Opcion(tr("Pedir aquí el divorcio de {n}").format(n=pers["nombre"]), lambda: menu_divorcio(p, pers, lambda: None),
                   ayuda=tr("Lo mismo que desde su ficha: eliges abogado y si es de mutuo acuerdo o contencioso."))]


def firma(p, pid, pers):
    """La firma del divorcio, por partes."""
    from .menus_iglesia import Ceremonia
    app = p.app
    nombre_z, _ = p.sep_juzgado()
    r = p.relacion(pid)
    if (r.get("sep") or {}).get("fase") != "firma":                     # ya firmado: no hay otro reparto que anunciar (foro 1111)
        app.decir(tr("Ya no tienes ningún divorcio pendiente de firmar."), True)
        return
    ab = D.abogado((r.get("sep") or {}).get("abogado"))
    parte, comp, pension, semanas = p.sep_reparto(r)
    hecho = {"texto": ""}
    e = Ceremonia(p, tr("La firma de tu divorcio, en {juzgado}").format(juzgado=nombre_z),
                  final=lambda: "" if hecho["texto"] else tr("Sales sin firmar. Puedes volver mientras dure el plazo."))
    e.paso(0.4, tr("la sala"), lambda: (e.son("puerta_entrar", vol=0.6), e.decir(tr("Una sala pequeña, con una mesa larga y dos sillas a cada lado. {n} ya está allí, con su abogado.").format(n=pers["nombre"]))))
    e.paso(3.5, tr("el convenio"), lambda: e.decir(tr("{abogado} lee el convenio: lo ganado durante el matrimonio, la casa y la pensión, según vuestro régimen.").format(abogado=ab["nombre"][:1].upper() + ab["nombre"][1:])))
    e.paso(4.0, tr("el reparto"), lambda: e.decir(
        (tr("A {n} le tocan {euros} euros").format(n=pers["nombre"], euros=parte + comp) if parte + comp else tr("No hay nada que repartir"))
        + (tr(", y una pensión de {euros} euros, {k} veces").format(euros=pension, k=semanas) if pension else "") + "."))

    def firmar():
        hecho["texto"] = p.sep_firmar(pid, presente=True)
        e.decir(hecho["texto"])
    e.paso(4.0, tr("la firma"), firmar)
    e.paso(3.0, tr("la salida"), lambda: e.decir(tr("Sales a la calle. Hace el mismo tiempo que al entrar, pero no es el mismo día.")))
    app.abrir(e)
