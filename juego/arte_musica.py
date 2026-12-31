"""Conciertos narrados. El repertorio viaja con la persona y el equipo necesita energía real."""
from . import alivio_actividades as AA, baterias_truco, espiritu_estado, estado_redes, i18n
from . import consumibles, posesion_estado, redes_urbanas, reservas_locales
from .i18n import tr
from .menus import Menu, Opcion


def _instrumentos():
    # Familia, nombre, primera temporada a la venta en el juego, precio y necesidad de alimentación.
    return {
        "voz": ("voz", tr("Canto sin acompañamiento"), -250000000, 0, False),
        "tambor": ("ritmo", tr("Tambor de mano"), -250000000, 18, False),
        "flauta_hueso": ("viento", tr("Flauta de hueso"), -250000000, 24, False),
        "flauta": ("viento", tr("Flauta de caña"), -35000, 30, False),
        "lira": ("cuerda", tr("Lira"), -2500, 120, False),
        "zampona": ("viento", tr("Zampoña andina"), -500, 44, False),
        "ud": ("cuerda", tr("Laúd árabe"), 800, 170, False),
        "koto": ("cuerda", tr("Koto japonés"), 850, 350, False),
        "dizi": ("viento", tr("Flauta china de bambú"), 900, 48, False),
        "flauta_dulce": ("viento", tr("Flauta dulce"), 1400, 20, False),
        "violin": ("cuerda", tr("Violín"), 1550, 215, False),
        "guitarra": ("guitarra", tr("Guitarra española"), 1650, 180, False),
        "piano": ("teclas", tr("Piano acústico"), 1750, 1100, False),
        "tabla": ("ritmo", tr("Tambores tabla"), 1800, 85, False),
        "acordeon": ("teclas", tr("Acordeón"), 1850, 245, False),
        "flauta_travesera": ("viento", tr("Flauta travesera de concierto"), 1850, 190, False),
        "guitarra_acustica": ("guitarra", tr("Guitarra acústica de acero"), 1900, 195, False),
        "bateria_musical": ("ritmo", tr("Batería acústica"), 1910, 375, False),
        "guitarra_electrica": ("guitarra", tr("Guitarra eléctrica con amplificador"), 1940, 345, True),
        "bajo": ("guitarra", tr("Bajo eléctrico"), 1960, 310, True),
        "teclado": ("teclas", tr("Teclado electrónico"), 1970, 250, True),
        "sintetizador": ("teclas", tr("Sintetizador"), 1970, 490, True),
        "platos_dj": ("dj", tr("Dos platos y una mesa de mezclas"), 1975, 530, True),
        "controlador_dj": ("dj", tr("Controlador digital de DJ"), 2000, 390, True),
        "arpa_aurora": ("cuerda", tr("Arpa de cristal de Aurora"), 2100, 650, True),
        "orbita_dj": ("dj", tr("Cabina orbital de DJ"), 2100, 850, True),
    }


def _familias():
    return {"voz": tr("Canto"), "ritmo": tr("Percusión"), "viento": tr("Viento"),
            "cuerda": tr("Cuerdas"), "guitarra": tr("Guitarra y bajo"), "teclas": tr("Teclados"), "dj": tr("Mezcla de DJ")}


def _anio(p, anio):
    return estado_redes.era(p) if anio is None else anio


def catalogo(p, anio=None):
    fecha = _anio(p, anio)
    return {k: f[1] for k, f in _instrumentos().items() if f[2] <= fecha}


def _estilo(anio, ident, turno):
    if ident == "orbita_dj" or anio >= 2100:
        return tr("En la música de Aurora, los pulsos de las dos lunas se cruzan y vuelven a coincidir.")
    if ident == "dizi":
        return tr("Una melodía china de bambú empieza con trinos y acaba en un hilo de aire.")
    if ident == "koto":
        return tr("En esta pieza japonesa, el sonido de cada cuerda se curva antes del silencio.")
    if ident == "ud":
        return tr("Un preludio de laúd árabe alterna frases libres y pausas largas.")
    if ident == "zampona":
        return tr("Una danza andina combina frases cortas y respuestas en un registro más alto.")
    if ident == "tabla":
        return tr("En este ciclo rítmico del norte de la India, los golpes graves contestan a los agudos.")
    if ident in ("platos_dj", "controlador_dj"):
        return (tr("Una sesión de disco enlaza dos ritmos sin perder el paso.") if turno % 2 == 0 or anio < 1990
                else tr("La mezcla de house se queda sin graves un instante antes de recuperar el pulso."))
    if anio < -2500:
        return tr("Un pulso lento imita unos pasos. La respuesta se acelera como una carrera.")
    if anio < 500:
        return tr("Una procesión mediterránea avanza al compás de una antigua danza circular.")
    if anio < 1600:
        return tr("Una canción de camino alterna estrofas y un estribillo fácil de recordar.")
    if anio < 1850:
        return tr("Una danza de salón cambia de pareja a cada vuelta.")
    if anio < 1910:
        return tr("Una habanera de puerto balancea la melodía sobre un ritmo pausado.")
    if anio < 1940:
        return tr("Un tango rioplatense alterna pasos marcados y silencios repentinos.")
    estilos = (tr("Una rumba de barrio invita a seguir el compás con las palmas."),
               tr("Un vals se balancea en tres tiempos y se despide con una vuelta más."),
               tr("Una pieza de samba juega con acentos a contratiempo."),
               tr("Una balada de jazz deja espacio para improvisar entre frases."))
    return estilos[turno % len(estilos)]


def _numero(d, clave):
    n = d.get(clave) if isinstance(d, dict) else None
    return n if type(n) is int and n > 0 else 0


def _elegir_npc(p, semilla, q, anio):
    catalogo_local = catalogo(p, anio)
    tabla = _instrumentos()
    ficha = getattr(q, "ficha", None) or {}
    objetos = getattr(q, "objetos", None) or {}
    elegido = ficha.get("instrumento")
    suyos = [k for k in tabla if k == elegido or _numero(objetos, k)]
    if suyos:
        luz = (any(_numero(objetos, k) for k in ("pilas", "bateria_externa", "generador"))
               or redes_urbanas.suministro(p, "luz", publico=True))
        ids = [k for k in suyos if not tabla[k][4] or luz] or ["voz"]
    else:
        ids = [k for k in catalogo_local if k != "voz" and not tabla[k][4]]
    return elegido if elegido in ids else ids[semilla % len(ids)]


def instrumento_npc(p, semilla=0, *, q=None, anio=None):
    return _instrumentos()[_elegir_npc(p, semilla, q, anio)][1]


def actuacion_npc(p, nombre, semilla=0, *, q=None, anio=None):
    ident = _elegir_npc(p, semilla, q, anio)
    return tr("{nombre} actúa. {instrumento}. {estilo}").format(
        nombre=nombre, instrumento=_instrumentos()[ident][1], estilo=_estilo(_anio(p, anio), ident, semilla))


def _estado(p):
    return p.j.honra.setdefault("arte_musica", {})


def _guitarra(p):
    return next((k for k in p.j.vida_mas.aficiones if i18n.original(k).lower() == "guitarra"), tr("guitarra"))


def nivel(p, disciplina=None):
    niveles = p.j.honra.get("arte_musica", {}).get("niveles", {})
    if disciplina in (None, "musica"):
        return max(nivel(p, k) for k in _familias() if k != "dj")
    puntos = _numero(niveles, disciplina)
    if disciplina == "guitarra":
        puntos = max(puntos, _numero(p.j.vida_mas.aficiones, _guitarra(p)) * 10)
    return min(100, puntos)


def puntuacion(p, disciplina=None):
    return 15 + nivel(p, disciplina) * 85 // 100


def _avanzar(p, familia, puntos):
    valor = min(100, nivel(p, familia) + puntos)
    _estado(p).setdefault("niveles", {})[familia] = valor
    if familia == "guitarra" and valor >= 10:
        p.j.vida_mas.aficiones[_guitarra(p)] = valor // 10
    return valor


def _tiene(p, ident):
    return ident == "voz" or _numero(p.j.objetos, ident) or ident in _estado(p).get("equipo", ())


def _fuentes():
    return {"auto": tr("Automática"), "red": tr("Red eléctrica"), "pilas": tr("Pilas"),
            "externa": tr("Batería externa"), "grupo": tr("Generador portátil")}


def _cargas(p, fuente):
    if fuente == "pilas":
        return _numero(p.j.objetos, "pilas")
    if fuente == "externa":
        return _numero(p.j.portatil, "externa")
    if fuente == "grupo":
        return _numero(_estado(p), "combustible")
    return int(redes_urbanas.suministro(p, "luz"))


def _alimentar(p):
    d = _estado(p)
    preferida = d.get("fuente", "auto")
    for fuente in ("red", "pilas", "externa", "grupo") if preferida == "auto" else (preferida,):
        if fuente == "grupo":
            if not d.get("generador"):
                continue
            if p.truco("combustible_infinito"):
                return fuente
        if not _cargas(p, fuente):
            continue
        if fuente in ("pilas", "externa") and (baterias_truco.activo(p) or p.truco("conservar_inventario")
                                               or consumibles.conservar(p)):
            return fuente
        if fuente == "pilas":
            p.j.objetos["pilas"] -= 1
            if not p.j.objetos["pilas"]:
                p.j.objetos.pop("pilas")
        elif fuente == "externa":
            p.j.portatil["externa"] -= 1
        elif fuente == "grupo":
            d["combustible"] -= 1
        return fuente
    return None


def _activo(p):
    return (espiritu_estado.local(p) and espiritu_estado.puede_actuar(p) and not posesion_estado.activa(p)
            and not p.transicion and p.j.salud > 0)


def _menu(p, titulo, filas):
    """Comprobar también las acciones que ya estaban en pantalla al cambiar de partida."""
    app, j, mapa = p.app, p.j, p.mundo
    escena = getattr(p, "_combate_interior", None)

    def permiso():
        return (app.pila and app.pila[-1] is m and _activo(p) and p.j is j
                and p.mundo is mapa and getattr(p, "_combate_interior", None) is escena)

    def hacer(fn):
        if not permiso():
            return
        mensaje = fn()
        if permiso():
            m.refrescar(False)
        if mensaje:
            p.decir(mensaje, True)

    def opciones():
        for texto, accion, ayuda in filas():
            yield Opcion(texto, (lambda f=accion: hacer(f)) if accion else None, ayuda=ayuda)

    if _activo(p):
        m = Menu(app, titulo, opciones)
        app.abrir(m)


def _compra(p, ident, anio):
    if ident not in catalogo(p, anio) or _tiene(p, ident):
        return
    _, nombre, _, precio, _ = _instrumentos()[ident]
    if not p.pagar_sin_fiar(precio):
        return
    if ident == "guitarra":
        p.j.objetos[ident] = 1
    else:
        _estado(p).setdefault("equipo", []).append(ident)
    return tr("Añades a tu equipo musical este instrumento. {nombre}.").format(nombre=nombre)


def _tienda(p, anio):
    def filas():
        for ident, nombre in catalogo(p, anio).items():
            if _tiene(p, ident):
                continue
            familia, _, _, precio, electrico = _instrumentos()[ident]
            ayuda = _familias()[familia] + ". " + (tr("Necesita electricidad.") if electrico else tr("Funciona sin electricidad."))
            yield tr("{nombre}, {n} euros").format(nombre=nombre, n=precio), lambda k=ident: _compra(p, k, anio), ayuda

    _menu(p, tr("Tienda de instrumentos"), filas)


def _energia(p, anio):
    from . import portatil
    d = _estado(p)

    def elegir(k):
        d["fuente"] = k
        return tr("Alimentación seleccionada. {fuente}.").format(fuente=_fuentes()[k])

    def comprar(k):
        if k == "pilas" and p.pagar_sin_fiar(6):
            p.j.objetos["pilas"] = _cargas(p, k) + 1
        elif k == "externa" and p.pagar_sin_fiar(portatil.AJ.entero("externa_precio")):
            portatil.estado(p)["externa"] += portatil.AJ.entero("externa_cargas")
        elif k == "grupo" and not d.get("generador") and p.pagar_sin_fiar(450):
            d.update(generador=True, combustible=6)
        elif k == "cargar" and d.get("generador") and reservas_locales.repostar(p, 12):
            d["combustible"] = _cargas(p, "grupo") + 6
        else:
            return
        return tr("Equipo actualizado. Quedan {n} cargas.").format(n=_cargas(p, "grupo" if k == "cargar" else k))

    def filas():
        for k, fuente in _fuentes().items():
            texto = fuente
            if k in ("pilas", "externa", "grupo"):
                texto += tr(". Quedan {n} cargas.").format(n=_cargas(p, k))
            if k == d.get("fuente", "auto"):
                texto += tr(" Seleccionada.")
            yield texto, lambda k=k: elegir(k), tr("Automática busca primero corriente local, luego pilas, batería externa y por último el generador.")
        if _anio(p, anio) >= 1900:
            yield tr("Comprar pilas por 6 euros"), lambda: comprar("pilas"), tr("Las pilas de linterna también sirven para una actuación.")
            if not d.get("generador"):
                yield tr("Comprar generador portátil por 450 euros"), lambda: comprar("grupo"), tr("Incluye combustible para seis actuaciones.")
        if _anio(p, anio) >= 2000:
            yield (tr("Comprar batería externa por {n} euros").format(n=portatil.AJ.entero("externa_precio")),
                   lambda: comprar("externa"), tr("Comparte las cargas con tu portátil."))
        if d.get("generador"):
            yield tr("Repostar el generador"), lambda: comprar("cargar"), tr("Seis actuaciones más con combustible propio o por 12 euros si hay suministro.")

    _menu(p, tr("Electricidad para actuar"), filas)


def _banda(p):
    if not p.truco("banda_solista"):
        return ()
    seleccion = {}
    for k, f in _instrumentos().items():
        if f[0] not in ("dj", "voz") and _tiene(p, k):
            seleccion.setdefault(f[0], k)
    return tuple(seleccion.values()) if len(seleccion) >= 3 else ()


def _actuar(p, instrumentos, anio, escena=False, resultado=None, vigente=None):
    tabla = _instrumentos()
    if (not _activo(p) or not instrumentos or any(not _tiene(p, k) for k in instrumentos)
            or len(instrumentos) > 1 and instrumentos != _banda(p) or vigente and not vigente()):
        return tr("Esta actuación ya no está disponible.")
    fuente = ""
    if any(tabla[k][4] for k in instrumentos):
        energia = _alimentar(p)
        if not energia:
            return tr("No hay corriente. Elige otra fuente o repón las cargas en Electricidad para actuar.")
        fuente = tr(" Alimentación mediante {fuente}.").format(fuente=_fuentes()[energia])
    d = _estado(p)
    familias = [tabla[k][0] for k in instrumentos]
    puntos = min(100, sum(puntuacion(p, f) for f in familias) // len(familias) + (10 if len(familias) > 1 else 0))
    nombres = ", ".join(tabla[k][1] for k in instrumentos)
    estilo = _estilo(_anio(p, anio), instrumentos[0], _numero(d, "conciertos"))
    descripcion = tr("Interpretas tu pieza. {instrumentos}. {estilo}").format(instrumentos=nombres, estilo=estilo) + fuente
    if resultado:
        p.app.cerrar(p.app.pila[-1])
        resultado(puntos, descripcion)
        return
    jugador, mundo = p.j, p.mundo
    alivio = AA.pasar(p, 0.5 if escena else 0.25)
    if not _activo(p) or p.j is not jugador or p.mundo is not mundo:
        return
    for f in familias:
        _avanzar(p, f, 3 if escena else 2)
    d["conciertos"] = _numero(d, "conciertos") + 1
    pago = 35 + puntos if escena else 2 + puntos // 4
    d["ganado"] = _numero(d, "ganado") + pago
    p.dar_dinero(pago)
    p.cambiar_animo(3)
    AA.terminar(p, alivio)
    if escena:
        return descripcion + tr(" Cobras {n} euros por el concierto.").format(n=pago)
    return descripcion + tr(" Recoges {n} euros en propinas.").format(n=pago)


def _tocar(p, anio, *, escena=False, disciplina=None, resultado=None, vigente=None):
    def tocar(ids):
        return _actuar(p, ids, anio, escena, resultado, vigente)

    def filas():
        hay = False
        for k, (familia, nombre, _, _, electrico) in _instrumentos().items():
            if (not _tiene(p, k) or disciplina == "dj" and familia != "dj"
                    or disciplina == "musica" and familia in ("voz", "dj")):
                continue
            hay = True
            texto = tr("{nombre}. Nivel {n} de 100.").format(nombre=nombre, n=nivel(p, familia))
            ayuda = tr("Necesita electricidad.") if electrico else tr("Funciona sin electricidad.")
            yield texto, lambda k=k: tocar((k,)), ayuda
        if disciplina != "dj" and p.truco("banda_solista"):
            ids = _banda(p)
            ayuda = tr("Toca a la vez un instrumento de cada familia que tengas. Necesitas al menos tres familias instrumentales.")
            if ids:
                hay = True
                yield tr("Tocar toda la banda a solas"), lambda: tocar(ids), ayuda
            else:
                yield tr("Faltan instrumentos para formar una banda"), None, ayuda
        if not hay:
            yield tr("No tienes equipo para esta categoría."), None, tr("Consigue el equipo en la tienda de instrumentos.")
        if any(_tiene(p, k) and f[4] for k, f in _instrumentos().items()):
            yield tr("Electricidad para actuar"), lambda: _energia(p, anio), tr("Elige la alimentación del equipo antes de tocar.")

    _menu(p, tr("Elige cómo actuar"), filas)


def concurso(p, disciplina, al_terminar, anio=None, vigente=None):
    """El certamen paga y avanza el tiempo. Una entrada instrumental no admite canto a capela."""
    if disciplina in ("musica", "dj"):
        _tocar(p, anio, disciplina=disciplina, resultado=al_terminar, vigente=vigente)


def escuela(p, anio=None):
    def clase(familia):
        actual = nivel(p, familia)
        if actual >= 100:
            return tr("Ya dominas esta especialidad.")
        if not p.pagar_sin_fiar(20):
            return
        jugador, mundo = p.j, p.mundo
        alivio = AA.pasar(p, 0 if p.truco("estudiar_sin_espera") else 1)
        if not _activo(p) or p.j is not jugador or p.mundo is not mundo:
            return
        n = _avanzar(p, familia, 10)
        AA.terminar(p, alivio)
        texto = tr("Clase de {familia}. Nivel {n} de 100.").format(familia=_familias()[familia], n=n)
        if n == 100:
            texto += tr(" Recibes el diploma de la escuela.")
        return texto

    def filas():
        permitidas = {f[0] for k, f in _instrumentos().items() if f[2] <= _anio(p, anio) or _tiene(p, k)}
        for familia, nombre in _familias().items():
            if familia not in permitidas:
                continue
            n = nivel(p, familia)
            if n == 100:
                yield tr("Diploma de {familia}").format(familia=nombre), None, tr("Ya dominas esta especialidad.")
                continue
            texto = tr("{familia}. Nivel {n} de 100. Clase por 20 euros.").format(familia=nombre, n=n)
            yield texto, lambda f=familia: clase(f), tr("La escuela presta el equipo durante la clase. Cada sesión añade diez puntos.")

    _menu(p, tr("Escuela de música"), filas)


def opciones_escenario(p, anio=None):
    return [Opcion(tr("Dar un concierto"), lambda: _tocar(p, anio, escena=True),
                   ayuda=tr("Actúa media hora en el escenario. El pago depende de tu dominio del instrumento."))]


def opciones(p, anio=None):
    if not _activo(p):
        return []
    return [Opcion(tr("Actuar aquí y recoger propinas"), lambda: _tocar(p, anio),
                   ayuda=tr("Canta, toca o haz una sesión de DJ durante quince minutos, incluso en un interior o un vehículo.")),
            Opcion(tr("Tienda de instrumentos"), lambda: _tienda(p, anio),
                   ayuda=tr("Compra instrumentos de la época. Los que ya tienes se pueden tocar en cualquier época.")),
            Opcion(tr("Electricidad para actuar"), lambda: _energia(p, anio),
                   ayuda=tr("Usa la red, pilas, la batería externa del portátil o un generador."))]
