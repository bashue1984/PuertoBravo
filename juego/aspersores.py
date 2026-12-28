"""Útiles agrícolas locales. Los menús de cultivo nunca apuntan a una persona."""
from . import defensa_propia, efectos_personales, espiritu_estado, estado_infancia, posesion_estado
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
