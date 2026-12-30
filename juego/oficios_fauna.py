"""La cofradía local y las cuadrillas contratadas comparten los cupos del paraje.

Los viveros de la cofradía y del personal contratado son independientes del estanque
de la lonja. Los nombres de los jornaleros se guardan solo en el parte del último turno.
"""
from . import catalogo_fauna, comercio_fauna, ecologia_local as E, estado_redes as ER, fauna_viva
from . import habitats, necesidades_npc, delitos_peatones, trucos_robo
from .almacen_industrial import zona
from .formato import euros
from .i18n import tr
from .industrias import SALARIO
from .menus import Menu, Opcion


OFICIOS = {"pesca": tr("Pesca"), "cria": tr("Criadero de peces y marisco"), "caza": tr("Caza y despiece")}
DESTINOS = {"guardar": tr("Guardar las raciones"), "pieza": tr("Guardar la pieza entera"),
            "fabrica": tr("Vender a la fábrica"), "restaurante": tr("Vender al restaurante")}
TITULO = tr("Cuadrillas de pesca, acuicultura y caza")


def _activo(p, anio):
    cfg = getattr(p.cfg, "v", p.cfg)
    return (ER.disponible(p) and cfg.get("fauna_viva", True) and cfg.get("oficios_fauna", True)
            and (ER.era(p) >= -300000 and p.mundo.tipo != "recinto" if anio is None else anio >= -300000))


def _turno(e):
    if e.anio is None:
        return e.p.dia
    return zona(e.p, e.anio).get("servicios", {}).get("turno", 0)


def _destino(e, k):
    if e.fecha < 1880 and k in ("fabrica", "restaurante"):
        return tr("Vender al obrador") if k == "fabrica" else tr("Vender al comedor")
    return DESTINOS[k]


def _datos(e):
    return zona(e.p, e.anio).setdefault("oficios_fauna", {"contratos": {}, "cooperativa": {}})


def _catalogo(e):
    """La carta local depende de la época y de los hábitats de este mapa."""
    p = e.p
    sitios = e.habitats()
    criadero = {}
    if p.sis.acuicultura.si():
        criadero = {s["id"]: s["dias_engorde"] for s in p.sis.acuicultura.especies() if s["id"] != "tortuga"}
    opciones = {k: {} for k in OFICIOS}
    for s in catalogo_fauna.especies(p):
        k = s["id"]
        f = e.fichas.get(k)
        if not s["raciones"] or not f or f["habitat"] not in sitios or not s["desde"] <= e.fecha <= s["hasta"]:
            continue
        if f["producto"] == "pescado":
            opciones["pesca"][k] = 0
            if k in criadero:
                opciones["cria"][k] = criadero[k]
        elif f["producto"] == "carne_caza":
            opciones["caza"][k] = 0
    return opciones


def contratar(e, oficio, destino, especie=""):
    if not _activo(e.p, e.anio) or not fauna_viva.activo(e.p) or not e.valido() or destino not in DESTINOS:
        return ""
    catalogo = _catalogo(e).get(oficio)
    if not catalogo or especie and especie not in catalogo:
        return ""
    contratos = _datos(e)["contratos"]
    if oficio in contratos:
        return ""
    contratos[oficio] = dict(destino=destino, especie=especie, inicio=_turno(e))
    e.p.son("trato", cat="interfaz")
    return tr("Personal contratado. El primer turno empieza en la próxima jornada local.")


def _vecinos(e):
    """Solo se remunera a adultos libres del mapa cargado, sin moverlos ni interrumpir otro servicio."""
    if e.anio is not None:
        return
    p = e.p
    for q in p.personas:
        if (q.tipo == "civil" and q.activo and not q.tag and not q.hostil and q.estado in ("quieto", "pasea")
                and getattr(q, "mapa", p.mundo.id) == p.mundo.id
                and not any(getattr(q, k, None) for k in ("veh", "rehen", "ko", "reducido", "inconsciente", "prision_id"))
                and necesidades_npc.disponible_para_servicio(p, q) and not necesidades_npc.oculto(p, q)
                and not delitos_peatones.protegido(p, q) and not p._va_contigo(q)):
            yield q


def cupo_agotado(e, k):
    """La pesca ordinaria anota el día. Las expediciones tienen además su propio reloj."""
    pescado_hoy = e.d["cupos"].get(k) == e.p.dia
    if e.anio is None:
        return pescado_hoy
    marca = e.d.get("turnos_fauna", {}).get(k, {})
    if marca.get("turno") == _turno(e):
        return True
    return pescado_hoy and marca.get("dia") != e.p.dia


def marcar_cupo(e, k):
    e.d["cupos"][k] = e.p.dia
    if e.anio is not None:
        e.d.setdefault("turnos_fauna", {})[k] = dict(dia=e.p.dia, turno=_turno(e))


def _disponible(e, k):
    f = e.fichas[k]
    # El mismo cupo y la misma veda sirven para los tres métodos de captura.
    return (not habitats.protegida(e, f["habitat"]) and e.actual(k) * 2 > f["cupo"]
            and not cupo_agotado(e, k) and e.d.get("refugio", {}).get(k) != e.p.dia)


def _turno_oficio(e, oficio, trabajo, especies, propio, q):
    p = e.p
    cria = oficio == "cria"
    destino = trabajo.get("destino")
    if not propio:
        pedidos = ("restaurante", "fabrica") if oficio == "pesca" else ("fabrica", "restaurante")
        destino = pedidos[trabajo.get("lotes", 0) % len(pedidos)]
    trabajo.update(entregadas=0, persona=q.nombre if q is not None else "")
    if not especies:
        return tr("No hay especies disponibles.")
    rotacion = list(especies)
    indice = trabajo.get("cursor", 0) % len(rotacion)
    fijada = trabajo.get("especie") or trabajo.get("lote")
    candidatas = [fijada] if fijada else rotacion[indice:] + rotacion[:indice]
    k = next((k for k in candidatas if k in especies and (cria or _disponible(e, k))), None)
    if not k:
        return tr("Sin capturas. Se respetan las reservas, las sueltas y los cupos.")
    ficha = catalogo_fauna.ficha(p, k)
    if cria:
        trabajo["lote"] = k
        trabajo["faltan"] = max(0, trabajo.get("faltan", especies[k]) - 1)
        if trabajo["faltan"]:
            return tr("Criadero de {animal}. Jornadas para cosechar, {n}.").format(animal=ficha["nombre"], n=trabajo["faltan"])
    vender = destino in ("restaurante", "fabrica")
    precio = comercio_fauna.precio(p, k, "carne", destino, e.anio) if vender else 0
    if vender and not precio:
        return tr("El comprador no admite pedidos. El turno queda en espera.")
    if propio and (p.j.dinero < SALARIO or not p.pagar(SALARIO)):
        return tr("Sin fondos para el jornal. El contrato sigue en espera.")
    if not cria:
        marcar_cupo(e, k)
        e.d["poblaciones"][k] = e.actual(k) - 1
    trabajo.pop("lote", None)
    trabajo.pop("faltan", None)
    trabajo["cursor"] = rotacion.index(k) + 1
    trabajo["lotes"] = trabajo.get("lotes", 0) + 1
    cantidad = 1 if destino == "pieza" else ficha["raciones"]
    if vender:
        if comercio_fauna.entregar(p, k, "carne", destino, e.anio, npc=not propio, cantidad=cantidad):
            trabajo["entregadas"] = cantidad
        elif propio:
            fauna_viva.guardar(p, k, "carne", cantidad)
    else:
        fauna_viva.guardar(p, k, "pieza" if destino == "pieza" else "carne", cantidad)
        trabajo["entregadas"] = cantidad
    cobro = precio * trabajo["entregadas"] if not propio else SALARIO
    if q is not None and cobro:
        bolsillo = trucos_robo._bolsillo(p, q)
        q.dinero = bolsillo["dinero"] = trucos_robo._entero(bolsillo.get("dinero")) + cobro
    return tr("{animal}. {destino}. Unidades, {n}.").format(
        animal=ficha["nombre"], destino=_destino(e, destino), n=trabajo["entregadas"])


def dia(p, anio=None):
    """Un turno por jornada activa o paso del capítulo. La cuadrilla propia tiene prioridad."""
    if not _activo(p, anio):
        return
    e = E.Paraje(p, anio)
    d = _datos(e)
    turno = _turno(e)
    if d.get("ultimo", -1) >= turno:
        return
    d["ultimo"] = turno
    catalogo = _catalogo(e)
    vecinos = _vecinos(e)
    for propio, tabla in ((True, d["contratos"]), (False, d["cooperativa"])):
        for oficio, especies in catalogo.items():
            if propio:
                if oficio not in tabla or tabla[oficio]["inicio"] >= turno:
                    continue
            elif not especies:
                tabla.pop(oficio, None)
                continue
            trabajo = tabla.setdefault(oficio, {})
            trabajo["informe"] = _turno_oficio(e, oficio, trabajo, especies, propio, next(vecinos, None))


def opciones(p, anio=None):
    if not _activo(p, anio) or not fauna_viva.activo(p):
        return []
    e = E.Paraje(p, anio)
    if not e.valido():
        return []
    app = p.app
    ayuda = tr("Cada equipo cobra {paga} por jornada con entrega. Se respetan los cupos y las reservas. El vivero tiene su propio ciclo.").format(
        paga=euros(SALARIO))

    def entrada(texto, fn):
        def ejecutar():
            if (menu in app.pila and fila in getattr(app.pila[-1], "opciones", ()) and e.valido() and fauna_viva.activo(p)
                    and _activo(p, anio) and zona(p, anio).get("ecologia") is e.d):
                fn()
        fila = Opcion(texto, ejecutar, ayuda=ayuda)
        return fila

    def elegir(oficio, destino):
        def confirmar(k):
            if aviso := contratar(e, oficio, destino, k):
                app.cerrar(lista)
                app.cerrar(reparto)
                p.decir(aviso, True)
        reparto = app.pila[-1]
        filas = [entrada(tr("Alternar especies"), lambda: confirmar(""))]
        for k, dias in _catalogo(e)[oficio].items():
            f = catalogo_fauna.ficha(p, k)
            nombre = f["nombre"]
            if dias:
                nombre = tr("{animal}. Jornadas por cosecha, {n}.").format(animal=nombre, n=dias)
            if destino in ("fabrica", "restaurante"):
                bruto = comercio_fauna.precio(p, k, "carne", destino, anio) * f["raciones"]
                nombre += " " + tr("Venta por lote, {bruto}. Jornal, {paga}.").format(bruto=euros(bruto), paga=euros(SALARIO))
            filas.append(entrada(nombre, lambda k=k: confirmar(k)))
        lista = Menu(app, OFICIOS[oficio], filas)
        app.abrir(lista)

    def encargos(oficio):
        destinos = [entrada(_destino(e, k), lambda k=k: elegir(oficio, k)) for k in DESTINOS]
        app.abrir(Menu(app, OFICIOS[oficio], destinos))

    def despedir(oficio):
        _datos(e)["contratos"].pop(oficio, None)
        menu.refrescar(False)
        p.decir(tr("Contrato terminado."), True)

    def filas():
        d = _datos(e)
        for k, especies in _catalogo(e).items():
            if contrato := d["contratos"].get(k):
                seleccion = catalogo_fauna.ficha(p, contrato["especie"]).get("nombre", tr("Alternar especies"))
                texto = tr("Despedir. {oficio}. {animal}. {destino}.").format(
                    oficio=OFICIOS[k], animal=seleccion, destino=_destino(e, contrato["destino"]))
                yield entrada(texto, lambda k=k: despedir(k))
                if contrato.get("informe"):
                    yield Opcion(contrato["informe"], ayuda=ayuda)
            elif especies:
                yield entrada(tr("{oficio}. Contratar personal").format(oficio=OFICIOS[k]), lambda k=k: encargos(k))
        for k, r in d["cooperativa"].items():
            if k in OFICIOS and r.get("informe"):
                yield Opcion(tr("{quien}. {oficio}. {parte}").format(
                    quien=r["persona"] or tr("Cofradía local"), oficio=OFICIOS[k], parte=r["informe"]),
                    ayuda=tr("Los vecinos venden por su cuenta. Ni el jornal ni los ingresos pasan por tu bolsillo."))

    def abrir():
        nonlocal menu
        if e.valido() and _activo(p, anio) and fauna_viva.activo(p) and app.pila and entrada_menu in getattr(app.pila[-1], "opciones", ()):
            menu = Menu(app, TITULO, filas)
            app.abrir(menu)

    menu = None
    entrada_menu = Opcion(TITULO, abrir, ayuda=ayuda)
    return [entrada_menu]
