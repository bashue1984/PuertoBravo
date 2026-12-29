"""Material histórico para la partida local. Las réplicas son armas normales del inventario."""
from . import ciclo_vida as C, espiritu_estado as E, estado_infancia, pacifismo, posesion_estado, senderos, trucos_armas
from . import arsenal_epocas as AR
from .i18n import tr
from .menus import Menu, Opcion
from .caja_articulos import CajaArticulos

ARCO, BALISTA, CATAPULTA, TRABUQUETE = ASEDIO = ("hist_arco", "hist_balista", "hist_catapulta", "hist_trabuquete")
LOTES = {
    -300000: ("hist_piedra", "hist_venablo"),
    -1200: (ARCO, "hist_bronce"),
    410: (BALISTA, CATAPULTA, "hist_gladius"),
    1250: (TRABUQUETE, "hist_maza"),
    1521: ("hist_ropera",),
    1914: ("hist_smle", "hist_bayoneta"),
    1939: ("hist_mas36",),
}
IDS = tuple(ident for lote in LOTES.values() for ident in lote)


def _asedio(p):
    datos = senderos.reglas(p).get("asedio")
    if not isinstance(datos, list):
        return
    limites = {"dano": 1000, "alcance": 1000, "cadencia": 100, "balas": 1000,
               "precio": 1000000, "precio_balas": 1000000}
    for f in datos:
        if (not isinstance(f, dict) or f.get("id") not in ASEDIO
                or not all(isinstance(f.get(k), str) and f[k].strip() for k in ("nombre", "desc", "unidad"))
                or not all(type(f.get(k)) is int and 1 <= f[k] <= tope for k, tope in limites.items())
                or type(f.get("ruido")) is not int or not 0 <= f["ruido"] <= 3
                or type(f.get("precision")) not in (int, float) or not 0 <= f["precision"] <= 1):
            continue
        # Como la ballesta, usa el disparo a distancia con una sola carga.
        yield dict(id=f["id"], nombre=tr(f["nombre"]), desc=tr(f["desc"]), unidad=tr(f["unidad"]),
                   tipo="fuego", especial="historica", proyectil_historico=True, cargador=1,
                   sonido="lanzar", sonido_recarga="amartillar", sin_silenciador=True,
                   precision=f["precision"], ruido=f["ruido"], **{k: f[k] for k in limites})


def _fichas(p):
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
    yield from _asedio(p)
    yield from AR.fichas(p)


def registrar(p):
    for a in _fichas(p):
        if a["id"] not in p.armas_d:
            p.armas_d[a["id"]] = a
            p.orden_armas.append(a["id"])


def disponible(p):
    return (E.local(p) and E.puede_actuar(p) and not p.transicion and p.j.salud > 0
            and not estado_infancia.en_curso(p) and C.adulto(p)
            and not pacifismo.activo(p) and not posesion_estado.activa(p)
            and not p.jus_preso() and not (p.mision and p.mision.get("def", {}).get("solo_punos")))


def _vigente(p, ident):
    return p.armas_d.get(ident, {}).get("especial") == "historica" and not trucos_armas.pendiente(p, ident)


def fabricar(p, ident):
    """El taller entrega una pieza nueva con su reserva, sin duplicarla ni cobrar aquí."""
    if (ident not in ASEDIO or not disponible(p) or ident in p.j.armas or not _vigente(p, ident)
            or not p.armas_d[ident].get("proyectil_historico")):
        return False
    p.dar_arma(ident, p.armas_d[ident]["balas"])
    return True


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
    app, j, mundo, cuerpo = p.app, p.j, p.mundo, C.cuerpo(p)

    def activa():
        return j is p.j and mundo is p.mundo and disponible(p) and cuerpo is C.cuerpo(p)

    def venta(a, caja):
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
        fila = caja.arma(Opcion(texto, elegir, ayuda=a["desc"]), a, factor, precio,
                          permiso=lambda: activa() and _vigente(p, k) and p.armas_d[k] is a and j.armas.get(k) is actual)
        return fila

    def filas():
        caja = CajaArticulos(p, lambda: menu)
        for k in (*IDS, *AR.IDS):
            if not _vigente(p, k) or k == "hist_mas36" and getattr(mundo, "epoca", None) == 1929:
                continue
            a = p.armas_d[k]
            if k in AR.IDS and not a.get("reliquia"):
                continue
            if k not in j.armas or a["tipo"] == "fuego":
                yield venta(a, caja)
        yield from caja.cierre()

    def abrir():
        nonlocal menu
        if activa() and app.pila and isinstance(app.pila[-1], Menu) and entrada in app.pila[-1].opciones:
            menu = Menu(app, tr("Armas históricas"), filas)
            app.abrir(menu)

    menu = None
    entrada = Opcion(tr("Armas históricas"), abrir,
                     ayuda=tr("Compra piezas históricas o repón flechas, virotes, piedras y munición de fusil."))
    return [entrada]
