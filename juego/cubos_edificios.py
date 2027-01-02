"""Recogida diaria en las fincas del mapa. Las paradas del turno de calle llevan su propia cuenta."""
from zlib import crc32

from . import alimentos_infinitos, comida_lotes, conservacion_urbana, edificios, estado_redes as ER
from . import reciclaje_local, saneamiento_aj
from .i18n import tr
from .menus import Menu, Opcion


CLASES = ("organicos", "reciclables", "resto")


def _activo(p):
    return ER.disponible(p) and p.cfg.v.get("recogida_selectiva", True)


def _estado(p, *, crear=False):
    z = ER.zona(p, crear=crear)
    return z.setdefault("cubos_edificios", {}) if crear else z.get("cubos_edificios", {})


def _sede(p, l):
    return p.lugares.get(l.get("edificio_id")) or l


def _generados(lid, dia, n):
    """Solo se guardan los depósitos manuales. Las viviendas y locales reparten su cuota entre tres cubos."""
    comienzo = (crc32(lid.encode("utf8")) + dia) % len(CLASES)
    base, extra = divmod(n, len(CLASES))
    return {k: base + ((i - comienzo) % len(CLASES) < extra) for i, k in enumerate(CLASES)}


def contenido(p, l):
    lid = _sede(p, l).id
    cuota = max(1, saneamiento_aj.AJ.entero("acumulacion"))
    propia = _estado(p).get("depositos", {}).get(lid, {})
    return {k: n + propia.get(k, 0) for k, n in _generados(lid, p.dia, cuota).items()}


def dia(p):
    """El camión recoge lo de ayer en cada dirección, visitada o no. Si no descarga, conserva la carga."""
    if not _activo(p) or _estado(p).get("dia") == p.dia:
        return
    sedes = {_sede(p, l).id for l in conservacion_urbana.inmuebles(p)}
    if not sedes:
        return
    d = _estado(p, crear=True)
    deposito = d.get("depositos", {})
    carga = d.get("pendiente", dict.fromkeys(CLASES, 0))
    cuota = max(1, saneamiento_aj.AJ.entero("acumulacion"))
    for lid in sedes:
        propia = deposito.pop(lid, {})
        for k, n in _generados(lid, p.dia - 1, cuota).items():
            carga[k] += n + propia.get(k, 0)
    d.update(dia=p.dia, direcciones=len(sedes), pendiente=carga)
    if reciclaje_local.entregar(p, **carga):
        d["entrega"] = d.pop("pendiente")


def resumen(p):
    if not _activo(p):
        return ""
    d = _estado(p)
    if "dia" not in d:
        return tr("El camión de los edificios hará la primera recogida al cambiar de día.")
    estado = tr("Carga pendiente de descarga") if d.get("pendiente") else tr("Entrega en la planta")
    return tr("Camión de edificios. Día {dia}. Direcciones, {n}. {estado}. Orgánicos, {organicos}. Reciclables, {reciclables}. Resto, {resto}.").format(
        dia=d["dia"], n=d["direcciones"], estado=estado, **(d.get("pendiente") or d["entrega"]))


def _sobras(p):
    return next((x for x in p.j.encima if comida_lotes.alimento(p, x) and comida_lotes.caducado(p, x)
                 and not comida_lotes.alterada(x) and x.get("n", 0) > 0), None)


def opciones_lugar(p, l, origen):
    if (not origen.escapable or not _activo(p) or not edificios.es_edificio(l) or l.mapa != p.mundo.id
            or p.lugares.get(l.id) is not l or getattr(p, "_local", None) is not l
            or l.tipo in ("casa", "casa_pareja") and getattr(origen, "_hogar_compartido", None) is not l):
        return []
    app, j, mundo, sede = p.app, p.j, p.mundo, _sede(p, l)
    casa = p.sis.casa_limpia

    def presente():
        return (p.j is j and p.mundo is mundo and p._local is l and origen in app.pila
                and _activo(p) and saneamiento_aj.activo(p))

    def depositar(k, n=1):
        cubos = _estado(p, crear=True).setdefault("depositos", {}).setdefault(sede.id, {})
        cubos[k] = cubos.get(k, 0) + n
        return True

    def fila(titulo, ayuda, hacer):
        def actuar():
            if not presente() or app.pila[-1] is not menu or op not in menu.opciones:
                return
            texto = hacer()
            if presente() and app.pila[-1] is menu:
                menu.refrescar(False)
                if texto:
                    p.decir(texto, True)
        op = Opcion(titulo, actuar, ayuda=ayuda)
        return op

    def filas():
        if not presente():
            return []
        cuenta = contenido(p, sede)
        ops = [Opcion(tr("Cubo de orgánicos. Unidades, {n}").format(n=cuenta["organicos"]), ayuda=entrada.ayuda),
               Opcion(tr("Cubo de reciclables. Unidades, {n}").format(n=cuenta["reciclables"]), ayuda=entrada.ayuda),
               Opcion(tr("Cubo de resto. Unidades, {n}").format(n=cuenta["resto"]), ayuda=entrada.ayuda)]
        lote = _sobras(p)
        if lote is not None:
            def tirar():
                if _sobras(p) is lote:
                    alimentos_infinitos.gastar(p, j.encima, lote)
                    depositar("organicos")
                    p.son("basura_contenedor", cat="interfaz")
                    return tr("Una ración en el cubo de orgánicos.")
            ops.append(fila(tr("Tirar una ración caducada de {nombre}").format(nombre=p.lote_info(lote)["nombre"]),
                            tr("Deja en el cubo de orgánicos una ración caducada sin alterar."), tirar))
        bolsa = j.limpieza.get("bolsa", [])
        if p.cfg["limpieza_agua"] and bolsa:
            def donar():
                if p.cfg["limpieza_agua"] and bolsa and j.limpieza.get("bolsa") is bolsa:
                    depositar("reciclables", len(bolsa))
                    p.limpieza_vaciar_bolsa(False)
            ops.append(fila(tr("Donar para reciclaje la basura recogida en el agua. Objetos, {n}").format(n=len(bolsa)),
                            tr("Vacía la bolsa en reciclables. Es una donación sin paga."), donar))
        tarea = casa.bolsa_pendiente(sede)
        if tarea:
            def sacar():
                if casa.bolsa_pendiente(sede):
                    return casa.limpiar(sede, [tarea], depositar=lambda: depositar("resto"))
            ops.append(fila(tr("Sacar la basura de casa al cubo de resto"),
                            tr("Completa esta tarea de limpieza aquí y deja libre el contenedor de la calle."), sacar))
        ops.append(Opcion(resumen(p), ayuda=entrada.ayuda))
        return ops

    def abrir():
        nonlocal menu
        if presente() and app.pila[-1] is origen and entrada in origen.opciones:
            menu = Menu(app, sede.nombre, filas)
            app.abrir(menu)

    menu = None
    entrada = Opcion(tr("Cubos de basura del edificio"), abrir,
                     ayuda=tr("Consulta los tres cubos y deja aquí tus residuos. Un camión los recoge cada día."))
    return [entrada]
