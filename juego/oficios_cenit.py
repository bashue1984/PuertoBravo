"""Mensajería de Cénit. Un solo envío en custodia, sin crear objetos vendibles al recogerlo."""
from . import recursos_infinitos as RI
from .i18n import tr
from .menus import Menu, Opcion


RUTAS = ("muelle", "jardin", "observatorio")
RESCATE = "rescate"


def _contratos(vuelta):
    """Nombre, petición, recogida, preparación, entrega y desenlace de cada encargo."""
    a, b, c = (RUTAS[(vuelta + i) % len(RUTAS)] for i in range(3))
    return {
        "muelle": (
            tr("Dos notas en la niebla"),
            tr("Narel ha afinado un silbato para que Iralú pueda avisar a los transbordadores desde el jardín."),
            ("muelle", 1, tr("Recoger el silbato de Narel")),
            ("muelle", 2, tr("Limpiar la sal de las dos lengüetas")),
            ("jardin", 3, "Iralú"),
            tr("Iralú sopla dos notas desde el toldo. Abajo, un barco le responde.")),
        "jardin": (
            tr("Una noche sin polvo"),
            tr("Iralú cultiva una fibra que atrapa el polvo de las estrellas. Samirén necesita un filtro para la cúpula."),
            ("jardin", 1, tr("Cortar la fibra con Iralú")),
            ("observatorio", 2, tr("Tejer el filtro en el telar de vacío")),
            ("observatorio", 3, "Samirén"),
            tr("Samirén enciende el ventilador. Tras meses de ruido, se oye pasar el tren de la cima.")),
        "observatorio": (
            tr("La hora de las mareas"),
            tr("Samirén ha calculado las mareas de todo el año. Narel quiere una tabla que se pueda leer al tacto."),
            ("observatorio", 1, tr("Recoger los cálculos de Samirén")),
            ("jardin", 2, tr("Grabar las horas en relieve sobre corteza")),
            ("muelle", 3, "Narel"),
            tr("Narel sigue con el dedo la primera fila y adelanta diez minutos la salida del ferry.")),
        RESCATE: (
            tr("Las cajas de eco"),
            tr("Un registrador perdido repite su última llamada. Recupéralo, completa la señal y devuelve la grabación."),
            (a, 1, tr("Recuperar el registrador entre los restos")),
            (b, 2, tr("Descifrar la llamada de retorno")),
            (c, 3, ("Samirén", "Narel", "Iralú")[vuelta % 3]),
            tr("La grabación revela otro tramo de la antigua línea de correo. Ya puedes buscar la siguiente caja.")),
    }


def _estado(d):
    r = d.get("oficios")
    if r is None:
        return dict(v=1, hechos=[], activo="", paso=0, rescates=0)
    if not isinstance(r, dict) or r.get("v") != 1:
        return None
    hechos, activo = r.get("hechos"), r.get("activo")
    if (not isinstance(hechos, list) or not all(k in RUTAS for k in hechos) or len(set(hechos)) != len(hechos)
            or activo not in ("", *RUTAS, RESCATE) or activo in hechos
            or type(r.get("paso")) is not int or r["paso"] not in (0, 1, 2) or not activo and r["paso"]
            or type(r.get("rescates")) is not int or r["rescates"] < 0
            or r.get("vale", "") not in ("", *RUTAS) or r.get("vale") and not hechos
            or len(hechos) < 3 and (activo == RESCATE or r["rescates"])):
        return None
    return dict(r, hechos=list(hechos))


def _objetivo(s, r):
    encargo = _contratos(r["rescates"])[r["activo"]]
    barrio, n, tarea = encargo[2 + r["paso"]]
    if r["paso"] == 2:
        tarea = tr("Entregar el envío a {nombre}").format(nombre=tarea)
    sitio = s.mapas[barrio]
    texto = tr("{encargo}. Paso {paso} de 3. {tarea}. {barrio}, {parada}.").format(
        encargo=encargo[0], paso=r["paso"] + 1, tarea=tarea, barrio=sitio["nombre"], parada=sitio["paradas"][n - 1])
    if barrio != s.clave:
        texto += " " + tr("U te lleva al enlace. Pulsa Intro y viaja a {barrio}. Allí pulsa O para marcar la parada.").format(
            barrio=sitio["nombre"])
        return 4, False, texto
    aqui = s.pos == s.puntos[n]
    if not aqui:
        texto += " " + tr("Pulsa U para ir a la parada y O al llegar.")
    return n, aqui, texto


def _pagos(rescate):
    extra = 1 if rescate else 0
    return (
        (tr("Agua, {n}.").format(n=3 + extra), dict(agua=3 + extra)),
        (tr("Materiales de obra, {n}.").format(n=2 + extra), dict(materiales=2 + extra)),
        (tr("Piezas de vehículo, {n}.").format(n=1 + extra), dict(piezas=1 + extra)),
    )


def _mercado():
    return tr("El muelle ofrece dos piezas y un material. El jardín ofrece cinco unidades de agua y una pieza. El observatorio ofrece tres materiales y dos unidades de agua.")


def _lote(barrio):
    lotes = {"muelle": dict(piezas=2, materiales=1), "jardin": dict(agua=5, piezas=1),
             "observatorio": dict(materiales=3, agua=2)}
    nombres = {"agua": tr("Agua, {n}."), "materiales": tr("Materiales de obra, {n}."), "piezas": tr("Piezas de vehículo, {n}.")}
    lote = lotes[barrio]
    return " ".join(nombres[k].format(n=n) for k, n in lote.items()), lote


def abrir(s):
    app, p, d = s.app, s.p, s.d
    if not app.pila or app.pila[-1] is not s or not s.vigente():
        return
    s.pasos.clear()
    r = _estado(d)
    if r is None:
        return s.anunciar(tr("No se puede leer el registro de envíos."))
    registro = d.get("oficios")
    origen = s.clave, s.pos
    contratos = _contratos(r["rescates"])
    clave = r["activo"]
    opciones = []

    def vigente():
        return (app.pila[-2:] == [s, menu] and s.vigente() and s.d is d and (s.clave, s.pos) == origen
                and d.get("sector") == s.sectores.index(s.clave)
                and d.get("oficios") is registro and _estado(d) == r)

    def fila(texto, accion, ayuda):
        def ejecutar():
            if vigente() and opcion in menu.opciones:
                accion()
        opcion = Opcion(texto, ejecutar, ayuda=ayuda)
        opciones.append(opcion)

    def seguir(nuevo, mensaje=""):
        d["oficios"] = nuevo
        if nuevo["activo"]:
            n, aqui, indicacion = _objetivo(s, nuevo)
            s.destino, s.guia = n, True
            mensaje = (mensaje + " " if mensaje else "") + indicacion
            if aqui:
                mensaje += " " + tr("Ya estás aquí. Pulsa O para continuar.")
        app.cerrar(menu)
        s.anunciar(mensaje)

    def entregar(pago, lote):
        if lote is not None and not RI.abastecer(p, **lote):
            return s.anunciar(tr("No se ha podido guardar el pago. Conservas el envío."))
        nuevo = dict(r, activo="", paso=0)
        mensaje = contratos[clave][5] + " " + tr("Pago recibido. {pago}").format(pago=pago)
        if lote is None:
            nuevo["vale"] = s.clave
            mensaje += " " + tr("Vale pendiente. No se acepta en {barrio}.").format(barrio=s.titulo)
        if clave == RESCATE:
            nuevo["rescates"] += 1
        else:
            nuevo["hechos"] = r["hechos"] + [clave]
            if len(nuevo["hechos"]) == 3:
                mensaje += " " + tr("Has obtenido la licencia de rescate. Pulsa O para buscar cajas de eco.")
        seguir(nuevo, mensaje)

    def avanzar():
        seguir(dict(r, paso=r["paso"] + 1))

    def canjear():
        texto, lote = _lote(s.clave)
        if not RI.abastecer(p, **lote):
            return s.anunciar(tr("No se ha podido guardar el lote. Conservas el vale."))
        seguir(dict(r, vale=""), tr("Vale canjeado. {lote}").format(lote=texto))

    def marcar_cafe():
        s.destino, s.guia = (4 if s.clave == r["vale"] else 3), True
        app.cerrar(menu)
        s.anunciar(s.indicacion(s.destino))

    def senal(n, respuesta):
        if n == respuesta:
            return avanzar()
        s.anunciar(tr("La grabación se corta. Escucha la serie de nuevo con F1 y prueba otro número."))

    if not clave:
        intro = tr("Entregas, {n} de 3. Rescates, {r}. Elige un encargo y pulsa F1 para oír la petición.").format(
            n=len(r["hechos"]), r=r["rescates"])
        if len(r["hechos"]) < 3:
            intro += " " + tr("Completa los tres encargos para conseguir la licencia de rescate.")
        for k in RUTAS if len(r["hechos"]) < 3 else (RESCATE,):
            if k in r["hechos"]:
                continue
            nombre, historia, recogida, _, entrega, _ = contratos[k]
            ruta = tr("De {salida} a {llegada}. Al entregar, elige agua, materiales o piezas.").format(
                salida=s.mapas[recogida[0]]["nombre"], llegada=s.mapas[entrega[0]]["nombre"])
            fila(tr("Aceptar. {nombre}").format(nombre=nombre), lambda k=k: seguir(dict(r, activo=k)), historia + " " + ruta)
    else:
        n, aqui, intro = _objetivo(s, r)
        encargo = contratos[clave]
        if not aqui:
            fila(tr("Marcar la ruta del envío"), lambda: seguir(r), intro)
        elif r["paso"] == 2:
            intro += " " + tr("Elige un solo pago. Escape conserva el envío.")
            for pago, lote in _pagos(clave == RESCATE):
                texto = tr("Entregar a {nombre}. {pago}").format(nombre=encargo[4][2], pago=pago)
                fila(texto, lambda t=pago, l=lote: entregar(t, l), intro)
            if not r.get("vale"):
                vale = tr("Vale de trueque.")
                texto = tr("Entregar a {nombre}. {pago}").format(nombre=encargo[4][2], pago=vale)
                ayuda = tr("En vez del pago inmediato, lleva el vale al café de otro barrio y pulsa O. Solo puedes guardar un vale.")
                fila(texto, lambda: entregar(vale, None), ayuda + " " + _mercado())
        elif clave == RESCATE and r["paso"] == 1:
            a, b = 1 + r["rescates"] % 3, 1 + (r["rescates"] + 1) % 3
            pista = tr("Los golpes alternan. {a}, {b}, {a}, {b}, {a}. ¿Cuántos siguen?").format(a=a, b=b)
            intro += " " + pista
            for i in (1, 2, 3):
                fila(tr("Responder con este número de golpes, {n}").format(n=i), lambda i=i: senal(i, b), pista)
        else:
            fila(encargo[2 + r["paso"]][2], avanzar, encargo[1] + " " + intro)
        opciones.append(Opcion(encargo[0] + ". " + encargo[1], ayuda=intro))
        fila(tr("Devolver el envío sin cobrar"), lambda: seguir(dict(r, activo="", paso=0),
             tr("Encargo cancelado. Puedes volver a aceptarlo con O.")),
             tr("Pierdes el avance de este encargo. Las entregas anteriores se conservan."))
    if r.get("vale"):
        aviso = tr("Vale pendiente. No se acepta en {barrio}.").format(barrio=s.mapas[r["vale"]]["nombre"])
        intro += " " + aviso
        if s.clave == r["vale"]:
            fila(tr("Marcar el enlace para cambiar de barrio"), marcar_cafe, aviso + " " + _mercado())
        elif s.pos != s.puntos[3]:
            fila(tr("Marcar el café de este barrio"), marcar_cafe, _mercado())
        else:
            fila(tr("Canjear el vale. {lote}").format(lote=_lote(s.clave)[0]), canjear, _mercado())
    menu = Menu(app, tr("Oficios de Cénit"), opciones, intro=intro)
    app.abrir(menu)
