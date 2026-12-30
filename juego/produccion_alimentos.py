"""Fábricas de cada localidad. Se procesa una tanda en persona y se conserva cada lote hasta su venta o recogida."""
from collections import Counter

from . import comida_lotes as CL, comercio_fauna, ganaderia, redes_urbanas as R, saneamiento
from .estado_redes import SITIOS
from .formato import euros
from .i18n import tr
from .impactos_urbanos import suspendida
from .menus import Menu, Opcion


def catalogo(p):
    return [d for d in p.datos.get("fabricas_alimentos", ()) if d.get("id") in SITIOS and d["id"].startswith("f_")
            and (d["id"] == "f_matadero" or d.get("ingredientes") and p.producto(d.get("producto"))
                 and all(p.producto(k) for k in d["ingredientes"]) and d.get("unidades") and d.get("venta"))]


def disponible(p):
    return saneamiento.activo(p) and not p.transicion and not p.jus_preso() and not getattr(p, "_combate_interior", None) and p.mundo.tipo not in ("mar", "recinto")


def _propias(p):
    return R.zona(p).setdefault("fabricas", {})


def _cerca(p, d):
    return disponible(p) and d in catalogo(p) and R.alcance(p, d["id"])


def comprar(p, d):
    if motivo := suspendida(p, d["id"]):
        return motivo
    if not _cerca(p, d) or d["id"] in _propias(p) or not p.pagar(d["precio"]):
        return ""
    _propias(p)[d["id"]] = {"lotes": [], "tandas": 0}
    return tr("Compras {nombre}. Ya puedes ponerla en marcha.").format(nombre=d["nombre"])


def _falta(p, d):
    if not _cerca(p, d) or d["id"] not in _propias(p):
        return tr("Debes estar en una fábrica de tu propiedad.")
    if motivo := suspendida(p, d["id"]):
        return motivo
    if not R.suministro(p, "luz") or not R.suministro(p, "agua"):
        return tr("Producción detenida. La planta necesita agua y electricidad.")
    return ""


def _compras(p, d):
    """Primero los productos que caducan antes. No se transforma un lote alterado, robado o caducado."""
    faltan = Counter(d["ingredientes"])
    retirar = []
    for lote in sorted(p.encima(), key=lambda x: x.get("cad") or 10 ** 9):
        if CL.alterada(lote) or CL.caducado(p, lote) or (lote.get("procedencia_negocio") or {}).get("generacion"):
            continue
        k = lote.get("id")
        n = min(faltan[k], lote["n"])
        if n > 0:
            retirar.append((lote, n))
            faltan[k] -= n
    return retirar, [p.producto(k)["nombre"] for k in faltan if faltan[k]]


def _tanda(p, d):
    _propias(p)[d["id"]]["tandas"] += 1
    p.son(d["sonido"], cat="interfaz", vol=0.5)
    p.pasar_horas(d["horas"])


def sacrificar(p, d, especie):
    error = _falta(p, d)
    if error or d["id"] != "f_matadero":
        return error
    g = p.sis.ganaderia
    if not g.activa() or g.adultos(especie) <= 0:
        return tr("Trae ganado adulto de tu granja.")
    antes = g.adultos(especie)
    texto = g.sacrificar(especie)
    if g.adultos(especie) < antes:
        _tanda(p, d)
    return texto


def producir(p, d, granja=False):
    error = _falta(p, d)
    if error or d["id"] == "f_matadero":
        return error
    lotes = _propias(p)[d["id"]]["lotes"]
    if p._total(lotes) + d["unidades"] > 5 * d["unidades"]:
        return tr("Almacén lleno. Recoge, vende o descarta algún lote.")
    if granja:
        g = p.sis.ganaderia
        k = {"f_carne": "carne", "f_leche": "leche"}.get(d["id"])
        n = len(d["ingredientes"])
        if not k or not g.activa() or g.existencias(k) < n:
            return tr("No hay suficiente materia prima en tu granja.")
        g.quitar(k, n)
    else:
        retirar, faltan = _compras(p, d)
        if faltan:
            return tr("Te falta traer {lista}.").format(lista=", ".join(faltan))
        for lote, n in retirar:
            lote["n"] -= n
        p.encima()
    prod = p.producto(d["producto"])
    p._meter(lotes, p._lote_de(prod, d["unidades"]))
    _tanda(p, d)
    return tr("Tanda terminada. {producto}, {n} unidades para recoger o vender.").format(producto=prod["nombre"], n=d["unidades"])


def retirar(p, d, lote, vender):
    """La venta y la recogida descuentan del mismo lote. La capacidad personal limita la recogida."""
    if not _cerca(p, d) or d["id"] not in _propias(p):
        return ""
    lotes = _propias(p)[d["id"]]["lotes"]
    if motivo := suspendida(p, d["id"]):
        return motivo
    if not any(x is lote for x in lotes):
        return ""
    if CL.caducado(p, lote):
        lotes.remove(lote)
        return tr("Lote caducado. Se retira sin cobrar.")
    if vender:
        lotes.remove(lote)
        n = lote["n"] * d["venta"]
        p.dar_dinero(n)
        return tr("Venta al por mayor. Cobras {e}.").format(e=euros(n))
    n = p.pasar_lote(lotes, p.j.encima, lote, lote["n"], p.encima_cabe(lote["n"]))
    return tr("Recoges {n} unidades.").format(n=n) if n else tr("No puedes cargar con más.")


def _menu(p, d):
    mundo, j, app = p.mundo, p.j, p.app
    k, nombre = d["id"], d["nombre"]

    def vigente():
        return app.partida is p and p.j is j and mundo is p.mundo and app.pila and app.pila[-1] is m and disponible(p)

    def ir():
        if vigente() and saneamiento._calle(p):
            p.fijar_gps(*R.punto(p, k), nombre, radio=R.regla(p, "radio", 8))
            p.repetir_gps_suave()

    def hacer(f, *args):
        def accion():
            if not vigente():
                return
            texto = f(p, d, *args)
            if vigente():
                m.refrescar(False)
                if texto:
                    app.decir(texto, True)
        return accion

    def opciones():
        filas = [Opcion(p.situar(*R.punto(p, k), nombre), ir, ayuda=tr("Intro fija el GPS. La compra y las operaciones se hacen allí en persona."))]
        if motivo := suspendida(p, k):
            return filas + [Opcion(motivo, ayuda=motivo)]
        if not _cerca(p, d):
            return filas
        envios = comercio_fauna.envios(p, k)
        if k not in _propias(p):
            return filas + [Opcion(tr("Comprar por {e}").format(e=euros(d["precio"])), hacer(comprar), ayuda=d["desc"])] + envios
        fabrica = _propias(p)[k]
        filas.append(Opcion(tr("Tandas realizadas, {n}. Horas por tanda, {h}").format(n=fabrica["tandas"], h=d["horas"]), ayuda=d["desc"]))
        if k == "f_matadero":
            g = p.sis.ganaderia
            for sp in ganaderia.ESPECIES:
                if g.activa() and g.adultos(sp["id"]):
                    filas.append(Opcion(tr("Sacrificar {animal} de la granja").format(animal=ganaderia.cuantos(sp, 1)), hacer(sacrificar, sp["id"]), ayuda=d["desc"]))
            if len(filas) == 2:
                filas.append(Opcion(tr("Trae ganado adulto de tu granja."), ayuda=d["desc"]))
            return filas + envios + _empleo(p, d, hacer)
        requisitos = ", ".join(tr("{nombre}, {n}").format(nombre=p.producto(i)["nombre"], n=n) for i, n in Counter(d["ingredientes"]).items())
        filas.append(Opcion(tr("Producir una tanda con lo que llevas. {ingredientes}").format(ingredientes=requisitos), hacer(producir), ayuda=d["desc"]))
        if k in ("f_carne", "f_leche"):
            texto = tr("Procesar un kilo de carne de la granja") if k == "f_carne" else tr("Procesar cuatro litros de leche de la granja")
            filas.append(Opcion(texto, hacer(producir, True), ayuda=d["desc"]))
        for lote in fabrica["lotes"]:
            if CL.caducado(p, lote):
                filas.append(Opcion(tr("Descartar {lote}").format(lote=p.lote_txt(lote)), hacer(retirar, lote, False), ayuda=tr("Retira el lote sin cobrar.")))
                continue
            filas.append(Opcion(tr("Recoger {lote}").format(lote=p.lote_txt(lote)), hacer(retirar, lote, False), ayuda=tr("Te llevas lo que quepa. Lo demás se queda aquí.")))
            filas.append(Opcion(tr("Vender {lote} por {e}").format(lote=p.lote_txt(lote), e=euros(lote["n"] * d["venta"])),
                                hacer(retirar, lote, True), ayuda=tr("Cobra por el lote entero y lo retira del almacén.")))
        return filas + envios + _empleo(p, d, hacer)
    m = Menu(app, nombre, opciones, intro=d["desc"])
    app.abrir(m)


def opcion(p):
    def abrir():
        if not disponible(p):
            return
        def opciones():
            return [Opcion(d["nombre"] + ". " + (tr("En propiedad") if d["id"] in _propias(p) else euros(d["precio"])),
                           lambda d=d: _menu(p, d), ayuda=d["desc"]) for d in catalogo(p)]
        p.app.abrir(Menu(p.app, tr("Fábricas de alimentos"), opciones))
    return Opcion(tr("Fábricas de alimentos"), abrir,
                   ayuda=tr("Localiza la planta, cómprala y lleva ingredientes para producir, vender o recoger. Cada fábrica necesita agua y luz."))


def _tarifa(d):
    if d["id"] == "f_matadero":
        return 5
    return max(1, d["unidades"] * d["venta"] // 2)


def _empleo(p, d, hacer):
    f = _propias(p)[d["id"]]

    def contratar(p, d, tarea):
        if not _cerca(p, d):
            return ""
        if tarea and (motivo := suspendida(p, d["id"])):
            return motivo
        f.update(empleo=tarea, informe="")
        return tr("Turnos actualizados.")

    ayuda = tr("Un turno por día en esta localidad. No se cobra si falta agua, luz, dinero o materia prima.")
    filas = []
    if f.get("empleo"):
        filas.append(Opcion(tr("Cancelar los turnos. {informe}").format(
            informe=f.get("informe") or tr("Equipo contratado")), hacer(contratar, ""), ayuda=ayuda))
    elif d["id"] == "f_matadero":
        for sp in ganaderia.ESPECIES:
            if p.sis.ganaderia.activa() and p.sis.ganaderia.adultos(sp["id"]):
                filas.append(Opcion(tr("Contratar para procesar un animal al día. {animal}, {e}").format(
                    animal=ganaderia.cuantos(sp, 1), e=euros(_tarifa(d))), hacer(contratar, sp["id"]), ayuda=ayuda))
    else:
        filas.append(Opcion(tr("Contratar para abastecer, producir y vender. Coste diario {e}").format(
            e=euros(_tarifa(d))), hacer(contratar, "proveedor"), ayuda=ayuda))
        if d["id"] in ("f_leche", "f_carne"):
            filas.append(Opcion(tr("Contratar con materias de tu granja. Coste diario {e}").format(
                e=euros(3)), hacer(contratar, "granja"), ayuda=ayuda))
    return filas


def jornada(p):
    propias = R.zona(p).get("fabricas")
    if not propias:
        return
    for d in catalogo(p):
        f = propias.get(d["id"])
        if not f or not f.get("empleo") or f.get("ultimo_turno") == p.dia:
            continue
        if motivo := suspendida(p, d["id"]):
            f["informe"] = motivo
            continue
        f["ultimo_turno"] = p.dia
        f["informe"] = _turno(p, d, f)


def _turno(p, d, f):
    if not R.suministro(p, "luz") or not R.suministro(p, "agua"):
        return tr("Sin suministro.")
    g, tarea = p.sis.ganaderia, f["empleo"]
    coste = 3 if tarea == "granja" else _tarifa(d)
    if p.j.dinero < coste:
        return tr("Sin fondos.")
    if d["id"] == "f_matadero":
        if not g.activa() or g.adultos(tarea) <= 0 or g.retirada(tarea, 1):
            return tr("No hay ganado apto.")
        if not p.pagar(coste):
            return ""
        texto = g.sacrificar(tarea)
        f["tandas"] += 1
        return texto
    origen = {"f_leche": "leche", "f_carne": "carne"}.get(d["id"])
    cantidad = len(d["ingredientes"])
    if tarea == "granja" and (not origen or not g.activa() or g.existencias(origen) < cantidad):
        return tr("No hay suficiente materia prima en tu granja.")
    if not p.pagar(coste):
        return ""
    if tarea == "granja":
        g.quitar(origen, cantidad)
    ingreso = d["unidades"] * d["venta"]
    f["tandas"] += 1
    p.dar_dinero(ingreso)
    return tr("Tanda vendida. Beneficio {e}.").format(e=euros(ingreso - coste))
