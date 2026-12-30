"""Archivo de ambientes. Los catálogos se consultan al grabar o al abrir el archivo, nunca en cada fotograma."""
from . import catalogo_sonidos as CS, constructor, cuaderno_campo, equitacion, flota_local, modelos_viajeros, nave_alienigena
from .i18n import tr
from .menus import Menu, Opcion


def _estado(p):
    return cuaderno_campo.archivo(p).get("grabaciones", {})


def total(p):
    return _estado(p).get("total", 0)


def pendientes(p):
    return max(0, total(p) - _estado(p).get("vendidas", 0))


def vender(p):
    if pendientes(p) > 0:
        _estado(p)["vendidas"] = total(p)


def _tomas():
    # Mismo orden y texto que en las cintas individuales de las partidas antiguas.
    return [momento + lluvia for momento in (tr("de día"), tr("de noche"))
            for lluvia in ("", " " + tr("con lluvia"))]


def _indice(p):
    return {grupo: ids for grupos, ids in _estado(p).get("lotes", ()) for grupo in grupos}


def incluido(p, lugar, sitio):
    indice = _indice(p)
    if lugar is not None:
        return lugar.id in indice.get("l/" + lugar.mapa, ())
    if sitio == p.mundo.nombre and p.mundo.id in indice.get("mapas", ()):
        return True
    return any(b["nombre"] == sitio and b["id"] in indice.get("b/" + p.mundo.id, ()) for b in p.mundo.barrios)


def _zonas(filas, fondo):
    zonas = {}
    for zona in filas:
        clave = str(zona.get("id", zona.get("anio")))
        sonidos = zona.get("sonidos") or ()
        ambiente = zona.get("ambiente") or (sonidos[0] if sonidos else fondo)
        zonas[clave] = zona["nombre"], ambiente
        for i, parada in enumerate(zona.get("paradas", ())):
            zonas[f"{clave}/{i}"] = (tr("{zona}. {parada}").format(zona=zona["nombre"], parada=parada),
                                     sonidos[i] if i < len(sonidos) else ambiente)
    return zonas


def _capitulos(p, modelos):
    h = next(iter(p.datos.get("historica", ())), {})
    yield "viajes", tr("Expediciones históricas"), _zonas(h.get("viajes", ()), "amb_campo")
    yield "paisajes", tr("Regiones históricas"), _zonas(h.get("paisajes", ()), "amb_campo")
    ruta = {"1912": (tr("1912. Titanic"), "sirena_barco")}
    for tramo in h.get("trayectos", ()):
        modelo = modelos.get(tramo["modelo"], {})
        ruta[str(tramo["anio"])] = tramo["titular"], modelo.get("motor", "amb_mar")
    yield "travesia", tr("La travesía desde 1912"), ruta
    yield "guerras", tr("Capítulos de guerra"), {
        str(c["anio"]): (tr("{anio}. {texto}").format(anio=c["anio"], texto=c["titular"]),
                         "amb_nc_muelles" if c["mapa"] == "puerto" else "tren") for c in h.get("guerras", ())}
    yield "orbitas", tr("Estaciones orbitales"), _zonas(p.datos.get("orbitas", ()), "motor_electrico")
    yield "aurora", tr("Aurora, mundo alienígena"), _zonas(p.datos.get("hogar_aurora", ()), "motor_electrico")


def catalogo(p):
    """Grupo, rótulo y fichas por identidad. No instanciar vehículos ni viajar para grabarlos."""
    mapas = {}
    for m in p.mapas.values():
        fondo = m.ambiente_general or next((b["ambiente"] for b in m.barrios if b.get("ambiente")), None)
        mapas[m.id] = m.nombre, fondo
    yield "mapas", tr("Mapas"), mapas
    for m in p.mapas.values():
        yield "b/" + m.id, tr("Barrios de {mapa}").format(mapa=m.nombre), {
            b["id"]: (b["nombre"], b.get("ambiente") or mapas[m.id][1]) for b in m.barrios}
        lugares = {l.id: (l.nombre, l.sonido or m.barrio(l.x, l.y).get("ambiente")) for l in m.lugares.values()}
        # Las bases de una banda se materializan al pasar el tiempo o entrar en su ciudad.
        # La misma clave evita cobrar dos veces por una base antes y después del viaje.
        if p.sis.sedes.activo():
            for lid, (_, ficha, _) in p.sis.sedes._rivales(m).items():
                lugares.setdefault(lid, (ficha["nombre"], ficha["sonido"]))
        yield "l/" + m.id, tr("Lugares y edificios de {mapa}").format(mapa=m.nombre), lugares
    modelos = p.modelos
    yield from _capitulos(p, modelos)
    fichas, variantes = {}, {}
    for i, modelo in modelos.items():
        familia, _, slug = i.partition("__")
        ficha = modelo["nombre"], modelo.get("motor")
        if slug and familia in flota_local.TIPOS and familia in modelos:
            # Un mod puede sustituir un nombre generado por un modelo completo con el mismo identificador.
            variantes.setdefault(familia, {})[slug] = ficha
        else:
            fichas[i] = ficha
    for i in (*equitacion.MONTURAS, *nave_alienigena.FLOTA, *modelos_viajeros.AERONAVES):
        m = modelos.get(i)
        if m:
            fichas[i] = m["nombre"], m.get("motor")
    yield "vehiculos", tr("Modelos de vehículos y monturas"), fichas
    for familia in flota_local.TIPOS:
        if familia not in fichas:
            continue
        nombre, motor = fichas[familia]
        grupo = variantes.get(familia, {})
        if modelos[familia].get("familia_local") == familia:
            for ident, etiqueta in modelos.etiquetas(familia):
                grupo[ident.split("__", 1)[1]] = etiqueta, motor
        if grupo:
            yield "v/" + familia, tr("Variantes de {modelo}").format(modelo=nombre), grupo


def grabar(p, archivo):
    """Una toma por sitio, hora y clima. Los grupos de modelos suelen compartir la misma lista de variantes."""
    # Antes del primer paso de la partida aún no se han colocado las parcelas y obras.
    constructor.colocar(p)
    indice = _indice(p)
    antiguas = set(archivo)
    tomas = _tomas()
    nuevas = 0
    for grupo, _, fichas in catalogo(p):
        ids = set(indice.get(grupo, ()))
        faltan = fichas.keys() - ids
        nuevas += len(faltan) * len(tomas)
        if antiguas and (grupo == "mapas" or grupo.startswith(("b/", "l/"))):
            for ident in faltan:
                for momento in tomas:
                    texto = fichas[ident][0] + " " + momento
                    if texto in antiguas:
                        antiguas.remove(texto)
                        nuevas -= 1
        if faltan:
            indice[grupo] = sorted(ids | faltan)
    lotes = {}
    for grupo, ids in indice.items():
        lotes.setdefault(tuple(ids), []).append(grupo)
    estado = cuaderno_campo.archivo(p).setdefault("grabaciones", {})
    estado["lotes"] = [[grupos, list(ids)] for ids, grupos in lotes.items()]
    estado["total"] = total(p) + nuevas
    return nuevas


def _escuchar(p, nombre, sonido):
    canales = []

    def parar():
        for canal in canales:
            canal.parar()
        canales.clear()

    def reproducir(i):
        parar()
        muestras = [sonido]
        if i >= 2:
            muestras.append("amb_noche")
        if i % 2:
            muestras.append("lluvia")
        for clave in dict.fromkeys(muestras):
            if clave and clave in p.mez.sonidos and CS.es_del_juego(clave) and not CS.es_de_adultos(clave):
                p.mez.pedir(clave)
                c = p.app.son(clave, vol=.45 if clave == sonido else .24)
                if c is not None:
                    canales.append(c)
        if not canales:
            p.app.decir(tr("Solo queda la ficha. La muestra no está instalada."), True)

    ayuda = tr("Intro reproduce una muestra del juego. Esc para detenerla y volver.")
    filas = [Opcion(t, lambda i=i: reproducir(i), ayuda=ayuda) for i, t in enumerate(_tomas())]
    p.app.abrir(Menu(p.app, nombre, filas, al_cerrar=parar))


def _lista(p, titulo, fichas):
    # Acotar las listas incluso con paquetes de miles de vehículos.
    if len(fichas) > 80:
        filas = []
        for i in range(0, len(fichas), 80):
            bloque = fichas[i:i + 80]
            texto = tr("Del {inicio} al {fin}. {primero}").format(inicio=i + 1, fin=i + len(bloque), primero=bloque[0][0])
            filas.append(Opcion(texto, lambda b=bloque: _lista(p, titulo, b), ayuda=tr("Abre este grupo de grabaciones.")))
    else:
        filas = [Opcion(nombre, lambda n=nombre, s=sonido: _escuchar(p, n, s),
                        ayuda=tr("Elige el momento del día y el tiempo para escuchar la muestra.")) for nombre, sonido in fichas]
    p.app.abrir(Menu(p.app, titulo, filas))


def abrir(p, archivo):
    indice = _indice(p)
    filas = []
    if archivo:
        titulo = tr("Grabaciones individuales")
        filas.append(Opcion(titulo, lambda t=titulo: p.app.abrir(Menu(p.app, t, [Opcion(x) for x in reversed(archivo)])),
                            ayuda=tr("Las cintas de mano se conservan con su título original.")))
    if indice:
        for grupo, titulo, fichas in catalogo(p):
            if grupo in indice:
                disponibles = [fichas[i] for i in indice[grupo] if i in fichas]
                if disponibles:
                    filas.append(Opcion(titulo, lambda t=titulo, d=disponibles: _lista(p, t, d),
                                        ayuda=tr("Ambientes disponibles en este grupo: {n}.").format(n=len(disponibles))))
    if filas:
        p.app.abrir(Menu(p.app, tr("Archivo de paisajes sonoros"), filas))
    else:
        p.app.decir(tr("Todavía no tienes grabaciones."), True)
