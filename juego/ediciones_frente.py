"""Ediciones de inventario. Cada edición usa una ficha nativa, sin importar reglas externas."""
from . import epocas, espiritu_estado as E, infancia_pertenencias, posesion_estado as PE
from .i18n import tr
from .menus import Menu, Opcion

PAGINA = 12


def disponible(p):
    return (bool(p.datos.get("coleccion_frente")) and E.local(p) and not p.transicion
            and not E.observador(p) and not PE.activa(p) and not infancia_pertenencias.menor(p))


def _coleccion(p):
    d = p.j.comunidad.ediciones
    if not isinstance(d, dict):
        return {}
    return d


def _personal(p):
    return (E.local(p) and not p.transicion and not E.en_espiritu(p) and not PE.activa(p)
            and not infancia_pertenencias.menor(p))


def portatil(p):
    """La postura depende del modelo equipado. Enfundar y cambiar de modelo la interrumpen."""
    ident = getattr(p.j, "arma", None)
    datos = getattr(getattr(p.j, "comunidad", None), "ediciones", None)
    if not datos or not isinstance(datos, dict) or not ident or ident in ("punos", "pies") or ident not in p.j.armas:
        return False
    if datos.get("puesto_portatil") == ident:
        return _personal(p)
    k = datos.get("elegidas", {}).get(ident)
    if not k or k not in datos.get("propias", {}):
        return False
    ficha = p.datos.get("coleccion_frente", {}).get(k)
    return bool(ficha and ficha[1] == "fijo" and _personal(p))


def opcion_portatil(p, vigente, cerrar):
    """También hay una postura local sin catálogos. No se duplica ni se consume inventario."""
    ident = p.j.arma
    if not _personal(p) or ident in ("punos", "pies") or ident not in p.j.armas or ident not in p.armas_d:
        return []
    datos, modelo = _coleccion(p), p.armas_d[ident]
    if not modelo.get("precio", 0) and not portatil(p):
        return []
    activo = portatil(p)

    def cambiar():
        if (not vigente() or not _personal(p) or p.j.arma != ident or ident not in p.j.armas
                or _coleccion(p) is not datos or activo != portatil(p)):
            return
        if activo:
            datos.pop("puesto_portatil", None)
            k = datos.get("elegidas", {}).get(ident)
            ficha = p.datos.get("coleccion_frente", {}).get(k)
            if ficha and ficha[1] == "fijo":
                datos["elegidas"].pop(ident, None)
        else:
            datos["puesto_portatil"] = ident
            p.parar_paseo()
            p._paso_manual_credito = None
        cerrar()
        p.decir(tr("Movimiento normal.") if activo else aviso(p), True)

    etiqueta = (tr("Quitar el puesto portátil") if activo
                else tr("Usar como puesto portátil"))
    return [Opcion(etiqueta, cambiar, ayuda=aviso(p))]


def aviso(p):
    return tr("Puesto portátil. A pie te quedas en el sitio. Pulsa {tecla} para guardarlo y volver a moverte.").format(
        tecla=p.tecla_enfundar_txt())


def conceder(p):
    if not disponible(p):
        return 0
    recibidas = _coleccion(p).setdefault("propias", {})
    n = 0
    for k in p.datos["coleccion_frente"]:
        if k not in recibidas:
            recibidas[k] = True
            n += 1
    return n


def nombre(p, ficha):
    if not p.datos.get("coleccion_frente") or not disponible(p):
        return ficha["nombre"]
    d = _coleccion(p)
    token = d.get("elegidas", {}).get(ficha["id"])
    par = p.datos["coleccion_frente"].get(token)
    if par and token in d.get("propias", {}):
        edicion = par[0]
        if par[1] == "fijo":
            edicion = tr("Edición portátil de {nombre}").format(nombre=edicion)
        return tr("{edicion}. Modelo de Puerto Bravo, {nombre}").format(
            edicion=edicion, nombre=ficha["nombre"])
    return ficha["nombre"]


def _bases(p, tienda):
    from .menus_lugar import se_vende_en
    for ficha in p.datos["armas"]:
        if not ficha.get("precio", 0) > 0 or ficha.get("truco") or ficha["id"] not in p.orden_armas:
            continue
        if ficha.get("opcion") and p.cfg.v.get(ficha["opcion"], True) in (False, "no"):
            continue
        if tienda:
            if se_vende_en(ficha, "armeria") and epocas.se_vende_aqui(p, ficha, "arma"):
                yield ficha
        elif ficha["id"] in p.j.armas:
            yield ficha


def _precio(p, ficha, factor):
    if ficha is None:
        return max(1, int(500 * factor))
    precio = ficha["precio"] * factor
    return max(1, int(precio / 10 if ficha["id"] in p.j.armas else precio))


def _anotar(p, token, ficha):
    d = _coleccion(p)
    if d.get("puesto_portatil") == ficha["id"]:
        d.pop("puesto_portatil", None)
    elegidas = d.setdefault("elegidas", {})
    for k in list(elegidas):
        if elegidas[k] == token:
            del elegidas[k]
    elegidas[ficha["id"]] = token


def opcion(p, factor=None, sede=None, vigente_sede=None):
    if not disponible(p):
        return []
    catalogo = p.datos["coleccion_frente"]
    app, j, mundo = p.app, p.j, p.mundo
    tienda = factor is not None

    def vigente():
        return (p.j is j and p.mundo is mundo and disponible(p)
                and catalogo is p.datos.get("coleccion_frente") and (sede is None or vigente_sede()))

    def filas(tipo=None):
        propias = _coleccion(p).get("propias", {})
        return [k for k, (_, clase) in catalogo.items()
                if (tipo is None or tipo == clase) and (tienda or k in propias)
                and (sede is None or clase == "fijo")]

    if not filas():
        return []

    def abrir():
        if vigente():
            menu(p, catalogo, vigente, filas, factor, sede)

    if sede is not None:
        k = sede.get("exposicion_frente")
        actual = catalogo[k][0] if k in filas() else tr("Ninguna instalación")
        return [Opcion(tr("Instalación de la base. {nombre}").format(nombre=actual),
                       abrir, ayuda=tr("Elige una instalación. Solo la primera refuerza la base, hasta su límite."))]
    return [Opcion(tr("Colección de Frente Sonoro. {n} fichas").format(n=len(filas())),
                   abrir, ayuda=tr("Las ediciones comparten los controles, sonidos y existencias de su modelo de Puerto Bravo."))]


def menu(p, catalogo, vigente, filas, factor, sede):
    app, j = p.app, p.j
    tienda = factor is not None
    d = _coleccion(p)

    def en(m):
        return vigente() and app.pila and app.pila[-1] is m

    def modelos(token, origen):
        if not en(origen):
            return
        etiqueta, tipo = catalogo[token]
        if sede is not None:
            if token in filas("fijo"):
                from .sedes_banda import AJ
                if not sede.get("exposicion_frente"):
                    antes = int(sede.get("resistencia", 0))
                    sede["resistencia"] = max(antes, min(AJ.entero("resistencia_max"), antes + AJ.entero("refuerzo")))
                sede["exposicion_frente"] = token
                app.decir(tr("{nombre}. Resistencia de la base, {n}.").format(
                    nombre=etiqueta, n=sede["resistencia"]), True)
            return
        portatil = tipo == "fijo" and not tienda
        if portatil:
            etiqueta = tr("Edición portátil de {nombre}").format(nombre=etiqueta)

        def elegir(a, coste):
            if not en(m) or token not in filas(tipo):
                return
            if a is not None and a not in _bases(p, tienda):
                return
            if tienda:
                if token in d.get("propias", {}):
                    return app.decir(tr("Ya forma parte de tu colección."), True)
                if coste != _precio(p, a, factor):
                    return app.decir(tr("El precio ha cambiado. Abre la lista otra vez."), True)
                if not p.pagar(coste):
                    return
                d.setdefault("propias", {})[token] = True
                if a is not None and a["id"] not in j.armas:
                    p.dar_arma(a["id"], a.get("balas", 0))
            if a is not None:
                _anotar(p, token, a)
                if not tienda:
                    p.elegir_arma(a["id"])
            if en(m):
                app.cerrar(m)
            if en(origen):
                origen.refrescar(False)
                mensaje = tr("En tu colección. {nombre}").format(nombre=etiqueta)
                if portatil and a is not None and j.arma == a["id"]:
                    mensaje += " " + aviso(p)
                app.decir(mensaje, True)

        ops = []
        for a in ([None] if tipo == "fijo" and tienda else _bases(p, tienda)):
            etiqueta_base = a["nombre"] if a is not None else tr("Instalación para la base")
            coste = _precio(p, a, factor) if tienda else 0
            texto = tr("{nombre}. {precio} euros").format(nombre=etiqueta_base, precio=coste) if tienda else etiqueta_base
            ops.append(Opcion(texto, lambda ficha=a, n=coste: elegir(ficha, n), ayuda=tr("Intro elige el modelo indicado. Escape cancela la selección.")))
        if not ops:
            return app.decir(tr("No tienes un modelo compatible de Puerto Bravo."), True)
        intro = (tr("Elige un modelo propio para el puesto portátil. A pie, lo guardas para volver a moverte. No ocupas una plaza fija.")
                 if portatil else tr("Elige una ficha de Puerto Bravo. Escape cancela."))
        m = Menu(app, etiqueta, ops, intro=intro)
        app.abrir(m)

    def pagina(tipo, claves, origen):
        if not en(origen):
            return

        def tocar(k):
            if en(m):
                if tienda and k in d.get("propias", {}):
                    return app.decir(tr("Ya forma parte de tu colección."), True)
                modelos(k, m)

        def opciones():
            ops = []
            for k in claves:
                etiqueta = catalogo[k][0]
                if tienda and k in d.get("propias", {}):
                    etiqueta += tr(". En tu colección")
                ops.append(Opcion(etiqueta, lambda k=k: tocar(k), ayuda=tr("Muestra los modelos compatibles y su precio si estás en la tienda.")))
            return ops

        m = Menu(app, nombres[tipo], opciones)
        app.abrir(m)

    def grupos(tipo):
        if not en(inicio):
            return
        claves = filas(tipo)
        if len(claves) <= PAGINA:
            return pagina(tipo, claves, inicio)
        ops = []
        for pos in range(0, len(claves), PAGINA):
            lote = claves[pos:pos + PAGINA]
            titulo = tr("{primero} a {ultimo}. {n} fichas").format(
                primero=catalogo[lote[0]][0], ultimo=catalogo[lote[-1]][0], n=len(lote))
            ops.append(Opcion(titulo, lambda lote=lote: pagina(tipo, lote, grupos_menu), ayuda=tr("Abre esta página para recorrer sus fichas.")))
        grupos_menu = Menu(app, nombres[tipo], ops)
        app.abrir(grupos_menu)

    def restaurar():
        if en(inicio):
            d.pop("elegidas", None)
            d.pop("puesto_portatil", None)
            app.decir(tr("Vuelves a los nombres de Puerto Bravo."), True)

    nombres = {"personal": tr("Ediciones personales"), "fijo": tr("Instalaciones fijas")}
    ops = [Opcion(tr("{nombre}. {n} fichas").format(nombre=nombre, n=len(filas(tipo))),
                  lambda tipo=tipo: grupos(tipo), ayuda=tr("Abre las páginas de esta categoría del catálogo.")) for tipo, nombre in nombres.items() if filas(tipo)]
    if not tienda and sede is None:
        ops.append(Opcion(tr("Restaurar los nombres originales"), restaurar, ayuda=tr("Vuelve a usar los nombres de Puerto Bravo sin perder tu colección.")))
    inicio = Menu(app, tr("Colección de Frente Sonoro"), ops)
    app.abrir(inicio)
