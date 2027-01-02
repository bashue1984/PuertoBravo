"""Huéspedes de un edificio. La casa, el negocio y la parcela conservan sus propios indicadores."""
from math import ceil
from zlib import crc32

from . import catalogo_fauna as CF, cuaderno_campo as C, edificios, espiritu_estado, estado_redes, fauna_viva
from .i18n import tr
from .menus import Menu, Opcion


def _activo(p):
    return (estado_redes.disponible(p) and p.cfg.v.get("fauna_viva", True)
            and p.cfg.v.get("plagas_interiores", True) and espiritu_estado.local(p))


def _reglas(p):
    return next((d for d in p.datos.get("plagas_interiores", ()) if isinstance(d, dict) and d.get("id") == "interiores"), {})


def _n(r, k):
    n = r.get(k)
    return n if type(n) is int and 1 <= n <= 365 else 1


def _grupo(r, clave):
    lista = r.get(clave)
    return [k for k in lista if isinstance(k, str) and k] if isinstance(lista, list) else []


def _casas(p):
    return C.archivo(p).setdefault("interiores", {})


def _tiene_camas(l):
    return l.tipo in ("casa", "casa_pareja", "hotel", "motel", "hospital", "prision", "residencia") or l.id in ("hotel", "mf_prision")


def _limpieza(p, l, d, r):
    """No hay un segundo contador donde ya se limpia por tareas o por encargo."""
    if l.tipo == "casa" and l.id in p.j.propiedades:
        casa = p.sis.casa_limpia
        return False, casa.activa() and casa.media(l.id) >= _n(r, "suciedad")
    local = p.j.locales.get(l.id) or {}
    gestionado = l.id in p.j.propiedades and (l.tipo == "negocio" or l.id in p.j.negocios_vivos.limpieza)
    if gestionado or local.get("modo") in ("propio", "comprado"):
        nv = p.sis.negocios_vivos
        return False, nv.activo() and nv.limpieza(l) <= 100 - _n(r, "suciedad")
    # Los demás edificios tienen un turno de limpieza. El jugador puede adelantarlo en persona.
    transcurrido = max(0, p.dia - d["limpieza"])
    periodo = _n(r, "dias_servicio")
    if transcurrido >= periodo:
        d["limpieza"] = p.dia - transcurrido % periodo
        d["animales"].clear()
    return True, p.dia - d["limpieza"] >= _n(r, "dias_polvo")


def _ocupante(p, l):
    if l.tipo == "casa":
        if p.j.convive and p.j.convive_casa == l.id:
            pers = p.conviviente()
            if pers:
                return pers["nombre"]
        if l.id in p.j.propiedades:
            return ""
        return tr("Un residente")
    personal = p.j.ciclo_vida.get("personal_lugares", {}).get(repr((l.mapa, l.id, "personal")), {})
    cuerpo = personal.get("cuerpo", {})
    if cuerpo.get("muerto") or cuerpo.get("desaparecido"):
        return ""
    ficha = personal.get("ficha", {})
    return " ".join(filter(None, (ficha.get("nombre"), ficha.get("apellido")))) or tr("Alguien del personal")


def _resolver(p, l, d, f, semilla):
    """Una visita pendiente termina una sola vez. Las mascotas de los vecinos no son capturas tuyas."""
    quien = _ocupante(p, l)
    clave = f["id"]
    if not quien:
        accion = "sale"
    else:
        opciones = ["estudia", "suelta", "caza"]
        if f.get("adoptable"):
            opciones.append("adopta")
        if f["raciones"]:
            opciones.append("come")
        accion = opciones[semilla % len(opciones)]
    if accion in ("adopta", "estudia"):
        historial = d.setdefault(accion, {})
        historial[clave] = historial.get(clave, 0) + 1
    d["ultimo"] = dict(accion=accion, quien=quien, id=clave, dia=p.dia)


def _informe(p, d):
    u = d.get("ultimo")
    if not u:
        return ""
    mensajes = {
        "adopta": tr("{quien} adopta un animal como mascota. Especie, {nombre}."),
        "estudia": tr("{quien} estudia el animal y lo devuelve al campo. Especie, {nombre}."),
        "suelta": tr("{quien} devuelve el animal al campo. Especie, {nombre}."),
        "sale": tr("El animal ha vuelto a salir. Especie, {nombre}."),
        "caza": tr("{quien} da caza al animal. Especie, {nombre}."),
        "come": tr("{quien} caza el animal y lo cocina para cenar. Especie, {nombre}."),
    }
    especie = CF.ficha(p, u["id"]).get("nombre", u["id"])
    return tr("Día {dia}. {texto}").format(dia=u["dia"], texto=mensajes[u["accion"]].format(quien=u["quien"], nombre=especie))


def registro(p, l):
    """Una ficha por dirección. Los menús comparten la población y cada día tiene una sola llegada."""
    r = _reglas(p)
    d = _casas(p).setdefault(l.id, {"animales": {}, "limpieza": p.dia})
    animales = d["animales"]
    manual, sucio = _limpieza(p, l, d, r)
    d["manual"], d["sucio"] = manual, sucio
    if not sucio:
        animales.clear()
    semilla = crc32(l.id.encode("utf8"))
    if sucio and d.get("plaga") != p.dia:
        d["plaga"] = p.dia
        seleccion = _grupo(r, "plagas")
        if seleccion:
            seleccion = [seleccion[0], seleccion[(semilla + p.dia) % len(seleccion)]]
        if _tiene_camas(l):
            seleccion += _grupo(r, "camas")
        for k in seleccion:
            f = CF.ficha(p, k)
            if f and f["desde"] <= estado_redes.era(p) <= f["hasta"]:
                animales.setdefault(k, 1)
    if d.get("dia") == p.dia:
        return d
    d["dia"] = p.dia
    if "visita" in d:
        f = CF.ficha(p, d["visita"]["id"])
        for presa in f.get("presas", ()):
            if animales.pop(presa, None):
                break
    if "visita" in d and p.dia - d["visita"]["dia"] >= _n(r, "dias_visita"):
        v = d.pop("visita")
        f = CF.ficha(p, v["id"])
        if f:
            _resolver(p, l, d, f, crc32(f"{l.id}:{v['dia']}".encode("utf8")))
    periodo = _n(r, "dias_reptil")
    especies = _grupo(r, "reptiles")
    if especies and "visita" not in d and (p.dia + semilla) % periodo == 0:
        clave = especies[((p.dia + semilla) // periodo) % len(especies)]
        f = CF.ficha(p, clave)
        if f and f["desde"] <= estado_redes.era(p) <= f["hasta"]:
            d["visita"] = dict(id=clave, dia=p.dia)
    return d


def _conocidos(p):
    era = estado_redes.era(p)
    for lid in _casas(p):
        l = p.lugares.get(lid)
        if l is not None and int(getattr(p.mapas.get(l.mapa), "epoca", None) or 2026) == era:
            yield l


def dia(p):
    if _activo(p):
        for l in _conocidos(p):
            registro(p, l)


def _poblacion(d):
    animales = dict(d["animales"])
    if "visita" in d:
        animales[d["visita"]["id"]] = 1
    return animales


def _fila(p, clave, cuantos, retirar, presente):
    """La disponibilidad se comprueba al abrir la especie y otra vez al actuar."""
    especie = CF.ficha(p, clave)
    titulo = tr("{nombre}. Ejemplares, {n}").format(nombre=especie["nombre"], n=cuantos())

    def disponibles():
        return cuantos() if presente() else 0

    def tomar():
        return bool(disponibles() and retirar())

    def abrir():
        if p.app.pila and fila in getattr(p.app.pila[-1], "opciones", ()) and disponibles():
            p.son(CF.sonido(especie), cat="interfaz", vol=.45)
            p.app.abrir(Menu(p.app, especie["nombre"], lambda: fauna_viva.opciones_encuentro(p, clave, disponibles, tomar)
                             if disponibles() else [Opcion(tr("No quedan ejemplares."))]))

    fila = Opcion(titulo, abrir, ayuda=tr("Examina el animal y elige qué hacer. Si lo retiras, desaparece de este lugar."))
    return fila


def opciones_lugar(p, l, origen):
    if (not origen.escapable or not _activo(p) or not edificios.es_edificio(l) or l.mapa != p.mundo.id
            or p.lugares.get(l.id) is not l or getattr(p, "_local", None) is not l
            or l.tipo in ("casa", "casa_pareja") and getattr(origen, "_hogar_compartido", None) is not l):
        return []
    app, j, mundo = p.app, p.j, p.mundo
    sede = p.lugares.get(l.get("edificio_id")) or l
    d = registro(p, sede)

    def presente():
        return (p.j is j and p.mundo is mundo and _activo(p) and fauna_viva.activo(p)
                and p._local is l and origen in app.pila and _casas(p).get(sede.id) is d)

    def fila(k):
        def cuantos():
            return _poblacion(registro(p, sede)).get(k, 0)

        def retirar():
            if d.get("visita", {}).get("id") == k:
                d.pop("visita")
            else:
                d["animales"].pop(k)
            return True

        return _fila(p, k, cuantos, retirar, presente)

    def limpiar():
        if not presente() or app.pila[-1] is not menu or not registro(p, sede)["manual"] or not d["sucio"]:
            return
        d["limpieza"] = p.dia
        registro(p, sede)
        p.son("barrer_casa", cat="interfaz", vol=.6)
        p.pasar_horas(_n(_reglas(p), "minutos") / 60)
        if presente() and app.pila[-1] is menu:
            menu.refrescar(False)
            p.decir(tr("Has limpiado el edificio. Ya no quedan plagas."), True)

    def filas():
        if not presente():
            return []
        animales = _poblacion(registro(p, sede))
        ops = [fila(k) for k in animales if CF.ficha(p, k)]
        if d["sucio"] and d["manual"]:
            ops.append(Opcion(tr("Limpiar el edificio. Minutos, {n}").format(n=_n(_reglas(p), "minutos")), limpiar,
                              ayuda=tr("Retira las plagas de este edificio sin molestar al reptil de visita.")))
        elif d["sucio"]:
            ops.append(Opcion(tr("Haz una limpieza a fondo desde el menú de la casa o del negocio.")))
        if d.get("ultimo"):
            ops.append(Opcion(_informe(p, d)))
        for k, n in d.get("adopta", {}).items():
            ops.append(Opcion(tr("Mascotas de los vecinos. {especie}, {n}").format(especie=CF.ficha(p, k).get("nombre", k), n=n)))
        for k, n in d.get("estudia", {}).items():
            ops.append(Opcion(tr("Estudios de los vecinos. {especie}, {n}").format(especie=CF.ficha(p, k).get("nombre", k), n=n)))
        return ops or [Opcion(tr("No hay plagas ni animales de visita."), ayuda=tr("Busca plagas y reptiles de paso. Una limpieza a fondo elimina las plagas."))]

    def abrir():
        nonlocal menu
        if presente() and app.pila[-1] is origen and entrada in origen.opciones:
            menu = Menu(app, sede.nombre, filas)
            app.abrir(menu)

    titulo = tr("Fauna del edificio. Ejemplares, {n}").format(n=sum(_poblacion(d).values()))
    entrada = Opcion(titulo, abrir, ayuda=tr("Busca plagas y reptiles de paso. Una limpieza a fondo elimina las plagas."))
    menu = None
    return [entrada]


def parcela(s):
    """Las capturas reducen el mismo daño que la inspección y los tratamientos."""
    p = s.p
    if not _activo(p) or not s.si() or not p.parcela_tiene() or not s.st.plaga_vista or s.plaga() <= 0:
        return []
    r, cultivo, siembra = _reglas(p), p.parcela_cultivo(), p.parcela().get("siembra", 0)
    especies = _grupo(r, "cultivo")
    if not cultivo or not especies or type(siembra) is not int:
        return []
    clave = especies[siembra % len(especies)]
    if not CF.ficha(p, clave):
        return []
    puntos = _n(r, "por_captura")
    j, mundo = p.j, p.mundo

    def vigente():
        return (p.j is j and p.mundo is mundo and _activo(p) and s.si() and s.st.plaga_vista
                and p.parcela_tiene() and p.parcela_cultivo() is cultivo and p.parcela().get("siembra") == siembra)

    def retirar():
        s.st.plaga = max(0., s.plaga() - puntos)
        s.st.plaga_vista = s.st.plaga > 0
        return True

    return [_fila(p, clave, lambda: ceil(s.plaga() / puntos), retirar, vigente)]


def opciones(p):
    if not _activo(p):
        return []
    j, mundo = p.j, p.mundo

    def vigente():
        return p.j is j and p.mundo is mundo and _activo(p)

    def fila(l, n):
        def ruta():
            if vigente() and p.app.pila[-1] is menu and destino in menu.opciones:
                p.gps_a_lugar(l, elegido=True)
        destino = Opcion(tr("{lugar}. Ejemplares, {n}").format(lugar=l.nombre, n=n), ruta,
                         ayuda=tr("Intro marca el edificio en el GPS. Entra para examinar a los animales."))
        return destino

    def filas():
        if not vigente():
            return []
        return [fila(l, n) for l in _conocidos(p) if (n := sum(_poblacion(registro(p, l)).values()))]

    def abrir():
        nonlocal menu
        if p.app.pila and vigente() and entrada in getattr(p.app.pila[-1], "opciones", ()):
            menu = Menu(p.app, titulo, lambda: filas() or [Opcion(tr("No hay plagas ni animales de visita."), ayuda=tr("Busca plagas y reptiles de paso. Una limpieza a fondo elimina las plagas."))])
            p.app.abrir(menu)

    titulo = tr("Plagas y reptiles en edificios conocidos")
    entrada = Opcion(titulo, abrir, ayuda=tr("Consulta los edificios que ya visitaste en esta época. Una dirección por edificio."))
    menu = None
    return [entrada]
