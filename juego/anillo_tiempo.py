"""La herencia permite volver al baúl sin duplicar la puerta ni saltarse su misión."""
from . import ciclo_vida as C, cronicas_mundo, epocas, espiritu_estado as E
from . import movilidad_personal, posesion_estado, vidas_epocas as V
from .i18n import tr
from .menus import Menu, Opcion


def actualizar_baul(p):
    # La carpeta de componentes puede conservar la descripción anterior.
    l = p.lugares.get("pb_baul_new_calder")
    if l is not None:
        l.desc = tr("En la notaría de Pilar Ocaña se guarda el baúl de la herencia. Junto al diario, la llave de latón, la foto y el mechero de plata hay un estuche para un anillo rúnico con reloj.")


def _herencia(p):
    return (E.local(p) and V.epoca(p) == V.PRESENTE and "nc00" in p.completadas
            and "nc00" not in p.saltadas)


def legar(p):
    # Solo una entrega nueva espera la elección. En partidas anteriores a esta
    # versión, terminar la misión ya significaba haber recibido la herencia.
    if _herencia(p):
        epocas.baul(p).setdefault("anillo_tiempo", False)


def _disponible(p):
    l = p.lugares.get("pb_baul_new_calder")
    return (_herencia(p) and epocas.es_baul(p, l) and p.lugar_abierto(l)
            and C.adulto(p) and not E.en_espiritu(p) and not posesion_estado.activa(p)
            and p.j.salud > 0 and not p.transicion and not p.jus_preso())


def _libre(p):
    return (movilidad_personal.puede_viajar(p) and not movilidad_personal.activo(p)
            and p.mundo.tipo not in ("mar", "recinto", "interior")
            and not p.j.estrellas and not p.mision and not p.trabajo and not p.guerra
            and not getattr(p, "_combate_interior", None))


def _volver_a_pie(p, diario, vigente):
    app = p.app
    l = p.lugares["pb_baul_new_calder"]
    destino = epocas.casa_baul(p) or l
    motivo = epocas.motivo_destino(p, destino)
    if diario and not motivo:
        entrada = p.lug(l.get("a_lugar"))
        motivo = epocas.motivo_destino(p, entrada) if entrada else tr("Ese destino no está disponible.")
    if motivo:
        return p.decir(motivo, True)
    # No descartar una decisión obligatoria ni cerrar una pantalla recién abierta.
    if p not in app.pila:
        return
    menus = app.pila[app.pila.index(p) + 1:]
    if any(not isinstance(m, Menu) or not m.escapable or m.al_cerrar for m in menus):
        return p.decir(tr("Termina primero la conversación."), True)
    for m in reversed(menus):
        if not app.pila or app.pila[-1] is not m or not vigente():
            return
        app.cerrar(m)
    if not app.pila or app.pila[-1] is not p or not vigente() or not _libre(p):
        return
    p.parar_paseo()
    p.cancelar_gps()
    if destino.mapa == p.mundo.id:
        p.teletransportar(destino.x, destino.y)
    else:
        p.cambiar_mapa(destino.mapa, destino.x, destino.y)
    if (not app.pila or app.pila[-1] is not p or not _disponible(p) or not _libre(p)
            or p.mundo.id != destino.mapa or (epocas.casa_baul(p) or l) is not destino):
        return
    p.son("teletransporte", cat="interfaz")
    if diario:
        # La misma puerta conserva las dos vidas, la travesía de 1912 y el regreso a casa.
        epocas.viajar_desde_casa(p, destino)
    else:
        p.decir(tr("El anillo te lleva al baúl. {lugar}.").format(lugar=p.nombre_lugar(destino)), True)


def opciones(p):
    if not _disponible(p):
        return []
    j, mundo, cuerpo = p.j, p.mundo, C.cuerpo(p)

    def vigente():
        return (p.app.partida is p and p.j is j and p.mundo is mundo and _disponible(p)
                and C.cuerpo(p) is cuerpo and not cuerpo.get("muerto") and not cuerpo.get("pendiente"))

    def delante():
        return p.app.pila and p.app.pila[-1] is menu and vigente()

    def recogido():
        return epocas.baul(p).get("anillo_tiempo", True)

    def recoger():
        if delante() and not recogido():
            epocas.baul(p)["anillo_tiempo"] = True
            menu.i = 0
            menu.al_entrar()

    def usar(runa):
        if not delante() or not recogido():
            return
        if not _libre(p):
            return p.decir(tr("Usa el anillo a pie y al aire libre, sin misiones, trabajo, combates ni persecuciones."), True)
        if runa == "tomo":
            if p.cfg["epoca_cronicas"]:
                cronicas_mundo.abrir(p)
        else:
            _volver_a_pie(p, runa == "diario", vigente)

    def filas():
        if not vigente():
            return []
        if not recogido():
            return [
                Opcion(tr("Recoger el anillo"), recoger, ayuda=tr("El reloj marca la hora actual. Elige una runa para viajar.")),
                Opcion(tr("Dejarlo en el baúl"), lambda: p.app.cerrar(menu) if delante() else None,
                       ayuda=tr("Podrás recogerlo más tarde desde este menú."))]
        opciones = [
            Opcion(tr("Teletransportarte al baúl"), lambda: usar("baul"),
                   ayuda=tr("Ve a la notaría o a la casa donde guardas el baúl.")),
            Opcion(tr("Abrir el diario"), lambda: usar("diario"),
                   ayuda=tr("Viaja hasta el baúl y abre el diario para vivir la historia familiar."))]
        if p.cfg["epoca_cronicas"]:
            opciones.append(Opcion(tr("Tomo del tiempo"), lambda: usar("tomo"), ayuda=cronicas_mundo.ayuda()))
        return opciones

    def abrir():
        if vigente():
            p.app.abrir(menu)

    menu = Menu(p.app, lambda: tr("Anillo rúnico del tiempo. {hora}").format(hora=p.hora_txt()), filas)
    return [Opcion(tr("Anillo rúnico del tiempo"), abrir,
                   ayuda=tr("Consulta la hora y elige el baúl, el diario o una época del tomo."))]
