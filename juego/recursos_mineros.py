"""Canteras, minas, plataformas y refinerías de cada localidad y época."""
from . import redes_urbanas as R, reservas_locales as RL, saneamiento, espiritu_estado
from . import conservacion_urbana as CU, equipos_mineros as EM
from .almacen_industrial import existencias
from .i18n import tr
from .menus import Menu, Opcion
from .formato import euros


SITIOS = {
    "cantera": tr("Cantera"),
    "pozo_mina": tr("Mina de carbón, metales y gemas"),
    "plataforma": tr("Embarcadero de la plataforma de petróleo y gas"),
    "refineria": tr("Refinería de combustible"),
}
REFINO = "combustible"


def _trabajos(p, anio=None):
    cat = RL.catalogo(p, anio)
    if "crudo" in cat:
        cat[REFINO] = dict(id=REFINO, sitio="refineria", nombre=tr("Combustible refinado"), tanda=3, precio=18)
    return cat


def _necesidades(p):
    return [d["nombre"] for d in RL.catalogo(p).values() if d["demanda"] and not RL.queda(p, d)]


def _motin(p):
    return RL.estado(p).get("motin") == p.dia and bool(_necesidades(p))


def _averias(p):
    return [d["nombre"] for d in RL.catalogo(p).values() if d["demanda"] and not RL.operativa(p, d)]


def _crisis(p):
    agotados = _necesidades(p)
    if not agotados:
        parados = _averias(p)
        if parados:
            return tr("Extracción detenida por avería. {lista}.").format(lista=", ".join(parados))
        return tr("Hay suministro para la población.")
    if _motin(p):
        return tr("Disturbios por la escasez de {lista}. La extracción y el refino se suspenden hoy.").format(lista=", ".join(agotados))
    return tr("Compras de pánico. Sin reservas de {lista}. Puedes ceder parte de tus existencias.").format(lista=", ".join(agotados))


def _avisar(p):
    e = RL.estado(p)
    faltas = _necesidades(p)
    if not faltas:
        e.pop("inicio", None)
        e.pop("motin", None)
    elif (p.dia - e.setdefault("inicio", p.dia)) % 3 == 1:
        e["motin"] = p.dia
    mensaje = _crisis(p)
    previo = e.get("aviso")
    urgente = faltas or _averias(p)
    if (previo or urgente) and mensaje != previo:
        p.po_noticia(mensaje)
        p.pe_apuntar("asunto_municipal", texto=mensaje, que="reservas")
        e["aviso"] = mensaje if urgente else ""


def _disponible(p, d, anio=None):
    if not RL.operativa(p, d, anio):
        return tr("Avería. Repara los equipos antes del siguiente turno.")
    if anio is None and _motin(p):
        return tr("Disturbios. Hoy no hay turno.")
    if d["id"] == REFINO:
        if existencias(p, anio).get("crudo", 0) < 2:
            return tr("La refinería necesita dos unidades de petróleo.")
        if anio is None and not R.suministro(p, "luz"):
            return tr("No hay electricidad.")
    elif not RL.queda(p, d, anio):
        return tr("El yacimiento está agotado.")
    return ""


def _turno(p, d, anio=None):
    almacen = existencias(p, anio)
    k = d["id"]
    if k == REFINO:
        almacen["crudo"] -= 2
        n = d["tanda"]
    else:
        n = RL.extraer(p, d, d["tanda"], anio)
    almacen[k] = almacen.get(k, 0) + n
    if n:
        for clave in EM.claves(d):
            CU.desgaste(p, clave, CU.regla(p, "desgaste_turno", 2), "uso", anio)
    return n


def _sueldo(d):
    return max(1, d["precio"] * d["tanda"] // 3)


def dia(p):
    """La plantilla trabaja una vez por día local. Si no hay dinero de mano no genera deuda."""
    if not R.disponible(p):
        return
    e = RL.estado(p)
    if e.get("dia") == p.dia:
        return
    e["dia"] = p.dia
    trabajos = _trabajos(p)
    for d in trabajos.values():
        if d.get("demanda"):
            RL.extraer(p, d, d["demanda"])
    _avisar(p)
    for k, d in trabajos.items():
        if k not in e.get("empleo", ()):
            continue
        paga = _sueldo(d)
        bloqueo = _disponible(p, d)
        if not bloqueo and (p.j.dinero < paga or not p.pagar(paga)):
            bloqueo = tr("Falta efectivo para el salario.")
        if not bloqueo:
            bloqueo = tr("Turno terminado. Unidades, {n}.").format(n=_turno(p, d))
        e.setdefault("partes", {})[k] = bloqueo
    _avisar(p)


def _puede(p, anio):
    return (saneamiento.activo(p) and not p.transicion and not p.jus_preso()
            and not getattr(p, "_combate_interior", None) and (anio is not None or p.mundo.tipo != "recinto"))


def trabajar(p, d, anio=None):
    if not _puede(p, anio) or d != _trabajos(p, anio).get(d["id"]):
        return ""
    if anio is None and not R.alcance(p, d["sitio"]):
        return tr("Acércate al punto indicado.")
    falta = _disponible(p, d, anio)
    if falta:
        return falta
    e = RL.estado(p, anio)
    if anio is not None:
        turnos = e.setdefault("turnos", {})
        if turnos.get(d["id"]) == p.dia:
            return tr("Ya has hecho este turno hoy.")
        turnos[d["id"]] = p.dia
    n = _turno(p, d, anio)
    p.son("taller_golpe", cat="interfaz")
    if anio is None:
        _avisar(p)
        p.pasar_horas(1)
    return tr("El almacén recibe {n} unidades de {nombre}.").format(n=n, nombre=d["nombre"])


def _contratar(p, d, estaba):
    k = d["id"]
    e = RL.estado(p)
    contratos = e.setdefault("empleo", [])
    if estaba != (k in contratos):
        return ""
    if estaba:
        contratos.remove(k)
        e.get("partes", {}).pop(k, None)
        return tr("Contrato cancelado.")
    contratos.append(k)
    return tr("Contrato firmado. La cuadrilla empezará mañana.")


def _entregar(p, d, n, donar, anio):
    almacen, k = existencias(p, anio), d["id"]
    if n < 1 or almacen.get(k, 0) < n:
        return tr("Existencias insuficientes.")
    if donar:
        if not d.get("demanda") or anio is not None or RL.queda(p, d) > 0:
            return ""
        RL.estado(p).setdefault("reservas", {})[k] = n
        almacen[k] -= n
        _avisar(p)
        return tr("El suministro local recibe {n} unidades.").format(n=n)
    almacen[k] -= n
    p.dar_dinero(n * d["precio"])
    return tr("Venta al por mayor. Cobras {importe}.").format(importe=euros(n * d["precio"]))


def _fila(p, d, anio):
    k = d["id"]
    estado = tr("En almacén, {n}").format(n=existencias(p, anio).get(k, 0))
    if k != REFINO:
        estado += ". " + tr("Reserva, {n}").format(n=RL.queda(p, d, anio))
    if not RL.operativa(p, d, anio):
        estado = tr("Fuera de servicio. {nombre}").format(nombre=estado)
    return d["nombre"] + ". " + estado


def _mantener(p, d, anio, clave, accion, importe=0):
    if (not _puede(p, anio) or not CU.mantenimiento(p) or clave not in EM.claves(d)
            or d != _trabajos(p, anio).get(d["id"])):
        return ""
    propios = CU.datos(p, anio).setdefault("equipos_propios", {})
    if accion == "comprar":
        if clave in propios or importe != CU.regla(p, "precio_equipo", 3000):
            return ""
        if p.j.dinero < importe:
            return tr("Necesitas el importe completo en efectivo.")
        p.j.dinero -= importe
        propios[clave] = False
        p.son("caja", cat="interfaz")
        return tr("Equipo adquirido. El yacimiento sigue siendo público.")
    if accion == "blindar":
        if clave not in propios or p.trucos_motivo():
            return ""
        propios[clave] = not propios[clave]
        if not propios[clave]:
            return tr("Protección desactivada.")
        p.trucos_usar()
        CU.reparar(p, clave, anio)
        p.son("truco_activar", cat="interfaz")
        return tr("Equipo reparado y protegido contra averías.")
    if accion != "reparar":
        return ""
    if importe:
        coste = (100 - CU.salud(p, clave, anio)) * CU.regla(p, "tarifa", 2)
        if coste != importe:
            return tr("Ha cambiado el estado de las obras. Revisa el presupuesto.")
        if not p.pagar_sin_fiar(coste):
            return ""
    elif anio is not None or not R.alcance(p, d["sitio"]) or CU.salud(p, clave) >= 100:
        return ""
    CU.reparar(p, clave, anio)
    p.son("taller_golpe", cat="interfaz")
    if not importe:
        p.pasar_horas(.5)
    return tr("Reparación terminada. {nombre}.").format(nombre=EM.instalaciones(p, anio)[clave][0])


def _equipos(p, d, anio, hacer):
    if not CU.mantenimiento(p):
        return
    propios = CU.datos(p, anio).get("equipos_propios", {})
    equipos = EM.instalaciones(p, anio)
    for clave in EM.claves(d):
        nombre = equipos[clave][0]
        salud = CU.salud(p, clave, anio)
        ayuda = tr("Cada turno desgasta el equipo. Con estado cero no hay extracción ni salario. La plataforma sirve al petróleo y al gas.")
        yield Opcion(tr("{nombre}, estado {n} %").format(nombre=nombre, n=salud), ayuda=ayuda)
        if salud < 100:
            if anio is None and R.alcance(p, d["sitio"]):
                yield Opcion(tr("Reparar en persona. {nombre}").format(nombre=nombre), hacer(_mantener, anio, clave, "reparar"),
                             ayuda=tr("Necesitas media hora. No pagas nada."))
            coste = (100 - salud) * CU.regla(p, "tarifa", 2)
            yield Opcion(tr("Reparar {nombre} por {precio}").format(nombre=nombre, precio=euros(coste)),
                         hacer(_mantener, anio, clave, "reparar", coste), ayuda=tr("La cuadrilla repara el equipo de inmediato."))
        if clave not in propios:
            precio = CU.regla(p, "precio_equipo", 3000)
            yield Opcion(tr("Comprar {nombre} por {precio}").format(nombre=nombre, precio=euros(precio)),
                         hacer(_mantener, anio, clave, "comprar", precio),
                         ayuda=tr("Pagas en efectivo por este equipo. Puedes protegerlo con trucos sin comprar el mapa."))
        elif p.trucos_motivo():
            yield Opcion(tr("{nombre}, en propiedad").format(nombre=nombre), ayuda=tr("Activa los trucos para usar las protecciones."))
        else:
            texto = tr("Evitar averías de {nombre}. {valor}").format(nombre=nombre, valor=tr("sí") if propios[clave] else tr("no"))
            yield Opcion(texto, hacer(_mantener, anio, clave, "blindar"),
                         ayuda=tr("Este truco repara y protege solo este equipo mientras se permitan los trucos. Las reservas siguen siendo finitas."))


def _detalle(p, d, anio, activo):
    app, k, sitio = p.app, d["id"], d["sitio"]
    nombre = SITIOS[sitio]
    if anio is None and p.mundo.tipo == "mar":
        nombre = {"plataforma": tr("Plataforma marina de petróleo y gas"), "refineria": tr("Refinería flotante"),
                  "pozo_mina": tr("Mina submarina"), "cantera": tr("Cantera submarina")}[sitio]

    def vigente():
        return activo() and app.pila and app.pila[-1] is m and d == _trabajos(p, anio).get(k)

    def ir():
        if vigente() and saneamiento._calle(p):
            p.fijar_gps(*R.punto(p, sitio), nombre, radio=R.regla(p, "radio", 8))
            p.repetir_gps_suave()

    def hacer(f, *args):
        def accion():
            if not vigente():
                return
            texto = f(p, d, *args)
            if vigente():
                m.refrescar(False)
                if texto:
                    p.decir(texto, True)
        return accion

    def filas():
        ayuda = (tr("Dos unidades de crudo dan tres de combustible. Cada entrega sirve para repostar una vez.")
                 if k == REFINO else tr("Cada turno retira hasta {n} unidades de la reserva local.").format(n=d["tanda"]))
        ops = [Opcion(_fila(p, d, anio), ayuda=ayuda)]
        if anio is None:
            ops.append(Opcion(p.situar(*R.punto(p, sitio), nombre), ir, ayuda=tr("Intro fija el GPS. Abre este menú de nuevo al llegar.")))
        if anio is not None or R.alcance(p, sitio):
            texto = (tr("Trabajar un turno en esta época") if anio is not None else
                     tr("Embarcar y trabajar una hora en la plataforma") if sitio == "plataforma" else tr("Trabajar una hora"))
            ops.append(Opcion(texto, hacer(trabajar, anio), ayuda=ayuda))
        if anio is None:
            e = RL.estado(p)
            estaba = k in e.get("empleo", ())
            texto = tr("Despedir a la cuadrilla") if estaba else tr("Contratar cuadrilla por {salario} al día").format(salario=euros(_sueldo(d)))
            ops.append(Opcion(texto, hacer(_contratar, estaba),
                              ayuda=tr("Un turno por día en esta localidad. Solo se cobra en efectivo y si se puede trabajar.")))
            if estaba and k in e.get("partes", {}):
                ops.append(Opcion(e["partes"][k], ayuda=tr("Último parte de la cuadrilla.")))
        ops.extend(_equipos(p, d, anio, hacer))
        n = existencias(p, anio).get(k, 0)
        if n:
            ops.append(Opcion(tr("Vender el lote por {precio}").format(precio=euros(n * d["precio"])),
                              hacer(_entregar, n, False, anio), ayuda=tr("Retira el lote del almacén industrial.")))
            if anio is None and d.get("demanda") and RL.queda(p, d) == 0:
                ayuda = tr("El combustible vuelve a la red pública. Cuando todos los servicios se recuperan, terminan los disturbios.")
                ops.append(Opcion(tr("Ceder el lote para aliviar la escasez"), hacer(_entregar, n, True, anio), ayuda=ayuda))
        return ops

    m = Menu(app, nombre, filas)
    app.abrir(m)


def opcion(p, anio=None, vigente=None):
    app, j, mundo = p.app, p.j, p.mundo
    titulo = tr("Canteras, minas, petróleo y gas")
    ayuda = tr("Busca un yacimiento, trabaja allí o contrata una cuadrilla. Vende la producción o úsala en las fábricas.")
    if anio is not None:
        titulo = tr("Minería de la época, {anio}").format(anio=anio)
        ayuda = tr("Cada recurso admite un turno al día. El almacén se queda en esta época.")

    def activo():
        return app.partida is p and p.j is j and p.mundo is mundo and (vigente is None or vigente()) and _puede(p, anio)

    def abrir():
        def filas():
            if not activo():
                return []
            opciones = []
            if anio is None:
                opciones.append(Opcion(_crisis(p), ayuda=tr("Las centrales que agotan sus reservas dejan de producir.")))
            for d in _trabajos(p, anio).values():
                opciones.append(Opcion(_fila(p, d, anio), lambda d=d: _detalle(p, d, anio, activo) if activo() else None,
                                       ayuda=SITIOS[d["sitio"]]))
            return opciones
        if activo():
            app.abrir(Menu(app, titulo, filas, intro=ayuda))
    return Opcion(titulo, abrir, ayuda=ayuda)


def opciones_epoca(p, anio, vigente):
    if not R.disponible(p) or espiritu_estado.observador(p) or not RL.catalogo(p, anio):
        return []
    return [opcion(p, anio, vigente)]
