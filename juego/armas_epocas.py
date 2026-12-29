"""Material histórico para la partida local. Las réplicas son armas normales del inventario."""
from . import espiritu_estado as E, estado_infancia, infancia_pertenencias, pacifismo, posesion_estado, trucos_armas
from .i18n import tr
from .menus import Menu, Opcion

LOTES = {
    -300000: ("hist_piedra", "hist_venablo"),
    -1200: ("hist_bronce",),
    410: ("hist_gladius",),
    1250: ("hist_maza",),
    1521: ("hist_ropera",),
    1914: ("hist_smle", "hist_bayoneta"),
    1939: ("hist_mas36",),
}
IDS = tuple(ident for lote in LOTES.values() for ident in lote)


def _fichas():
    cuerpo = [
        ("hist_piedra", tr("Piedra de mano"), 16, 2, .55, 12, "golpe", tr("Una piedra de río que cabe en la palma. Golpe corto, sin filo.")),
        ("hist_venablo", tr("Lanza de caza de madera"), 30, 4, .85, 65, "go_acero", tr("Una antigua lanza de madera. Tiene más alcance que la piedra.")),
        ("hist_bronce", tr("Lanza de bronce"), 43, 4.5, .85, 300, "go_acero", tr("Punta de bronce de la última Edad del Bronce sobre un asta larga.")),
        ("hist_gladius", tr("Gladius romano"), 45, 2.6, .48, 550, "navaja", tr("Espada corta de una legión antigua, conservada como reliquia familiar.")),
        ("hist_maza", tr("Maza medieval"), 55, 3, .9, 470, "golpe", tr("El peso de la cabeza hace que tardes en recuperar la guardia.")),
        ("hist_ropera", tr("Espada ropera"), 37, 3.3, .42, 680, "go_tajo", tr("Espada civil del siglo XVI. Estocadas rápidas.")),
        ("hist_bayoneta", tr("Bayoneta de 1907"), 35, 2.5, .45, 215, "navaja", tr("Bayoneta de la Gran Guerra. Se usa en la mano, separada del fusil.")),
    ]
    for ident, nombre, dano, alcance, cadencia, precio, sonido, desc in cuerpo:
        yield dict(id=ident, nombre=nombre, desc=desc, especial="historica", tipo="cuerpo", sonido=sonido,
                   dano=dano, alcance=alcance, cadencia=cadencia, precio=precio, precision=.93,
                   ruido=0, noquea=ident == "hist_piedra")
    for ident, nombre, cap, dano, precio, desc in (
            ("hist_smle", tr("Fusil Lee-Enfield SMLE Mk III"), 10, 66, 2800, tr("Fusil de la Primera Guerra Mundial. Diez disparos por cargador.")),
            ("hist_mas36", tr("Fusil MAS-36"), 5, 73, 3100, tr("Fusil francés de la Segunda Guerra Mundial. Cinco disparos por cargador."))):
        yield dict(id=ident, nombre=nombre, desc=desc, especial="historica", tipo="fuego", sonido="disparo_rifle",
                   dano=dano, alcance=85, cadencia=1.2, precio=precio, precio_balas=95, balas=20, cargador=cap,
                   precision=.95, ruido=3, epoca="siempre" if ident == "hist_smle" else None)


def registrar(p):
    for a in _fichas():
        if a["id"] not in p.armas_d:
            p.armas_d[a["id"]] = a
            p.orden_armas.append(a["id"])


def disponible(p):
    return (E.local(p) and E.puede_actuar(p) and not p.transicion and p.j.salud > 0
            and not estado_infancia.en_curso(p) and not infancia_pertenencias.menor(p)
            and not pacifismo.activo(p) and not posesion_estado.activa(p)
            and not p.jus_preso() and not (p.mision and p.mision.get("def", {}).get("solo_punos")))


def _vigente(p, ident):
    return p.armas_d.get(ident, {}).get("especial") == "historica" and not trucos_armas.pendiente(p, ident)


def entregar(p, anio):
    """Cada visita puede reclamar un lote. Perder o vender lo recibido no lo repone."""
    if type(anio) is not int or not disponible(p):
        return ""
    clave = 1914 if 1914 <= anio <= 1918 else 1939 if 1939 <= anio <= 1945 else anio
    lote = LOTES.get(clave)
    if not lote:
        return ""
    recogidos = p.j.comunidad.nucleo.setdefault("lotes_historicos", [])
    if clave in recogidos:
        return tr("Ya recogiste el equipo de esta época.")
    nuevos = [k for k in lote if k not in p.j.armas and _vigente(p, k)]
    if not nuevos:
        return tr("Ya tienes el equipo de esta época.")
    recogidos.append(clave)
    for k in nuevos:
        p.dar_arma(k, p.armas_d[k].get("balas", 0))
    return tr("Equipo histórico recibido. {lista}.").format(lista=", ".join(p.armas_d[k]["nombre"] for k in nuevos))


def opcion(p, comprar, factor, precio):
    if not disponible(p):
        return []
    app, j, mundo = p.app, p.j, p.mundo

    def activa():
        return j is p.j and mundo is p.mundo and disponible(p)

    def venta(a):
        k = a["id"]
        actual = j.armas.get(k)

        def elegir():
            if (activa() and app.pila and app.pila[-1] is menu and fila in menu.opciones and _vigente(p, k)
                    and p.armas_d[k] is a and j.armas.get(k) is actual):
                comprar(a)()
                if app.pila and app.pila[-1] is menu:
                    menu.refrescar(False)

        if actual is None:
            n, aid = precio(a)
            importe = p.sis.mercado_precios.visto(aid, n)
            nombre = a["nombre"]
        else:
            importe = int(a["precio_balas"] * factor)
            nombre = tr("Munición para {nombre}").format(nombre=a["nombre"])
        texto = tr("{nombre}. Precio: {precio}.").format(nombre=nombre, precio=importe)
        fila = Opcion(texto, elegir, ayuda=a["desc"])
        return fila

    def filas():
        for k in IDS:
            if not _vigente(p, k) or k == "hist_mas36" and getattr(mundo, "epoca", None) == 1929:
                continue
            a = p.armas_d[k]
            if k not in j.armas or a["tipo"] == "fuego":
                yield venta(a)

    def abrir():
        nonlocal menu
        if activa() and app.pila and isinstance(app.pila[-1], Menu) and entrada in app.pila[-1].opciones:
            menu = Menu(app, tr("Armas históricas"), filas)
            app.abrir(menu)

    menu = None
    entrada = Opcion(tr("Armas históricas"), abrir,
                     ayuda=tr("Compra piezas históricas para el inventario o repón la munición de tus fusiles."))
    return [entrada]
