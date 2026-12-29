"""Muestras consumidas, material pagado y existencias físicas de un anexo propio."""
import copy
import math
from weakref import WeakSet

from . import empresa_temporal as ET, espiritu_estado as E, epocas, movilidad_personal as MP
from . import negocio_legalidad as NL, recursos_infinitos as RI
from . import produccion_anexos as A, produccion_muestras as M
from .estado_infancia import activa as infancia_activa
from .i18n import tr
from .menus import Menu, Opcion
from .formato import euros

_OCUPADOS = WeakSet()


def presente(p, l):
    return (A.activo(p) and E.puede_actuar(p) and A.propio(p, l) and not infancia_activa(p)
            and p.j.veh is None and not MP.activo(p) and not p.transicion and not p.caida and p.j.salud > 0
            and p.mundo.lugares.get(l.id) is l and l.mapa == p.mundo.id
            and math.hypot(l.x - p.pos()[0], l.y - p.pos()[1]) <= 7)


def _cantidad(n, tope):
    return isinstance(n, int) and not isinstance(n, bool) and 0 < n <= tope


def _esperar(p, l, recibo, horas, valido):
    transcurrido, correcto = 0., True

    def tiempo(horas=0., dormir=False):
        nonlocal transcurrido, correcto
        correcto = correcto and ET.vigente(p, recibo) and presente(p, l) and valido()
        if correcto:
            transcurrido += max(0., horas)

    p.eventos.escuchar("pasar_horas", tiempo)
    try:
        p.pasar_horas(horas)
    finally:
        p.eventos.dejar("pasar_horas", tiempo)
    return (correcto and transcurrido + 1e-7 >= horas and ET.vigente(p, recibo)
            and presente(p, l) and valido())


def _coste_muestra(d, categoria):
    banco = categoria == "arma" and not (d and d.get("armas"))
    precio = A.AJ.entero("muestra_precio") + (0 if d else A.AJ.entero("instalacion_precio"))
    horas = A.AJ("muestra_horas") + (0 if d else A.AJ("instalacion_horas"))
    return (precio + (A.AJ.entero("banco_precio") if banco else 0),
            horas + (A.AJ("banco_horas") if banco else 0))


def introducir(p, l, muestra):
    if (p in _OCUPADOS or not presente(p, l) or not M.vigente(p, muestra)
            or p.ritmo_reloj() <= 0):
        return False
    previo = A.taller(p, l)
    arma = muestra.categoria == "arma"
    if previo and ET.conocido(p, muestra.categoria, muestra.ident) and (not arma or previo.get("armas")):
        return False
    recibo = ET.preparar(p, muestra.categoria, muestra.ident, lugar=l, motivo="muestra")
    if recibo is None:
        return False
    precio, horas = _coste_muestra(previo, muestra.categoria)
    if p.j.dinero < precio:
        return False
    _OCUPADOS.add(p)
    try:
        if not _esperar(p, l, recibo, horas,
                        lambda: M.vigente(p, muestra) and A.taller(p, l) is previo):
            return False
        if p.j.dinero < precio or not p.pagar_sin_fiar(precio):
            return False
        if not M.consumir(p, muestra):
            raise RuntimeError("La muestra cambió dentro de una transacción sin callbacks.")
        if previo is None:
            previo = {"epoca": ET.epoca(p), "material": 0, "stock": [], "armas": False,
                      "muestra": [muestra.categoria, muestra.ident]}
            ET.estado(p).setdefault("talleres", {})[l.id] = previo
        previo["armas"] = bool(previo.get("armas") or arma)
        ET.confirmar(p, recibo)
        p.son("taller_armas_listo", cat="interfaz")
        return True
    finally:
        _OCUPADOS.discard(p)


def _gestion(p, l):
    return (A.activo(p) and E.puede_actuar(p) and A.propio(p, l) and not infancia_activa(p)
            and p.j.salud > 0 and l.mapa in p.mapas)


def instalar(p, l, armas=False):
    """La compra remota paga una mejora real, sin fabricar ni mover una muestra."""
    if p in _OCUPADOS or not _gestion(p, l) or p.ritmo_reloj() <= 0:
        return False
    d = A.taller(p, l)
    if d is not None and (not armas or d.get("armas")):
        return False
    j, mundo, cuerpo = p.j, p.mundo, p.j.ciclo_vida.get("jugador")
    if cuerpo is None:
        return False
    precio = (A.AJ.entero("instalacion_precio") if d is None else 0) + (A.AJ.entero("banco_precio") if armas else 0)
    horas = (A.AJ("instalacion_horas") if d is None else 0) + (A.AJ("banco_horas") if armas else 0)
    if j.dinero < precio:
        return False
    transcurrido, correcto = 0., True

    def vigente():
        return (p.j is j and p.mundo is mundo and p.j.ciclo_vida.get("jugador") is cuerpo
                and _gestion(p, l) and A.taller(p, l) is d)

    def tiempo(horas=0., dormir=False):
        nonlocal transcurrido, correcto
        correcto = correcto and vigente()
        if correcto:
            transcurrido += max(0., horas)

    _OCUPADOS.add(p)
    p.eventos.escuchar("pasar_horas", tiempo)
    try:
        p.pasar_horas(horas)
        if not correcto or not vigente() or transcurrido + 1e-7 < horas or j.dinero < precio:
            return False
        if not p.pagar_sin_fiar(precio):
            return False
        if d is None:
            d = {"epoca": "1929" if epocas.de_lugar(p, l) == 1929 else "presente",
                 "material": 0, "stock": [], "armas": False}
            ET.estado(p).setdefault("talleres", {})[l.id] = d
        d["armas"] = bool(d.get("armas") or armas)
        p.son("taller_armas_listo", cat="interfaz")
        return True
    finally:
        p.eventos.dejar("pasar_horas", tiempo)
        _OCUPADOS.discard(p)


def opciones_gestion(p, l, envolver=None):
    if not _gestion(p, l):
        return []
    j, mundo, cuerpo = p.j, p.mundo, p.j.ciclo_vida.get("jugador")

    def accion(armas):
        usado = False

        def hacer():
            nonlocal usado
            if (usado or p.j is not j or p.mundo is not mundo
                    or p.j.ciclo_vida.get("jugador") is not cuerpo):
                return False
            usado = True
            return instalar(p, l, armas)
        return envolver(hacer) if envolver is not None else hacer

    d = A.taller(p, l)
    ops = []
    if d is None:
        ops.append(Opcion(tr("Instalar anexo de producción: {precio}, {horas} horas").format(
            precio=euros(A.AJ.entero("instalacion_precio")), horas=A.AJ("instalacion_horas")),
            accion(False), ayuda=tr("Paga la instalación en este edificio real, incluso al gestionarlo desde otra época. No traslada materiales, muestras ni productos.")))
    elif not d.get("armas"):
        ops.append(Opcion(tr("Añadir banco de armas: {precio}, {horas} horas").format(
            precio=euros(A.AJ.entero("banco_precio")), horas=A.AJ("banco_horas")),
            accion(True), ayuda=tr("Habilita el taller nativo por modelos sin cambiar el tipo del edificio. Requiere material nativo y planos disponibles.")))
    return ops


def material(p, l, n):
    d = A.taller(p, l)
    if (p in _OCUPADOS or not presente(p, l) or d is None
            or not _cantidad(n, A.AJ.entero("material_tope"))
            or not isinstance(d.get("material"), int) or d["material"] < 0
            or d["material"] + n > A.AJ.entero("material_tope")):
        return False
    precio = n * A.AJ.entero("material_precio")
    if p.j.dinero < precio or not p.pagar_sin_fiar(precio):
        return False
    d["material"] += n
    if NL.actividad(p, l):
        d["material_delictivo"] = d.get("material_delictivo", 0) + n
    p.son("bolsa", cat="interfaz")
    return True


def fabricar(p, l, categoria, ident, n=1):
    d, receta = A.taller(p, l), A.receta(p, categoria, ident)
    if (p in _OCUPADOS or not presente(p, l) or categoria not in ("objeto", "producto")
            or d is None or receta is None or not ET.conocido(p, categoria, ident)
            or not _cantidad(n, A.AJ.entero("lote_tope")) or p.ritmo_reloj() <= 0):
        return False
    reserva = RI.materiales(p)
    coste = 0 if reserva else receta["material"] * n
    if not isinstance(d.get("material"), int) or d["material"] < coste or not isinstance(d.get("stock"), list):
        return False
    operacion = NL.firma(p, l)
    marcado = min(d["material"], d.get("material_delictivo", 0))
    if NL.legalizado(p, l) and d["material"] - marcado < coste:
        return False
    recibo = ET.preparar(p, categoria, ident, lugar=l)
    if recibo is None:
        return False
    estado = copy.deepcopy(d)
    _OCUPADOS.add(p)
    try:
        if not _esperar(p, l, recibo, receta["horas"] * n,
                        lambda: A.taller(p, l) is d and d == estado and A.receta(p, categoria, ident) == receta
                        and NL.firma(p, l) == operacion and RI.materiales(p) == reserva):
            return False
        salida = {"categoria": categoria, "id": ident, "n": n}
        if categoria == "producto":
            salida["lote"] = p._lote_de(p.producto(ident), n)
        if NL.convertido(p, l):
            salida["procedencia_negocio"] = NL.procedencia(p, l)
            if "lote" in salida:
                salida["lote"]["procedencia_negocio"] = NL.procedencia(p, l)
            if coste and marcado and NL.criminal(p, l):
                d["material_delictivo"] = max(0, marcado - coste)
        d["material"] -= coste
        d["stock"].append(salida)
        ET.confirmar(p, recibo, n)
        p.son("taller_armas_listo", cat="interfaz")
        return True
    finally:
        _OCUPADOS.discard(p)


def recoger(p, l, salida):
    d = A.taller(p, l)
    if (p in _OCUPADOS or not presente(p, l) or d is None
            or not any(x is salida for x in d.get("stock", []))
            or not isinstance(salida.get("n"), int) or salida["n"] <= 0):
        return False
    categoria, ident = salida.get("categoria"), salida.get("id")
    definicion = ET.definicion(p, categoria, ident)
    if definicion is None or ET.preparar(p, categoria, ident, lugar=l) is None:
        return False
    if categoria == "producto":
        lote = salida.get("lote", {})
        if (lote.get("id") != ident or lote.get("n") != salida["n"]
                or (lote.get("cad") and p.dia > lote["cad"]) or p.encima_cabe() < 1):
            return False
        nuevo = copy.deepcopy(lote)
        nuevo["n"] = 1
        p._meter(p.j.encima, nuevo)
        lote["n"] -= 1
    elif categoria == "objeto":
        if any(x.get("id") == ident for x in p.datos.get("objetos", [])):
            p.j.objetos[ident] = int(p.j.objetos.get(ident, 0)) + 1
        elif not p.moc_meter(ident, callar=True):
            return False
    else:
        return False
    salida["n"] -= 1
    if not salida["n"]:
        d["stock"][:] = [x for x in d["stock"] if x is not salida]
    p.son("bolsa", cat="interfaz")
    return True


class MenuProduccion(Menu):
    def __init__(self, p, l):
        self.p, self.l, self.jugador, self.mundo = p, l, p.j, p.mundo
        self.cuerpo = p.j.ciclo_vida.get("jugador")
        self.generacion = 0
        super().__init__(p.app, tr("Producción y muestras"), self.filas)

    def vigente(self, generacion):
        return (generacion == self.generacion and self.p.j is self.jugador and self.p.mundo is self.mundo
                and self.p.j.ciclo_vida.get("jugador") is self.cuerpo and presente(self.p, self.l)
                and self.app.pila and self.app.pila[-1] is self)

    def filas(self):
        self.generacion += 1
        generacion, p, l = self.generacion, self.p, self.l
        operacion = NL.firma(p, l)

        def hacer(f):
            usado = False

            def accion():
                nonlocal usado
                if usado or not self.vigente(generacion) or NL.firma(p, l) != operacion:
                    return
                usado = True
                ok = f()
                self.app.decir(tr("Operación terminada.") if ok else tr("La operación no se ha realizado."), True)
                self.refrescar(False)
            return accion

        d = A.taller(p, l)
        ops = [Opcion(tr("Cada estudio consume una muestra física. Su opción anuncia el precio y las horas."), ayuda=tr("La primera muestra instala un anexo en este edificio propio. El plano sirve en ambas épocas; la muestra física se consume. El trabajo requiere estar aquí."))]
        ops += opciones_gestion(p, l, envolver=lambda f: hacer(f))
        for m in M.muestras(p):
            if d and ET.conocido(p, m.categoria, m.ident) and (m.categoria != "arma" or d.get("armas")):
                continue
            nombre = ET.definicion(p, m.categoria, m.ident).get("nombre", m.ident)
            precio_m, horas_m = _coste_muestra(d, m.categoria)
            ops.append(Opcion(tr("Introducir una muestra de {nombre}: {precio}, {horas} horas").format(
                nombre=nombre, precio=euros(precio_m), horas=horas_m),
                              hacer(lambda m=m: introducir(p, l, m)),
                              ayuda=tr("Consume esta muestra real y paga el estudio solo al completarse. Un arma habilita el banco nativo por modelos.")))
        if d:
            ops.append(Opcion(tr("Materiales de construcción infinitos") if RI.materiales(p) else tr("Material del anexo: {n}").format(n=d["material"]),
                              ayuda=RI.ayuda(p, "materiales_infinitos") if RI.materiales(p) else
                              tr("Material finito compartido por este edificio, conservado al cambiar de época o cuerpo.")))
            for n in (1, 10, 100):
                ops.append(Opcion(tr("Comprar {n} lotes de material: {precio}").format(
                    n=n, precio=euros(n * A.AJ.entero("material_precio"))),
                    hacer(lambda n=n: material(p, l, n)), ayuda=tr("Se paga con dinero disponible y se guarda en este anexo.")))
            for categoria in ("objeto", "producto"):
                for ident in ET.consultar(p).get("planos", {}).get(categoria, {}):
                    r = A.receta(p, categoria, ident)
                    if r and ET.conocido(p, categoria, ident):
                        nombre = ET.definicion(p, categoria, ident).get("nombre", ident)
                        ops.append(Opcion(tr("Fabricar {nombre}: {material} lotes, {horas} horas").format(
                            nombre=nombre, material=r["material"], horas=r["horas"]),
                            hacer(lambda c=categoria, i=ident: fabricar(p, l, c, i)),
                            ayuda=tr("El producto terminado queda en el almacén. Debes recogerlo; se respetan la capacidad y la caducidad.")))
            for salida in list(d["stock"]):
                definicion = ET.definicion(p, salida["categoria"], salida["id"])
                if definicion:
                    ops.append(Opcion(tr("Recoger una unidad de {nombre}; quedan {n}").format(
                        nombre=definicion.get("nombre", salida["id"]), n=salida["n"]),
                        hacer(lambda s=salida: recoger(p, l, s)), ayuda=tr("Traslada una unidad existente al inventario, sin crear ni refrescar su caducidad.")))
            if d.get("armas") and not NL.legalizado(p, l):
                ops.append(Opcion(tr("Abrir el banco nativo de armas"),
                    lambda: p.sis.taller_armas.menu(l) if self.vigente(generacion) else None,
                    ayuda=tr("La cola nativa consume su material y trabaja cada noche. No hay un segundo productor; cada edificio cuenta una vez.")))
                ops.append(Opcion(tr("Comprar diez lotes de material para el banco de armas"),
                    hacer(lambda: p.arm_material(10, l)[0]),
                    ayuda=tr("Usa el precio, el material y el límite del taller de armas nativo; es distinto del almacén de productos.")))
        ops.append(Opcion(tr("Volver"), lambda: self.app.cerrar(self), ayuda=tr("Vuelve al menú anterior.")))
        return ops


def opciones_movil(p):
    if not A.activo(p) or not E.puede_actuar(p):
        return []
    return [Opcion(tr("Producción en {nombre}").format(nombre=l.nombre),
                   lambda l=l: p.app.abrir(MenuProduccion(p, l)) if presente(p, l) else p.decir(
                       tr("Debes estar en este edificio propio para trabajar o recoger existencias."), True),
                   ayuda=tr("Presenta una muestra, paga un anexo y fabrica productos con material y tiempo reales. Los planos se comparten entre épocas; las existencias permanecen en su edificio."))
            for l in p.lugares.values() if A.propio(p, l) and l.mapa == p.mundo.id]


def opciones(si_no):
    return [si_no("produccion_temporal", tr("Producción e introducción de objetos entre épocas"),
        tr("Permite consumir muestras en un edificio propio para estudiar sus planos, con precio y tiempo. El anexo produce bienes con material finito y el banco nativo fabrica armas. Los planos se comparten entre épocas; las existencias deben recogerse físicamente."))]
