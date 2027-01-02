"""Directorio, visitas y mesas abiertas del barrio. La participación siempre es voluntaria."""
import math
from types import MappingProxyType
import webbrowser

from . import acceso_vehiculo, ciclo_vida as C, comunidades_datos as CD, discernimiento as D, encuentros, epocas
from . import espiritu_estado as E, estado_infancia, estres_personas as EP, iglesias, posesion_estado, reloj_epocas
from . import refugios_epocas, programa_diario as PD, llamadas_comunidad as LC
from .permiso_comunidades import activo as _activo, vigencia as _vigencia
from .i18n import tr
from .menus import Menu, Opcion


# El destino que se anuncia y se abre nunca viene de datos editables ni del guardado.
LECTURAS = MappingProxyType({
    "cristiana": "https://www.biblegateway.com/",
    "musulmana": "https://quran.com/",
    "judia": "https://www.sefaria.org/texts/Tanakh",
    "hindu": "https://heritage.iitk.ac.in/gitasupersite",
    "budista": "https://suttacentral.net/pitaka/sutta",
    "humanista": "https://humanists.international/what-is-humanism/the-amsterdam-declaration/",
    "cultural": "https://www.gutenberg.org/",
})


def sede(p, l):
    """Las iglesias existentes conservan su entrada y su horario propios."""
    return bool(l.get("sede_comunitaria") and _activo(p))


def _sedes(p):
    return PD.sedes(p)


def _aqui(p, l, radio_pie=7):
    if (p.mundo.id != l.mapa or p.lugares.get(l.id) is not l or epocas.motivo_destino(p, l)
            or not encuentros.local_abierto(p, l)[0]):
        return False
    v = p.j.veh
    if v and (not p.truco_en_vehiculo_al_sitio() or v.muerto or abs(v.vel) > 3):
        return False
    if math.dist(p.pos(), (l.x, l.y)) > acceso_vehiculo.radio(p, l, 16 if v else radio_pie):
        return False
    ig = iglesias.templo(l)
    return ig is None or p.igl_abierta(ig)


def _registro(p, grupo):
    c = C.cuerpo(p)
    return c.setdefault("visitas_comunitarias", {}).setdefault(reloj_epocas.epoca(p), {}).setdefault(grupo["id"], {})


def _faltan(p, grupo):
    return (grupo["dia"] - p.dia) % grupo["cada"]


def _anuncio(p, grupo):
    dias = _faltan(p, grupo)
    if not dias:
        return tr("Hoy se celebra {fiesta}.").format(fiesta=grupo["fiesta"])
    return tr("{fiesta} se celebra el día {dia}.").format(fiesta=grupo["fiesta"], dia=p.dia + dias)


def _archivo(p, grupo):
    memoria = p.j.comunidad.bienestar.get("fiestas_1929", {})
    if reloj_epocas.epoca(p) == "presente" and grupo["id"] in memoria:
        return tr("El archivo del barrio conserva el programa de {fiesta} que ayudaste a organizar en 1929.").format(
            fiesta=grupo["fiesta"])
    return ""


def _lectura(p, grupo, permiso):
    url = LECTURAS[grupo["id"]]

    def abrir():
        if not permiso(confirmacion):
            return
        p.app.cerrar(confirmacion)
        try:
            ok = webbrowser.open_new_tab(url)
        except (OSError, webbrowser.Error):
            ok = False
        if not ok:
            p.decir(tr("No se pudo abrir el navegador. La dirección es {url}.").format(url=url), True)

    def cancelar():
        if p.app.pila and p.app.pila[-1] is confirmacion:
            p.app.cerrar(confirmacion)

    confirmacion = Menu(p.app, tr("¿Abrir {titulo} en tu navegador? {url}").format(
        titulo=grupo["lectura"], url=url), [
            Opcion(tr("Cancelar"), cancelar, ayuda=tr("Regresa sin abrir ninguna página.")),
            Opcion(tr("Abrir la página externa"), abrir, ayuda=url)])
    p.app.abrir(confirmacion)


def _transcurrir(p, minutos, menu, permiso):
    completados, valido = 0., True

    def tiempo(minutos, dt=0.):
        nonlocal completados, valido
        valido = valido and bool(permiso(menu))
        completados += max(0., minutos)

    eventos = p.eventos
    menu._en_actividad = True
    eventos.escuchar("tiempo", tiempo)
    try:
        p.pasar_horas(minutos / 60.)
    finally:
        eventos.dejar("tiempo", tiempo)
        menu._en_actividad = False
    return valido and permiso(menu) and completados >= minutos - 1e-7


def _participar(p, grupo, l, fiesta, menu, permiso):
    if not permiso(menu) or getattr(menu, "_en_actividad", False):
        return False
    clave, dia = ("fiesta" if fiesta else "visita"), p.dia
    registro = _registro(p, grupo)
    if registro.get(clave) == dia or (fiesta and _faltan(p, grupo)):
        return False
    minutos = grupo["minutos_fiesta" if fiesta else "minutos"]
    alivio = EP.preparar_alivio(p)
    if (not _transcurrir(p, minutos, menu, permiso) or registro is not _registro(p, grupo)
            or registro.get(clave) == dia):
        return False
    registro[clave] = dia
    if fiesta and reloj_epocas.epoca(p) == "1929":
        p.j.comunidad.bienestar.setdefault("fiestas_1929", {})[grupo["id"]] = dia
    p.cambiar_animo(grupo["animo"])
    EP.aliviar_actividad(p, alivio)
    menu.refrescar(False)
    _relatar(p, grupo, l, grupo["celebracion" if fiesta else "texto"])
    return True


def _programa(p, grupo, l, presencial):
    vigente = _vigencia(p)

    def permiso(menu):
        return (vigente(menu) and any(f is grupo and lugar is l for f, lugar in _sedes(p))
                and (not presencial or _aqui(p, l)))

    def ruta():
        if permiso(m):
            p.gps_a_lugar(l, elegido=True)

    def opciones():
        filas = []
        if presencial:
            registro = _registro(p, grupo)
            for fiesta in (False, True):
                if fiesta and _faltan(p, grupo):
                    continue
                nombre = grupo["fiesta" if fiesta else "actividad"]
                minutos = grupo["minutos_fiesta" if fiesta else "minutos"]
                if registro.get("fiesta" if fiesta else "visita") == p.dia:
                    filas.append(Opcion(tr("{nombre}. Ya participaste hoy.").format(nombre=nombre),
                                        ayuda=tr("Puedes volver en la próxima convocatoria.")))
                else:
                    filas.append(Opcion(tr("{nombre}, {n} minutos").format(nombre=nombre, n=minutos),
                        lambda f=fiesta: _participar(p, grupo, l, f, m, permiso),
                        ayuda=tr("Compartes tiempo con el barrio. Al terminar mejora tu ánimo y se reduce el estrés. No hay cuota ni afiliación.")))
        else:
            filas.append(Opcion(tr("Marcar {lugar} en el GPS").format(lugar=l.nombre), ruta,
                                 ayuda=tr("Ve en persona y pulsa Intro en la puerta para participar.")))
            if grupo["id"] in LECTURAS:
                filas.append(_opcion_diaria(p, grupo, l, False, permiso, lambda: m))
        filas.append(Opcion(_anuncio(p, grupo), ayuda=tr("Las jornadas siguen el calendario ficticio del barrio. Las fechas no corresponden al calendario religioso real.")))
        memoria = _archivo(p, grupo)
        if memoria:
            filas.append(Opcion(memoria, ayuda=memoria))
        if grupo["id"] in LECTURAS:
            filas.append(Opcion(tr("Lectura en internet. {nombre}").format(nombre=grupo["lectura"]),
                                 lambda: _lectura(p, grupo, permiso) if permiso(m) else None,
                                 ayuda=tr("Primero oirás la dirección y podrás cancelar. El navegador usa tu conexión a internet.")))
        return filas

    m = Menu(p.app, l.nombre, opciones, intro=l.desc)
    p.app.abrir(m)


def menu_comunidades(p):
    """El directorio permite buscar direcciones y leer. Las actividades se hacen en la sede."""
    if not _activo(p):
        p.decir(tr("Los encuentros solo están disponibles en una partida local con las visitas activadas y libertad de movimiento."), True)
        return False
    vigente = _vigencia(p)

    def elegir(grupo, l):
        if vigente(m) and any(f is grupo and lugar is l for f, lugar in _sedes(p)):
            _programa(p, grupo, l, False)

    opciones = [Opcion(tr("{sede}, {ciudad}. {acto}").format(sede=l.nombre, ciudad=p.mapas[l.mapa].nombre,
                acto=_anuncio(p, g)), lambda g=g, l=l: elegir(g, l), ayuda=g["nombre"] + ". " + l.desc)
                for g, l in sorted(_sedes(p), key=lambda par: (par[1].mapa != p.mundo.id, _faltan(p, par[0])))]
    if not opciones:
        p.decir(tr("No hay sedes disponibles en esta época."), True)
        return False
    m = Menu(p.app, tr("Comunidades del barrio"), opciones,
             intro=tr("Todas las visitas son voluntarias. Las fiestas siguen el calendario del juego."))
    p.app.abrir(m)
    return True


def _comedor(p, l, comprar, vigente, origen):
    def factor():
        return (3. if l.get("caro") else 1.) * p.mercado("comida", l.id)

    def pedir(plato, precio):
        if (not vigente(menu) or not _aqui(p, l) or not any(c is plato for c in CD.platos(p))
                or precio != int(plato["precio"] * factor())):
            return
        # Un pedido por selección. Cerrar antes de pagar invalida el botón ya pulsado.
        p.app.cerrar(menu)
        if not vigente(origen) or not _aqui(p, l) or not any(c is plato for c in CD.platos(p)):
            return
        actual = factor()
        if precio == int(plato["precio"] * actual):
            comprar(p, plato, actual)()

    def opciones():
        filas = []
        for c in CD.platos(p):
            precio = int(c["precio"] * factor())
            filas.append(Opcion(tr("{nombre}, {precio} euros").format(nombre=c["nombre"], precio=precio),
                lambda c=c, precio=precio: pedir(c, precio), ayuda=c["desc"]))
        return filas

    menu = Menu(p.app, tr("Mesa comunitaria"), opciones,
                intro=tr("Elige cualquier plato. F1 anuncia sus ingredientes y preparación. El pedido se consume al pagar."))
    p.app.abrir(menu)


def opciones_lugar(p, l, menu, comprar):
    asamblea = getattr(getattr(p, "sis", None), "cabildos", None)
    filas = asamblea.opciones_lugar(l, menu) if asamblea is not None else []
    sirve_comida = l.tipo in ("comida", "pizzeria", "bar", "taberna", "heladeria")
    if not sirve_comida and not (l.get("sede_comunitaria") or iglesias.templo(l)):
        return filas
    if not _activo(p):
        return filas
    grupo = next((f for f, lugar in _sedes(p) if lugar is l), None)
    vigente = _vigencia(p)
    if l.get("sede_comunitaria") or iglesias.templo(l):
        filas.extend(refugios_epocas.opciones(p, permiso=lambda: _activo(p) and _aqui(p, l)))
    diaria = grupo or PD.grupo_de(p, l)
    if diaria and diaria["id"] in LECTURAS:
        def aqui(m):
            return vigente(m) and _aqui(p, l)
        filas.append(_opcion_diaria(p, diaria, l, True, aqui, lambda: menu))
    if grupo is None and not sirve_comida:
        return filas
    if grupo:
        def visitar():
            if vigente(menu) and _aqui(p, l):
                _programa(p, grupo, l, True)
        filas.append(Opcion(tr("Actividades y celebraciones del barrio"), visitar, ayuda=_anuncio(p, grupo)))
    if any(CD.platos(p)):
        def comer():
            if vigente(menu) and _aqui(p, l):
                _comedor(p, l, comprar, vigente, menu)
        filas.append(Opcion(tr("Mesa comunitaria"), comer,
                            ayuda=tr("Platos halal, kosher, vegetarianos, veganos y sin cerdo ni alcohol. Elige libremente en cada visita.")))
    return filas


def anunciar(sistema, l, menu=None):
    """Una sola llamada local por acto. La radio y el teléfono no trasladan al oyente."""
    p = sistema.p
    if (l is None or not (l.get("sede_comunitaria") or iglesias.templo(l)) or not _activo(p)
            or not _aqui(p, l, radio_pie=12) or not p.app.pila or p.app.pila[-1] is not (menu or p)):
        return
    grupo = PD.grupo_de(p, l)
    nombre = grupo and PD.en_sesion(p, grupo, l)
    marca = (id(p.j), p.dia, l.id, int(p.reloj // 60))
    if not nombre or sistema.avisos_actos.get(l.id) == marca:
        return
    sistema.avisos_actos[l.id] = marca
    if grupo["id"] in LC.SENALES:
        sistema.llamada.sonar(l, grupo["id"])
    if menu is not None:
        return
    aviso = LC.aviso(grupo["id"])
    anuncio = tr("{lugar}. En curso, {nombre}. Pulsa Intro para consultar el programa diario.").format(
        lugar=l.nombre, nombre=nombre)
    p.decir(" ".join(filter(None, (aviso, anuncio))))


def _presentes(p, l):
    rutas = p.sis.interiores_fisicos.visitas.rutas
    return ((q, r) for q, r in rutas.items() if r["lugar"] is l and not r["persigue"] and q in p.personas
            and q.activo and not q.hostil and getattr(q, "_visita_local", None) == "dentro")


def _asistentes(p, l):
    return [q.nombre for q, _ in _presentes(p, l)]


def _relatar(p, grupo, l, escena):
    """Solo al concluir el acto presencial puede un asistente pedir que le enseñen."""
    ident = grupo["id"]
    if ident in CD.CULTOS or ident == "humanista":
        visitas = p.sis.interiores_fisicos.visitas
        for q, ruta in _presentes(p, l):
            if (ruta.get("oficio") or ruta.get("salir") or ruta.get("cita") or not visitas._libre(q)
                    or getattr(q, "inconsciente", False) or D.AZAR.random() >= .35):
                continue
            postura = D.iniciativa()
            guia = next((a for a, turnos in _presentes(p, l) if a is not q and D.doctrina(a) == ident
                         and not turnos.get("salir") and visitas._libre(a) and not getattr(a, "inconsciente", False)), None)
            if D.transmitir(p, q, ident, postura, guia=guia):
                escena += " " + tr("Al terminar, {persona} pide aprender esta costumbre y la practica con integrantes de la {grupo}.").format(
                    persona=q.nombre, grupo=grupo["nombre"])
                break
    p.decir(escena, True)


def _opcion_diaria(p, grupo, l, presencial, permiso, origen):
    def abrir():
        if permiso(origen()) and PD.grupo_de(p, l) is grupo:
            _programa_diario(p, grupo, l, presencial, permiso)

    texto = tr("Programa diario")
    actual = PD.en_sesion(p, grupo, l)
    if actual:
        texto += tr(". En curso, {nombre}.").format(nombre=actual)
    return Opcion(texto, abrir, ayuda=tr("Horarios ficticios de hoy, en hora local. La participación es voluntaria y presencial."))


def _programa_diario(p, grupo, l, presencial, permiso):
    dia = p.dia
    llamada = p.sis.cabildos.llamada if presencial and grupo["id"] in LC.SENALES else None

    def escuchar():
        if llamada and valido(m) and not getattr(m, "_en_actividad", False):
            llamada.alternar(l, grupo["id"])

    def valido(menu):
        return (permiso(menu) and dia == p.dia and PD.grupo_de(p, l) is grupo
                and (not presencial or _aqui(p, l)))

    def elegir(h, escena, espera):
        if not valido(m) or getattr(m, "_en_actividad", False):
            return
        if not presencial:
            p.decir(escena, True)
            return
        registro = _registro(p, grupo)
        clave = "acto_" + str(h)
        falta = h * 60 - p.reloj
        if registro.get(clave) == dia:
            return
        if espera:
            if falta > 0 and _transcurrir(p, falta, m, valido):
                if llamada:
                    anunciar(p.sis.cabildos, l, m)
                m.refrescar()
            return
        if not -15 < falta <= 0:
            return
        alivio = EP.preparar_alivio(p)
        if (_transcurrir(p, 15, m, valido) and registro is _registro(p, grupo)
                and registro.get(clave) != dia):
            registro[clave] = dia
            p.cambiar_animo(2)
            EP.aliviar_actividad(p, alivio)
            m.refrescar(False)
            _relatar(p, grupo, l, escena)

    def opciones():
        filas = []
        visitas = C.cuerpo(p).get("visitas_comunitarias", {})
        registro = visitas.get(reloj_epocas.epoca(p), {}).get(grupo["id"], {})
        for h, nombre, escena in PD.actos(p, grupo, l):
            etiqueta = f"{h:02d}:00. {nombre}. "
            accion = None
            if registro.get("acto_" + str(h)) == dia:
                etiqueta += tr("Ya has asistido.")
            elif p.reloj >= h * 60 + 15:
                etiqueta += tr("Inscripción cerrada.")
            elif p.reloj < h * 60:
                etiqueta += tr("Esperar hasta el comienzo.") if presencial else tr("Próxima sesión.")
                accion = lambda h=h, e=escena: elegir(h, e, True)
            else:
                etiqueta += tr("Participar durante 15 minutos.") if presencial else tr("En curso.")
                accion = lambda h=h, e=escena: elegir(h, e, False)
            if not presencial:
                accion = lambda h=h, e=escena: elegir(h, e, False)
            filas.append(Opcion(etiqueta, accion, ayuda=escena))
        if llamada:
            filas.append(Opcion(lambda: llamada.opcion(grupo["id"]), escuchar, ayuda=tr(
                "Pulsa Intro para escuchar o detener el sonido. Al salir del programa se detiene.")))
        if presencial and PD.en_sesion(p, grupo, l):
            presentes = _asistentes(p, l)
            if presentes:
                filas.append(Opcion(tr("Vecinos presentes. {nombres}.").format(nombres=", ".join(presentes))))
        return filas

    intro = (tr("Puedes esperar hasta el comienzo o unirte durante los primeros 15 minutos. Cada sesión mejora tu ánimo y alivia el estrés una vez al día.")
             if presencial else tr("Pulsa Intro para escuchar una descripción. Acude en persona durante los primeros 15 minutos para participar."))
    m = Menu(p.app, l.nombre, opciones, intro=intro, al_cerrar=llamada.parar if llamada else None)
    p.app.abrir(m)
    if llamada and valido(m):
        anunciar(p.sis.cabildos, l, m)
