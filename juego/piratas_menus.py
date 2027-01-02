"""Los menús de las tripulaciones piratas (piratas.py): la taberna, el patio de Isla Ceniza, la comisaría, el móvil y el peaje,
y su opción en Opciones."""
from . import piratas_golpes as golpes
from .banda_ajena_menus import _abrir, _preguntar
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .piratas_datos import AJ, num

ESCONDER = (10, 25, 50)


# ====================================================================== en los sitios
def opciones_lugar(s, l):
    """Lo que ponen en el menú de un sitio (oficios_jugados.extras)."""
    if l is None or not s.activo():
        return []
    st = s.st()
    if s.en_patio(l):
        return [Opcion(tr("Hablar con la tripulación"), lambda: patio(s), ayuda=tr("Entrar en la tripulación, ver qué hay hoy, repartir el botín, estar con tu gente o dejarlo."))]
    if l.id in AJ.lista("lugares_contacto") and not st.nombre and not st.contacto and not s.motivo_no():
        return [Opcion(tr("Invitar a una ronda a los del fondo: {euros}").format(euros=euros(AJ.entero("ronda_precio"))), lambda: s.p.app.decir(s.ronda(), True), callado=True,
                       ayuda=tr("Marineros que saben lo que pasa en alta mar. Una vez al día. Cuanta más fama tengas, antes se fiarán de ti."))]
    if l.tipo == "comisaria" and st.nombre:
        return [Opcion(tr("Contar lo que sabes de {tripulacion}").format(tripulacion=s.tripulacion()["nombre"]), lambda: entregar(s),
                       ayuda=tr("Entregas a la tripulación pirata con la que navegas. Te pagan y los vecinos lo agradecen; pero en la calle no gusta, y alguno escapará y te buscará."))]
    return []


def entregar(s):
    if not s.sabe_bastante():
        s.p.app.decir(s.entregar(), True)
        return
    _preguntar(s, tr("¿Entregas a {tripulacion}? No hay vuelta atrás.").format(tripulacion=s.tripulacion()["nombre"]), tr("Sí, contarlo todo"), lambda: s.p.app.decir(s.entregar(), True),
               tr("Cobras la recompensa y sales de la tripulación. Alguno escapará, y sabrá quién ha hablado."))


def patio(s):
    """El patio de Isla Ceniza."""
    p, st = s.p, s.st()

    def ops(hablar, m):
        if not st.nombre:
            return _sin_entrar(s, hablar)
        out = [Opcion(s.estado_txt, ayuda=tr("Cómo estás en la tripulación y lo que te falta para subir."))]
        if isinstance(st.encima, dict):
            n = int(num(st.encima, "valor"))
            out.append(Opcion(tr("Entregar el botín entero: {euros}").format(euros=euros(n)), lambda: hablar(s.repartir()), callado=True,
                              ayuda=tr("Te toca el {parte} por ciento, y se fían más de ti.").format(parte=s.parte())))
            out += [Opcion(tr("Entregarlo, guardándote {euros} sin decirlo").format(euros=euros(int(n * x / 100.0))), lambda x=x: hablar(s.repartir(x)), callado=True,
                           ayuda=tr("Si lo notan, te lo quitan y pierdes mucha lealtad. Cuanto más a menudo y cuanto más, más fácil es que lo noten.")) for x in ESCONDER]
        out.append(Opcion(tr("Qué hay hoy"), lambda: trabajo(s), ayuda=tr("Los golpes de hoy. Con más rango eliges entre más.")))
        out.append(Opcion(tr("Estar con tu gente"), lambda: gente(s), ayuda=tr("Hablar con tus compañeros y pagar una ronda. Cuenta si algún día hay votación.")))
        if s.puede_votar():
            out.append(Opcion(tr("Pedir la votación para mandar tú"), lambda: hablar(s.votar()), callado=True,
                              ayuda=tr("Cada compañero vota según lo que te aprecie. Hace falta más de la mitad. Si la pierdes, hay que esperar unos días.")))
        if not s.limpio():
            out.append(Opcion(tr("Untar al cabo de la guardia costera: {euros}").format(euros=euros(AJ.entero("limpio_precio"))), lambda: hablar(s.untar()), callado=True,
                              ayuda=tr("Durante {dias} días no saldrán patrulleras a por ti.").format(dias=AJ.entero("limpio_dias"))))
        if s.tuyos():
            out.append(Opcion(lambda: tr("De tu banda viene contigo: {nombre}").format(nombre=(s.con_tuyo() or {}).get("n") or tr("nadie")), lambda: llevar(s),
                              ayuda=tr("Alguien de tu propia banda te echa una mano en los asaltos. Si salen mal, puede acabar herido.")))
        out.append(Opcion(tr("Dejar la tripulación"), lambda: dejar(s), ayuda=tr("Pagando, en paz. O por las bravas, y entonces te buscarán.")))
        return out
    return _abrir(s, s.tripulacion()["nombre"], ops, intro=str(s.tripulacion().get("desc") or ""))


def _sin_entrar(s, hablar):
    st, p = s.st(), s.p
    if isinstance(st.encima, dict) and isinstance(st.prueba, dict):
        return [Opcion(tr("Enseñar lo que has recogido"), lambda: hablar(s.entrar()), callado=True, ayuda=tr("Has pasado la prueba: entras en la tripulación."))]
    if isinstance(st.prueba, dict):
        return [Opcion(tr("La prueba: recoger fardos en alta mar"), lambda: hablar(s.ahora_txt()), callado=True, ayuda=tr("Empieza en cuanto salgas a alta mar con tu barco. Si no ha salido bien, puedes repetirla desde el móvil, en El mar."))]
    motivo = s.motivo_no()
    if motivo:
        return [Opcion(tr("Hablar con {capitan}").format(capitan=s.capitan_txt()), lambda: p.app.decir(motivo, True), callado=True, ayuda=motivo)]
    return [Opcion(tr("Decir que quieres entrar en {tripulacion}").format(tripulacion=s.tripulacion()["nombre"]), lambda: hablar(s.pedir_prueba()), callado=True,
                   ayuda=tr("Te pondrán una prueba en el mar. Puedes tener además tu propia banda. Con placa de policía, no."))]


def trabajo(s):
    """Los golpes de hoy."""
    p, app = s.p, s.p.app
    hay = s.golpes_hoy()
    if not hay:
        app.decir(s.sin_golpes_txt(), True)
        return None
    if s.golpe is not None or isinstance(s.st().prueba, dict):
        app.decir(s.ahora_txt(), True)
        return None

    def elegir(t):
        def f():
            texto = s.elegir_golpe(t)
            if texto:
                app.cerrar(m)
                app.decir(texto, True)
                return
            while len(app.pila) > 1 and app.pila[-1] is not p:    # ya en alta mar: a navegar, que empieza
                app.cerrar(app.pila[-1])
        return f
    m = Menu(app, tr("Qué hay hoy"), [Opcion(golpes.nombres()[t], elegir(t), ayuda=golpes.ayudas()[t], callado=True) for t in hay])
    app.abrir(m)
    return m


def gente(s):
    def ops(hablar, _m):
        out = [Opcion(tr("{nombre}. {como}").format(nombre=c["n"], como=_aprecio(c)), lambda c=c: hablar(s.charlar(c)), callado=True, ayuda=tr("Pasar un rato juntos. Una vez al día.")) for c in s.companeros()]
        out.append(Opcion(tr("Pagar una ronda para todos: {euros}").format(euros=euros(AJ.entero("convidar_precio"))), lambda: hablar(s.convidar()), callado=True,
                          ayuda=tr("Sube la lealtad y el aprecio de cada uno. Una vez al día.")))
        return out
    return _abrir(s, tr("Tu gente"), ops)


def _aprecio(c):
    n = num(c, "lealtad")
    return tr("Daría la cara por ti") if n >= 75 else tr("Te aprecia") if n >= 50 else tr("Te va conociendo") if n >= 25 else tr("No se fía de ti")


def llevar(s):
    app, st = s.p.app, s.st()

    def poner(n):
        def f():
            st.uno_tuyo = n
            app.cerrar(m)
            app.decir(tr("{nombre} vendrá contigo.").format(nombre=n) if n else tr("No llevas a nadie de tu banda."), True)
        return f
    ops = [Opcion(f["n"], poner(f["n"]), callado=True, ayuda=tr("Vendrá en los asaltos hasta que elijas a otra persona.")) for f in s.tuyos()]
    m = Menu(app, tr("Quién viene contigo"), ops + [Opcion(tr("Nadie"), poner(""), callado=True, ayuda=tr("Irás a los asaltos sin nadie de tu banda."))])
    app.abrir(m)
    return m


def dejar(s):
    app, n = s.p.app, s.salida_precio()

    def y_fuera(fn):
        def f():
            t = fn()
            if t:
                app.cerrar(m)
                app.decir(t, True)
        return f
    m = Menu(app, tr("Dejar {tripulacion}").format(tripulacion=s.tripulacion()["nombre"]), [
        Opcion(tr("No, me quedo"), lambda: app.cerrar(m), ayuda=tr("No pasa nada y vuelves atrás.")),
        Opcion(tr("En paz, pagando {euros}").format(euros=euros(n)) if n else tr("En paz, y sin pagar: te aprecian"), y_fuera(s.salir_en_paz), callado=True,
               ayuda=tr("Nadie te guarda rencor, y podrás volver a entrar.")),
        Opcion(tr("Por las bravas"), y_fuera(s.salir_bravas), callado=True, ayuda=tr("Te vas sin pagar. Te buscarán unos días, y no podrás volver en una temporada."))])
    app.abrir(m)
    return m


# ====================================================================== en el móvil, en El mar
def opciones_mar(s, a_navegar):
    if not s.en_movil() and s.pers is None:
        return []
    st, app = s.st(), s.p.app
    out = []
    if s.en_movil():
        out.append(Opcion(s.ahora_txt, lambda: app.decir((s.estado_txt() + " " if st.nombre else "") + s.ahora_txt(), True), callado=True,
                          ayuda=tr("Lo tuyo con los piratas. Intro dice además tu rango, tu parte y tu lealtad.")))
    if s.golpe is not None:
        out.append(Opcion(tr("Dejar el golpe"), a_navegar(s.dejar_golpe), callado=True, ayuda=tr("Das la vuelta. Baja algo tu lealtad.")))
    elif isinstance(st.prueba, dict) and not st.encima:
        out.append(Opcion(tr("Empezar la prueba"), a_navegar(lambda: _probar(s)), callado=True, ayuda=tr("Recoger fardos en alta mar. Se puede repetir hasta que acabe el plazo.")))
    elif st.nombre and s.p.sis.mar_abierto.fuera():
        out.append(Opcion(tr("Qué hay hoy"), lambda: trabajo(s), ayuda=tr("Los golpes de hoy: empiezan aquí mismo.")))
    if s.perseguido():
        out.append(Opcion(tr("Tirar la carga por la borda"), a_navegar(s.tirar_carga), callado=True, ayuda=tr("La patrullera se para a recogerla y deja de seguirte. Pierdes el botín.")))
    refugio = next((l for l in s.p.mundo.lugares.values() if l.get("refugio")), None)
    if refugio is not None and s.deja_atracar():
        out.append(Opcion(tr("Ir a {nombre}").format(nombre=refugio.nombre), a_navegar(lambda: s.p.gps_a_lugar(refugio)), callado=True, ayuda=tr("El GPS te lleva hasta la cala de los piratas.")))
    return out


def _probar(s):
    s.pendiente = {"tipo": "rescate", "prueba": True}
    if not s._puede_empezar():
        s.p.decir(tr("Empezará en cuanto estés en alta mar, en tu barco y sin nada más entre manos."), True)


# ====================================================================== el peaje
def peaje(s):
    """Te han alcanzado: el mundo espera mientras eliges."""
    app = s.p.app
    rencor = s.rencor()

    def con(fn):
        def f():
            app.cerrar(m)
            t = fn()
            if isinstance(t, str) and t:
                app.decir(t, True)
        return f
    ops = []
    if not rencor:
        ops.append(Opcion(tr("Pagar {euros}").format(euros=euros(s.peaje_euros())), con(s.pagar_peaje), callado=True, ayuda=tr("Te dejan seguir.")))
        if not s.st().contacto:
            ops.append(Opcion(tr("Pedir hablar con quien manda"), con(s.hablar_peaje), callado=True, ayuda=tr("Es una manera de llegar a su isla y, si quieres, de unirte a ellos.")))
    ops.append(Opcion(tr("Plantarles cara"), con(s.plantar_cara), callado=True, ayuda=tr("Un asalto de oído: respondes con la flecha del lado por el que te vienen. Si pierdes, se llevan el doble.")))
    if rencor:
        ops.append(Opcion(tr("Darles lo que llevas"), con(lambda: s.pagar_peaje()), callado=True, ayuda=tr("Con eso se dan por satisfechos, por hoy.")))
    nombre = next((h.get("nombre") for h in reversed(s.st().historial) if isinstance(h, dict)), s.tripulacion()["nombre"])
    m = Menu(app, tr("Piratas al costado"), ops, escapable=False,
             intro=AJ.frase("frases_vengados", tripulacion=nombre) if rencor else AJ.frase("frases_peaje_cogido", euros=euros(s.peaje_euros())))
    app.abrir(m)
    return m


def opciones(si_no, lista_p, D):
    return [lista_p("piratas", tr("Las tripulaciones piratas de alta mar"),
                    {"no": tr("no"), "suave": tr("suave"), "normal": tr("normal"), "duro": tr("duro")},
                    tr("En alta mar, los piratas te salen al paso a cobrar peaje, y puedes unirte a una tripulación: se pregunta en las tabernas del puerto, se pasa una prueba y se dan golpes de oído, con su "
                       "rango, su reparto, la guardia costera y las consecuencias de fallarles o de irse. Con suave, el botín es menor, las patrulleras son más lentas y tienes más tiempo. Con normal, que es lo "
                       "de serie, como está pensado. Con duro, más botín, patrulleras que casi te alcanzan y multas mayores. Con no, no hay piratas de estos, y lo que tuvieras con ellos se queda en pausa. "
                       "Hace falta tener activada alta mar. En un servidor en línea no se usa."),
                    depende=D("mar_abierto", cuando=lambda c: c["mar_abierto"] != "no"))]
