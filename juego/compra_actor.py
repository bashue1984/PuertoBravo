"""Pedido presencial pagado por el cuerpo poseído; nunca sustituye al Jugador."""
import copy
import uuid

from . import ciclo_vida as C, posesion_estado as PE, control_recinto as CR, control_actor as A
from . import necesidades_npc as N, inventario_npc as I, inventario_lotes as L
from . import premisas_identidad as PI, negocio_legalidad as NL
from . import comida_lotes as CL, estres_personas as EP, nucleo_estado as NE
from .compra import AJ as COCINA
from .i18n import tr
from .menus import Menu, Opcion


def actor(p, s):
    q = PE.actor(p)
    return q if (q is not None and PE.dirigido(p, q) and N.humano(q) and not A.inmovil(p, q)
                 and CR.pertenece(p, q, s) and s.control.host is q and getattr(q, "veh", None) is None) else None


def abierto(p, s):
    l = PI.origen(p, s.l)
    return l is not None and N._abierto(p, l) and N._abierto(p, s.l)


def firma(p, s):
    q = actor(p, s)
    if q is None:
        return None
    b = I.preparar(p, q)
    return q, C.cuerpo(p, q)["id"], q.necesidades_id, id(b), s.control


def ofertas(p, l):
    """Solo el catálogo físico; cada producto tiene una única caja nativa."""
    comercio = p.sis.comercio_local
    servicios = comercio.servicios(l)
    if comercio.negocio(l) is None:
        return {prod["id"]: dict(producto=copy.deepcopy(prod), precio=p.precio_producto(l, prod),
                                servicio=None, disponibles=None)
                for _, genero in p.surtido(l) for prod in genero if not p.agotado(l, prod)}
    out = {}
    duplicados = set()
    for s in servicios:
        if s.get("estilo", "mostrador") != "mostrador":
            continue
        for o in comercio.ofertas(l, s["id"], "llevar"):
            if o["id"] in out:
                duplicados.add(o["id"])
            out[o["id"]] = dict(producto=copy.deepcopy(p.producto(o["id"])), precio=o["precio"],
                                servicio=copy.deepcopy(s), disponibles=o["disponibles"])
    return {pid: o for pid, o in out.items() if pid not in duplicados}


def cotizar(p, s, pedido):
    """No reserva género, mueve dinero ni modifica los lotes del comprador."""
    q = actor(p, s)
    if q is None or not abierto(p, s) or not isinstance(pedido, dict) or not pedido:
        return None
    disponibles, lineas = ofertas(p, s.l), []
    for pid, n in pedido.items():
        o = disponibles.get(pid)
        if (not isinstance(pid, str) or not isinstance(n, int) or isinstance(n, bool) or n <= 0 or o is None
                or not isinstance(o["precio"], int) or isinstance(o["precio"], bool) or o["precio"] <= 0):
            return None
        lineas.append(dict(o, id=pid, cantidad=n))
    return dict(ident=uuid.uuid4().hex, firma=firma(p, s), pedido=copy.deepcopy(pedido), lineas=lineas,
                procedencia=NL.firma(p, s.l), dia=p.dia,
                total=sum(o["precio"] * o["cantidad"] for o in lineas), consumido=False)


def pagar(p, s, presupuesto, permiso):
    if (not isinstance(presupuesto, dict) or presupuesto.get("consumido") or not callable(permiso)
            or not permiso() or firma(p, s) != presupuesto["firma"]
            or NL.firma(p, s.l) != presupuesto["procedencia"] or p.dia != presupuesto["dia"]):
        return False
    q = actor(p, s)
    actual = cotizar(p, s, presupuesto["pedido"])
    if actual is None or actual["lineas"] != presupuesto["lineas"] or actual["total"] != presupuesto["total"]:
        p.decir(tr("El precio o la disponibilidad ha cambiado. Revisa el pedido en el mostrador."), True)
        return False
    bolsillo = I.preparar(p, q)
    lotes = copy.deepcopy(L.guardados(q))
    recibos = copy.deepcopy(bolsillo.get("compras_recibos", []))
    if (not isinstance(recibos, list) or not all(isinstance(r, str) for r in recibos)
            or presupuesto["ident"] in recibos):
        return False
    usados = L.cantidad(lotes)
    cantidad = sum(o["cantidad"] for o in actual["lineas"])
    if usados is None or usados + cantidad > COCINA.entero("capacidad_encima"):
        p.decir(tr("Este cuerpo no puede cargar con toda la compra. No se ha cobrado el pedido."), True)
        return False
    dinero, total = bolsillo["dinero"], actual["total"]
    if dinero < total:
        p.decir(tr("Este cuerpo no tiene dinero suficiente para el pedido."), True)
        return False
    compras_antes = getattr(q, "necesidades_compras", 0)
    compras = I.entero(compras_antes) + 1
    comercio = p.sis.comercio_local
    anterior, preparado = comercio.datos, comercio.datos
    bolsa = copy.deepcopy(lotes)
    procedencia = NL.procedencia(p, s.l)
    for indice, o in enumerate(actual["lineas"]):
        if o["disponibles"] is not None and o["cantidad"] > o["disponibles"]:
            p.decir(tr("No quedan suficientes unidades de ese producto."), True)
            return False
        lote = p._lote_de(o["producto"], o["cantidad"])
        if not L.valido(p, lote):
            return False
        lote["procedencia_negocio"] = copy.deepcopy(procedencia)
        L.meter(p, bolsa, lote)
        if o["servicio"] is not None:
            identidad = presupuesto["ident"] + ":" + str(indice)
            recibo = [actual["firma"][1], s.l.id, o["servicio"]["id"], o["id"], o["cantidad"], "npc_llevar"]
            preparado, _ = comercio._anotar(identidad, recibo, o["servicio"], o["id"], o["cantidad"],
                                            o["precio"] * o["cantidad"], datos=preparado)
    # Las validaciones pueden llamar a las reglas del local, nunca después del débito.
    ultima = cotizar(p, s, presupuesto["pedido"])
    if (not permiso() or firma(p, s) != presupuesto["firma"]
            or ultima is None or ultima["lineas"] != actual["lineas"] or ultima["total"] != total
            or NL.firma(p, s.l) != presupuesto["procedencia"] or p.dia != presupuesto["dia"]
            or comercio.datos is not anterior
            or getattr(q, "tr_bolsillo", None) is not bolsillo or bolsillo["dinero"] != dinero
            or q.dinero != dinero or L.guardados(q) != lotes
            or bolsillo.get("compras_recibos", []) != recibos
            or getattr(q, "necesidades_compras", 0) != compras_antes):
        return False
    presupuesto["consumido"] = True
    q.dinero = bolsillo["dinero"] = dinero - total
    bolsillo[L.CLAVE] = bolsa
    bolsillo["compras_recibos"] = recibos + [presupuesto["ident"]]
    q.necesidades_compras = compras
    if preparado is not anterior:
        p.j.comercio_local.datos = preparado
    p.son("caja")
    p.decir(tr("Pedido pagado por {nombre}. La compra queda en las pertenencias de ese cuerpo.").format(nombre=q.nombre), True)
    return True


def _alimento(p, lote):
    if (not L.valido(p, lote) or not CL.alimento(p, lote) or CL.caducado(p, lote)
            or lote.get("comida_alterada") is not None):
        return None
    info = p.lote_info(lote)
    return info if info["comestible"] else None


def menu_lotes(p, q):
    """Una opción consume una unidad de la misma bolsa, nunca de la del espíritu."""
    if not PE.dirigido(p, q) or not N.humano(q):
        return False
    firma, bolsillo, lotes = PE.firma(p), q.tr_bolsillo, L.guardados(q)
    cuerpo = C.cuerpo(p, q)["id"]

    def opcion(i, lote):
        if not L.valido(p, lote):
            return Opcion(tr("Lote de un mod: conservado sin modificar."), ayuda=tr("Los productos de un mod se guardan sin abrirlos ni consumirlos."))
        texto, info = p.lote_txt(lote), _alimento(p, lote)
        if info is None:
            return Opcion(texto, ayuda=tr("Este lote se conserva. El cuerpo solo puede tomar alimentos y bebidas aptos."))
        original = copy.deepcopy(lote)

        def consumir():
            if (not p.app.pila or p.app.pila[-1] is not menu or PE.firma(p) != firma
                    or not PE.dirigido(p, q) or not p.sis.posesion.autorizada() or NE.miembro(p, q)
                    or not N.humano(q) or A.inmovil(p, q) or C.cuerpo(p, q)["id"] != cuerpo
                    or not (CR.pertenece(p, q) or any(a is q for a in N.actores(p)))
                    or p.j.posesion.datos.get("cuerpo") != cuerpo or q.tr_bolsillo is not bolsillo
                    or L.guardados(q) is not lotes or i >= len(lotes) or lotes[i] is not lote
                    or lote != original or _alimento(p, lote) != info):
                return False
            N._preparar(p, q)
            alivio = EP.preparar_alivio(p, q)
            lote["n"] -= 1
            if not lote["n"]:
                lotes.pop(i)
            q.hambre = max(0., min(100., q.hambre - info["hambre"]))
            q.sed = max(0., min(100., q.sed - info["sed"]))
            EP.aliviar_actividad(p, alivio)
            p.app.cerrar(menu)
            p.son("beber" if info["bebida"] else "comer", cat="interfaz")
            p.decir(tr("{nombre} ha tomado {producto}. Hambre {hambre}, sed {sed}.").format(
                nombre=q.nombre, producto=info["nombre"], hambre=int(q.hambre), sed=int(q.sed)), True)
            return True

        return Opcion(texto, consumir, ayuda=tr("Pulsa Intro para tomar una unidad con este cuerpo."))

    opciones = ([opcion(i, lote) for i, lote in enumerate(lotes)] if isinstance(lotes, list)
                else [Opcion(tr("Lote de un mod: conservado sin modificar."), ayuda=tr("Los productos de un mod se guardan sin abrirlos ni consumirlos."))])
    menu = Menu(p.app, tr("Compra que lleva este cuerpo"),
                opciones or [Opcion(tr("Este cuerpo no lleva compra."), ayuda=tr("Compra alimentos con este cuerpo para encontrarlos aquí."))], espiritu=True)
    p.app.abrir(menu)
    return True
