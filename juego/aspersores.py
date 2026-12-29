"""Útiles agrícolas locales. Los menús de cultivo nunca apuntan a una persona."""
from . import comida_lotes, defensa_propia, efectos_personales, espiritu_estado, estado_infancia, posesion_estado
from . import nucleo_estado as NE
from .formato import euros
from .i18n import tr
from .maquinaria_campo import AJ
from .menus import Opcion
from .trabajos_mundo import tope

ABONO = "esparcidor_estiercol"
HIERBA = "pulverizador_orina"


def registrar(p):
    """Se conservan en el inventario aunque se desactive la maquinaria de campo."""
    if not defensa_propia.local(p):
        return
    modelos = (
        (ABONO, tr("Esparcidor de estiércol"), "esparcidor_precio", "saco_cargar",
         tr("Una carga recupera hasta {n} puntos de salud de cada cultivo dañado.").format(n=AJ.entero("aspersor_salud"))),
        (HIERBA, tr("Pulverizador de orina"), "pulverizador_precio", "riego",
         tr("Una carga quita hasta {n} puntos de malas hierbas de cada cultivo.").format(n=AJ.entero("aspersor_hierba"))),
    )
    for ident, nombre, precio, sonido, desc in modelos:
        if ident in p.armas_d:
            continue
        p.armas_d[ident] = dict(id=ident, nombre=nombre, tipo="defensa", especial="aspersor",
                                dano=0, alcance=AJ.entero("aspersor_alcance"), precision=1, cadencia=1.2,
                                sonido=sonido, ruido=0, cargador=AJ.entero("aspersor_cargas"),
                                precio=AJ.entero(precio), donde="cooperativa", unidad=tr("carga de aspersor|cargas de aspersor"), desc=desc)
        p.orden_armas.append(ident)


def ficha(a):
    return tr(
        "Úsalo en Tu parcela o en el huerto de tu granja. La cooperativa rellena el depósito de {n} cargas. "
        "Puedes recuperar una carga al ir al baño o desde la compra caducada. La comida sirve para el esparcidor y las bebidas para el pulverizador. "
        "A pie, elige a alguien con Q y pulsa Espacio para salpicarle a {m} metros. No hace daño. "
        "Si lo haces sin motivo, pueden denunciarte."
    ).format(n=a["cargador"], m=a["alcance"])


def disponible(p):
    return (espiritu_estado.local(p) and espiritu_estado.puede_actuar(p) and not posesion_estado.activa(p)
            and not estado_infancia.activa(p) and p.j.salud > 0 and p.sis.maquinaria_campo.grado() != "no")


def gastar(p, a):
    deposito = p.j.armas.get(a["id"])
    if deposito is None:
        return False
    if p.truco("municion_infinita"):
        deposito["cargador"] = a["cargador"]
    elif deposito.get("cargador", 0) > 0:
        deposito["cargador"] -= 1
    else:
        p.son("espray_vacio", vol=0.7)
        p.decir(tr("Depósito vacío. Puedes rellenarlo en la cooperativa."), True)
        return False
    p.son(efectos_personales.preparar(p.mez, "aspersor_agua", a["sonido"]), vol=0.8)
    return True


def admite_recarga(p, ident):
    """Con munición infinita se puede usar incluso en vacío, sin gastar recursos."""
    a, deposito = p.armas_d.get(ident), p.j.armas.get(ident)
    return (a is not None and a.get("especial") == "aspersor" and deposito is not None
            and 0 <= deposito.get("cargador", 0) < a["cargador"] and disponible(p) and not p.truco("municion_infinita"))


def _avisar_recarga(p, a, deposito, mensaje):
    p.son("recarga", cat="interfaz", vol=0.5)
    aviso = tr("{nombre} gana una carga. Depósito, {n} de {maximo}.").format(
        nombre=a["nombre"], n=deposito["cargador"], maximo=a["cargador"])
    p.decir(" ".join(t for t in (mensaje, aviso) if t), True)


def recarga_automatica(p):
    """Una sola carga antes del accidente. No se vuelve a avanzar el reloj desde necesidades."""
    if not (p.cfg.v.get("bano_recarga_auto", False) or p.truco("bano_recarga_auto")):
        return False
    candidatos = [i for i in (ABONO, HIERBA) if admite_recarga(p, i)]
    if not candidatos:
        return False
    j = p.j
    ident = j.arma if j.arma in candidatos else min(candidatos, key=lambda i: j.armas[i].get("cargador", 0))
    j.bano.ganas = 0.
    deposito = j.armas[ident]
    deposito["cargador"] = deposito.get("cargador", 0) + 1
    _avisar_recarga(p, p.armas_d[ident], deposito, tr("Evitas un accidente."))
    return True


def recarga_automatica_npc(p, q):
    """Solo el depósito que lleva esta persona. Nunca se genera equipo ni se usa el del jugador."""
    ident = getattr(q, "arma", None)
    if (ident not in (ABONO, HIERBA) or not NE.local(p) or q.muerto or q.salud <= 0
            or p.sis.maquinaria_campo.grado() == "no" or NE.compartido(p, q, "municion_infinita")
            or not (p.cfg.v.get("bano_recarga_auto", False) or NE.compartido(p, q, "bano_recarga_auto"))):
        return False
    a = p.armas_d.get(ident)
    bolsillo = getattr(q, "tr_bolsillo", None)
    n = bolsillo.get("municion") if isinstance(bolsillo, dict) else None
    if not a or a.get("especial") != "aspersor" or type(n) is not int or not 0 <= n < a["cargador"]:
        return False
    bolsillo["municion"] = n + 1
    q.ganas_bano = 0.
    return True


def opcion_recarga(p, ident, texto, ayuda, consumir, *, cerrar=False):
    """La fila pertenece a un único depósito y solo vale en su menú original."""
    j, mapa = p.j, p.mundo
    deposito = j.armas[ident]
    a = p.armas_d[ident]

    def vigente():
        return (j is p.j and mapa is p.mundo and j.armas.get(ident) is deposito
                and p.armas_d.get(ident) is a and admite_recarga(p, ident))

    def hacer():
        menu = p.app.pila[-1] if p.app.pila else None
        if fila not in getattr(menu, "opciones", ()) or not vigente():
            return
        # El baño puede avanzar el reloj o fallar por falta de dinero.
        mensaje = consumir()
        if mensaje is None or not vigente():
            return
        deposito["cargador"] = deposito.get("cargador", 0) + 1
        if cerrar:
            p.app.cerrar(menu)
        elif menu in p.app.pila:
            menu.refrescar(False)
        _avisar_recarga(p, a, deposito, mensaje)

    fila = Opcion(texto, hacer, ayuda=ayuda, callado=True)
    return fila


def _destino(p, lote):
    if (not comida_lotes.caducado(p, lote) or comida_lotes.alterada(lote) or not comida_lotes.conservar(p, lote)
            or int(lote.get("n", 0)) < 1):
        return None
    return HIERBA if p.lote_info(lote)["bebida"] else ABONO


def opciones_lote(p, lote, casa=None, *, numero=None):
    """Una sola unidad del lote real, sin ingerirla ni activar los efectos de otra acción."""
    ident = _destino(p, lote)
    if not ident or not admite_recarga(p, ident):
        return []
    j = p.j
    lotes = j.encima if casa is None else j.despensa.get(casa.id)
    if not lotes:
        return []

    def consumir():
        if casa is None:
            if lotes is not j.encima:
                return None
        elif (lotes is not j.despensa.get(casa.id) or casa.id not in j.propiedades
              and not (j.convive and casa.id == j.convive_casa)):
            return None
        pos = next((i for i, actual in enumerate(lotes) if actual is lote), None)
        if pos is None or _destino(p, lote) != ident:
            return None
        lote["n"] = int(lote["n"]) - 1
        if not lote["n"]:
            lotes.pop(pos)
        return tr("Unidades restantes del lote, {n}.").format(n=lote["n"])

    nombre, detalle = p.armas_d[ident]["nombre"], p.lote_txt(lote)
    if numero is None:
        texto = tr("Recargar {nombre} con una unidad de este lote. {lote}").format(nombre=nombre, lote=detalle)
    else:
        texto = tr("Recargar {nombre} con una unidad del lote {n}. {lote}").format(nombre=nombre, n=numero, lote=detalle)
    ayuda = tr("Canjeas una unidad caducada por una carga. El resto del lote se conserva. No comes ni bebes nada.")
    return [opcion_recarga(p, ident, texto, ayuda, consumir, cerrar=casa is not None)]


def _atender(p, a):
    ident = a["id"]
    if ident in p.j.armas:
        if p.j.armas[ident].get("cargador", 0) >= a["cargador"]:
            p.decir(tr("El depósito ya está lleno."), True)
            return
        if not p.truco("municion_infinita") and not p.pagar(AJ.entero("aspersor_recarga")):
            return
        p.j.armas[ident]["cargador"] = a["cargador"]
    else:
        if not p.pagar(a["precio"]):
            return
        p.dar_arma(ident)
    p.decir(tr("{nombre} listo. Depósito lleno, {n} cargas.").format(nombre=a["nombre"], n=a["cargador"]), True)


def _cultivar(p, a, huerto):
    if huerto:
        bancales = p.sis.huerto.bancales() if p.sis.huerto.si() else []
    else:
        bancales = [p.parcela()] if p.parcela_tiene() and p.parcela_cultivo() else []
    abono = a["id"] == ABONO
    cambios = []
    for b in bancales:
        if not b.get("cultivo"):
            continue
        maximo = 100 if huerto else tope(b)
        if abono and 0 < b.get("salud", maximo) < maximo:
            cambios.append((b, "salud", min(maximo, b["salud"] + AJ.entero("aspersor_salud"))))
        elif not abono and b.get("hierba", 0) > 0:
            cambios.append((b, "hierba", max(0, b["hierba"] - AJ.entero("aspersor_hierba"))))
    if not cambios:
        p.decir(tr("Ningún cultivo lo necesita. No gastas ninguna carga."), True)
        return
    if not gastar(p, a):
        return
    for b, clave, valor in cambios:
        b[clave] = valor
    mensaje = tr("Has abonado los cultivos dañados.") if abono else tr("Has reducido las malas hierbas.")
    p.decir(mensaje + " " + tr("Cargas restantes, {n}.").format(n=p.j.armas[a["id"]]["cargador"]), True)


def _opcion(p, a, zona):
    j, mapa = p.j, p.mundo
    ident = a["id"]
    deposito = j.armas.get(ident)
    cargas = deposito.get("cargador", 0) if deposito is not None else 0
    if zona != "tienda":
        texto = tr("Usar {nombre}, {n} cargas").format(nombre=a["nombre"], n=cargas)
    elif deposito is None:
        texto = tr("Comprar {nombre}, {precio}").format(nombre=a["nombre"], precio=euros(a["precio"]))
    elif cargas < a["cargador"]:
        precio = 0 if p.truco("municion_infinita") else AJ.entero("aspersor_recarga")
        texto = tr("Recargar {nombre}, {precio}").format(nombre=a["nombre"], precio=euros(precio))
    else:
        texto = tr("{nombre}, depósito lleno").format(nombre=a["nombre"])

    def elegir():
        menu = p.app.pila[-1] if p.app.pila else None
        if (not disponible(p) or j is not p.j or mapa is not p.mundo or j.armas.get(ident) is not deposito
                or p.armas_d.get(ident) is not a or opcion not in getattr(menu, "opciones", ())):
            return
        if zona == "tienda":
            _atender(p, a)
        else:
            _cultivar(p, a, zona == "huerto")
        menu.refrescar(False)

    opcion = Opcion(texto, elegir, ayuda=a["desc"] + " " + ficha(a), callado=True)
    return opcion


def opciones(p, zona):
    if not disponible(p):
        return []
    return [_opcion(p, p.armas_d[i], zona) for i in (ABONO, HIERBA)
            if p.armas_d.get(i, {}).get("especial") == "aspersor" and (zona == "tienda" or i in p.j.armas)]
