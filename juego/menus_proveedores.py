"""Contratos domésticos, compras y cobertura municipal desde la guía y el presupuesto."""
from . import proveedores as P, hacienda_local as HL, estado_redes as ER
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def velocidad(v):
    if v is None:
        return tr("Velocidad ilimitada")
    if v == 8000000000:
        return tr("1 TB por segundo, 8 terabits por segundo")
    if v >= 1000000000:
        return tr("{n} terabits por segundo").format(n=v // 1000000000)
    if v >= 1000000:
        return tr("{n} gigabits por segundo").format(n=v // 1000000)
    if v >= 1000:
        return tr("{n} megabits por segundo").format(n=v // 1000)
    return tr("{n} kilobits por segundo").format(n=v)


def fuentes():
    return dict(impuestos=tr("Impuestos municipales"), donativos=tr("Donativos municipales"),
                dinero=tr("Mi efectivo"), banco=tr("Mi cuenta bancaria"))


def opcion(p):
    return Opcion(tr("Compañías y tarifas locales"), lambda: abrir(p),
                  ayuda=tr("Compara proveedores. Como alcalde puedes comprar compañías, fusionarlas y financiar el servicio universal."))


def abrir(p):
    app, mundo, j = p.app, p.mundo, p.j
    cuenta = P.cuenta(p)

    def vigente():
        return (app.partida is p and p.mundo is mundo and p.j is j and P.activo(p)
                and not p.transicion and not p.jus_preso() and not getattr(p, "_combate_interior", None)
                and P.cuenta(p) is cuenta)

    def mostrar(titulo, filas):
        if vigente():
            app.abrir(Menu(app, titulo, lambda: filas() if vigente() else []))

    def accion(fn, mensaje):
        def ejecutar():
            if not vigente():
                return
            ok = fn()
            if isinstance(app.pila[-1], Menu):
                app.pila[-1].refrescar(False)
            p.decir(mensaje if ok else tr("Operación pendiente. Revisa el saldo, la red, el cargo y las condiciones."), True)
        return ejecutar

    def cancelar(k):
        P.cancelar(p, k)
        return True

    def sector(k):
        if k not in P.sectores(p):
            return []
        red = P.disponible(p, k)
        filas = [Opcion(tr("Red en servicio") if red else tr("Red interrumpida"))]
        if k == "datos":
            filas.append(Opcion(tr("Módem de 300 bits por segundo. Enlace entre ordenadores anterior a la web.")))
        c = P.contrato(p, k)
        gratis = P.gratuito(p, k)
        if gratis:
            filas.append(Opcion(tr("El ayuntamiento cubre el servicio de hoy.")))
        if c:
            texto = tr("Cancelar {marca}, quedan {n} días").format(marca=c["marca"], n=c["fin"] - p.dia)
            filas.append(Opcion(texto, accion(lambda: cancelar(k), tr("Contrato cancelado.")),
                                ayuda=tr("La baja es inmediata. No se devuelve el plazo ya pagado.")))
            if P.averia(p, k):
                filas.append(Opcion(tr("Solicitar reparación incluida"), accion(lambda: P.asistencia(p, k), tr("Reparación terminada.")),
                                    ayuda=tr("Una visita por contrato y período de pago. La cuadrilla repara el suministro para todo el barrio.")))
        opciones = P.ofertas(p, k)
        for marca in P.MARCAS:
            nombre = marca
            fusion = P.fusionada(p, k, marca)
            if fusion:
                nombre = tr("Mi grupo, {marca}").format(marca=marca)
            n = sum(1 for x in cuenta.get("clientes", {}).values() if k in x
                    and x[k]["marca"] == marca and x[k]["fin"] > p.dia)
            filas.append(Opcion(tr("{marca}. Contratos vecinales, {n}. Ventas, {ventas}.").format(
                marca=nombre, n=n, ventas=euros(cuenta.get("ventas", {}).get(k + "/" + marca, 0)))))
            if P.gobierno(p) and not fusion:
                if not P.propia(p, k, marca):
                    texto = tr("Comprar {marca} por {precio}").format(marca=marca, precio=euros(P.precio(p, k, marca)))
                    filas.append(Opcion(texto, accion(lambda m=marca: P.adquirir(p, k, m), tr("Compañía adquirida.")),
                                        ayuda=tr("Pago en efectivo. Conservas la empresa y cobras la mitad de sus futuras ventas vecinales.")))
                else:
                    texto = tr("Fusionar {marca} con mi grupo").format(marca=marca)
                    filas.append(Opcion(texto, accion(lambda m=marca: P.integrar(p, k, m), tr("Fusión completada.")),
                                        ayuda=tr("La marca conserva sus clientes. Tu margen sube al 75 por ciento y baja el coste del servicio gratuito.")))
            if not red or gratis:
                continue
            for (m, v), coste in opciones.items():
                if m != marca or c and (c["marca"], c["kbps"]) == (m, v):
                    continue
                plan = marca + (", " + velocidad(v) if v else "")
                precio = 0 if p.truco("servicios_personales_gratis") else coste
                texto = tr("Contratar {plan}, {precio} cada 30 días").format(plan=plan, precio=euros(precio))
                filas.append(Opcion(texto, accion(lambda m=m, v=v: P.contratar(p, k, m, v), tr("Contrato en vigor.")),
                                    ayuda=tr("Pago en efectivo. Sustituye tu contrato sin reembolso. Horizonte da respaldo en cortes de luz, agua y comunicaciones.")))
        return filas

    def fijar():
        filas = []
        for anio, v, _ in P.TARIFAS:
            if anio <= ER.era(p):
                filas.append(Opcion(velocidad(v), accion(lambda v=v: P.fijar_velocidad(p, v), tr("Tarifa municipal elegida."))))
        if not p.trucos_motivo():
            filas.append(Opcion(tr("Truco de velocidad ilimitada para todos"),
                                accion(lambda: P.fijar_velocidad(p, -1), tr("Tarifa municipal elegida."))))
        return filas

    def suspender():
        if not P.gobierno(p):
            return False
        cuenta.pop("fuente", None)
        return True

    def financiar():
        mid = P.gobierno(p)
        if not mid:
            return []
        personas, entidades = P._poblacion(p)
        filas = [Opcion(tr("Cobertura diaria para {p} personas y {e} entidades. Coste, {n}.").format(
            p=personas, e=entidades, n=euros(P.presupuesto(p))))]
        if "internet" in P.sectores(p):
            filas.append(Opcion(tr("Velocidad por persona y organización. {v}").format(v=velocidad(P.tarifa_publica(p))),
                                lambda: mostrar(tr("Internet municipal"), fijar),
                                ayuda=tr("Elige la velocidad antes de financiar el día. Para cambiarla, suspende la renovación y espera a mañana.")))
        if cuenta.get("fuente"):
            texto = tr("Suspender la renovación. Pagan los fondos de {fuente}").format(fuente=fuentes()[cuenta["fuente"]])
            filas.append(Opcion(texto, accion(suspender, tr("Se mantiene la cobertura pagada hasta mañana."))))
        for k, nombre in fuentes().items():
            if k in ("impuestos", "donativos") and HL.voluntaria(p, mid) != (k == "donativos"):
                continue
            filas.append(Opcion(tr("Dar servicios gratuitos con {nombre}").format(nombre=nombre),
                                accion(lambda k=k: P.financiar(p, k), tr("Servicios financiados. La población agradece tu ayuda.")),
                                ayuda=tr("Pago diario. Si ya pagaste hoy, solo cambia el próximo cobro. Elige impuestos o donativos en Hacienda municipal.")))
        return filas

    def filas():
        lista = [Opcion(tr("Afecto vecinal, {a}. Confianza, {c}.").format(a=cuenta.get("afecto", 0), c=cuenta.get("confianza", 0)))]
        if "internet" in P.sectores(p):
            lista.append(Opcion(tr("Tu conexión. {v}").format(v=velocidad(P.kbps(p))),
                                ayuda=tr("La conexión básica es de 20 kilobits por segundo. Sin fibra hay un límite de 500. Los cortes afectan a la red.")))
        if P.gobierno(p):
            lista.append(Opcion(tr("Servicios gratuitos para todos"), lambda: mostrar(tr("Cobertura municipal"), financiar),
                                ayuda=tr("Incluye viviendas, profesionales, empresas e instituciones de esta localidad.")))
        if cuenta.get("beneficios"):
            lista.append(Opcion(tr("Ingresar {n} de beneficios en el banco").format(n=euros(cuenta["beneficios"])),
                                accion(lambda: P.cobrar_beneficios(p), tr("Beneficios ingresados."))))
        for k, s in P.sectores(p).items():
            nombre = tr(s["nombre"])
            lista.append(Opcion(nombre, lambda k=k, nombre=nombre: mostrar(nombre, lambda: sector(k)),
                                ayuda=tr("Compara las dos empresas, consulta los contratos o cambia de tarifa.")))
        return lista

    mostrar(tr("Compañías y tarifas locales"), filas)
