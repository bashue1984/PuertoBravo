"""La aplicación Mercado del móvil y del portátil (issue 171): buscar, la ficha de cada cosa, comparar, seguir precios y
llevarte en el GPS. Las cuentas y los precios, en mercado_precios.py; aquí solo se enseñan, en líneas cortas y con lo más
importante delante. Es la misma aplicación en los dos aparatos, así que dicen lo mismo a la vez."""
from .i18n import tr
from .menus import Menu, Opcion, pedir_numero
from .formato import euros
from . import menus_extra, mercado_precios as MP

CATEGORIAS = ("", "casa", "negocio", "arma", "vehiculo")


class MenuMercado(Menu):
    """Un menú del mercado: se vuelve a leer solo cuando llegan precios nuevos del servidor."""
    es_mercado = True


def _filtro(p):
    return p.sis.mercado_precios.filtro


def _distritos(mk, cat=""):
    vistos = {}
    for a in mk.catalogo()[0]:
        if not cat or a["cat"] == cat:
            vistos.setdefault(a["dist"], a["distrito"])
    return sorted(vistos.items(), key=lambda x: x[1])


def resultados(p):
    """Lo que encaja con el filtro, del más barato al más caro: [(activo, precio)]."""
    mk, f = p.sis.mercado_precios, _filtro(p)
    out = []
    for a in mk.catalogo()[0]:
        if (f["cat"] and a["cat"] != f["cat"]) or (f["dist"] and a["dist"] != f["dist"]):
            continue
        n = mk.precio(a["id"])
        if n is None or (f["min"] and n < f["min"]) or (f["max"] and n > f["max"]):
            continue
        out.append((a, n))
    return sorted(out, key=lambda x: (x[1], x[0]["nombre"]))


def _filtro_txt(p):
    f = _filtro(p)
    partes = [MP.NOMBRE_CAT.get(f["cat"], tr("todo")) if f["cat"] else tr("todo")]
    if f["dist"]:
        partes.append(dict(_distritos(p.sis.mercado_precios)).get(f["dist"], f["dist"]))
    if f["min"]:
        partes.append(tr("desde {e}").format(e=euros(f["min"])))
    if f["max"]:
        partes.append(tr("hasta {e}").format(e=euros(f["max"])))
    return ", ".join(partes)


def linea(p, a, n):
    """Una línea de la lista: qué, dónde, cuánto y hacia dónde va."""
    mk = p.sis.mercado_precios
    mk.visto(a["id"], n)
    extra = ""
    if a["cat"] in ("casa", "negocio"):
        e = mk.estimacion(a, n)
        if e.get("neto"):
            extra = tr(", da unos {e} al día").format(e=euros(e["neto"]))
        return tr("{nombre}, en {d}: {e}{extra}, {t}").format(nombre=a["nombre"], d=a["distrito"], e=euros(n), extra=extra, t=mk.tendencia_txt(a))
    return tr("{nombre} en {sitio}, {d}: {e}, {t}").format(nombre=a["nombre"], sitio=a["sitio"], d=a["distrito"], e=euros(n), t=mk.tendencia_txt(a))


def abrir(p):
    app = p.app
    mk = p.sis.mercado_precios
    if mk.en_red() and mk.red() is None:
        mk.pedir()
    f = _filtro(p)

    def cambiar_cat():
        i = CATEGORIAS.index(f["cat"]) if f["cat"] in CATEGORIAS else 0
        f["cat"] = CATEGORIAS[(i + 1) % len(CATEGORIAS)]
        if f["dist"] and f["dist"] not in dict(_distritos(mk, f["cat"])):
            f["dist"] = ""
        m.refrescar(False)
        app.decir(tr("Categoría: {c}").format(c=MP.NOMBRE_CAT.get(f["cat"], tr("todo")) if f["cat"] else tr("todo")), True)

    def cambiar_dist():
        lista = [("", tr("todos"))] + _distritos(mk, f["cat"])
        i = next((k for k, (d, _) in enumerate(lista) if d == f["dist"]), 0)
        f["dist"] = lista[(i + 1) % len(lista)][0]
        m.refrescar(False)
        app.decir(tr("Distrito: {d}").format(d=lista[(i + 1) % len(lista)][1]), True)

    def precio(clave):
        def poner(n):
            f[clave] = int(n)
            m.refrescar(False)
        return lambda: pedir_numero(app, tr("Precio mínimo, en euros") if clave == "min" else tr("Precio máximo, en euros"), poner)

    def quitar_precios():
        f["min"] = f["max"] = 0
        m.refrescar(False)
        app.decir(tr("Sin límite de precio."), True)

    def ops():
        vig = p.j.mercado_precios.vigila
        comp = p.j.mercado_precios.comparar
        return [
            Opcion(lambda: tr("Ver lo que encaja: {n}. {f}").format(n=len(resultados(p)), f=_filtro_txt(p)), lambda: lista_resultados(p),
                   ayuda=tr("Del más barato al más caro. Las armas y los vehículos salen por modelo, y dentro, cada tienda con su precio.")),
            Opcion(lambda: tr("Categoría: {c}").format(c=MP.NOMBRE_CAT.get(f["cat"], tr("todo")) if f["cat"] else tr("todo")), cambiar_cat, callado=True,
                   ayuda=tr("Intro cambia entre todo, casas, negocios, armas y vehículos.")),
            Opcion(lambda: tr("Distrito: {d}").format(d=dict(_distritos(mk)).get(f["dist"], tr("todos")) if f["dist"] else tr("todos")), cambiar_dist, callado=True,
                   ayuda=tr("Intro pasa al siguiente distrito con algo en venta.")),
            Opcion(lambda: tr("Precio mínimo: {e}").format(e=euros(f["min"]) if f["min"] else tr("ninguno")), precio("min"), ayuda=tr("Escribe la cantidad.")),
            Opcion(lambda: tr("Precio máximo: {e}").format(e=euros(f["max"]) if f["max"] else tr("ninguno")), precio("max"), ayuda=tr("Escribe la cantidad.")),
            Opcion(tr("Quitar los límites de precio"), quitar_precios, ayuda=tr("Vuelve a enseñar todos los precios, sin mínimo ni máximo.")),
            Opcion(lambda: tr("Lo que sigues: {n}").format(n=len(vig)), lambda: lista_ids(p, tr("Lo que sigues"), list(vig)),
                   ayuda=tr("Los precios que vigilas. El móvil avisa cuando uno cruza tu umbral.")),
            Opcion(lambda: tr("Comparar: {n} de {t}").format(n=len(comp), t=MP.AJ.entero("comparar_max")), lambda: comparar(p),
                   ayuda=tr("Lo que has añadido para comparar, uno al lado del otro: precio, lo que da y la tendencia.")),
            Opcion(lambda: tr("Cómo va el mercado hoy"), lambda: app.decir(resumen(p), True), ayuda=tr("Los sucesos que mueven hoy los precios y cuándo se actualizó.")),
        ]
    m = MenuMercado(app, tr("Mercado"), ops, intro=tr("Precios de hoy sin ir a cada sitio. Se compra en el propio sitio."))
    app.abrir(m)


def resumen(p):
    mk = p.sis.mercado_precios
    partes = [mk.actualizado_txt()]
    evs = [e.get("nombre", e.get("id")) for e in mk.eventos()]
    partes.append(tr("Hoy mueven los precios: {l}.").format(l=", ".join(evs)) if evs else tr("Hoy no hay ningún suceso que mueva los precios."))
    return " ".join(partes)


def lista_resultados(p):
    app = p.app
    res = resultados(p)
    if not res:
        app.son("error")
        app.decir(tr("No hay nada en venta que encaje con lo que buscas."), True)
        return
    grupos = {}
    for a, n in res:
        if a["cat"] in ("arma", "vehiculo"):
            grupos.setdefault((a["cat"], a["cosa"]), []).append((a, n))

    def ops():
        lista, hechos = [], set()
        for a, n in resultados(p):
            g = (a["cat"], a["cosa"])
            if a["cat"] in ("arma", "vehiculo") and len(grupos.get(g, [])) > 1:
                if g in hechos:
                    continue
                hechos.add(g)
                tiendas = grupos[g]
                lista.append(Opcion(tr("{nombre}: desde {e}, en {t} tiendas").format(nombre=a["nombre"], e=euros(n), t=len(tiendas)),
                                    (lambda ids=[x[0]["id"] for x in tiendas], nom=a["nombre"]: lista_ids(p, nom, ids)),
                                    ayuda=tr("Intro dice cada tienda con su precio, de la más barata a la más cara.")))
            else:
                lista.append(Opcion((lambda a=a: linea(p, a, p.sis.mercado_precios.precio(a["id"]) or 0)), (lambda a=a: ficha(p, a["id"])),
                                    ayuda=tr("Intro abre su ficha: precio, lo que da, la tendencia y por qué.")))
        return lista
    app.abrir(MenuMercado(app, tr("Lo que encaja: {n}").format(n=len(res)), ops))


def lista_ids(p, titulo, ids):
    app = p.app
    mk = p.sis.mercado_precios
    if not ids:
        app.decir(tr("No hay nada en esta lista."), True)
        return

    def ops():
        pares = [(mk.activo(i), mk.precio(i)) for i in ids]
        pares = sorted([x for x in pares if x[0] is not None and x[1] is not None], key=lambda x: x[1])
        return [Opcion((lambda a=a: linea(p, a, mk.precio(a["id"]) or 0)), (lambda a=a: ficha(p, a["id"])), ayuda=tr("Intro abre su ficha."))
                for a, _ in pares] or [Opcion(tr("Ahora no hay precio para esto."))]
    app.abrir(MenuMercado(app, titulo, ops))


def lineas_ficha(p, aid):
    """Las líneas de la ficha, de lo más importante a lo menos: lo mismo en el móvil y en el portátil."""
    mk = p.sis.mercado_precios
    a = mk.activo(aid)
    n = mk.precio(aid)
    if a is None or n is None:
        return [tr("Ahora no hay precio para esto.")]
    mk.visto(aid, n)
    out = [tr("{nombre}: {e}, {t}.").format(nombre=mk.nombre_de(a), e=euros(n), t=mk.tendencia_txt(a))]
    e = mk.estimacion(a, n)
    if a["cat"] in ("casa", "negocio"):
        que = tr("Alquilada, deja unos {e} al día") if a["cat"] == "casa" else tr("Da unos {e} al día")
        out.append((que + tr(", entre {a} y {b}; unos {s} a la semana. Confianza {c}.")).format(
            e=euros(e["neto"]), a=euros(e["min"]), b=euros(e["max"]), s=euros(e["neto"] * 7), c=e["confianza"]))
        out += e["lineas"] + e.get("porque", [])
    else:
        lo, hi = e["reventa"]
        out.append(tr("Si lo revendes, según su estado: entre {a} y {b}.").format(a=euros(lo), b=euros(hi)))
    out.append(mk.semana_txt(a))
    por = mk.porque(a)
    out.append(tr("Por qué: {l}").format(l=" ".join(por)) if por else tr("Por qué: nada especial hoy."))
    out.append(mk.actualizado_txt())
    out.append(tr("Está en {sitio}, {d}. Se compra allí.").format(sitio=a["sitio"], d=a["distrito"]))
    return out


def ficha(p, aid):
    app = p.app
    mk = p.sis.mercado_precios
    st = p.j.mercado_precios
    a = mk.activo(aid)
    if a is None:
        return

    def gps():
        menus_extra._volver_al_juego(p)
        p.gps_a_lugar(a["lugar"])

    def seguir():
        n = mk.precio(aid) or 0
        if aid in st.vigila:
            mk.dejar_de_seguir(aid)
            app.decir(tr("Dejas de seguir este precio."), True)
            m.refrescar(False)
            return

        def poner(u):
            mk.seguir(aid, u, "baja" if u <= n else "sube")
            app.son("notificacion")
            app.decir(tr("Te avisará el móvil cuando baje de {e}.").format(e=euros(u)) if u <= n else
                      tr("Te avisará el móvil cuando suba de {e}.").format(e=euros(u)), True)
            m.refrescar(False)
        pedir_numero(app, tr("¿A qué precio te aviso? Ahora está a {e}").format(e=euros(n)), poner)

    def comparar_lo():
        if aid in st.comparar:
            st.comparar.remove(aid)
            app.decir(tr("Quitado de la comparación."), True)
        elif len(st.comparar) >= MP.AJ.entero("comparar_max"):
            app.son("error")
            app.decir(tr("Ya comparas {n}: quita uno antes.").format(n=len(st.comparar)), True)
        else:
            st.comparar.append(aid)
            app.decir(tr("Añadido a la comparación: llevas {n}.").format(n=len(st.comparar)), True)
        m.refrescar(False)

    def ops():
        lista = [Opcion(t, ayuda=tr("Flechas para leer la ficha línea a línea.")) for t in lineas_ficha(p, aid)]
        lista += [Opcion(tr("Marcarlo en el GPS"), gps, ayuda=tr("Te guía hasta el sitio, aunque esté en otra localidad.")),
                  Opcion(lambda: tr("Dejar de seguir este precio") if aid in st.vigila else tr("Seguir este precio"), seguir,
                         ayuda=tr("Eliges un precio y el móvil te avisa cuando lo cruce.")),
                  Opcion(lambda: tr("Quitarlo de la comparación") if aid in st.comparar else tr("Añadirlo a la comparación"), comparar_lo,
                         ayuda=tr("Se comparan hasta tres a la vez, en Comparar."))]
        return lista
    m = MenuMercado(app, mk.nombre_de(a), ops)
    app.abrir(m)


def lineas_comparar(p):
    mk = p.sis.mercado_precios
    out = []
    mejor_p, mejor_d = None, None
    for aid in p.j.mercado_precios.comparar:
        a, n = mk.activo(aid), mk.precio(aid)
        if a is None or n is None:
            continue
        e = mk.estimacion(a, n)
        da = tr(", da unos {e} al día").format(e=euros(e["neto"])) if e.get("neto") else ""
        out.append(tr("{nombre}: {e}{da}, {t}.").format(nombre=mk.nombre_de(a), e=euros(n), da=da, t=mk.tendencia_txt(a)))
        if mejor_p is None or n < mejor_p[1]:
            mejor_p = (a, n)
        if e.get("neto") and (mejor_d is None or e["neto"] > mejor_d[1]):
            mejor_d = (a, e["neto"])
    if len(out) >= 2:
        out.append(tr("Lo más barato: {n}.").format(n=mk.nombre_de(mejor_p[0])))
        if mejor_d is not None:
            out.append(tr("Lo que más da: {n}.").format(n=mk.nombre_de(mejor_d[0])))
    return out


def comparar(p):
    app = p.app
    if not p.j.mercado_precios.comparar:
        app.decir(tr("No comparas nada todavía: en la ficha de cada cosa, Añadirlo a la comparación."), True)
        return

    def vaciar():
        p.j.mercado_precios.comparar[:] = []
        app.cerrar(m)
        app.decir(tr("Comparación vacía."), True)

    def ops():
        return [Opcion(t, ayuda=tr("Una de las cosas que comparas: su precio, lo que deja y cómo va.")) for t in lineas_comparar(p)] + [Opcion(tr("Vaciar la comparación"), vaciar, ayuda=tr("Quita todo lo que comparas."))]
    m = MenuMercado(app, tr("Comparar"), ops)
    app.abrir(m)
