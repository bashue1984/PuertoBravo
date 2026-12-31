"""La guía se lleva en el inventario. Consultarla no consume batería."""
from . import maquinas_limpieza, saneamiento, menus_charla, produccion_alimentos
from . import redes_urbanas as R, hacienda_local as HL
from .i18n import tr
from .menus import Menu, Opcion
from . import recursos_mineros, reservas_locales as RL, ecologia_local, casas_trabajo, industrias, menus_industrias
from . import colecciones_vivas, proveedores, menus_proveedores, almacenamiento, riesgo_exterior
from . import conservacion_urbana as CU
from . import alumbrado, ferias_vivas, menus_conservacion
from . import cartelera_artes
from . import cadena_trofica, oficios_fauna, plagas_interiores, cubos_edificios, reciclaje_local
from .formato import euros


def opciones(p):
    if not R.disponible(p) or not saneamiento.activo(p):
        return []
    return [Opcion(tr("Servicios urbanos, agua y energía"), lambda: abrir(p),
                   ayuda=tr("Consulta los suministros, trabaja en la red, compra máquinas o baja a las alcantarillas. También en el inventario."))]


def abrir(p):
    j, mundo = p.j, p.mundo
    app = p.app

    def vigente():
        return (app.partida is p and p.j is j and p.mundo is mundo and not p.transicion and saneamiento.activo(p)
                and not p.jus_preso() and not getattr(p, "_combate_interior", None))

    def informar(texto):
        if vigente():
            if app.pila and isinstance(app.pila[-1], Menu):
                app.pila[-1].refrescar(False)
            p.decir(texto, True)

    def opcion(nombre, accion, ayuda):
        return Opcion(nombre, lambda: accion() if vigente() else p.decir(
            tr("Vuelve a la calle para usar este servicio."), True), ayuda=ayuda)

    def estado():
        return ". ".join(tr("{tipo}. Red pública {red}. Tu suministro {casa}").format(
            tipo=nombre, red=si(R.red_publica(p, k)), casa=si(R.suministro(p, k))) for k, nombre in R.SERVICIOS.items())

    def si(valor):
        return tr("disponible") if valor else tr("sin servicio")

    def instalar(k):
        informar(R.instalar(p, k))

    def repostar():
        r = R.red(p)
        if RL.infinito(p) or r.get("hasta", 0) > R.fecha(p):
            return informar(tr("Aún tienes combustible."))
        if not RL.repostar(p, 0 if R.construir_gratis(p) else 35):
            return
        r["hasta"] = R.fecha(p) + 7
        informar(tr("Combustible para siete días."))

    def privados():
        r = R.red(p)
        filas = []
        for k, (_, coste, nombre) in R.PROPIOS.items():
            ayuda = tr("Solo para ti en este mapa. Los planos aprendidos sirven en todas las épocas. El satélite necesita electricidad.")
            if k in r.get("equipo", ()):
                if k == "grupo":
                    if RL.infinito(p):
                        filas.append(Opcion(tr("Grupo electrógeno, combustible ilimitado"), ayuda=ayuda))
                        continue
                    dias = max(0, r.get("hasta", 0) - R.fecha(p))
                    texto = tr("Repostar el grupo. Quedan {dias} días. {coste}").format(
                        dias=dias, coste=euros(0 if R.construir_gratis(p) or RL.propio(p) else 35))
                    filas.append(opcion(texto, repostar, tr("Repón el combustible cuando se agote.")))
                else:
                    filas.append(Opcion(tr("{nombre}, en propiedad").format(nombre=nombre), ayuda=ayuda))
                continue
            if R.plan(p, k):
                texto = tr("Instalar {nombre}, {precio}").format(nombre=nombre, precio=euros(0 if R.construir_gratis(p) else coste))
            else:
                texto = tr("Estudiar el diseño de {nombre}, {precio}").format(
                    nombre=nombre, precio=euros(R.regla(p, "investigar", 300)))
            filas.append(opcion(texto, lambda k=k: instalar(k), ayuda))
        return filas

    def gps(k):
        if saneamiento._calle(p):
            p.fijar_gps(*R.punto(p, k), R.sitios(p)[k], radio=R.regla(p, "radio", 8))
            p.repetir_gps_suave()

    def ampliar(k):
        lista = R.red(p).setdefault("ampliadas", [])
        if not R.alcance(p, k) or k in lista:
            return
        if not R.construir_gratis(p):
            mid, coste = HL.mandato(p), R.CENTRALES[k][2]
            if not (HL.aportar(p, mid, coste) if mid else p.pagar(coste)):
                return
        lista.append(k)
        if not R.construir_gratis(p):
            p.pasar_horas(2)
        informar(tr("La central ya tiene el doble de capacidad."))

    def financiar(k, mid):
        if HL.mandato(p) != mid or not R.alcance(p, k) or not R.averiada(p, k):
            return
        if HL.aportar(p, mid, R.regla(p, "paga", 35) * 3):
            CU.reparar(p, k)
            if k in R.averias(p):
                R.averias(p).remove(k)
            R.red(p)["reparados"].append(k)
            informar(tr("La cuadrilla ha reparado la avería con tu aportación."))

    def compuertas():
        r = R.red(p)
        if not R.alcance(p, "presa"):
            return
        if R.averiada(p, "presa"):
            return informar(tr("Primero hay que reparar la presa."))
        r["compuertas"] = not r.get("compuertas")
        p.son("menu_ok", cat="interfaz")
        informar(tr("El río corre libre. Turbinas detenidas.") if r["compuertas"]
                 else tr("Embalse en servicio. Turbinas activas."))

    def navegar(k, destino):
        if not R.alcance(p, k) or p.j.veh or getattr(mundo, "tipo", None) == "recinto":
            return informar(tr("Ve al embarcadero a pie."))
        if R.averiada(p, "presa"):
            return informar(tr("La esclusa está averiada."))
        if not saneamiento._calle(p):
            return
        p.pasar_horas(.25 if R.red(p).get("compuertas") and k == "rio" else .5)
        if vigente() and not p.j.veh:
            p.teletransportar(*R.punto(p, destino))
            p.decir(tr("La barca llega a {lugar}.").format(lugar=R.sitios(p)[destino]), True)

    def comunicar(k):
        if not R.alcance(p, k):
            return
        if k == "cabina" and (R.averiada(p, k) or not R.suministro(p, "telefono")):
            return informar(tr("Teléfono sin línea. Prueba en la posta."))
        if k == "correo":
            p.pasar_horas(1)
        if vigente():
            menus_charla.conocidos(p, via=k)

    def visita(k):
        nombre = R.sitios(p)[k]

        def acciones():
            filas = [opcion(p.situar(*R.punto(p, k), nombre), lambda: gps(k),
                            tr("Intro marca la ruta. Vuelve a este menú al llegar."))]
            if not R.alcance(p, k):
                return filas
            if k in ("rio", "orilla", "presa"):
                for dest in ("rio", "presa", "orilla"):
                    if dest != k:
                        filas.append(opcion(tr("Barca hasta {destino}").format(destino=R.sitios(p)[dest]),
                                            lambda dest=dest: navegar(k, dest), tr("Viaja por el río a pie de embarcadero.")))
            if k in ("cabina", "correo"):
                filas.append(opcion(tr("Llamar a un conocido") if k == "cabina" else tr("Mandar recado a un conocido"),
                                    lambda: comunicar(k), tr("Consulta tus contactos aunque tu móvil no tenga batería.")))
            if k == "presa":
                filas.append(opcion(tr("Cerrar compuertas") if R.red(p).get("compuertas") else tr("Abrir compuertas"),
                                    compuertas, tr("Abiertas, aceleran el descenso y paran la central hidroeléctrica.")))
            if k in R.CENTRALES and k not in R.red(p).get("ampliadas", ()):
                filas.append(opcion(tr("Ampliar central, {precio}").format(precio=euros(
                    0 if R.construir_gratis(p) else R.CENTRALES[k][2])), lambda: ampliar(k),
                    tr("Duplica la capacidad de esta central para toda la localidad.")))
            mid = HL.mandato(p)
            if mid and R.averiada(p, k):
                coste = euros(R.regla(p, "paga", 35) * 3)
                filas.append(opcion(tr("Pagar la reparación de mi bolsillo, {precio}").format(precio=coste),
                                    lambda: financiar(k, mid), tr("Una cuadrilla repara la avería. Ganas apoyo en vez de cobrar el turno.")))
            filas.append(opcion(tr("Reparar la avería") if R.averiada(p, k) else tr("Trabajar en mantenimiento"),
                                lambda: informar(R.mantener(p, k)), tr("Una revisión por punto al día. Reparar una avería paga el triple.")))
            return filas

        app.abrir(Menu(app, nombre, acciones))

    def mapa():
        fallos = {k for k in R.sitios(p) if R.averiada(p, k)}
        filas = []
        for k, nombre in R.sitios(p).items():
            texto = p.situar(*R.punto(p, k), nombre)
            if k in fallos:
                texto = tr("Avería. {texto}").format(texto=texto)
            filas.append((k not in fallos, not R.alcance(p, k), opcion(texto, lambda k=k: visita(k),
                          tr("Intro para marcar el sitio o trabajar al llegar."))))
        return [fila[2] for fila in sorted(filas, key=lambda x: x[:2])]

    titulo = tr("Redes y río")
    propio = tr("Suministro propio")

    def filas():
        potencia = tr("Potencia pública {actual} de {demanda} necesarias").format(
            actual=R.potencia(p), demanda=R.regla(p, "demanda", 45))
        return [*riesgo_exterior.opciones(p),
                opcion(titulo, lambda: app.abrir(Menu(app, titulo, mapa)), tr("Mantenimiento, centrales, embarcaderos y teléfonos públicos.")),
                opcion(propio, lambda: app.abrir(Menu(app, propio, privados)), tr("Monta tu propia red para los cortes.")),
                opcion(tr("Saneamiento, alcantarillas y turnos"), lambda: saneamiento.abrir(p),
                       tr("Recogida de basura, limpieza, jardinería y alcantarillado.")),
                *alumbrado.opcion(p, vigente),
                *([almacenamiento.opcion_centro(p)] if almacenamiento.D.activo(p) else []),
                *([menus_proveedores.opcion(p)] if proveedores.activo(p) else []),
                *([menus_conservacion.opcion(p)] if menus_conservacion.disponible(p) else []),
                recursos_mineros.opcion(p),
                maquinas_limpieza.opcion(p),
                produccion_alimentos.opcion(p),
                menus_industrias.opcion(p),
                ecologia_local.opcion(p),
                *([ferias_vivas.opcion(p)] if p.cfg["ferias_vivas"] and mundo.tipo not in ("mar", "recinto") else []),
                *([colecciones_vivas.opcion(p)] if colecciones_vivas.activo(p) else []),
                casas_trabajo.opcion(p),
                opcion(potencia, lambda: informar(estado()), tr("Intro compara tus suministros con los públicos."))]

    if vigente():
        app.abrir(Menu(app, tr("Servicios urbanos"), filas))
    else:
        p.decir(tr("Vuelve a la calle para usar este servicio."), True)


def dia(p):
    """La jornada de producción pertenece a la localidad y a la época en curso."""
    cartelera_artes.dia(p)
    if not R.disponible(p) or p.mundo.tipo == "recinto":
        return
    CU.dia(p)
    proveedores.dia(p)
    almacenamiento.dia(p)
    ecologia_local.dia(p)
    cadena_trofica.turno(p)
    oficios_fauna.dia(p)
    plagas_interiores.dia(p)
    cubos_edificios.dia(p)
    reciclaje_local.dia(p)
    recursos_mineros.dia(p)
    industrias.comercio_diario(p)
    produccion_alimentos.jornada(p)
