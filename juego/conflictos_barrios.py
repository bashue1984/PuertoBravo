"""Las redes vecinales se forman en las puertas reales de una misma localidad."""
from . import comunidades, comunidades_datos as CD, epocas, espiritu_estado as E
from . import estado_infancia, estres_personas as EP, necesidades_npc as N
from . import posesion_estado, premisas_identidad, reloj_epocas as RE
from .i18n import tr
from .menus import Opcion


DIA = 24 * 60
MAX_BARRIOS = 3
SERVICIOS = ("ong", "periodico", "hospital", "empleo", "comida", "pizzeria", "gimnasio")
CIVICOS = ("ayuntamiento", "nc_ayuntamiento", "biblioteca", "nc_juzgado")


def _barrio(mapa, l):
    if not getattr(mapa, "barrios", ()):
        return {}
    return mapa.barrio(l.x, l.y) or {}


def _puerta(p, mapa, l):
    return (l is not None and l.mapa == mapa.id and mapa.lugares.get(l.id) is l
            and p.lugares.get(l.id) is l and not premisas_identidad.es_alias(l)
            and not l.get("adultos") and not l.get("puerta_interior")
            and (l.id in CIVICOS or l.tipo in SERVICIOS
                 or p.cfg["vida_comunidades"] and l.get("sede_comunitaria"))
            and not epocas.motivo_destino(p, l))


def preparar(p, d):
    """Una sede comunitaria, un servicio público y otra sede si existen barrios distintos."""
    mapa = p.mapas[d["mapa"]]
    d.update(barrios=[], alcance=1, pacto=False)
    if not getattr(mapa, "barrios", ()):
        return
    sedes, servicios = [], []
    for l in mapa.lugares.values():
        if l.get("sede_comunitaria") and p.cfg["vida_comunidades"]:
            sedes.append(l)
        elif l.id in CIVICOS or l.tipo in SERVICIOS:
            servicios.append(l)
    servicios.sort(key=lambda l: (len(SERVICIOS) if l.id in CIVICOS else SERVICIOS.index(l.tipo), l.id))
    vistos = set()
    for lista in (sedes, servicios, sedes, servicios, servicios):
        if not lista or len(vistos) >= MAX_BARRIOS:
            continue
        inicio = (d["serie"] - 1) % len(lista) if lista is sedes else 0
        for l in lista[inicio:] + lista[:inicio]:
            barrio = _barrio(mapa, l).get("id")
            if not barrio or barrio in vistos or not _puerta(p, mapa, l):
                continue
            d["barrios"].append({"id": barrio, "lugar": l.id, "turno": "", "abierto": False, "comida": False})
            vistos.add(barrio)
            break


def puestos(p, d):
    """Resuelve los identificadores al consultar. Una sede borrada o cerrada por historia no da acceso."""
    mapa = p.mapas.get(d.get("mapa"))
    filas = d.get("barrios")
    if not isinstance(filas, list) or mapa is None or RE.epoca(p, mapa) != RE.epoca(p):
        return
    vistos = set()
    for i, b in enumerate(filas[:MAX_BARRIOS]):
        if not isinstance(b, dict) or not isinstance(b.get("lugar"), str):
            continue
        l = p.lugares.get(b["lugar"])
        if not _puerta(p, mapa, l):
            continue
        barrio = _barrio(mapa, l)
        if not barrio.get("id") or barrio["id"] != b.get("id") or barrio["id"] in vistos:
            continue
        vistos.add(barrio["id"])
        yield i, b, l, barrio["nombre"]


def _etapa(d):
    return d.get("alcance", 0) if type(d.get("alcance")) is int else 0


def ampliar(p, d, ahora):
    """La tregua conserva las oficinas que ya se movilizaron."""
    if d.get("tregua") or not d.get("barrios"):
        return ""
    anterior = _etapa(d)
    etapa = 1 + int(ahora >= d["aviso"]) + int(ahora >= d["aviso"] + DIA)
    d["alcance"] = min(etapa, len(d["barrios"]))
    if d["alcance"] <= anterior:
        return ""
    cambios = []
    for i, b, l, nombre in puestos(p, d):
        if anterior <= i < d["alcance"]:
            if b.get("turno"):
                cambios.append(tr("{barrio} mantiene la atención en {lugar} gracias al turno vecinal.").format(barrio=nombre, lugar=l.nombre))
            else:
                cambios.append(tr("La protesta llega a {barrio}. En {lugar}, la mesa de ayuda necesita voluntarios.").format(barrio=nombre, lugar=l.nombre))
    return " ".join(cambios)


def puede_pactar(p, d):
    turnos = {b["turno"] for _, b, _, _ in puestos(p, d) if b.get("turno") in ("acta", "reparto")}
    return d.get("activa") and len(turnos) == 2 and all(k in d["escuchados"] for k in ("a", "b"))


def cerrar(p, d, resultado):
    """La votación solo afecta a las mesas del conflicto, nunca a la atención ordinaria del local."""
    abiertas = pendientes = 0
    for i, b, _, _ in puestos(p, d):
        b["abierto"] = bool(d.get("pacto") or b.get("turno") == "reparto"
                            or i < _etapa(d) and resultado in ("paz", "b"))
        if b["abierto"]:
            abiertas += 1
        elif i < _etapa(d):
            pendientes += 1
    if not abiertas and not pendientes:
        return ""
    return tr("Mesas abiertas, {n}. Por reabrir, {m}. Dispones de un día para visitarlas.").format(n=abiertas, m=pendientes)


def permitido(p):
    return (E.local(p) and not p.transicion and p.cfg["politica_municipal"] == "efectos"
            and E.puede_actuar(p) and not posesion_estado.activa(p) and not estado_infancia.en_curso(p)
            and not p.jus_preso() and p.j.salud > 0 and not p.j.ciclo_vida.get("muerte_pendiente"))


def _vigente(p, d):
    return d.get("activa") or RE.transcurrido(p, RE.epoca(p)) < d.get("proxima", 0)


def _participan(d, i, b):
    return d.get("activa") or b.get("abierto") or i < _etapa(d)


def _situacion(d, i, b):
    if not d["activa"]:
        if not b.get("abierto"):
            return tr("hace falta un turno de reapertura")
        return tr("ración recogida") if b.get("comida") else tr("comedor abierto")
    if b.get("turno") == "reparto":
        return tr("reparto asegurado")
    if b.get("turno") == "acta":
        return tr("acta vecinal firmada")
    if i >= _etapa(d):
        return tr("prevención")
    return tr("en tregua") if d["tregua"] else tr("movilización en curso")


def rutas(p, d, fila, activo):
    if not _vigente(p, d):
        return []
    filas = []
    for i, b, l, nombre in puestos(p, d):
        if not _participan(d, i, b):
            continue
        texto = tr("{barrio}, {lugar}. {estado}.").format(barrio=nombre, lugar=l.nombre, estado=_situacion(d, i, b))
        ayuda = tr("Marca la puerta en el GPS. Pulsa Intro allí para colaborar. También puedes preparar un barrio antes de que llegue la protesta.")
        if activo and permitido(p):
            filas.append(fila(tr("Ruta vecinal. {texto}").format(texto=texto), ("ruta", l), ayuda))
        else:
            filas.append(Opcion(texto, ayuda=texto))
    if len(filas) >= 2 and d["activa"]:
        guia = tr("La protesta puede extenderse a las 24 y 48 horas. Para un pacto, escucha a ambos grupos y organiza un reparto y una audiencia en barrios distintos.")
        filas.insert(0, Opcion(guia, ayuda=tr("Una tregua frena la propagación. El pacto termina el conflicto y abre todas las mesas, incluso durante la guerra de facciones.")))
    return filas


def marcar(p, d, l):
    if permitido(p) and _vigente(p, d) and any(q is l and _participan(d, i, b) for i, b, q, _ in puestos(p, d)):
        p.gps_a_lugar(l, elegido=True)
        return tr("Destino vecinal. {nombre}.").format(nombre=l.nombre)
    return ""


def _acta(era, caso):
    if era == "1929":
        return (
            tr("La enfermera lee las altas solicitadas. Las familias eligen a quien hablará ante el juez."),
            tr("Dos testigos cuentan por qué se retractaron. La escribana anota sus palabras sin publicar sus nombres."),
            tr("Cada familia decide qué folios podrán leerse en la sala y cuáles quedarán en privado."),
        )[caso]
    return (
        tr("La cooperativa y los vecinos acuerdan un registro de camas sin casilla de afiliación."),
        tr("La banda de música ensaya al amanecer. Los comerciantes reservan la tarde para el mercado."),
        tr("El público sortea los turnos de palabra. La emisora guarda una copia íntegra del debate."),
    )[caso]


def _racion(p):
    platos = list(CD.platos(p))
    return next((c for c in platos if c["id"] == "com_vegano"), platos[0] if platos else None)


def _repartir(p, barrio):
    """La cocina reparte en el barrio actual sin cambiar dueños, tareas ni inventarios."""
    plato = _racion(p)
    if not plato or not N.activo(p):
        return 0
    atendidos = 0
    excluir = {id(q) for v in p.vehiculos for q in getattr(v, "pasajeros", ())}
    for q in p.personas:
        if (id(q) in excluir or not N.humano(q) or getattr(q, "veh", None) is not None
                or N.dentro(p, q) is not None or hasattr(q, "_interior_pos_original")
                or _barrio(p.mundo, q).get("id") != barrio):
            continue
        hambre, sed = getattr(q, "hambre", 0.), getattr(q, "sed", 0.)
        if not E.finito(hambre) or not E.finito(sed) or max(hambre, sed) <= 0:
            continue
        q.hambre = max(0., hambre - plato["hambre"])
        q.sed = max(0., sed - plato["sed"])
        excluir.add(id(q))
        atendidos += 1
    return atendidos


def _tareas(p, d, i, b):
    if d.get("activa"):
        if not b.get("turno"):
            yield ("reparto", tr("Organizar el reparto vecinal, una hora"),
                   tr("La cocina atiende a ambos bandos y cuenta como ayuda para la tregua. Elige un solo turno por barrio."))
            if all(k in d["escuchados"] for k in ("a", "b")):
                yield ("acta", tr("Dirigir la audiencia vecinal, una hora"),
                       tr("Escucha a los vecinos y recoge su propuesta para el pacto. Hace falta un reparto en otro barrio."))
    elif b.get("abierto"):
        plato = _racion(p)
        if plato and not b.get("comida"):
            yield ("comida", tr("Comida solidaria gratis. {plato}").format(plato=plato["nombre"]),
                   tr("Una ración por mesa y conflicto. Reduce el hambre y la sed sin gastar dinero."))
    elif i < _etapa(d):
        yield ("reabrir", tr("Reabrir el comedor vecinal, una hora"),
               tr("Los vecinos retoman el reparto tras la protesta y puedes compartir una comida."))


def _realizar(p, d, b, nombre, accion, vigente):
    alivio = EP.preparar_alivio(p)
    if accion == "comida":
        plato = _racion(p)
        if not plato or not vigente():
            return ""
        b["comida"] = True
        d["revision"] += 1
        p.tomar(plato["hambre"], plato["sed"])
        p.mez.sonar("comer", cat="interfaz")
        EP.aliviar_actividad(p, alivio)
        return tr("Compartes {plato} con los vecinos de {barrio}.").format(plato=plato["nombre"], barrio=nombre)
    era = RE.epoca(p)
    inicio = RE.transcurrido(p, era)
    limite = d["vence"] if d["activa"] else d["proxima"]
    if inicio + 60 >= limite:
        return ""
    p.pasar_horas(1)
    if not vigente(tras_turno=accion) or not inicio + 60 - 1e-6 <= RE.transcurrido(p, era) < limite:
        return ""
    d["revision"] += 1
    if accion == "reabrir":
        b["abierto"] = True
    else:
        b["turno"] = accion
    if accion == "acta":
        texto = tr("Audiencia en {barrio}. {acta}").format(barrio=nombre, acta=_acta(era, d["caso"]))
    else:
        if accion == "reparto":
            d["ayuda"] = True
        atendidos = _repartir(p, b["id"])
        texto = tr("La cocina de {barrio} organiza la entrega de comidas para todos.").format(barrio=nombre)
        if atendidos:
            texto += " " + tr("Vecinos atendidos en la calle, {n}.").format(n=atendidos)
    p.cambiar_ciudadania(1.)
    EP.aliviar_actividad(p, alivio)
    return texto


def opciones_lugar(p, l, m, consultar, ficha, noticia, actualizar):
    """Solo la puerta física emite turnos. La ruta del móvil no acredita presencia."""
    if not getattr(p.j.comunidad, "cabildos", None):
        return []
    d = consultar(p)
    if not d.get("barrios") or not permitido(p) or not _vigente(p, d):
        return []
    fila = next((r for r in puestos(p, d) if r[2] is l), None)
    if not fila or not comunidades._aqui(p, l):
        return []
    i, b, _, nombre = fila
    if not _participan(d, i, b):
        return []
    sello, mapa = ficha(p), p.mundo

    def vigente(tras_turno=None):
        ahora = ficha(p)
        # La protesta puede llegar a otro barrio durante la hora de trabajo.
        # Se valida la misma mesa y acción aunque cambie la fase automática.
        if tras_turno:
            if not any(k == tras_turno for k, _, _ in _tareas(p, d, i, b)):
                return False
            ahora = (ahora[0], sello[1], *ahora[2:])
        return bool(p.app.pila and p.app.pila[-1] is m and p.mundo is mapa and permitido(p)
                    and ahora == sello and consultar(p) is d and _vigente(p, d)
                    and any(q is l and zona is b for _, zona, q, _ in puestos(p, d))
                    and comunidades._aqui(p, l))

    def hacer(accion):
        if not vigente() or getattr(m, "_turno_vecinal", False):
            return
        actualizar(p)
        if not vigente() or not any(k == accion for k, _, _ in _tareas(p, d, i, b)):
            m.refrescar()
            return
        m._turno_vecinal = True
        try:
            texto = _realizar(p, d, b, nombre, accion, vigente)
        finally:
            m._turno_vecinal = False
        if texto and accion != "comida":
            texto = noticia(p, d, texto)
        if p.app.pila and p.app.pila[-1] is m:
            m.refrescar(False)
            if not texto:
                p.app.son("error")
            p.app.decir(texto or tr("Turno sin completar. Comprueba la hora de cierre y el plazo de la asamblea."), True)

    estado = tr("Red vecinal de {barrio}. {estado}.").format(barrio=nombre, estado=_situacion(d, i, b))
    filas = [Opcion(estado, ayuda=tr("Consulta la asamblea en el móvil para escuchar a ambos grupos y encontrar las demás sedes."))]
    for accion, texto, ayuda in _tareas(p, d, i, b):
        filas.append(Opcion(texto, lambda a=accion: hacer(a), ayuda=ayuda))
    return filas
