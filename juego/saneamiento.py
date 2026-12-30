"""Recogida, saneamiento y limpieza viaria. El trabajo usa los turnos y el GPS de la partida.

Se conservan los niveles en el mapa de cada época. La hoja de ruta y la carga pertenecen
al turno y al vehículo con que se empezó. Al abandonar se ceden a la cuadrilla sin cobrar.
"""
import math

from . import alivio_actividades, maquinas_limpieza as ML, posesion_estado, productos_limpieza
from . import cubos_edificios, reciclaje_local
from .estado_redes import punto, zona
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .saneamiento_aj import AJ, activo
from .saneamiento_red import BOCAS, CAMARAS, Galeria, NOMBRES

CUBOS = ("contenedor", "contenedor_2", "contenedor_3")
LUGARES = {
    **NOMBRES,
    **{k: tr("Cubo de basura {n}").format(n=i) for i, k in enumerate(CUBOS, 1)},
    "basura": tr("Tramo de barrido"),
    "vertedero": tr("Planta de residuos"),
    "parque": tr("Jardines públicos"),
    "limpieza": tr("Vestíbulo municipal"),
}
TAREAS = {
    "basura": tr("Recogida de basura"),
    "barrer": tr("Barrido de calles"),
    "alcantarilla": tr("Mantenimiento de alcantarillas"),
    "cisterna": tr("Bombeo de aguas residuales"),
    "segar": tr("Jardinería, cortar el césped"),
    "soplar": tr("Jardinería, retirar las hojas"),
    "aspirar": tr("Limpieza, aspirar el polvo"),
    "pulir": tr("Limpieza, pulir el suelo"),
}
OFICIOS = {
    "basura": tr("basurer[o|a]"),
    "barrer": tr("barrender[o|a]"),
    "alcantarilla": tr("operari[o|a] de alcantarillado"),
    "jardineria": tr("jardiner[o|a]"),
    "limpieza_local": tr("personal de limpieza"),
}
OFICIO = {"cisterna": "alcantarilla", "segar": "jardineria", "soplar": "jardineria", "aspirar": "limpieza_local", "pulir": "limpieza_local"}
RUTAS = {
    "basura": CUBOS,
    "barrer": ("basura", "contenedor_2", "contenedor_3"),
    "alcantarilla": CAMARAS,
    "cisterna": ("alcantarilla", "registro"),
    "segar": ("parque",), "soplar": ("parque",),
    "aspirar": ("limpieza",), "pulir": ("limpieza",),
}
DESCARGA = {"basura": "vertedero", "cisterna": "depuradora"}
AYUDA = {
    "basura": tr("Vacía los cubos con la pinza, el carro o el camión. Lleva la carga a la planta de residuos y descárgala allí."),
    "alcantarilla": tr("Baja a pie, recorre los ramales y desatasca la rejilla y la bomba con la varilla. El colector enlaza las dos cámaras."),
    "cisterna": tr("Conduce el camión cisterna hasta cada registro, extrae las aguas residuales y descarga en la depuradora."),
    "barrer": tr("Barre la calle y los alrededores de los cubos con una escoba o una barredora."),
    "segar": tr("Recorta las franjas de césped del parque con un cortacésped."),
    "soplar": tr("Agrupa las hojas de los jardines con un soplador."),
    "aspirar": tr("Quita el polvo de las alfombras del vestíbulo con una aspiradora."),
    "pulir": tr("Limpia y abrillanta las baldosas del vestíbulo con una pulidora o fregadora."),
}


def _cantidad(d, k, defecto=0):
    n = d.get(k, defecto)
    return n if type(n) is int and n >= 0 else defecto


def _estado(p):
    """Acumula como máximo lo que cabe. El desborde de cada cubo deja residuos en su calle."""
    z = zona(p)
    if not isinstance(z.get("saneamiento"), dict):
        z["saneamiento"] = {}
    d = z["saneamiento"]
    dias = max(0, p.dia - _cantidad(d, "dia", p.dia))
    d["dia"] = p.dia
    limite = max(1, AJ.entero("capacidad"))
    incremento = dias * max(1, AJ.entero("acumulacion"))
    for tarea, ruta in RUTAS.items():
        if not isinstance(d.get(tarea), dict):
            d[tarea] = {}
        for i, lugar in enumerate(ruta):
            defecto = (2, 3, 1)[i] if tarea == "basura" else 2 if len(ruta) > 1 else 4
            n = _cantidad(d[tarea], lugar, defecto) + incremento
            if tarea == "barrer" and d["basura"][CUBOS[i]] == limite:
                n += dias
            d[tarea][lugar] = min(n, limite)
    return d


def _distancia(p, lugar):
    return math.dist(p.pos(), punto(p, lugar))


def _cerca(p, lugar):
    return _distancia(p, lugar) <= AJ("radio_vehiculo" if p.j.veh else "radio")


def _tarea(m):
    if m["id"] in ("urb_aspirador_jardin", "urb_aspirador_exterior", "fl_aspirador"):
        return "soplar"
    return "cisterna" if m["id"] == "fl_cisterna" else m["tarea"]


def turno(p):
    t = p.trabajo
    return t if t and t.get("tipo") == "saneamiento" else None


def _mismo(p, t):
    return (turno(p) is t and activo(p) and t["mapa"] is p.mundo and t["zona"] is zona(p)
            and t["control"] == posesion_estado.firma(p)
            and (not t.get("veh") or (p.j.veh is t["veh"] and not p.j.veh.muerto)))


def vigilar(p):
    t = turno(p)
    if not t:
        return
    if not _mismo(p, t) or (p.j.estrellas >= 2 and not p.truco("trabajar_buscado")):
        p.terminar_trabajo(tr("Se interrumpe el turno municipal. La cuadrilla se hace cargo de lo pendiente."))


def _destino(t):
    if not t["ruta"]:
        return DESCARGA[t["tarea"]]
    k = t["ruta"][0]
    return BOCAS[CAMARAS.index(k)] if k in CAMARAS else k


def marcar(p, hablar=True):
    t = turno(p)
    if not t or not _mismo(p, t):
        return False
    destino = _destino(t)
    lugar = LUGARES[destino]
    if not t["ruta"]:
        accion = tr("Descarga en {lugar}. Carga, {n}.").format(lugar=lugar, n=t["hecho"])
    elif t["tarea"] == "alcantarilla":
        accion = tr("Baja por {lugar} y limpia {sala}.").format(lugar=lugar, sala=NOMBRES[t["ruta"][0]])
    else:
        accion = tr("Acércate a {lugar} y usa la herramienta. Quedan {n} unidades aquí.").format(
            lugar=lugar, n=t["pendiente"][t["ruta"][0]])
    t["texto"] = TAREAS[t["tarea"]] + ". " + accion
    p.fijar_gps(*punto(p, destino), lugar, auto=True, callar=True, radio=AJ("radio"))
    if hablar:
        p.decir(t["texto"], True)
        p.repetir_gps_suave()
    return True


def _calle(p):
    """Sale de los menús ordinarios. Respeta escenas y preguntas que exigen respuesta."""
    app = p.app
    if p not in app.pila:
        return False
    menus = app.pila[app.pila.index(p) + 1:]
    if any(not isinstance(m, Menu) or not m.escapable for m in menus):
        p.decir(tr("Vuelve al mapa antes de empezar."), True)
        return False
    for m in reversed(menus):
        if not app.pila or app.pila[-1] is not m or app.partida is not p:
            return False
        app.cerrar(m)
    if not app.pila or app.pila[-1] is not p or not activo(p):
        return False
    p.salir_interior(silencio=True)
    return True


def empezar(p, tarea):
    if not activo(p) or tarea not in RUTAS:
        return False
    if p.trabajo or p.vuelo_trabajo or p.mision:
        p.decir(tr("Termina el trabajo o la misión que tienes en curso."), True)
        return False
    if p.j.estrellas and not p.truco("trabajar_buscado"):
        p.decir(tr("No puedes trabajar mientras te busca la policía."), True)
        return False
    if not any(_tarea(m) == tarea for m in ML.disponibles(p)):
        p.decir(AYUDA[tarea] + " " + tr("Abre Equipo de limpieza y jardinería o sube al vehículo de ese oficio."), True)
        return False
    d = _estado(p)[tarea]
    ruta = [k for k in RUTAS[tarea] if d[k]]
    if not ruta:
        p.decir(tr("El trabajo de hoy está hecho. Vuelve mañana."), True)
        return False
    ruta.sort(key=lambda k: _distancia(p, BOCAS[CAMARAS.index(k)] if k in CAMARAS else k))
    veh = p.j.veh
    if not _calle(p) or p.j.veh is not veh or p.trabajo or p.mision:
        return False
    t = dict(tipo="saneamiento", tarea=tarea, mapa=p.mundo, zona=zona(p), control=posesion_estado.firma(p),
             ruta=ruta, pendiente={k: d[k] for k in ruta}, hecho=0, limite=None, tr_menu_j=True)
    if veh:
        t["veh"] = veh
    p.trabajo = t
    p.son("notificacion", cat="interfaz")
    return marcar(p)


def _cobrar(p, t):
    if not _mismo(p, t) or t["ruta"] or t["hecho"] <= 0:
        return ""
    tarea = t["tarea"]
    oficio = OFICIO.get(tarea, tarea)
    paga = round(t["hecho"] * AJ("paga") * p.mult_trabajo(oficio))
    clasificacion = descargar(p, t)
    p.terminar_trabajo(None)
    p.dar_dinero(paga)
    p.servicio_hecho(oficio, OFICIOS[oficio], base_pension=paga)
    p.son("mision_ok", cat="interfaz")
    texto = tr("Turno terminado. {trabajo}. Cobras {paga}.").format(trabajo=TAREAS[tarea], paga=euros(paga))
    return " ".join(filter(None, (texto, clasificacion)))


def descargar(p, t):
    if (t.get("tarea") != "basura" or not t.get("hecho") or t.get("descargado")
            or not p.cfg.v.get("recogida_selectiva", True) or not _mismo(p, t)
            or t["ruta"] or not _cerca(p, "vertedero")):
        return ""
    carga = t.get("clasificacion", {})
    mensaje = reciclaje_local.entregar(p, **carga)
    if mensaje:
        t["descargado"] = True
    return mensaje


def _clasificar(p, t, lugar, n):
    """Las bolsas identificadas conservan su destino. El separador distribuye el resto del contenido de calle."""
    pendientes = _estado(p).get("depositos", {}).get(lugar, {})
    carga = t.setdefault("clasificacion", dict.fromkeys(cubos_edificios.CLASES, 0))
    for k in carga:
        conocido = min(n, pendientes.get(k, 0))
        if conocido:
            pendientes[k] -= conocido
            carga[k] += conocido
            n -= conocido
    for i in range(n):
        carga[cubos_edificios.CLASES[(t["hecho"] + i) % len(carga)]] += 1


def _trabajar(p, t, maquina, camara=None):
    tarea = t["tarea"]
    if not _mismo(p, t) or tarea != _tarea(maquina) or p.j.veh is not t.get("veh"):
        return tr("El equipo no corresponde a este turno.")
    if p.j.veh and abs(p.j.veh.vel) > .5:
        return tr("Detén el vehículo para trabajar.")
    destino = _destino(t)
    if tarea == "alcantarilla":
        if camara != t["ruta"][0]:
            return tr("Baja a la red y ve a {sala}.").format(sala=NOMBRES[t["ruta"][0]])
    elif not _cerca(p, destino):
        return p.situar(*punto(p, destino), LUGARES[destino])
    if not t["ruta"]:
        p.son("basura_contenedor" if tarea == "basura" else "digestor_biogas", cat="interfaz")
        alivio = alivio_actividades.preparar(p, t)
        mensaje = _cobrar(p, t)
        alivio_actividades.terminar(p, alivio, bool(mensaje))
        return mensaje
    lugar = t["ruta"][0]
    d = _estado(p)[tarea]
    n = min(t["pendiente"][lugar], maquina["rendimiento"], d[lugar])
    if n <= 0 or not ML.consumir(p, maquina["id"]):
        return ""
    d[lugar] -= n
    if tarea == "basura":
        # Las bolsas retiradas dejan el cubo incluso si se apaga la opción a mitad del turno.
        _clasificar(p, t, lugar, n)
    t["hecho"] += n
    t["pendiente"][lugar] -= n
    if not t["pendiente"][lugar]:
        t["ruta"].pop(0)
    alivio = alivio_actividades.pasar(p, AJ("minutos") / 60)
    if not _mismo(p, t):
        return ""
    avance = tr("{lugar}. Has retirado {n}. Total del turno, {total}.").format(
        lugar=LUGARES[lugar], n=n, total=t["hecho"])
    if not t["ruta"] and tarea not in DESCARGA:
        mensaje = _cobrar(p, t)
        alivio_actividades.terminar(p, alivio)
        return avance + " " + mensaje
    marcar(p, hablar=False)
    if camara:
        return avance + " " + tr("Sigue en {sala}. Faltan {n} unidades.").format(
            sala=NOMBRES[t["ruta"][0]], n=t["pendiente"][t["ruta"][0]])
    return avance + " " + t["texto"]


def usar(p, ident):
    """Espacio, mando o menú. Solo consume equipo si el trabajo y el punto coinciden."""
    if not activo(p):
        return False
    maquina = next((m for m in ML.disponibles(p) if m["id"] == ident), None)
    if maquina is None:
        return False
    t = turno(p)
    if not t:
        empezar(p, _tarea(maquina))
        return True
    texto = _trabajar(p, t, maquina)
    if texto:
        p.decir(texto, True)
    return True

def _sumar(p, tarea, lugar, clase=None):
    d = _estado(p)[tarea]
    if clase and d[lugar] < AJ.entero("capacidad") and p.cfg.v.get("recogida_selectiva", True):
        conocidos = _estado(p).setdefault("depositos", {}).setdefault(lugar, {})
        conocidos[clase] = conocidos.get(clase, 0) + 1
    d[lugar] = min(max(1, AJ.entero("capacidad")), d[lugar] + 1)


def bolsa_casa(p):
    if activo(p):
        k = min(CUBOS, key=lambda k: _distancia(p, k))
        if _estado(p)["basura"][k] >= AJ.entero("capacidad"):
            _sumar(p, "barrer", RUTAS["barrer"][CUBOS.index(k)])
        else:
            _sumar(p, "basura", k, "resto")


def cisterna(p):
    if activo(p):
        _sumar(p, "cisterna", min(RUTAS["cisterna"], key=lambda k: _distancia(p, k)))


def _tirar(p, k):
    if not activo(p) or not _cerca(p, k) or p.j.veh or not p.cfg["limpieza_agua"]:
        return
    if _estado(p)["basura"][k] >= AJ.entero("capacidad"):
        p.decir(tr("El cubo está lleno. Busca otro o empieza la recogida."), True)
    elif p.limpieza_estado()["bolsa"]:
        _sumar(p, "basura", k, "reciclables")
        p.limpieza_vaciar_bolsa(False)


def _boca(p):
    return min(BOCAS, key=lambda k: _distancia(p, k))


def _barco(p):
    return p.mundo.tipo == "mar" and p.j.veh and p.j.veh.modelo.get("barco") and abs(p.j.veh.vel) <= .5


def bajar(p, acceso):
    if (not activo(p) or acceso not in BOCAS or not _cerca(p, acceso) or p.transicion or p.jus_preso()
            or p.rendido or getattr(p, "_combate_interior", None) or getattr(p, "pasajero", None) is not None):
        return False
    if p.j.veh and not _barco(p):
        p.decir(tr("Baja del vehículo antes de entrar en las galerías."), True)
        return False
    origen, j, veh = p.mundo, p.j, p.j.veh
    control = posesion_estado.firma(p)

    def vigente():
        return (p.mundo is origen and p.j is j and j.veh is veh and activo(p)
                and posesion_estado.firma(p) == control and p.app.pila and p.app.pila[-1] is galeria)

    def estado(nodo):
        d = _estado(p)
        if nodo in CAMARAS:
            n = d["alcantarilla"][nodo]
            texto = tr("Atasco, {n} unidades.").format(n=n) if n else tr("El agua corre libremente.")
        elif nodo == "colector":
            texto = tr("La corriente se bifurca entre la rejilla y la bomba.")
        else:
            texto = tr("Hay una escalera hasta la superficie.")
        t = turno(p)
        if t and t["tarea"] == "alcantarilla":
            texto += " " + tr("Objetivo, {sala}.").format(sala=NOMBRES[t["ruta"][0]])
        return texto

    def acciones(menu, nodo):
        t = turno(p)
        if not t or t["tarea"] != "alcantarilla" or nodo != t["ruta"][0]:
            return []

        def limpiar(m):
            if not vigente() or menu.nodo != nodo or t is not turno(p):
                return
            texto = _trabajar(p, t, m, camara=nodo)
            if vigente():
                menu.i = 0
                menu.refrescar(False)
                if texto:
                    p.decir(texto, True)

        return [Opcion(tr("Desatascar con {equipo}").format(equipo=ML.etiqueta(p, m["id"])),
                       lambda m=m: limpiar(m), callado=True,
                       ayuda=tr("Retiras los restos de esta cámara. Repite hasta que corra el agua."))
                for m in ML.disponibles(p) if _tarea(m) == "alcantarilla"]

    if not _calle(p) or p.mundo is not origen or p.j.veh is not veh:
        return False
    galeria = Galeria(p, acceso, vigente, acciones, estado)
    p.son("tunel_boca", cat="interfaz")
    p.app.abrir(galeria)
    return True


def _gps(p, k):
    if _calle(p):
        p.fijar_gps(*punto(p, k), LUGARES[k], radio=AJ("radio"))
        p.repetir_gps_suave()


def _mapa(p):
    def ops():
        d = _estado(p)
        filas = []
        for k in (*BOCAS, *CUBOS, "vertedero", "basura", "parque", "limpieza"):
            texto = p.situar(*punto(p, k), LUGARES[k])
            if k in CUBOS:
                texto += ". " + tr("Bolsas, {n} de {maximo}").format(n=d["basura"][k], maximo=AJ.entero("capacidad"))
            if k in RUTAS["cisterna"]:
                texto += ". " + tr("Aguas residuales, {n} de {maximo}").format(n=d["cisterna"][k], maximo=AJ.entero("capacidad"))
            filas.append(Opcion(texto, lambda k=k: _gps(p, k), ayuda=tr("Intro marca este punto en el GPS.")))
        return filas
    p.app.abrir(Menu(p.app, tr("Saneamiento en {mapa}").format(mapa=p.mundo.nombre), ops))


def _encargos(p):
    d = _estado(p)
    tareas = TAREAS if not p.j.veh else [_tarea(m) for m in ML.disponibles(p)]
    filas = []
    for tarea in tareas:
        n = sum(d[tarea].values())
        oficio = OFICIO.get(tarea, tarea)
        salario = euros(round(n * AJ("paga") * p.mult_trabajo(oficio)))
        texto = tr("{trabajo}. {n} unidades. {salario}. Turnos completos, {turnos}").format(
            trabajo=TAREAS[tarea], n=n, salario=salario, turnos=p.servicios_de(oficio))
        filas.append(Opcion(texto, lambda tarea=tarea: empezar(p, tarea), ayuda=AYUDA[tarea]))
    if not filas:
        filas.append(Opcion(tr("Baja del vehículo para consultar todos los turnos."),
                            ayuda=tr("Cada máquina de trabajo ofrece su propio turno.")))
    return filas


def abrir(p):
    if not activo(p):
        return
    origen = p.mundo

    def volver_gps():
        if _calle(p):
            p.enfocar_objetivo()

    def dejar():
        if turno(p):
            p.terminar_trabajo(tr("Dejas el turno sin cobrar. La cuadrilla recoge la carga pendiente."))
            menu.refrescar(False)

    def realizar(ident):
        if p.mundo is origen and turno(p):
            usar(p, ident)
            menu.refrescar(False)

    def bolsa(k):
        _tirar(p, k)
        menu.refrescar(False)

    def ops():
        if not activo(p) or p.mundo is not origen:
            return []
        filas = []
        t = turno(p)
        if t:
            if t["tarea"] != "alcantarilla":
                for m in ML.disponibles(p):
                    if _tarea(m) == t["tarea"]:
                        nombre = (tr("Usar {equipo}").format(equipo=ML.etiqueta(p, m["id"])) if t["ruta"]
                                  else tr("Descargar en {lugar}").format(lugar=LUGARES[_destino(t)]))
                        filas.append(Opcion(nombre, lambda i=m["id"]: realizar(i), callado=True, ayuda=AYUDA[t["tarea"]]))
            filas.append(Opcion(t["texto"], volver_gps, ayuda=tr("Intro retoma el GPS del turno. O repite el objetivo cuando estés en la calle.")))
            filas.append(Opcion(tr("Terminar el turno sin cobrar"), dejar, ayuda=tr("La cuadrilla se ocupa de la carga pendiente.")))
        acceso = _boca(p)
        if _cerca(p, acceso):
            filas.append(Opcion(tr("Bajar por {acceso}").format(acceso=LUGARES[acceso]), lambda: bajar(p, acceso),
                                ayuda=tr("Recorre las galerías a pie. Elige un ramal con las flechas y pulsa Intro para seguirlo.")))
        if not p.j.veh and p.cfg["limpieza_agua"] and p.limpieza_estado()["bolsa"]:
            for k in CUBOS:
                if _cerca(p, k):
                    filas.append(Opcion(tr("Dejar la bolsa de la pesca en {nombre}").format(nombre=LUGARES[k]), lambda k=k: bolsa(k),
                                        ayuda=tr("Entregas la bolsa sin cobrar, como buena acción. Ocupa un sitio en el cubo.")))
        filas.append(Opcion(tr("Localizar cubos, alcantarillas y lugares de trabajo"), lambda: _mapa(p),
                            ayuda=tr("Elige el destino. Al llegar, abre de nuevo Saneamiento para bajar o utilizar el equipo.")))
        if informe := cubos_edificios.resumen(p):
            filas.append(Opcion(informe, ayuda=tr("Consulta el último recorrido del camión municipal.")))
        filas.extend(reciclaje_local.opciones(p))
        filas.append(ML.opcion(p))
        filas.append(productos_limpieza.inventario(p))
        if not t:
            filas.extend(_encargos(p))
        return filas
    menu = Menu(p.app, tr("Saneamiento y limpieza municipal"), ops)
    p.app.abrir(menu)


def opciones_empleo(p):
    if not activo(p):
        return []
    return [Opcion(tr("Saneamiento y limpieza municipal"), lambda: abrir(p),
                   ayuda=tr("Turnos de recogida de basura, alcantarillado, barrido, jardinería y limpieza. Incluye equipo de mano y vehículos."))]


def menu_j(p):
    if activo(p) and (turno(p) or (not p.trabajo and not p.vuelo_trabajo and ML.vehiculo(p))):
        abrir(p)
        return True
    return False


def maquinas_casa(casa, l, faltan, obtener_menu):
    """Las máquinas completan las mismas tareas que una limpieza a mano."""
    p = casa.p
    if not activo(p) or p.j.veh:
        return []
    equivalencias = {"aspirar": ("barrer", "polvo"), "pulir": ("fregar",), "barrer": ("barrer",)}

    def hacer(m, tareas):
        menu = obtener_menu()
        if (not activo(p) or not casa.activa() or l.id not in casa.mias() or p.j.veh
                or not p.app.pila or p.app.pila[-1] is not menu or not any(f in menu.opciones for f in lista)):
            return
        pendientes = [t for t in tareas if casa.suciedad(l.id, t) > 0]
        if pendientes and ML.consumir(p, m["id"]):
            texto = casa.limpiar(l, pendientes, rendimiento=m["rendimiento"])
            menu.refrescar(False)
            p.decir(texto, True)

    lista = []
    for m in ML.disponibles(p):
        tareas = [t for t in faltan if t["id"] in equivalencias.get(_tarea(m), ())]
        if tareas:
            texto = tr("Usar {equipo}").format(equipo=ML.etiqueta(p, m["id"]))
            lista.append(Opcion(texto, lambda m=m, tareas=tareas: hacer(m, tareas), callado=True,
                                ayuda=tr("Completa estas tareas con un uso del equipo. {tareas}").format(tareas=", ".join(t["nombre"] for t in tareas))))
    return lista + productos_limpieza.tareas_casa(casa, l, faltan, obtener_menu)
