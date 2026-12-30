"""Casas de trabajo, módulo de deudores y cooperativas de los recintos penitenciarios."""
from . import ciclo_vida as C, estado_redes as ER, estres_personas as EP, justicia as J, saneamiento
from . import deudas_civiles as DC, identidad_prision as IP
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def _paga():
    return max(1, J.AJ.entero("taller_paga"))


def _horas():
    return max(1, J.AJ.entero("taller_horas"))


def _titulo():
    return tr("Casa de trabajo y prisión de deudores")


def _ayuda():
    return tr("La casa de trabajo ofrece cama, comida y un jornal. El ingreso por deudas es voluntario y solo sirve para liquidar estudios, facturas atrasadas y embargos.")


def _resumen(p):
    return tr("Deuda pendiente, {saldo}").format(saldo=euros(DC.saldo(p)))


def recibo(p, n):
    if not n:
        return _resumen(p) + "."
    return tr("Pagas {importe}. {saldo}.").format(importe=euros(n), saldo=_resumen(p))


def _presente(p, j):
    return (p.app.partida is p and p.j is j and not p.transicion and saneamiento.activo(p)
            and C.adulto(p) and p in p.app.pila)


def _ingresable(p):
    return (J.activo(p) and ER.era(p) >= 2000 and not p.jus_preso() and not p.jus_causa()
            and not p.jus().get("fugado") and not p.j.estrellas and p.j.puntos_busqueda <= 0
            and p.lug(J.PRISION) is not None and DC.saldo(p) > 0)


def _libre(p):
    return (not p.jus_preso() and not p.trabajo and not p.vuelo_trabajo and not p.mision
            and not p.j.veh and p.mundo.tipo not in ("mar", "recinto") and not getattr(p, "_combate_interior", None))


def _racion(p):
    alivio = EP.preparar_alivio(p)
    p.ha_comido(60.)
    p.ha_bebido(60.)
    p.cambiar_animo(J.AJ("comedor_animo"))
    EP.aliviar_actividad(p, alivio)
    p.son("comedor_carcel", cat="interfaz")


def _casa(p, estado, anio, vigente, *, por_turnos=False):
    """Una plaza por jornada. En un mapa de época no avanza el reloj de la calle."""
    def turno(cama):
        if not vigente() or p.app.pila[-1] is not m or estado.get("dia") == p.dia:
            return
        estado["dia"] = p.dia
        _racion(p)
        if cama:
            p.j.sueno = max(0., p.j.sueno - 70.)
            txt = tr("Una cena caliente y una cama en el dormitorio común. Recuperas fuerzas.")
        else:
            p.son("taller_carcel", cat="interfaz")
            sobrante = DC.abonar(p, _paga())
            if sobrante:
                p.dar_dinero(sobrante)
            txt = tr("Recibes comida y un jornal de {paga}. {abono} Te quedan {resto} del jornal.").format(
                paga=euros(_paga()), abono=recibo(p, _paga() - sobrante), resto=euros(sobrante))
        if not por_turnos:
            p.pasar_horas(2 * _horas() if cama else _horas())
        if m in p.app.pila:
            m.refrescar(False)
        p.decir(txt, True)

    def filas():
        if estado.get("dia") == p.dia:
            return [Opcion(tr("Ya usaste tu plaza. Vuelve mañana."))]
        labor = tr("Deshacer cabos para obtener estopa") if anio < 1950 else tr("Preparar paquetes en el centro de empleo")
        return [Opcion(tr("{labor}, con comida y jornal de {paga}").format(labor=labor, paga=euros(_paga())),
                       lambda: turno(False), ayuda=tr("Un turno al día. El jornal salda primero tus deudas y te quedas con el resto.")),
                Opcion(tr("Pedir cena y cama en vez de trabajar"), lambda: turno(True),
                       ayuda=tr("Plaza de alojamiento gratuita. Al elegirla renuncias al jornal de hoy."))]

    titulo = tr("Casa de trabajo") if anio < 1950 else tr("Casa de trabajo, centro de acogida y empleo")
    m = Menu(p.app, lambda: titulo + ". " + _resumen(p), filas)
    p.app.abrir(m)


def opcion(p):
    j, mundo = p.j, p.mundo

    def abrir():
        if not _presente(p, j) or p.mundo is not mundo or not _libre(p):
            return p.decir(tr("Debes estar a pie en tierra, sin misión ni trabajo en curso."), True)
        origen = p.app.pila[-1]

        def vigente():
            return (_presente(p, j) and p.mundo is mundo and _libre(p)
                    and origen in p.app.pila and m in p.app.pila)

        def plaza():
            if vigente() and p.app.pila[-1] is m:
                _casa(p, ER.cuenta(p).setdefault("casa_trabajo", {}), ER.era(p), vigente)

        def solicitar():
            if not vigente() or p.app.pila[-1] is not m or not _ingresable(p):
                return p.decir(tr("Necesitas deuda, el juicio y la cárcel activados y estar en el presente sin búsqueda, causa pendiente ni fuga."), True)

            def aceptar():
                if (vigente() and p.app.pila[-1] is confirmar and _ingresable(p)
                        and saneamiento._calle(p) and _presente(p, j) and _ingresable(p) and _libre(p)):
                    p.jus_ingresar(7, deudores=True)

            confirmar = Menu(p.app, tr("¿Ingresar en Monteferro para pagar tus deudas?"), [
                Opcion(tr("No, seguir en libertad"), lambda: p.app.cerrar(confirmar)),
                Opcion(tr("Sí, ingresar voluntariamente"), aceptar, ayuda=condiciones())])
            p.app.abrir(confirmar)

        m = Menu(p.app, lambda: _titulo() + ". " + _resumen(p), [
            Opcion(tr("Solicitar plaza en la casa de trabajo"), plaza, ayuda=_ayuda()),
            Opcion(tr("Solicitar ingreso en la prisión de deudores"), solicitar, ayuda=condiciones())])
        p.app.abrir(m)

    return Opcion(_titulo(), abrir, ayuda=_ayuda())


def condiciones():
    return tr("Ingresas hasta siete días. Al saldar la deuda sales antes. El saldo pendiente al salir se conserva. No genera antecedentes ni acorta una condena penal.")


def _cooperativa(p, d):
    caja = d.setdefault("cooperativa", {})
    if caja.get("dia") != p.dia:
        caja.update(dia=p.dia, raciones=3, pan=2, fruta=2)
    return caja


def _mercado():
    return tr("Mercado, restaurante y ocio de la prisión")


def _ayuda_mercado():
    return tr("El mercado se repone a diario y los turnos de cocina y reparto añaden existencias. En Monteferro pagas con el peculio. En los viajes usas efectivo.")


def opciones_modulo(p, preso, vigente):
    if not preso or not ER.disponible(p):
        return []
    j = p.j

    def permitido():
        return vigente() and _presente(p, j) and IP.actividad(p) is preso

    def abrir():
        if not permitido():
            return
        if p.jus_aislado():
            return p.decir(tr("El mercado está cerrado para ti mientras dure el aislamiento."), True)
        _abrir_mercado(p, p.jus(), lambda: permitido() and not p.jus_aislado(), preso=preso)

    return [Opcion(_mercado(), abrir, ayuda=_ayuda_mercado())]


def opciones_epoca(p, ficha, d, vigente, dar_alta):
    """En el primer puesto el guardia abre la cooperativa y la oficina de deudas."""
    if not ER.disponible(p):
        return []
    j = p.j
    clave = str(ficha["id"])
    numero = clave.replace("ac", "-", 1)
    anio = int(numero) if numero.removeprefix("-").isdecimal() else 2100

    def permitido():
        return vigente() and _presente(p, j)

    def abrir():
        if permitido():
            _abrir_mercado(p, d, permitido, anio=anio, dar_alta=dar_alta)

    def casa():
        if permitido():
            _casa(p, d.setdefault("casa_trabajo", {}), anio, permitido, por_turnos=True)

    filas = [Opcion(_mercado(), abrir, ayuda=_ayuda_mercado())]
    if 1400 <= anio < 1950 and not d.get("turnos") and not d.get("fuga"):
        filas.append(Opcion(tr("Casa de trabajo"), casa, ayuda=_ayuda()))
    if anio < -5000:
        return []
    return filas


def _abrir_mercado(p, estado, vigente, *, preso=None, anio=2026, dar_alta=None):
    visita = preso is None
    app = p.app
    origen = app.pila[-1]

    def disponible():
        return max(0, int(p.j.dinero if visita else preso.get("peculio", 0)))

    def vigencia():
        return vigente() and origen in app.pila and app.pila[-1] is m

    def cobrar(n):
        if not vigencia():
            return False
        if disponible() < n:
            p.app.son("error")
            p.decir(tr("Saldo insuficiente. Puedes trabajar en la cooperativa."), True)
            return False
        if visita:
            p.j.dinero -= n
        else:
            preso["peculio"] -= n
        return True

    def terminar(txt, horas=0):
        if not visita:
            if horas:
                p.pasar_horas(horas)
            if preso is not IP.actividad(p) or p.jus_revisar():
                return
        elif estado.get("deudores") and not DC.saldo(p):
            return dar_alta(m)
        if vigencia():
            m.refrescar(False)
            p.decir(txt, True)

    def comprar(k, prod, precio):
        if not vigencia() or _cooperativa(p, estado)[k] <= 0:
            return
        if p.encima_cabe(1) < 1:
            return p.decir(tr("No te queda espacio en la bolsa."), True)
        if not cobrar(precio):
            return
        _cooperativa(p, estado)[k] -= 1
        p._meter(p.j.encima, p._lote_de(prod, 1))
        p.son("caja", cat="interfaz")
        terminar(tr("Guardas {nombre} en la bolsa. Quedan {saldo}.").format(nombre=prod["nombre"], saldo=euros(disponible())))

    def cenar(precio):
        if not vigencia() or _cooperativa(p, estado)["raciones"] <= 0 or not cobrar(precio):
            return
        _cooperativa(p, estado)["raciones"] -= 1
        _racion(p)
        terminar(tr("Te sirven un guiso con pan, fruta y agua."), J.AJ("comedor_horas"))

    def disfrutar(k, precio):
        if not vigencia() or _cooperativa(p, estado).get(k) == p.dia or not cobrar(precio):
            return
        _cooperativa(p, estado)[k] = p.dia
        recibo = EP.preparar_alivio(p)
        p.cambiar_animo(J.AJ("comedor_animo"))
        EP.aliviar_actividad(p, recibo)
        p.son("patio_carcel", cat="interfaz")
        if k == "teatro":
            texto = tr("Se alza el telón. La compañía del patio representa una comedia de enredos.")
        elif k == "cine":
            texto = tr("Apagan las luces y empieza el pase de cine. El desenlace arranca una ovación.")
        else:
            texto = tr("Compartes una partida de dados con el resto del módulo.")
            if not visita and preso.get("celda"):
                p.jus_sumar_confianza(preso["celda"], 1)
        terminar(texto, 1)

    def abonar(efectivo=False):
        if not vigencia():
            return
        n = min(max(0, int(p.j.dinero)) if efectivo else disponible(), DC.saldo(p))
        if not n:
            return p.decir(tr("No hay saldo para pagar deudas."), True)
        if efectivo:
            p.j.dinero -= n
        elif not cobrar(n):
            return
        DC.abonar(p, n)
        p.son("caja", cat="interfaz")
        terminar(recibo(p, n))

    def turno(reparto):
        if not vigencia():
            return
        c = _cooperativa(p, estado)
        if c.get("turno") == p.dia:
            return
        if visita and not (estado.get("turnos") or estado.get("deudores")):
            return
        c["turno"] = p.dia
        if reparto:
            c["pan"] += 3
            c["fruta"] += 3
            txt = tr("Repones los puestos del mercado.")
        else:
            c["raciones"] += 6
            txt = tr("Preparas seis raciones para el restaurante.")
        neto = DC.abonar(p, _paga()) if (preso or estado).get("deudores") else _paga()
        if visita:
            if neto:
                p.dar_dinero(neto)
        else:
            preso["peculio"] = disponible() + neto
        p.son("taller_carcel", cat="interfaz")
        terminar(tr("{texto} Jornal de {paga}. {abono}").format(texto=txt, paga=euros(_paga()),
                 abono=recibo(p, _paga() - neto)), _horas())

    def ingresar():
        if (vigencia() and visita and not estado.get("turnos") and not estado.get("fuga")
                and not estado.get("deudores") and DC.saldo(p)):
            estado["deudores"] = True
            terminar(tr("Entras en el módulo de deudores. Puedes trabajar o pagar con tu efectivo."))

    def titulo():
        saldo = tr("Efectivo, {importe}") if visita else tr("Peculio, {importe}")
        return ". ".join([_mercado(), saldo.format(importe=euros(disponible())), _resumen(p)])

    def filas():
        c = _cooperativa(p, estado)
        ops = []
        if visita and 0 < anio < 1950 and not estado.get("turnos") and not estado.get("fuga"):
            if estado.get("deudores"):
                ops.append(Opcion(tr("Salir del módulo de deudores"), lambda: dar_alta(m) if vigencia() else None,
                                  ayuda=tr("Al salir conservas la deuda pendiente. La condena local va por separado.")))
            elif DC.saldo(p):
                ops.append(Opcion(tr("Ingresar voluntariamente en el módulo de deudores"), ingresar,
                                  ayuda=tr("Trabaja para saldar tu deuda. El pago te deja libre. Puedes renunciar sin cancelar lo pendiente.")))
        if DC.saldo(p):
            ops.append(Opcion(tr("Pagar deuda con el saldo disponible"), abonar,
                              ayuda=tr("Se descuenta como máximo lo que debes. No reduce una condena penal.")))
            if not visita:
                ops.append(Opcion(tr("Pagar deuda con efectivo personal, {saldo}").format(saldo=euros(max(0, int(p.j.dinero)))),
                                  lambda: abonar(True), ayuda=tr("Se descuenta como máximo lo que debes. No reduce una condena penal.")))
        if not visita or estado.get("turnos") or estado.get("deudores"):
            if c.get("turno") == p.dia:
                ops.append(Opcion(tr("Turno de cooperativa completado hoy"), ayuda=_ayuda_mercado()))
            else:
                for reparto, nombre in ((False, tr("Cocinar en el restaurante")), (True, tr("Reponer el mercado"))):
                    ops.append(Opcion(tr("{labor}, jornal de {paga}").format(labor=nombre, paga=euros(_paga())),
                                      lambda r=reparto: turno(r),
                                      ayuda=tr("Un turno diario. En el módulo de deudores el jornal se destina primero al pago de la deuda.")))
        for k, prod_id in (("pan", "pan"), ("fruta", "manzanas")):
            prod = p.producto(prod_id)
            if not prod or not c[k]:
                continue
            precio = max(1, int(prod["precio"]))
            ops.append(Opcion(tr("Puesto de {nombre}, {n} en venta. {precio}").format(
                nombre=prod["nombre"], n=c[k], precio=euros(precio)),
                lambda k=k, prod=prod, precio=precio: comprar(k, prod, precio), ayuda=_ayuda_mercado()))
        comida = max(1, _paga() // 3)
        if c["raciones"]:
            ops.append(Opcion(tr("Restaurante. Menú del día, {n} raciones. {precio}").format(n=c["raciones"], precio=euros(comida)),
                              lambda: cenar(comida), ayuda=tr("Come y bebe aquí a cualquier hora.")))
        espectaculos = [("dados", tr("Sala de juegos"), 0), ("teatro", tr("Teatro del patio"), max(1, comida // 2))]
        if anio >= 1900:
            espectaculos.append(("cine", tr("Sala de cine"), comida))
        for k, nombre, importe in espectaculos:
            if c.get(k) != p.dia:
                ops.append(Opcion(tr("{sala}, entrada de {precio}").format(sala=nombre, precio=euros(importe)),
                                  lambda k=k, n=importe: disfrutar(k, n),
                                  ayuda=tr("Una sesión por sala y día para mejorar tu ánimo y aliviar el estrés.")))
        return ops

    m = Menu(app, titulo, filas)
    app.abrir(m)
