"""La planta municipal procesa las entregas por fecha y localidad. El vertedero solo recibe rechazos."""
from . import almacen_industrial as A, cultivo, estado_redes as ER, ganado_aprovecha as GA
from . import sanidad_cultivos as SC, trabajos_mundo as TM
from .i18n import tr
from .menus import Menu, Opcion


def _activo(p):
    return ER.disponible(p) and getattr(p.cfg, "v", p.cfg).get("recogida_selectiva", True)


def _regla(p, clave, defecto, tope=100):
    datos = next((c for c in p.datos.get("saneamiento", ()) if isinstance(c, dict)), {})
    try:
        valor = int(datos.get(clave, defecto))
    except (ValueError, TypeError, OverflowError):
        return defecto
    return valor if 1 <= valor <= tope else defecto


def estado(p):
    return ER.zona(p).setdefault("reciclaje", {
        "lotes": {}, "espera": 0, "vertedero": 0, "materiales": {}, "compost": 0,
        "vecinos": 0, "campo": {}, "cosecha": 0, "solicitud": False, "parcela": 0,
    })


def _sumar(tabla, clave, n):
    if n > 0:
        tabla[clave] = tabla.get(clave, 0) + n


def entregar(p, organicos=0, reciclables=0, resto=0, escombros=0):
    """Entrega de la ruta. No acepta un lote parcialmente inválido ni factura dinero por la carga."""
    cantidades = organicos, reciclables, resto, escombros
    if not _activo(p) or not any(cantidades) or any(type(n) is not int or n < 0 for n in cantidades):
        return ""
    d = estado(p)
    total = p.truco("reciclaje_total")
    desviados = resto if total else 0
    if total:
        organicos += resto // 2
        reciclables += resto - resto // 2
        resto = 0
    d["vertedero"] += resto

    def programar(clave, n, dias):
        if n:
            lote = d["lotes"].setdefault(str(int(p.dia) + max(1, dias)), {})
            _sumar(lote, clave, n)

    if organicos:
        programar("organicos", organicos, p.sis.ganado_aprovecha.compost_dias())
    programar("limpios" if total else "reciclables", reciclables, 1)
    if escombros:
        programar("escombros", escombros, _regla(p, "dias_aridos", 2, 365))
    mensaje = tr("Planta municipal. Orgánicos, {o}. Reciclables, {r}. Escombros limpios, {e}. Al vertedero, {v}.").format(
        o=organicos, r=reciclables, e=escombros, v=resto)
    if desviados:
        _sumar(d, "rescate", desviados)
        p.cambiar_ciudadania(1)
        mensaje += " " + tr("Gracias a ti, {n} unidades se aprovechan en vez de enterrarse. Cuenta para tu prestigio.").format(n=desviados)
    return mensaje


def _clasificar(p, d):
    """Los lotes del truco llegan ya limpios, aunque se desactive antes de su vencimiento."""
    limpios = 0
    for fecha in tuple(d["lotes"]):
        if int(fecha) > p.dia:
            continue
        lote = d["lotes"].pop(fecha)
        _sumar(d["materiales"], "piedra", lote.get("escombros", 0))
        d["espera"] += lote.get("reciclables", 0)
        limpios += lote.get("limpios", 0)
        if bolsas := lote.get("organicos", 0):
            kg = bolsas * _regla(p, "kg_bolsa", 4)
            d["compost"] += round(kg * max(0, 1 - GA.AJ("compost_merma") / 100), 1)
    tam = _regla(p, "lote_reciclaje", 4)
    if p.truco("reciclaje_total"):
        limpios += d["espera"]
        d["espera"] = 0
    lotes, d["espera"] = divmod(d["espera"], tam)
    d["vertedero"] += lotes
    metal = 0
    if ER.era(p) >= -1300:
        metal = (lotes if tam > 1 else 0) + limpios // tam
    _sumar(d["materiales"], "hierro", metal)
    _sumar(d["materiales"], "fibra", lotes * (tam - 1) + limpios - metal)


def _repartir(p, d):
    """El suelo y la rotación ocupan la parcela incluso mientras crece el abono verde."""
    campo = d["campo"]
    if campo and campo["listo"] <= p.dia:
        d["cosecha"] += campo["kg"]
        campo.clear()
    if not d["compost"]:
        return
    factor = max(0.1, GA.AJ("compost_abono"))
    if d["solicitud"]:
        suelo = p.sis.sanidad_cultivos
        if suelo.cabe_abono() and not p.parcela().get("cultivo") and int(suelo.st.verde_hasta) < p.dia:
            usados = suelo.abonar(int(d["compost"] / 2 * factor), origen="compost", automatico=True)
            kg = usados / factor
            d["compost"] -= kg
            d["parcela"] += kg
    if campo:
        return
    estacion = TM.estacion(p)
    cultivos = [c for c in TM.CULTIVOS if estacion in (c.get("siembra") or (estacion,))]
    if not cultivos:
        return
    c = cultivos[d.get("rotacion", 0) % len(cultivos)]
    d["rotacion"] = d.get("rotacion", 0) + 1
    kg_punto = max(1, SC.AJ("abono_kg_punto"))
    kg = min(d["compost"], SC.AJ("abono_max_ciclo") * kg_punto / factor)
    d["compost"] -= kg
    d["vecinos"] += kg
    campo.update(cultivo=c["id"], listo=p.dia + cultivo.dias(c), kg=cultivo.kilos(c, 80 + kg * factor / kg_punto))


def dia(p):
    if not _activo(p):
        return
    d = ER.zona(p, crear=False).get("reciclaje")
    if not d or d.get("dia", -1) >= p.dia:
        return
    d["dia"] = p.dia
    _clasificar(p, d)
    _repartir(p, d)


def opciones(p):
    if not _activo(p):
        return []
    app = p.app
    zona = ER.zona(p)
    d = estado(p)
    menu = None
    titulo = tr("Centro de reciclaje y compostaje")
    ayuda = tr("Los camiones separan la carga. El compost maduro va a campos en barbecho. Solo los escombros limpios dan áridos.")
    ayuda_materiales = tr("Pasa la fibra, el hierro y los áridos para construcción al almacén industrial de esta localidad.")
    ayuda_campo = tr("La cooperativa abonará tu parcela si está en barbecho y admite abono. Como máximo recibirás la mitad de lo disponible en cada reparto.")

    def vigente():
        return _activo(p) and ER.zona(p, crear=False) is zona and d is zona.get("reciclaje") and app.pila

    def accion(texto, hacer, pista):
        def ejecutar():
            if vigente() and app.pila[-1] is menu and fila in menu.opciones:
                aviso = hacer()
                menu.refrescar(False)
                if aviso:
                    p.decir(aviso, True)
        fila = Opcion(texto, ejecutar, ayuda=pista)
        return fila

    def solicitar():
        d["solicitud"] = not d["solicitud"]
        return tr("Tu parcela recibirá compost.") if d["solicitud"] else tr("Solicitud de compost cancelada.")

    def retirar():
        if d["materiales"]:
            almacen = A.existencias(p)
            for k, n in d["materiales"].items():
                _sumar(almacen, k, n)
            d["materiales"].clear()
            return tr("Materiales en el almacén industrial.")

    def recuperar():
        if d["vertedero"] and p.truco("reciclaje_total"):
            mensaje = entregar(p, resto=d["vertedero"])
            if mensaje:
                d["vertedero"] = 0
            return mensaje

    def filas():
        m = d["materiales"]
        yield accion(tr("Retirar materiales. Fibra, {f}. Hierro, {h}. Áridos, {a}.").format(
            f=m.get("fibra", 0), h=m.get("hierro", 0), a=m.get("piedra", 0)), retirar, ayuda_materiales)
        yield accion(tr("Cancelar reparto de compost") if d["solicitud"] else tr("Solicitar compost para mi parcela"),
                     solicitar, ayuda_campo)
        yield Opcion(tr("Compost en kilos. Disponible, {n}. Para los vecinos, {v}. Para tu parcela, {p}. Cosecha vecinal, {k} kilos.").format(
            n=round(d["compost"], 1), v=round(d["vecinos"], 1), p=round(d["parcela"], 1), k=d["cosecha"]), ayuda=ayuda_campo)
        yield Opcion(tr("Unidades pendientes de completar un lote, {n}. En el vertedero, {v}.").format(
            n=d["espera"], v=d["vertedero"]), ayuda=ayuda)
        if d.get("rescate"):
            yield Opcion(tr("Unidades recuperadas gracias a ti, {n}. Cada entrega cuenta para tu prestigio.").format(
                n=d["rescate"]), ayuda=ayuda)
        if d["vertedero"] and p.truco("reciclaje_total"):
            yield accion(tr("Recuperar el contenido del vertedero"), recuperar,
                         tr("Con el truco se separa todo lo enterrado y se envía de nuevo a la planta para su tratamiento."))
        if d["lotes"]:
            lotes = d["lotes"]
            yield Opcion(tr("En proceso. Orgánicos, {o}. Reciclables, {r}. Escombros, {e}. Próximo lote listo el día {d}.").format(
                o=sum(l.get("organicos", 0) for l in lotes.values()),
                r=sum(l.get("reciclables", 0) + l.get("limpios", 0) for l in lotes.values()),
                e=sum(l.get("escombros", 0) for l in lotes.values()), d=min(map(int, lotes))), ayuda=ayuda)

    def abrir():
        nonlocal menu
        if vigente() and entrada in getattr(app.pila[-1], "opciones", ()):
            menu = Menu(app, titulo, filas)
            app.abrir(menu)

    entrada = Opcion(titulo, abrir, ayuda=ayuda)
    return [entrada]
