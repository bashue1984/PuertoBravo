"""Las pantallas de «el mundo cuenta lo que pasa» y del tiempo y el calendario (1.8.3; mundo_cuenta.py y sus módulos):
el quiosco y la redacción del periódico, el Diario por secciones, la tertulia desde el móvil, el tiempo, las estaciones
y las fiestas, el parte del seguro por la gota fría y la crónica de Puerto Bravo (en la biblioteca, en los museos y en el
móvil). Todo con menús, para teclado y mando."""
from .i18n import tr

from .menus import Menu, Opcion
from . import periodico as PE
from . import clima as CL


def _decir(p, texto):
    if texto:
        p.app.decir(texto, True)


def _fecha(p, dia):
    return p.fecha_txt(dia)


# ====================================================================== el Diario
def leer_diario(p, dd, titulo=None):
    """El periódico por secciones: Intro en una sección lee sus titulares, uno por línea."""
    app = p.app
    secs = dd.get("secciones") or {}

    def seccion(s):
        def f():
            lista = [t for t in secs.get(s) or [] if t]
            app.abrir(Menu(app, PE.nombre_seccion(s), [Opcion(t, ayuda=tr("Un titular. Las flechas pasan al siguiente.")) for t in lista]
                           or [Opcion(tr("Hoy no hay nada en esta sección"), ayuda=tr("Esta sección viene vacía hoy. Escape vuelve al periódico."))]))
        return f
    ops = [Opcion(tr("{seccion}: {n} titulares").format(seccion=PE.nombre_seccion(s), n=len(secs.get(s) or [])), seccion(s),
                  ayuda=tr("Intro abre la sección y lee sus titulares, uno a uno.")) for s in PE.SECCIONES if secs.get(s)]
    portada = (secs.get("portada") or [""])[0]
    app.abrir(Menu(app, titulo or tr("{nombre} del {fecha}").format(nombre=p.pe_nombre(), fecha=_fecha(p, dd.get("dia", p.dia))), ops,
                   intro=portada or None))


def _comprar_y_leer(p, movil=False):
    dd = p.pe_comprar(movil)
    if dd is None:
        return
    p.app.decir(PE.AJ.frase("frases_comprar", nombre=p.pe_nombre()), True)
    leer_diario(p, dd)


def menu_diario_movil(p):
    """En el móvil: la edición digital de hoy y los que guardaste."""
    app = p.app

    def ops():
        out = []
        if p.pe_comprado_hoy() or p.mcj().get("dueno"):
            out.append(Opcion(tr("Leer el {nombre} de hoy").format(nombre=p.pe_nombre()), lambda: leer_diario(p, p.pe_guardar()),
                              ayuda=tr("Por secciones: portada, sucesos, sociedad, deportes, economía, el tiempo y lo que se dice en la calle.")))
        else:
            out.append(Opcion(tr("Comprar la edición digital de hoy: {euros} euros").format(euros=PE.AJ.entero("precio_movil")), lambda: _comprar_y_leer(p, True),
                              callado=True, ayuda=tr("El periódico de hoy, con lo que pasó ayer. En papel, en el quiosco del periódico, cuesta algo más.")))
        for x in reversed(p.mcj().get("comprados") or []):
            if isinstance(x, dict) and x.get("dia") != p.dia:
                out.append(Opcion(tr("El del {fecha}").format(fecha=_fecha(p, x.get("dia", 0))), lambda x=x: leer_diario(p, x),
                                  ayuda=tr("Un periódico que compraste: se vuelve a leer por secciones.")))
        return out
    app.abrir(Menu(app, p.pe_nombre(), ops))


def menu_quiosco(p, l, portada="", de_siempre=None):
    """El quiosco del periódico: el Diario de hoy, la redacción y, con el truco de las noticias, El Faro."""
    app = p.app

    def ops():
        out = []
        if p.pe_comprado_hoy() or p.mcj().get("dueno"):
            out.append(Opcion(tr("Leer el {nombre} de hoy").format(nombre=p.pe_nombre()), lambda: leer_diario(p, p.pe_guardar()),
                              ayuda=tr("Por secciones, con Intro en cada una.")))
        else:
            out.append(Opcion(tr("Comprar el {nombre} de hoy: {euros} euros").format(nombre=p.pe_nombre(), euros=PE.AJ.entero("precio")), lambda: _comprar_y_leer(p),
                              callado=True, ayuda=tr("Lo que pasó ayer en la ciudad, por secciones. Se queda en el móvil para releerlo.")))
        if p.truco("noticias_mundo"):
            from . import trucos_mundo, world_news
            out.append(Opcion(lambda: (tr("Leer El Faro de hoy, ya comprado") if world_news.purchased(p) else
                                       tr("Comprar El Faro de hoy: {precio} euros").format(precio=trucos_mundo.AJ.entero("periodico_precio"))),
                              lambda: trucos_mundo.comprar_faro(p),
                              ayuda=tr("Lo que ha pasado de verdad en tu partida, con el truco de las noticias.")))
        out.append(Opcion(tr("Hablar con la redacción: tapar o airear una noticia"), lambda: menu_redaccion(p),
                          ayuda=tr("Pagas para que mañana no salga lo tuyo, o para que salga algo contra otro, con su efecto en la ciudad.")))
        if p.mcj().get("dueno"):
            out.append(Opcion(tr("El periódico es tuyo: te deja {euros} euros cada medianoche").format(euros=PE.AJ.entero("ingresos_dia")),
                              ayuda=tr("Tapar y airear noticias no te cuesta nada.")))
        else:
            out.append(Opcion(tr("Comprar el periódico: {euros} euros").format(euros=PE.AJ.entero("comprar_precio")), lambda: _decir(p, p.pe_comprar_negocio()),
                              callado=True, ayuda=tr("Te quedas con el periódico: deja dinero cada día y decides lo que se tapa y lo que se airea, sin pagar.")))
        if de_siempre is not None:
            out.append(Opcion(tr("Mirar la portada de El Faro"), lambda: de_siempre(p, l), ayuda=tr("El titular grande de El Faro, como siempre.")))
        return out
    m = Menu(app, l.nombre, ops, intro=portada or None)
    app.abrir(m)
    return m


def menu_redaccion(p):
    app = p.app

    def tapar():
        t = p.pe_tapar()
        if t:
            app.decir(t, True)

    def airear(bl):
        def f():
            t = p.pe_airear(bl)
            if t:
                app.decir(t, True)
        return f
    precio = p.pe_precio_tapar()
    ops = [Opcion(tr("Que mañana no salga nada de lo tuyo: {euros} euros").format(euros=precio) if precio else tr("Que mañana no salga nada de lo tuyo"), tapar, callado=True,
                  ayuda=tr("Lo que te vieron hacer hoy no sale en el periódico de mañana, y la policía no refuerza el barrio por esa noticia. Cuanto más hayas hecho, más cuesta."))]
    for bl in PE.BLANCOS:
        pr = p.pe_precio_airear(bl)
        ops.append(Opcion(tr("Airear algo contra {nombre}: {euros} euros").format(nombre=bl["nombre"], euros=pr) if pr else tr("Airear algo contra {nombre}").format(nombre=bl["nombre"]),
                          airear(bl), callado=True, ayuda=tr("Sale mañana en portada, con su efecto en la ciudad.")))
    app.abrir(Menu(app, tr("La redacción"), ops))


# ====================================================================== la tertulia
def menu_tertulia(p):
    app = p.app
    mot = p.pe_llamada_motivo()
    if mot:
        app.son("error")
        app.decir(mot, True)
        return

    def llamar(x):
        def f():
            app.cerrar(m)
            app.decir(p.pe_llamar(x), True)
        return f
    m = Menu(app, tr("Llamas a {programa}. ¿Qué dices?").format(programa=PE.AJT.frase("programa")),
             [Opcion(x["texto"], llamar(x), callado=True, ayuda=tr("Lo que dices en antena. Toda la ciudad te escucha.")) for x in PE.LLAMADAS])
    app.abrir(m)


# ====================================================================== el tiempo y las fiestas
def menu_tiempo(p):
    app = p.app
    from .fiestas import FIESTAS

    def ops():
        out = [Opcion(p.cl_cielo_txt(), ayuda=tr("El tiempo de ahora. La T lo dice en cualquier momento."))]
        if p.cl_activo():
            out.append(Opcion(CL.AJ.frase("frases_prevision", tiempo=p.cl_nombre(p.cl_prevision(p.dia + 1))), ayuda=tr("La previsión: lo más probable, pero no lo seguro.")))
        if p.cl_estacion() is not None:
            from . import ocio
            nombre, dia, n = ocio.estacion(p)
            out.append(Opcion(tr("Es {estacion}, día {d} de {n}.").format(estacion=p.cl_estacion()["nombre"], d=dia, n=n),
                              ayuda=tr("La estación de toda la ciudad, la misma del campo y la caza.")))
        parte = p.cl_parte()
        if parte:
            out.append(Opcion(tr("Reclamar al seguro por la gota fría: {euros} euros").format(euros=parte["euros"]), lambda: (app.decir(p.cl_cobrar_parte(), True), m.refrescar(False)),
                              callado=True, ayuda=tr("El parte por {vehiculo}, tal cual.").format(vehiculo=parte.get("vehiculo", ""))))
            out.append(Opcion(tr("Hinchar el parte del seguro"), lambda: (app.decir(p.cl_cobrar_parte(inflar=True), True), m.refrescar(False)), callado=True,
                              ayuda=tr("Pides más de lo que perdiste. Si el perito no se lo cree, te multan.")))
        if p.fi_activo():
            ahora = p.fi_ahora()
            for f in ahora:
                l = p.fi_lugar(f)
                out.append(Opcion(tr("Ahora: {nombre}").format(nombre=f["nombre"]) + (tr(", en {lugar}").format(lugar=l.nombre) if l else ""),
                                  (lambda l=l: (app.cerrar(m), p.gps_a_lugar(l))) if l else None, ayuda=tr("Intro te lleva con el GPS.")))
                if f["puesto"]:
                    out.append(Opcion(tr("Montar un puesto en {nombre}: {euros} euros el sitio").format(nombre=f["nombre"], euros=int(f["puesto_precio"])),
                                      lambda f=f: (_decir(p, p.fi_montar_puesto(f)), m.refrescar(False)), callado=True,
                                      ayuda=tr("Estando allí: pasan unas horas y vendes entre la gente. Una vez por fiesta y día.")))
            from . import nochevieja
            out += nochevieja.opciones_movil(p, Opcion)                 # invitar a los tuyos a la Nochevieja en la plaza (1.8.4, foro)
            prox = []
            for f in FIESTAS:
                if f in ahora:
                    continue
                k = p.fi_proximo(f, 28)
                if k is not None:
                    prox.append((k, f))
            for k, f in sorted(prox, key=lambda x: x[0]):
                l = p.fi_lugar(f)
                cuando = tr("hoy") if k == p.dia else tr("el {dia}").format(dia=p.fecha_txt(k))
                out.append(Opcion(tr("{nombre}: {cuando}, a las {h}").format(nombre=f["nombre"][:1].upper() + f["nombre"][1:], cuando=cuando, h=int(f["hora_desde"]))
                                  + (tr(", en {lugar}").format(lugar=p.nombre_lugar(l)) if l else ""),
                                  (lambda l=l: (app.cerrar(m), p.gps_a_lugar(l))) if l else None, ayuda=tr("Una fiesta del calendario. Intro marca su sitio en el GPS.")))
        return out
    m = Menu(app, tr("El tiempo, las estaciones y las fiestas"), ops)
    app.abrir(m)


# ====================================================================== la crónica
def menu_cronica(p):
    app = p.app
    from . import cronica as CR
    entradas = p.cr_entradas()

    def ano(n):
        def f():
            lista = [e for e in entradas if int(e.get("ano", 1)) == n]
            app.abrir(Menu(app, CR.AJ.frase("frases_ano", n=n), [Opcion(tr("Día {d}: {texto}").format(d=e.get("dia", 0), texto=e["texto"]),
                                                                       ayuda=tr("Una entrada de la crónica, por orden.")) for e in lista]))
        return f
    anos = sorted({int(e.get("ano", 1)) for e in entradas})
    ops = [Opcion(tr("Tu vida hasta hoy: {titulo}").format(titulo=p.cr_titulo()["titulo"]), lambda: app.decir(p.cr_resumen(), True),
                  ayuda=tr("El título que mejor te describe ahora, según lo que has hecho, y unas cifras. Cambia con lo que hagas."))]
    ops += [Opcion(tr("{ano}: {n} entradas").format(ano=CR.AJ.frase("frases_ano", n=n), n=sum(1 for e in entradas if int(e.get("ano", 1)) == n)), ano(n),
                   ayuda=tr("Intro abre ese año de la crónica.")) for n in anos]
    app.abrir(Menu(app, tr("Crónica de Puerto Bravo"), ops, intro=None if entradas else CR.AJ.frase("frases_vacia")))


def opciones_cronica(p):
    """Para la biblioteca y los museos."""
    if not p.cr_activa():
        return []
    return [Opcion(tr("Leer la Crónica de Puerto Bravo"), lambda: menu_cronica(p),
                   ayuda=tr("Lo importante que ha pasado en la partida, tuyo y de la ciudad, año a año, y el título de tu vida."))]


# ====================================================================== el móvil
def opciones_movil(p, Opcion_=Opcion):
    out = []
    if p.pe_activo():
        out.append(Opcion_(lambda: p.pe_nombre() + (tr(": el de hoy, sin leer") if not p.pe_comprado_hoy() else ""), lambda: menu_diario_movil(p),
                           ayuda=tr("El periódico de cada mañana, con lo que pasó ayer, en su edición digital; y los que has comprado.")))
    if p.pe_tertulia_activa() and p.pe_tertulia_ahora():
        out.append(Opcion_(tr("Llamar a la tertulia de la radio"), lambda: menu_tertulia(p),
                           ayuda=tr("De noche, en la emisora de noticias, la gente llama y opina. Llamas tú y eliges qué decir: una vez por noche.")))
    if p.cl_activo() or p.cl_estacion() is not None or p.fi_activo() or p.cl_parte():
        out.append(Opcion_(tr("El tiempo, las estaciones y las fiestas"), lambda: menu_tiempo(p),
                           ayuda=tr("El tiempo de ahora y la previsión, la estación, las fiestas que vienen y las de ahora, el puesto en la feria y el seguro de la gota fría.")))
    if p.cr_activa():
        out.append(Opcion_(tr("Crónica de Puerto Bravo"), lambda: menu_cronica(p),
                           ayuda=tr("Lo importante de la partida, año a año, y el título de tu vida.")))
    return out
