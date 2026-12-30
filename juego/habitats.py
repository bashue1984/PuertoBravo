"""Parajes, aldeas y reservas naturales. Cada ruta se conserva con el mapa y la época."""
from .formato import euros
from .i18n import tr


SITIOS = {
    "montana": tr("Montaña y paso de las Águilas"),
    "cueva": tr("Cuevas del Eco"),
    "polar": tr("Región polar y fiordo del Norte"),
    "estanque": tr("Estanque de los Juncos"),
    "lago": tr("Lago de las Islas"),
    "volcan": tr("Volcán y valle de ceniza"),
}
SONIDOS = {"montana": "viento_playa", "cueva": "crujido_entibado", "polar": "calle_frio",
           "estanque": "salpicadura", "lago": "olas_casco", "volcan": "pico_roca"}
ALDEAS = {
    "montana": tr("Aldea del Puerto Alto"),
    "cueva": tr("Barrio de las Grutas"),
    "polar": tr("Puerto del Hielo"),
    "estanque": tr("Casas del Juncal"),
    "lago": tr("Pueblo de los Barqueros"),
    "volcan": tr("Villa del Basalto"),
}
TAREAS = {
    "montana": tr("Señalizar la senda de la cumbre"),
    "cueva": tr("Despejar el paso a la fuente subterránea"),
    "polar": tr("Llevar provisiones a los refugios"),
    "estanque": tr("Reparar los nidos flotantes"),
    "lago": tr("Ayudar a descargar las barcas"),
    "volcan": tr("Retirar ceniza de los cultivos"),
}
COSTUMBRES = {
    "montana": tr("Las familias guían a los viajeros entre bancales y se turnan para mantener el paso abierto."),
    "cueva": tr("Las viviendas se agrupan en la boca de la cueva. Los vecinos comparten una cisterna y dejan las galerías oscuras para los murciélagos."),
    "polar": tr("La gente comparte la pesca del fiordo. Cada familia deja víveres en un refugio para quien llegue después."),
    "estanque": tr("La cooperativa teje esteras. Cada temporada reserva una franja de juncos para los nidos."),
    "lago": tr("Los barqueros llevan fruta y pescado a las islas y vuelven con cestas de mimbre."),
    "volcan": tr("Los vecinos cultivan la ladera y marcan rutas de salida por encima del valle."),
}


def costumbre(e, k):
    if e.fecha < -5000:
        return tr("El campamento sigue las estaciones. El grupo comparte el alimento y reconoce las huellas de paso.")
    return COSTUMBRES[k]


def protegida(e, k):
    return bool(e.d.get("reservas", {}).get(k))


def declarar(e, k):
    if not e.cerca(k) or k not in e.habitats() or e.fecha < -300000 or protegida(e, k):
        return ""
    if e.d["censos"].get(k) != e.p.dia:
        return tr("Completa primero el censo de hoy en este lugar.")
    if not e.p.pagar(e.precio("reserva_coste")):
        return ""
    e.d.setdefault("reservas", {})[k] = True
    e._apoyo(5)
    return e._trabajo("menu_ok", tr("Reserva natural creada. Queda protegida la zona y se recuperará con más rapidez."))


def colaborar(e, k):
    if k not in ALDEAS or not e.cerca(k) or e.fecha < -300000:
        return ""
    trabajos = e.d.setdefault("trabajo_poblados", {})
    if trabajos.get(k) == e.p.dia:
        return tr("Ya has colaborado aquí hoy.")
    trabajos[k] = e.p.dia
    e._apoyo(2)
    paga = e.precio("ayuda_poblado")
    e.p.dar_dinero(paga)
    return e._trabajo(SONIDOS[k], tr("Trabajo terminado en {lugar}. Recibes {e} y ganas la confianza de la comunidad.").format(lugar=ALDEAS[k], e=euros(paga)))


def opciones(e, k, opcion):
    if e.fecha < -300000:
        return
    if k in ALDEAS:
        texto = costumbre(e, k)
        yield opcion(ALDEAS[k], lambda: texto, texto)
        if e.d.get("trabajo_poblados", {}).get(k) != e.p.dia:
            yield opcion(TAREAS[k], lambda: colaborar(e, k),
                         tr("Una tarea al día por asentamiento. Cobras {paga} y mejoras la confianza.").format(paga=euros(e.precio("ayuda_poblado"))))
    if k not in e.habitats():
        return
    ayuda = tr("En una reserva no se puede talar, cazar ni pescar. El censo y la recuperación siguen disponibles.")
    if protegida(e, k):
        yield opcion(tr("Reserva natural protegida"), lambda: ayuda, ayuda)
    else:
        yield opcion(tr("Declarar reserva natural, {importe}").format(importe=euros(e.precio("reserva_coste"))),
                     lambda: declarar(e, k), tr("Requiere el censo del día. La protección es permanente.") + " " + ayuda)
