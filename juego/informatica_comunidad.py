"""Comercios de informática locales y el ordenador de sobremesa de una vivienda propia."""
from . import defensa_propia, discos, portatil, redes_urbanas as R
from .formato import euros
from .i18n import tr
from .menus import Opcion


# Se traducen con el resto de los lugares en mundo.cargar_datos.
TIENDAS = {
    "puerto_bravo": ("pb_informatica", "Informática del Puerto"),
    "san_lucero": ("sl_informatica", "Informática Lucero"),
    "monteferro": ("mf_informatica", "Informática de la Sierra"),
}
SOBREMESA = {"id": "sobremesa_faro", "precio": 440}


def instalar(d):
    """Añade escaparates sin sustituir los locales ni los catálogos de un mod."""
    mapas = [m for m in d.get("mapas", ()) if isinstance(m, dict)]
    usados = {l.get("id") for m in mapas for l in m.get("lugares", ()) if isinstance(l, dict)}
    tiendas = [t for t in d.get("tiendas_portatil") or () if isinstance(t, dict) and t.get("id")]
    tiendas = tiendas or list(portatil.TIENDAS_SERIE)
    usados.update(t["id"] for t in tiendas)
    modelos = [m["id"] for m in d.get("modelos_portatil") or () if isinstance(m, dict) and m.get("id")]
    modelos = modelos or [m["id"] for m in portatil.MODELOS_SERIE]
    for m in mapas:
        if m.get("id") not in TIENDAS or m.get("tipo") != "ciudad" or m.get("epoca"):
            continue
        ident, nombre = TIENDAS[m["id"]]
        if ident in usados or len(m.get("avenidas", ())) < 3 or len(m.get("calles", ())) < 4:
            continue
        if m.get("bloques", {}).get("1,2", "pared") != "pared":
            continue
        m.setdefault("lugares", []).append({
            "id": ident, "nombre": nombre, "tipo": "tienda", "vende": [],
            "bloque": [1, 2], "lado": "E", "pos": 37, "sin_conexion": True, "informatica_comunidad": True,
            "desc": "Tienda de informática. Ordenadores de sobremesa, portátiles, baterías externas, accesorios y unidades de almacenamiento."})
        usados.add(ident)
        tiendas.append({"id": ident, "modelos": list(modelos), "externa": True})
        d["tiendas_portatil"] = tiendas


def agrupar(p, mundo, categorias, grupos):
    """Atajo en Lugares, incluidos los comercios que ya vendían portátiles."""
    clave = "informatica_comunidad"
    if clave in grupos or not defensa_propia.local(p):
        return
    ids = dict.fromkeys(t["id"] for t in portatil.tiendas(p))
    tiendas = [mundo.lugares[i] for i in ids if i in mundo.lugares and mundo.lugares[i].tipo == "tienda"]
    if tiendas:
        categorias.append({"id": clave, "nombre": tr("Tiendas de informática"),
                           "ayuda": tr("Busca una tienda de ordenadores en esta localidad. Intro abre la lista y F1 describe cada tienda.")})
        grupos[clave] = tiendas


def _vigente(p, j, l):
    return (p.app.partida is p and p.j is j and defensa_propia.local(p)
            and p.mundo.lugares.get(l.id) is l)


def equipo(p):
    dato = portatil.estado(p).get("sobremesa")
    return dato if isinstance(dato, dict) and dato.get("modelo") == SOBREMESA["id"] else None


def opciones_tienda(p, l, caja=None):
    j = p.j
    if not _vigente(p, j, l) or not any(t["id"] == l.id for t in portatil.tiendas(p)):
        return []

    def texto():
        if equipo(p):
            return tr("Ordenador de sobremesa Faro. Ya tienes uno")
        return tr("Ordenador de sobremesa Faro, {euros} euros").format(euros=portatil.precio(p, SOBREMESA, l))

    def comprar():
        if not _vigente(p, j, l):
            return
        if equipo(p):
            p.decir(tr("Ya tienes este ordenador. Puedes instalarlo en otra casa tuya sin volver a pagar."), True)
            return
        if p.pagar(portatil.precio(p, SOBREMESA, l)):
            portatil.estado(p)["sobremesa"] = {"modelo": SOBREMESA["id"], "casa": ""}
            p.son("dinero", cat="interfaz")
            p.decir(tr("Has comprado un ordenador de sobremesa. En el menú de una casa tuya, elige instalarlo."), True)

    def cotizar():
        return portatil.precio(p, SOBREMESA, l), int(_vigente(p, j, l) and not equipo(p))

    def entregar(n):
        portatil.estado(p)["sobremesa"] = {"modelo": SOBREMESA["id"], "casa": ""}

    op = Opcion(texto, comprar, ayuda=tr("Incluye pantalla y teclado. Se enchufa en casa y usa las aplicaciones del portátil aunque no tengas uno. No gasta batería."))
    lista = [caja.linea(op, "sobremesa", cotizar, entregar) if caja else op]
    if discos.activo(p):
        lista.extend(_accesorio(p, l, caja, f) for f in discos.catalogo(p).values() if f["tipo"] in ("unidad", "accesorio"))
    return lista


def _accesorio(p, l, caja, f):
    j, k = p.j, f["id"]
    nombre = tr(f["nombre"])
    if f["tipo"] == "unidad":
        nombre += tr(", {kb}, {velocidad} kbps").format(kb=discos.tamano(f["kb"]), velocidad=f["kbps"])

    def cotizar():
        libre = _vigente(p, j, l) and discos.activo(p) and not discos.comprado(p, k)
        return portatil.precio(p, f, l), int(libre)

    def texto():
        if discos.comprado(p, k):
            return tr("{nombre}, en propiedad").format(nombre=nombre)
        return tr("{nombre}, {precio}").format(nombre=nombre, precio=euros(cotizar()[0]))

    def entregar(n):
        discos.comprar(p, k)

    def comprar():
        precio, libre = cotizar()
        if libre and p.pagar(precio):
            entregar(1)
            p.son("dinero", cat="interfaz")
            p.decir(tr("Accesorio comprado. Úsalo en Archivos, accesorios y nube en cualquiera de tus ordenadores."), True)

    op = Opcion(texto, comprar, ayuda=tr("Compatible con ambos ordenadores. Las unidades incluyen el soporte y permiten copiar y borrar archivos."))
    return caja.linea(op, ("accesorio", k), cotizar, entregar) if caja else op


def opciones_casa(p, l, abrir, refrescar):
    j = p.j
    pc = equipo(p)

    def disponible():
        return (_vigente(p, j, l) and equipo(p) is pc and l.id in j.propiedades and not p.alquilada(l.id)
                and not p.sis.casa_hijos.ocupada(l) and p.casa_aqui() is l)

    if not pc or not disponible():
        return []
    anterior = pc.get("casa")

    def usar():
        if not disponible() or pc.get("casa") != anterior:
            return
        if anterior == l.id:
            if not R.suministro(p, "luz"):
                p.decir(tr("Sin electricidad. El ordenador de sobremesa no arranca."), True)
                return
            p.app.son("portatil_arranque")
            abrir(p, aparato=portatil.SOBREMESA)
            return
        pc["casa"] = l.id
        refrescar()
        p.decir(tr("Ordenador instalado en {casa}. Pulsa Intro para usarlo.").format(casa=l.nombre), True)

    if anterior == l.id:
        return [Opcion(tr("Usar el ordenador de sobremesa"), usar,
                       ayuda=tr("Abre aquí las aplicaciones del portátil sin gastar batería. Las llamadas se hacen desde el móvil."))]
    texto = tr("Traer el ordenador de sobremesa a esta casa") if anterior else tr("Instalar el ordenador de sobremesa en esta casa")
    return [Opcion(texto, usar, ayuda=tr("Coloca tu único ordenador de sobremesa en esta casa, sin coste. Puedes trasladarlo a otra vivienda tuya desde su menú."))]
