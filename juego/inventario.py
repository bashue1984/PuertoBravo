"""Inventario por categorías: las acciones siguen perteneciendo a sus sistemas nativos."""
from .i18n import tr
from .menus import Menu, Opcion
from . import carreras_epocas, flota_viajera, menus_fauna, festival, flota_guardada
from . import cartelera_artes
from . import materiales_inventario, servicios_urbanos, asamblea_aurora, equipo_especial, traje_sigilo, servicios_calle
from . import menus_cocina, recoleccion_cuerpos
from . import retransmisiones, vehiculos_inventario, vehicle_conversion, dormir_calle
from . import menus_trucos, trucos_robo
from . import menus_joyeria, recursos_infinitos as RI
from . import infancia_pertenencias as P
from .menus_pertenencias_infancia import desviar


def _objetos(p):
    return {o["id"]: o for o in p.datos["objetos"]}


def _cantidad(p, ident, nombre):
    if ident == RI.MATERIAL and RI.materiales(p):
        return tr("Materiales de construcción infinitos")
    if ident == RI.COMPONENTES and RI.piezas(p):
        return nombre + ". " + tr("Piezas de máquinas y tecnología infinitas")
    return tr("{nombre}: {cantidad}").format(nombre=nombre, cantidad=p.j.objetos.get(ident, 0))


def _accion(p, menu, f):
    jugador = p.j
    def hacer():
        m = menu()
        if p.app.partida is not p or p.j is not jugador or not p.app.pila or p.app.pila[-1] is not m or P.bloquear(p):
            return
        f()
        if m in p.app.pila:
            m.refrescar(False)
    return hacer


def salud(p):
    if desviar(p):
        return
    def opciones():
        return [Opcion(lambda: _cantidad(p, "botiquin", tr("Botiquines")), _accion(p, lambda: m, p.usar_botiquin), callado=True,
                       ayuda=tr("Intro usa un botiquín con las mismas reglas que Z: te cura, o ayuda a un aliado herido cercano si tú estás bien. No se gasta si nadie lo necesita.")),
                p.sis.proteccion.opcion_inventario()] + traje_sigilo.opciones(p) + equipo_especial.opciones_proteccion(p) + p.sis.apoyos_movilidad.opciones_inventario()
    m = Menu(p.app, tr("Salud y protección"), opciones)
    p.app.abrir(m)


def comida(p):
    if desviar(p):
        return
    m = Menu(p.app, tr("Comida y bebida"), lambda: menus_cocina.opciones_movil(p) + recoleccion_cuerpos.opcion_comida(p, lambda: m))
    p.app.abrir(m)


def herramientas(p):
    if desviar(p):
        return
    catalogo = _objetos(p)

    def opciones():
        from . import rehabilitacion, movilidad_personal, hiperimpulso, listin_papel
        lista = movilidad_personal.opciones_inventario(p)
        lista.extend(hiperimpulso.opciones_inventario(p))
        if listin_papel.R.disponible(p):
            lista.append(listin_papel.entrada(p))
        acciones = {}
        if p.j.perro:
            def dar_pienso():
                d = p.perro()
                if d is None or d.dist(*p.pos()) > 15:
                    p.app.son("error")
                    p.decir(tr("{perro} no está a tu lado. Llámalo desde «Tu perro», en el móvil, y dale de comer cuando llegue.").format(perro=p.j.perro), True)
                    return
                p.alimentar_perro()
            lista.append(Opcion(lambda: tr('Raciones de pienso para {perro}: {get}').format(perro=p.j.perro, get=p.j.objetos.get('pienso', 0)),
                                _accion(p, lambda: m, dar_pienso), callado=True,
                                ayuda=(catalogo.get("pienso", {}).get("desc") or "") + " " + tr("Pulsa Intro para darle una ración, si está a tu lado.")))
        acciones[rehabilitacion.COMPONENTES] = lambda: rehabilitacion.menu_componentes(p)
        if p.combustible_activo():
            acciones["bidon"] = p.usar_bidon
        v = p.j.veh or p.tu_vehiculo(30)
        if p.averias_activas() or getattr(v, "pinchos", False):
            acciones["rueda"] = p.cambiar_rueda
        nombres = {"bidon": tr("Bidones de gasolina"), "rueda": tr("Ruedas de repuesto"),
                   rehabilitacion.COMPONENTES: tr("Componentes de vehículos"), RI.MATERIAL: tr("Materiales de construcción")}
        ayudas = {"bidon": tr("Con el combustible activado, Intro vierte un bidón en tu vehículo o en el que has dejado cerca. Conserva las condiciones normales para repostar."),
                  rehabilitacion.COMPONENTES: tr("Consulta los componentes recuperados y utilízalos para reparar un vehículo."),
                  "rueda": tr("Con las averías activadas o una rueda pinchada por pinchos, Intro cambia la rueda usando el repuesto. El vehículo debe estar parado y cerca; tarda el tiempo habitual.")}
        excluidos = {"botiquin", "chaleco", "walkman", "televisor_portatil", "mascara_gas", "tapones_oidos", "organos_recolectados", "carne_recolectada", "jetpack", hiperimpulso.OBJETO}
        if p.j.perro:
            excluidos.add("pienso")
        visibles = {ident for ident, n in p.j.objetos.items() if n > 0}
        if RI.materiales(p):
            visibles.add(RI.MATERIAL)
            ayudas[RI.MATERIAL] = RI.ayuda(p, "materiales_infinitos")
        if RI.piezas(p):
            visibles.add(RI.COMPONENTES)
        for ident in sorted(visibles):
            if ident in excluidos:
                continue
            o = catalogo.get(ident, {})
            nombre = o.get("nombre", nombres.get(ident, ident))
            f = acciones.get(ident)
            lista.append(Opcion(lambda ident=ident, nombre=nombre: _cantidad(p, ident, nombre),
                                _accion(p, lambda: m, f) if f else None, callado=bool(f),
                                ayuda=o.get("desc") or ayudas.get(ident) or tr("Objeto que llevas contigo. Se utiliza en su situación habitual; Intro vuelve a leerlo.")))
        if p.j.paracaidas:
            lista.append(Opcion(lambda: tr("Paracaídas: {cantidad}").format(cantidad=p.j.paracaidas),
                                ayuda=tr("During personal-flight free fall, S opens a real parachute and consumes one. Looking at your parachutes in the inventory consumes nothing.")))
        if p.j.equipo_buceo:
            lista.append(Opcion(tr("Equipo de buceo con propulsor"),
                                ayuda=tr("Funciona al bucear. En el agua, X empieza o termina la inmersión; conserva el aire y los controles normales del equipo.")))
        return lista or [Opcion(tr("No llevas herramientas ni equipo"),
                                ayuda=tr("Aquí aparecen tus ganzúas, repuestos, pienso y demás equipo cuando los consigues."))]
    m = Menu(p.app, tr("Herramientas y equipo"), opciones)
    p.app.abrir(m)


def multimedia(p):
    if desviar(p):
        return

    def opciones():
        lista = retransmisiones.opciones_inventario(p) + p.sis.emisoras_locales.opciones_inventario()
        if p.j.objetos.get("walkman", 0):
            lista.append(Opcion(tr("Reproductor con auriculares"), _accion(p, lambda: m, p.walkman), callado=True,
                                ayuda=tr("Intro enciende el reproductor o pasa a la siguiente emisora, igual que su control habitual. Una de las emisoras es apagado.")))
        return lista or [Opcion(tr("No llevas reproductores"), ayuda=tr("El reproductor con auriculares se compra en las tiendas."))]
    m = Menu(p.app, tr("Radio y televisión"), opciones)
    p.app.abrir(m)


def tienda(p):
    if desviar(p):
        return
    if not trucos_robo.local(p):
        p.app.son("error")
        p.decir(tr("La tienda de campaña solo se puede usar en una partida local."), True)
        return
    menus_trucos._tienda_campana(p, None)


def abrir(p):
    if desviar(p):
        return
    from . import ayuda_bano, menus_juego, mochila, retransmisiones
    # Solo la opción explícita de directos puede entregar su televisor; este menú no activa trucos.
    retransmisiones.asegurar_televisor(p)

    def opciones():
        lista = [Opcion(tr("Armas"), lambda: menus_juego.menu_armas(p, al_elegir=lambda: p.app.cerrar(m)),
                        ayuda=tr("Abre tus armas y su munición. Intro empuña una; F1 describe sus efectos. Escape vuelve al inventario.")),
                 Opcion(tr("Tienda de campaña"), lambda: tienda(p),
                        ayuda=tr("Abre tu tienda. Aunque te busque la policía, puedes ducharte, usar el armario y recogerla sin perder estrellas.")),
                 Opcion(tr("Comida y bebida"), lambda: comida(p),
                        ayuda=tr("Comida y compra que llevas, y resúmenes de las cocinas de tus casas. Lo comestible se consume desde su menú; los ingredientes siguen necesitando cocina.")),
                 Opcion(tr("Salud y protección"), lambda: salud(p),
                        ayuda=tr("Usar tus botiquines, consultar el blindaje y equipar o guardar tu máscara de gas y tus tapones protectores.")),
                 Opcion(tr("Herramientas y equipo"), lambda: herramientas(p),
                        ayuda=tr("Usar los repuestos y el pienso disponibles, y consultar las ganzúas y el equipo que actúa en su situación habitual.")),
                 Opcion(tr("Objetos de valor y mercancía"), lambda: mochila.menu_mochila(p),
                        ayuda=tr("Abre la mochila real. Puedes consultar su espacio y dejar un objeto en el suelo; el armario se usa desde una casa o tu tienda."))]
        if dormir_calle.en_vuelo(p):
            veh, j = p.j.veh, p.j
            def dormir():
                if (p.app.pila and p.app.pila[-1] is m and p.j is j and p.j.veh is veh and dormir_calle.en_vuelo(p)):
                    p.app.cerrar(m)
                    texto = p.dc_dormir()
                    if texto:
                        p.decir(texto, True)
            lista.append(Opcion(tr("Dormir en vuelo"), dormir, ayuda=tr("Descansas sin aterrizar. En caída libre no se puede dormir.")))
        lista.extend(servicios_calle.opciones(p, lambda: p.app.cerrar(m)))
        if servicios_calle.menu_disponible(p):
            lista.append(ayuda_bano.opcion(p, lambda: p.app.pila and p.app.pila[-1] is m))
        if vehicle_conversion.local(p):
            lista.append(Opcion(tr("Vehículos"), lambda: vehiculos_inventario.abrir(p, m, flota_guardada.opciones),
                                ayuda=tr("Elige un vehículo para conducirlo o prestárselo a tu pareja.")))
        lista.extend(servicios_urbanos.opciones(p))
        lista.extend(menus_fauna.opciones(p))
        lista.extend(festival.opciones(p))
        lista.extend(cartelera_artes.opciones(p))
        lista.extend(flota_viajera.opcion(p))
        lista.extend(carreras_epocas.opciones(p, None, lambda: m in p.app.pila))
        lista.extend(asamblea_aurora.suministros(p))
        lista.extend(menus_joyeria.opciones_inventario(p))
        lista.extend(p.sis.salud_social.opciones_tabaco(lambda: m))
        lista.extend(materiales_inventario.opciones(p))
        if p.j.objetos.get("walkman", 0) or p.j.objetos.get(retransmisiones.TELEVISOR, 0):
            lista.append(Opcion(tr("Radio y televisión"), lambda: multimedia(p),
                                ayuda=tr("Tus reproductores y el televisor portátil. Cada uno conserva sus controles y condiciones normales.")))
        if p.modo_adulto():
            from . import menus_adultos
            lista.append(Opcion(tr("Sustancias"), lambda: menus_adultos.menu_sustancias(p),
                                ayuda=tr("Abre el menú habitual de las sustancias que llevas y sus efectos.")))
        if equipo_especial.local(p):
            lista.append(Opcion(lambda: recoleccion_cuerpos.titulo(p), lambda: recoleccion_cuerpos.menu(p),
                                ayuda=lambda: (recoleccion_cuerpos.ayuda_mapa() if recoleccion_cuerpos.todo_el_mapa(p)
                                else tr("Selecciona una persona real caída o fallecida cercana. La recolección requiere confirmación, es letal si vive y no se puede repetir."))
                                + " " + tr("La comida y las ventas también están disponibles en esta lista cuando tienes existencias.")))
        lista.append(Opcion(tr("Volver"), lambda: p.app.cerrar(m), ayuda=tr("Vuelve a la pantalla anterior. También sirve Escape.")))
        return lista
    m = Menu(p.app, tr("Inventario"), opciones, intro=tr("Elige una categoría con las flechas y ábrela con Intro. F1 explica cada opción; Escape vuelve"))
    p.app.abrir(m)
