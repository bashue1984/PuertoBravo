"""Los menús de entrar en una banda que ya existe (banda_ajena.py): los que se abren desde Territorios, en el móvil, y en el
cuartel de cada banda, y las opciones de Opciones."""
from . import banda_ajena_encargos as encargos, banda_ajena_golpe as golpe
from .banda_ajena_datos import AJ, ENCARGOS, PREPARATIVOS, RANGOS, de, num, y_lista
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def _abrir(s, titulo, ops, intro=None):
    """Un menú con «Volver» al final. ops() recibe la función que dice algo y refresca, y el propio menú."""
    app = s.p.app
    caja = []

    def hablar(t):
        if t:
            app.decir(t, True)
        caja[0].refrescar(False)

    def todas():
        return ops(hablar, caja[0] if caja else None) + [Opcion(tr("Volver"), lambda: app.cerrar(caja[0]), ayuda=tr("Vuelve atrás. También sirve Escape."))]
    m = Menu(app, titulo, lambda: todas() if caja else [Opcion(tr("Volver"))], intro=intro)
    caja.append(m)
    m.refrescar(False)
    app.abrir(m)
    return m


def _preguntar(s, texto, si_txt, si, ayuda=""):
    """Confirmar algo con consecuencias: «No» va primero. Se cierra antes de hacerlo."""
    app = s.p.app

    def hacer():
        app.cerrar(m)
        si()
    m = Menu(app, texto, [Opcion(tr("No, volver"), lambda: app.cerrar(m), ayuda=tr("No pasa nada y vuelves atrás.")), Opcion(si_txt, hacer, ayuda=ayuda or texto, callado=True)])
    app.abrir(m)
    return m


def _a_la_calle(s, extra=None):
    """Cierra los menús hasta volver a la partida y, si se le da, dice algo."""
    app = s.p.app
    while len(app.pila) > 1 and app.pila[-1] is not s.p:
        app.cerrar(app.pila[-1])
    if extra:
        app.decir(extra, True)


# ====================================================================== dónde salen
def opciones_territorios(s):
    """En Territorios, en el móvil."""
    st = s.st
    if s.modo() == "no" and not st.banda:
        return []
    if s.en_red() or s.modo() == "no":
        motivo = s.motivo_red() if s.en_red() else tr("Entrar en una banda está apagado en Opciones. Lo que tenías en {banda} queda en pausa.").format(banda=st.banda)
        return [Opcion(tr("La banda en la que estás: {banda}, en pausa").format(banda=st.banda) if st.banda else tr("Entrar en una banda que ya existe: aquí no se puede"),
                       lambda: s.p.app.decir(motivo, True), ayuda=motivo)]
    if st.banda:
        return [Opcion(lambda: tr("La banda en la que estás: {banda}, {rango}").format(banda=s.st.banda, rango=s.rango_txt()) if s.st.banda else tr("Entrar en una banda que ya existe"),
                       lambda: menu_banda(s) if s.st.banda else menu_elegir(s),
                       ayuda=tr("Tu rango, los encargos de hoy, lo que debes, tus compañeros, el golpe al jefe y cómo irte."))]
    return [Opcion(tr("Entrar en una banda que ya existe") + (tr(": tienes a medias la prueba de {banda}").format(banda=st.prueba["banda"]) if st.prueba else
                                                             tr(": {banda} te ha invitado").format(banda=st.invitacion["banda"]) if st.invitacion and st.invitacion.get("dicha") else ""),
                   lambda: menu_elegir(s) if not s.st.banda else menu_banda(s),
                   ayuda=tr("Las bandas de aquí, lo que valora cada una y si te admitirían. Se entra con una prueba, en su cuartel. No hace falta dejar la tuya, si tienes."))]


def opciones_lugar(s, l):
    """En el cuartel de una banda: el tuyo, o el de una a la que te puedes presentar."""
    if not s.activo() or l is None or "xy" in l.d:
        return []
    st = s.st
    if st.banda:
        if not s.en_cuartel(st.banda, l):
            return []
        return [Opcion(tr("Ver a los de {banda}").format(banda=st.banda), lambda: menu_banda(s), ayuda=tr("Es vuestro cuartel: encargos, cuentas, compañeros y todo lo de la banda."))]
    if s.p.es_agente():
        return []
    return [Opcion(tr("Preguntar por {banda}").format(banda=b), lambda b=b: menu_presentarse(s, b),
                   ayuda=tr("Aquí se la encuentra. Valoran {que}. Si te admiten, te ponen una prueba.").format(que=s.valora_txt(b))) for b in s.bandas() if s.en_cuartel(b, l)]


# ====================================================================== entrar
def menu_invitacion(s, intro=None):
    """Aceptar, rechazar o dejarlo para luego. Escape es dejarlo para luego."""
    inv = s.st.invitacion
    if not inv:
        return None
    app = s.p.app

    def hacer(fn):
        def f():
            app.cerrar(m)
            app.decir(fn(), True)
        return f
    m = Menu(app, tr("{banda} te ofrece entrar").format(banda=inv["banda"]), [
        Opcion(tr("Aceptar"), hacer(s.aceptar), ayuda=tr("Vas a su cuartel, el GPS te lleva, y allí te dicen la prueba. Aún puedes echarte atrás.")),
        Opcion(tr("Dejarlo para luego"), hacer(s.luego), ayuda=tr("La invitación se queda en el móvil, en Por contestar, unos días.")),
        Opcion(tr("Rechazar"), hacer(s.rechazar), ayuda=tr("No hay rencor: durante un tiempo no volverán a llamarte, y puedes presentarte tú."))], intro=intro)
    app.abrir(m)
    return m


def banda_txt(s, b):
    """Una banda de la lista: lo que valora, dónde está y si te admiten."""
    motivo = s.motivo_presentarte(b)
    barrios = s.barrio_nombre(b)
    return tr("{banda}{barrios}. Valoran {que}. {estado}").format(banda=b, barrios=", " + barrios if barrios else "", que=s.valora_txt(b),
                                                                 estado=motivo or tr("Te recibirían."))


def menu_elegir(s):
    def ops(hablar, m):
        out = [Opcion(tr("Cómo funciona esto"), lambda: hablar(como_funciona(s)), callado=True, ayuda=tr("Una explicación corta, de la invitación al golpe al jefe."))]
        inv = s.st.invitacion
        if inv and inv.get("dicha"):
            out.append(Opcion(tr("Contestar a {banda}").format(banda=inv["banda"]), lambda: menu_invitacion(s), ayuda=tr("Aceptar, rechazar o dejarlo para luego.")))
        for b in sorted(s.bandas(), key=lambda b: (bool(s.motivo_presentarte(b)), b)):
            out.append(Opcion(lambda b=b: banda_txt(s, b), lambda b=b: menu_presentarse(s, b),
                              ayuda=lambda b=b: (s.perfil(b)["lema"] + " " + tr("Con ellos estás así: {como}. Se llevan mal con {rivales}.").format(
                                  como=s.p.rep_banda_txt(s.p.rep_banda(b)), rivales=y_lista(s.perfil(b)["enemigas"]) or tr("nadie en especial"))).strip()))
        return out
    return _abrir(s, tr("Entrar en una banda"), ops)


def menu_presentarse(s, b):
    """Una banda: ir a su cuartel, presentarte allí y hacer la prueba."""
    def ops(hablar, m):
        st = s.st
        l = s.cuartel(b)
        nombre = l.nombre if l is not None else b
        if st.banda:
            return []
        out = [Opcion(lambda: banda_txt(s, b), ayuda=lambda: s.perfil(b)["lema"] or tr("Lo que se sabe de ellos."))]
        aqui = s.en_cuartel(b)
        mia = st.prueba and st.prueba["banda"] == b
        if not aqui:
            out.append(Opcion(tr("Marcar en el GPS su cuartel: {lugar}").format(lugar=nombre), lambda: (s.gps(l), hablar("")),
                              ayuda=tr("Para presentarte y para la prueba hay que ir allí.")))
        elif not mia:
            out.append(Opcion(tr("Presentarte a {jefe}").format(jefe=s.jefe(b)), lambda: hablar(s.presentarte(b)), callado=True,
                              ayuda=tr("Si te admiten, te dicen la prueba. Presentarte no te compromete a nada.")))
        if mia:
            e = de(ENCARGOS, st.prueba["encargo"]) or ENCARGOS[0]
            motivo = encargos.motivo_prueba(s)
            if aqui:
                out.append(Opcion(tr("Hacer la prueba: {que}").format(que=e["nombre"]) + (". " + motivo if motivo else ""), lambda: encargos.empezar_prueba(s), callado=True,
                                  ayuda=tr("Se juega como un encargo. Si sale, ya eres de {banda}. Si no, puedes repetirla más adelante.").format(banda=b)))
            else:
                out.append(Opcion(tr("La prueba, {que}, se empieza en {lugar}").format(que=e["nombre"], lugar=nombre), lambda: (s.gps(l), hablar("")), ayuda=tr("Intro marca el sitio en el GPS.")))
            out.append(Opcion(tr("Echarte atrás"), lambda: hablar(s.dejar_prueba()), callado=True, ayuda=tr("Dejas la prueba. No tiene consecuencias.")))
        return out
    return _abrir(s, b, ops)


def como_funciona(s):
    return tr("Una banda te invita si tienes fama y se te da bien lo que valora, o te presentas tú en su cuartel. Hay una prueba. Dentro haces encargos, subes de rango, la banda se queda una parte de "
              "lo que ganas y te da una paga. Su barrio te protege y sus enemigos te buscan. Tus compañeros te cogen lealtad si hablas con ellos, les ayudas y vais juntos. Puedes irte cuando quieras, "
              "pagando o sin pagar. Y con rango y {n} compañeros leales, puedes preparar el golpe al jefe y quedarte con todo. Nadie te echa sin avisarte antes.").format(n=AJ.entero("golpe_leales"))


# ====================================================================== dentro
def estado_txt(s):
    """Cómo estás en la banda, de una vez."""
    p, st = s.p, s.st
    if not st.banda:
        return tr("No estás en ninguna banda.")
    partes = [tr("Eres {rango} de {banda} desde el {dia}.").format(rango=s.rango_txt(), banda=st.banda, dia=p.fecha_txt(int(st.desde))),
              tr("Respeto, {r} de 100. Méritos, {m}.").format(r=int(st.respeto), m=int(st.puntos)), s.falta_txt()]
    if st.deuda > 0:
        partes.append(tr("Les debes {euros}").format(euros=euros(int(st.deuda))) + (tr(", hasta el {dia}.").format(dia=p.fecha_txt(int(st.deuda_dia) + s.plazo("parte_plazo"))) if st.deuda_dia >= 0 else "."))
    if st.aviso >= 0:
        partes.append(tr("Atención: si no recuperas respeto antes del {dia}, te echan.").format(dia=p.fecha_txt(int(st.aviso))))
    barrios = s.barrio_nombre(st.banda)
    if barrios:
        partes.append(tr("Mandáis en {barrios}.").format(barrios=barrios))
    partes.append(tr("Manda {jefe}. Encargos cumplidos, {a}; fallados, {b}.").format(jefe=s.jefe(st.banda), a=int(st.cumplidos), b=int(st.fallados)))
    return " ".join(partes)


def menu_banda(s):
    def ops(hablar, m):
        st = s.st
        if not st.banda:
            return []
        l = s.cuartel(st.banda)
        aqui = s.en_cuartel(st.banda)
        out = [Opcion(lambda: s.estado_txt(), ayuda=tr("Tu rango, el respeto que te tienen, lo que te falta para subir y lo que debes.")),
               Opcion(lambda: tr("Encargos de hoy: {n}").format(n=len(encargos.ofertas(s)) if not encargos.hechos_hoy(s) or len(encargos.hechos_hoy(s)) < AJ("encargos_dia") else 0),
                      lambda: menu_encargos(s), ayuda=tr("Se juegan ahora, donde estés. Dan dinero, méritos y respeto. Puedes llevarte a un compañero.")),
               Opcion(lambda: tr("Compañeros: {n}, {k} leales a ti").format(n=len(s.st.gente), k=len(s.leales())), lambda: menu_companeros(s),
                      ayuda=tr("Hablar con ellos, ayudarles en sus apuros e invitar a una ronda. Con los que te son leales se puede contar para el golpe al jefe."))]
        if st.deuda > 0:
            out.append(Opcion(tr("Entregar la parte de la banda: {euros}").format(euros=euros(int(st.deuda))), lambda: hablar(s.entregar()), callado=True,
                              ayuda=tr("Es su parte de lo que has ganado por tu cuenta fuera de los encargos. Entregarla a tiempo sube el respeto; pasado el plazo, baja cada día.")))
        motivo = s.refuerzos_motivo()
        out.append(Opcion(tr("Llamar a los tuyos") + (". " + motivo if motivo else ""), lambda: hablar(s.llamar()), callado=True,
                          ayuda=tr("Acuden y pelean a tu lado dos horas del reloj del juego. Cuántos, según tu rango.")))
        out.append(Opcion(tr("Los rangos"), lambda: menu_rangos(s), ayuda=tr("Lo que pide y lo que da cada rango.")))
        if not aqui and l is not None:
            out.append(Opcion(tr("Marcar en el GPS el cuartel: {lugar}").format(lugar=l.nombre), lambda: (s.gps(l), hablar("")), ayuda=tr("Allí se paga la ronda y se decide el golpe al jefe.")))
        out.append(Opcion(tr("El golpe al jefe"), lambda: menu_golpe(s), ayuda=tr("Quedarte con la banda, con quienes te son leales. Se prepara, y las posibilidades se oyen antes de decidir.")))
        out.append(Opcion(tr("Irte de la banda"), lambda: menu_irse(s), ayuda=tr("Pagando, sin rencores; o sin pagar, y que te busquen. Se te dice todo antes.")))
        return out
    return _abrir(s, s.st.banda, ops)


def menu_encargos(s):
    def elegir(e):
        def con(c=None):
            return lambda: encargos.empezar(s, e, c)
        motivo = encargos.motivo(s)
        if motivo:
            s.p.app.son("error")
            return s.p.app.decir(motivo, True)

        def ops(hablar, m):
            pct = AJ.entero("acompana_reparto_pct")
            return [Opcion(tr("Ir en solitario"), con(), ayuda=tr("Todo para ti."), callado=True)] + [
                Opcion(tr("Con {n}, {caracter}").format(n=c["n"], caracter=s.caracter_txt(c)), con(c), callado=True,
                       ayuda=tr("Pelea a tu lado y se lleva el {pct} por ciento de lo tuyo. Si sale bien, te coge lealtad; si cae, la pierde.").format(pct=pct) + " " + s.lealtad_txt(c)) for c in s.st.gente]
        _abrir(s, tr("{encargo}. ¿Con quién vas?").format(encargo=e["nombre"]), ops)

    def ops(hablar, m):
        if not s.st.banda:
            return []
        motivo = encargos.motivo(s)
        out = [Opcion(motivo, ayuda=motivo)] if motivo else []
        for e in encargos.ofertas(s):
            out.append(Opcion(encargos.dificil_txt(s, e), lambda e=e: elegir(e), ayuda=tr("Da {p} puntos de méritos y {r} de respeto, antes de contar el ritmo que tengas en Opciones. Si lo dejas a medias, pierdes algo.").format(
                p=int(num(e, "puntos", 5)), r=int(num(e, "respeto", 4)))))
        return out
    return _abrir(s, tr("Encargos de {banda}").format(banda=s.st.banda), ops)


def menu_companeros(s):
    def uno(ident):
        def ops(hablar, m):
            c = s.companero(ident)
            if c is None:
                return []
            out = [Opcion(lambda: s.lealtad_txt(c), ayuda=tr("Es {caracter}. Sube con lo que hacéis juntos.").format(caracter=s.caracter_txt(c))),
                   Opcion(tr("Charlar un rato"), lambda: hablar(s.charlar(c)), callado=True, ayuda=tr("Una vez al día con cada compañero."))]
            a = s.apuro(c)
            if a is not None:
                nombre = str(a["nombre"]).replace("{n}", c["n"])
                out.append(Opcion(tr("Echarle una mano: {euros}").format(euros=euros(int(num(a, "euros")))), lambda: hablar(s.ayudar(c)), callado=True, ayuda=nombre))
                out.append(Opcion(tr("Decirle que ahora no puedes"), lambda: hablar(s.ayudar(c, False)), callado=True, ayuda=tr("Pierdes un poco de su lealtad.")))
            return out
        c = s.companero(ident)
        a = s.apuro(c)
        return lambda: _abrir(s, tr("{n}, {caracter}").format(n=c["n"], caracter=s.caracter_txt(c)), ops, intro=str(a["nombre"]).replace("{n}", c["n"]) if a else None)

    def ops(hablar, m):
        if not s.st.banda:
            return []
        out = []
        if s.en_cuartel(s.st.banda):
            out.append(Opcion(tr("Invitar a una ronda: {euros}").format(euros=euros(AJ.entero("ronda_euros"))), lambda: hablar(s.ronda()), callado=True,
                              ayuda=tr("Una vez al día. Sube un poco la lealtad de todos y tu respeto.")))
        for c in s.st.gente:
            out.append(Opcion(lambda c=c: tr("{n}, {caracter}: lealtad {k}").format(n=c["n"], caracter=s.caracter_txt(c), k=c["lealtad"]) + (tr(", tiene un apuro") if s.apuro(c) else ""), uno(c["id"]),
                              ayuda=tr("Intro para hablar o echarle una mano.")))
        return out
    return _abrir(s, tr("Compañeros de {banda}").format(banda=s.st.banda), ops)


def menu_rangos(s):
    def ops(hablar, m):
        return [Opcion(tr("{rango}{actual}: {puntos} de méritos y {respeto} de respeto. Paga {paga} al día y la banda se queda el {pct} por ciento").format(
            rango=s.nombre_rango(r), actual=tr(", el tuyo") if r is s.rango() else "", puntos=int(num(r, "puntos")), respeto=int(num(r, "respeto")), paga=euros(int(num(r, "paga"))),
            pct=int(num(r, "parte_pct"))), ayuda=str(r.get("ayuda") or s.nombre_rango(r))) for r in RANGOS]
    return _abrir(s, tr("Los rangos"), ops)


def menu_golpe(s):
    def ops(hablar, m):
        st = s.st
        if not st.banda:
            return []
        motivo = golpe.motivo(s)
        if motivo:
            return [Opcion(motivo, ayuda=golpe.regla_txt(s))]
        g = golpe.estado(s)
        pct = golpe.probabilidad(s)
        out = [Opcion(lambda: tr("Posibilidades: {palabras}, {pct} por ciento. Sospecha del jefe, {sos} de 100").format(palabras=golpe.palabras(golpe.probabilidad(s)), pct=golpe.probabilidad(s),
                                                                                                                       sos=int(golpe.estado(s)["sospecha"])),
                      ayuda=tr("Cuentan los compañeros leales, el respeto que te tienen y lo que prepares. La sospecha baja sola cada día; si llega a 100 después de avisarte, te descubren.")),
               Opcion(tr("Qué pasa si sale"), lambda: hablar(golpe.regla_txt(s)), callado=True, ayuda=golpe.regla_txt(s))]
        for x in PREPARATIVOS:
            hecho = x["id"] in g["hechos"]
            coste = y_lista([euros(int(num(x, "euros"))) if num(x, "euros") else "", tr("{n} horas").format(n=int(num(x, "horas"))) if num(x, "horas") else ""])
            texto = tr("{que}: hecho").format(que=x["nombre"]) if hecho else tr("{que}{coste}. Suma {suma} y levanta {sos} de sospecha").format(
                que=x["nombre"], coste=": " + coste if coste else "", suma=int(num(x, "suma")), sos=int(round(num(x, "sospecha") * s.ritmo()[1])))
            out.append(Opcion(texto, None if hecho else (lambda x=x: _preparar(s, x, hablar)), callado=True, ayuda=str(x.get("ayuda") or x["nombre"])))
        ahora = golpe.motivo_ahora(s)
        fin = ". " + ahora if ahora else ""
        no = tr("Si no sale, estás fuera de {banda}, te buscan unos días y no podrás volver en un tiempo. No pierdes nada más.").format(banda=st.banda)
        out.append(Opcion(tr("Dar el golpe a las bravas, contra el jefe y {k} más").format(k=golpe.guardias(s)) + fin, lambda: hablar(ahora) if ahora else _preguntar(
            s, tr("Vas a pelear por {banda} con {gente}. ¿Seguro?").format(banda=st.banda, gente=y_lista(c["n"] for c in s.leales())), tr("Sí, ahora"), lambda: golpe.pelear(s), no), callado=True,
            ayuda=tr("Se juega: una pelea en el cuartel, con los tuyos. Cuantas más posibilidades, menos gente tiene el jefe.") + " " + no))
        out.append(Opcion(tr("Contar las manos, con un {pct} por ciento").format(pct=pct) + fin, lambda: hablar(ahora) if ahora else _preguntar(
            s, tr("Se decide en un momento, con un {pct} por ciento de posibilidades. ¿Seguro?").format(pct=pct), tr("Sí, que se vote"), lambda: (_a_la_calle(s), golpe.votar(s)), no), callado=True,
            ayuda=tr("Sin pelea: los de la banda eligen entre el jefe y tú.") + " " + no))
        return out
    return _abrir(s, tr("El golpe al jefe"), ops)


def _preparar(s, x, hablar):
    golpe.preparar(s, x)
    if not s.p.mision:
        hablar("")


def menu_irse(s):
    def ops(hablar, m):
        st = s.st
        if not st.banda:
            return []
        n = s.precio_irse()
        dias = AJ.entero("veto_dias")
        paz = tr("Te llevas peor con ellos, pero nadie te busca. No podrás volver a entrar en {dias} días.").format(dias=dias)
        fuga = tr("No pagas nada, pero {banda} te la guarda: pierdes mucho de lo que te respetaban, vendrán {n} a buscarte en menos de un día y no podrás volver en {dias} días.").format(
            banda=st.banda, n=AJ.entero("fuga_gente"), dias=dias)

        def ir(pagando):
            def f():
                banda = st.banda
                t = s.irse(pagando)
                if t:
                    _a_la_calle(s, t)
                elif s.st.banda == banda:
                    hablar("")
            return f
        return [Opcion(tr("Irte en paz, pagando {euros}").format(euros=euros(n)), lambda: _preguntar(s, tr("Irte de {banda} pagando {euros}. ").format(banda=st.banda, euros=euros(n)) + paz, tr("Sí, pagar e irme"), ir(True)),
                       ayuda=paz + " " + tr("El precio sube con el rango e incluye lo que les debas.")),
                Opcion(tr("Irte sin pagar"), lambda: _preguntar(s, tr("Irte de {banda} sin pagar. ").format(banda=st.banda) + fuga, tr("Sí, irme sin pagar"), ir(False)), ayuda=fuga)]
    return _abrir(s, tr("Irte de {banda}").format(banda=s.st.banda), ops)


# ====================================================================== Opciones
def opciones(lista_p, D):
    """En Opciones, Tu banda, tu armero y tu taller de armas (menus_opciones.py)."""
    return [
        lista_p("banda_ajena", tr("Entrar en una banda que ya existe"),
                {"invitaciones": tr("te invitan, y también puedes presentarte"), "presentarte": tr("solo si te presentas tú"), "no": tr("no")},
                tr("Las bandas de la ciudad pueden tenerte entre los suyos: una prueba, rangos, encargos, compañeros y, si quieres, el golpe al jefe para quedártela. Con te invitan, que es lo de serie, "
                   "alguna te busca cuando tienes fama y se te da bien lo que valora. Con solo si te presentas tú, nadie te llama: vas a su cuartel, desde el móvil, en Territorios. Con no, no sale nada; "
                   "si ya estabas en una, queda en pausa. No vale en un servidor en línea ni jugando con amigos.")),
        lista_p("banda_ajena_ritmo", tr("Dureza de la banda en la que entras"),
                {"suave": tr("suave"), "normal": tr("normal"), "exigente": tr("exigente")},
                tr("Con suave, se sube antes, se pierde la mitad de respeto cuando algo sale mal, los plazos son el doble y tus enemigos te buscan menos. Con normal, que es lo de serie, lo que dicen los "
                   "datos. Con exigente, cuesta más subir, los fallos y la sospecha pesan más y los plazos son más cortos. En los tres, se avisa antes de echarte."),
                depende=D("banda_ajena", cuando=lambda c: c["banda_ajena"] != "no")),
    ]
