"""Los menús de tu grupo pequeño (grupo_golpes.py): el grupo y su gente, planear un golpe, los traslados, el reparto, pasar de
banda a grupo y de grupo a banda, y el atajo a lo que tengas (Alt B y «Tu banda o tu grupo», en el móvil)."""
from . import banda_ajena_menus, detenidos, golpes, grupo_datos as GG, grupo_traslados as GT, menus_enlinea, menus_extra, menus_partidas, misvehiculos, sistemas
from .i18n import tr
from .menus import EntradaTexto, Menu, Opcion


def _volver(app, m):
    return Opcion(tr("Volver"), lambda: app.cerrar(m()), ayuda=tr("Vuelve atrás. También sirve Escape."))


def _decir(p, ok, texto):
    if not ok and texto:
        p.app.son("error")
    if texto:
        p.app.decir(texto, True)


# ====================================================================== el atajo
def entrada(p):
    """La entrada del móvil a tu banda o tu grupo, con lo que tienes ahora."""
    j = p.j

    def txt():
        if p.sis.grupo.es():
            return tr("Tu grupo: {n}, {k} de {cupo}").format(n=p.sis.grupo.nombre_txt(), k=j.banda, cupo=p.sis.grupo.plazas())
        if p.en_servidor or j.banda or j.territorios or p.sis.banda_ajena.dentro():
            return tr("Tu banda o tu grupo")
        return tr("Tu banda o tu grupo: no tienes")
    o = Opcion(txt, lambda: abrir(p), ayuda=tr("Va directo a las opciones de tu banda, de tu grupo o de la banda en la que estés. Si no tienes ninguna, te dice cómo tener gente: formar "
                                                  "un grupo pequeño sin barrios, conquistar un barrio o entrar en una banda que ya existe. Jugando, también con Alt B."))
    o.grupo_movil, o.es_mia, o.app_aparatos = "calle", True, "tu_banda"      # su sitio en el móvil (movil_apartados.py, portatil.py)
    return o


def abrir(p):
    """Lo que tengas: el menú de tu grupo, el de tu banda o el de la banda en la que estás; y si no hay nada, cómo tener gente."""
    if p.en_servidor:
        return menus_enlinea.banda(p)
    propia, ajena = bool(p.sis.grupo.es() or p.j.banda or p.j.territorios), p.sis.banda_ajena.dentro()
    if propia and ajena:
        app = p.app
        m = Menu(app, tr("Tu banda o tu grupo"), [
            Opcion(tr("Tu grupo") if p.sis.grupo.es() else tr("Tu banda"), lambda: sistemas.menu_banda(p, Menu, Opcion, EntradaTexto), ayuda=tr("La gente que es tuya.")),
            Opcion(tr("La banda en la que estás"), lambda: banda_ajena_menus.menu_banda(p.sis.banda_ajena), ayuda=tr("Tu rango, los encargos y tus compañeros.")),
            _volver(app, lambda: m)])
        return app.abrir(m)
    if propia:
        return sistemas.menu_banda(p, Menu, Opcion, EntradaTexto)
    if ajena:
        return banda_ajena_menus.menu_banda(p.sis.banda_ajena)
    return menu_sin_nadie(p)


def menu_sin_nadie(p):
    app, g = p.app, p.sis.grupo

    def ops():
        motivo = g.motivo_formar()
        out = [Opcion(tr("Formar un grupo pequeño, sin barrios") + (". " + motivo if motivo else ""), (lambda: formar(p, lambda: app.cerrar(m))) if not motivo else (lambda: _decir(p, False, motivo)),
                      ayuda=tr("Unos pocos de confianza para dar golpes y traslados de vez en cuando. No hay que conquistar nada, no cobran paga y entre un trabajo y otro no piden nada. "
                               "Más adelante puedes meter a más gente o convertirlo en una banda de verdad.")),
               Opcion(tr("Tener una banda de verdad: conquistar un barrio"), lambda: menus_extra.territorios(p),
                      ayuda=tr("Con un barrio puedes reclutar gente, cobrar tributo y tener sede, pero hay que defenderlo y pagar a los tuyos cada medianoche."))]
        out += p.sis.banda_ajena.opciones_territorios()
        return out + [_volver(app, lambda: m)]
    m = Menu(app, tr("No tienes banda ni grupo"), ops, intro=tr("Elige cómo quieres tener gente"))
    app.abrir(m)
    return m


def formar(p, antes=None):
    """Pide el nombre y forma el grupo. Vacío, el juego le pone uno."""
    app = p.app

    def hecho(t):
        if antes:
            antes()
        ok, texto = p.sis.grupo.formar(t)
        if ok:
            menu(p)
        _decir(p, ok, texto)
    app.abrir(EntradaTexto(app, tr("Nombre de tu grupo"), hecho, maximo=30, propuestas=lambda: GG.AJ.lista("nombres"),
                           ayuda=tr("De hasta treinta letras. Tabulador propone nombres. Si lo dejas vacío, el juego le pone uno.")))


# ====================================================================== el menú del grupo
def menu(p):
    app, j, g = p.app, p.j, p.sis.grupo

    def decir(r):
        ok, texto = (bool(r[0]), r[1]) if isinstance(r, tuple) else (True, r)
        _decir(p, ok, texto)
        m.refrescar(False)

    def plan_txt():
        l = p.lug(g.st.plan.get("lugar")) if isinstance(g.st.plan, dict) else None
        return tr("Planear un golpe: tienes planeado el de {lugar}").format(lugar=l.nombre) if l is not None else tr("Planear un golpe")

    def traslado_txt():
        n = len(GT.ofertas(g))
        if n:
            return tr("Traslados: hay {n} para elegir").format(n=n)
        return tr("Traslados: ninguno hasta el {dia}").format(dia=p.fecha_txt(int(g.st.traslado_dia)))

    def reparto_txt():
        return tr("El reparto: {como}").format(como={"papeles": tr("según el papel de cada uno"), "iguales": tr("a partes iguales, contigo"), "generoso": tr("generoso: se llevan más"),
                                                     "tacano": tr("el jefe se lleva más")}[g.reparto()])

    def reparto(d=1):
        r = GG.REPARTOS
        p.cfg["grupo_reparto"] = r[(r.index(g.reparto()) + (d or 1)) % len(r)]
        app.cfg.guardar()

    def nombrar():
        def hecho(t):
            t = " ".join(t.split())[:30]
            if t:
                j.banda_nombre = t
                app.decir(tr("Tu grupo se llama ahora {t}.").format(t=t), True)
                m.refrescar(False)
        app.abrir(EntradaTexto(app, tr("Nombre de tu grupo"), hecho, maximo=30, inicial=j.banda_nombre, propuestas=lambda: GG.AJ.lista("nombres"), ayuda=tr("De hasta treinta letras.")))

    def deshacer():
        def si():
            app.cerrar(conf)
            t = g.deshacer()
            if not g.es():
                app.cerrar(m)
            app.decir(t, True)
        conf = Menu(app, tr("¿Deshaces {grupo}? Se van los {k}").format(grupo=g.nombre_txt(), k=j.banda) if j.banda != 1 else tr("¿Deshaces {grupo}? Se va quien está contigo").format(grupo=g.nombre_txt()), [
            Opcion(tr("No, sigue como está"), lambda: app.cerrar(conf), ayuda=tr("No cambia nada.")),
            Opcion(tr("Sí, deshacerlo"), si, callado=True, ayuda=tr("No se puede deshacer. Cada uno por su lado, sin rencores. Puedes formar otro cuando quieras."))])
        app.abrir(conf)

    def ops():
        gente = bool(j.banda)
        out = []
        if gente:
            out += [Opcion(plan_txt, lambda: menu_planear(p, lambda: m.refrescar(False)),
                           ayuda=tr("Eliges el sitio y el papel de cada uno, y el GPS te lleva. Al llegar a la puerta, en Preparar el golpe, acuden y ya saben lo suyo.")),
                    *([Opcion(traslado_txt, lambda: menu_traslados(p), ayuda=tr("Encargos cortos: recoger una carga y llevarla a otro sitio. Puede haber una emboscada o un control. Salen cada pocos días, y no "
                                                                             "pasa nada si no los haces."))] if g._op("grupo_traslados", GG.TRASLADOS_MODOS) != "no" else []),
                    Opcion(tr("Llamar a los tuyos"), lambda: decir(sistemas.llamar(p)), callado=True, ayuda=tr("Acuden a donde estés, suben a tu vehículo y pelean a tu lado.")),
                    Opcion(tr("Mandarlos a casa"), lambda: decir(sistemas.despedir(p)), callado=True, ayuda=tr("Los que van contigo se dispersan, y vuelven cuando los llames."))]
        out += [Opcion(tr("Buscar a alguien de confianza"), lambda: menu_buscar(p, lambda: m.refrescar(False)),
                       ayuda=tr("Los que se ofrecen estos días, con lo que vale cada uno, y tus conocidos de la calle. Cobran una vez, al entrar; después, su parte de cada trabajo."))]
        if gente:
            out += [Opcion(tr("Tu gente, uno por uno"), lambda: golpes.menu_gente(p), ayuda=tr("El nombre de cada uno, lo que vale y lo leal que te es. Desde su ficha puedes hablarle, invitarle o echarle.")),
                    Opcion(reparto_txt, lambda: (reparto(), m.refrescar()), ajuste=reparto,
                           ayuda=tr("Cómo se reparte lo que sacáis. Intro, o izquierda y derecha, lo cambian; es la misma opción que en Opciones, Tu banda. Con más parte para ellos, más leales; con menos, menos.")),
                    Opcion(tr("Chófer: que venga uno de los tuyos a recogerte"), lambda: misvehiculos.menu_chofer(p),
                           ayuda=tr("Viene con un vehículo y conduce hasta el destino que marques en el GPS.")),
                    *p.sis.arsenal.opciones_banda(Opcion)]
        out += detenidos.opciones_banda(p, Menu, Opcion, lambda: m.refrescar(False)) if p.det_lista() else []
        return out + [
            Opcion(tr("Convertirlo en una banda de verdad"), lambda: menus_extra.territorios(p),
                   ayuda=tr("Hace falta un barrio: aquí se abre Territorios, para conquistar o comprar uno. En cuanto lo tengas se te pregunta si os convertís en banda, con paga, rangos, sede y "
                            "barrios que defender, o si lo dejas y seguís en grupo.")),
            Opcion(tr("Cambiar el nombre"), nombrar, ayuda=tr("Así os llamarán en la calle.")),
            Opcion(tr("Cómo funciona un grupo"), lambda: como_funciona(p), ayuda=tr("Una explicación corta, con las cifras de tu partida.")),
            Opcion(tr("Deshacer el grupo"), deshacer, ayuda=tr("Te pregunta antes.")),
            _volver(app, lambda: m)]
    m = Menu(app, lambda: tr("Tu grupo: {n}, {k} de {cupo}").format(n=g.nombre_txt(), k=j.banda, cupo=g.plazas()), ops)
    m._es_banda = True
    app.abrir(m)
    return m


def como_funciona(p):
    app, g = p.app, p.sis.grupo
    caben = (tr("Ahora cabéis {k}, y como mucho {t}. Con cada trabajo que sale bien cabe alguien más.") if g._op("grupo_crecer", GG.CRECER) == "trabajos" else
             tr("Cabéis {k}, desde el principio.")).format(k=g.plazas(), t=GG.tope(p.j))
    lealtad = {"trabajos": tr("La lealtad solo cambia con los trabajos: sube si salen bien y baja si salen mal."), "fija": tr("La lealtad no cambia: así lo tienes en Opciones."),
               "enfria": tr("Si pasan más de {d} días sin trabajo, la gente se va enfriando, y al final se va.").format(d=GG.AJ.entero("enfria_dias"))}[g.lealtad()]
    lineas = [tr("Un grupo es gente de confianza para dar un golpe de vez en cuando. Sin barrios, sin guerras con otras bandas y sin paga cada medianoche."), caben,
              tr("Los golpes son los preparados de siempre: un banco, un local con caja o un proveedor. Cada uno hace un papel y se lleva su parte."),
              tr("Los traslados son encargos cortos que salen cada pocos días. Nadie te obliga."), lealtad,
              tr("Si ganas un barrio, decides: os convertís en una banda de verdad o dejas el barrio. Y una banda puede volver a ser un grupo."),
              tr("Todo se cambia en Opciones, Tu banda, tu armero y tu taller de armas.")]
    ops = [Opcion(t.rstrip("."), ayuda=tr("Una parte de la explicación. Las demás, con las flechas arriba y abajo.")) for t in lineas]
    ops.append(Opcion(tr("Cómo funcionan los golpes preparados"), lambda: golpes.como_funciona(p), ayuda=tr("Los papeles, las fases y el reparto.")))
    ops.append(_volver(app, lambda: m))
    m = Menu(app, tr("Cómo funciona un grupo"), ops)
    app.abrir(m)


# ====================================================================== la gente
def menu_buscar(p, al_cambiar=None):
    app, g = p.app, p.sis.grupo

    def hacer(f):
        def h():
            r = f()
            _decir(p, *r)
            m.refrescar(False)
            if al_cambiar:
                al_cambiar()
        return h

    def ops():
        motivo = g.motivo_sitio()
        out = [Opcion(motivo, ayuda=tr("Hasta entonces no cabe nadie más."))] if motivo else []
        for f in g.ofrecidos():
            x = golpes.papel(f["papel"])
            out.append(Opcion(tr("{n}, para {papel}: {v} de 100 en {que}. {e} euros").format(n=f["n"], papel=x["nombre"].lower(), v=f[x["atributo"]], que=golpes.ATRIBUTOS[x["atributo"]], e=f["precio"]),
                              hacer(lambda f=f: g.fichar(f)), callado=True,
                              ayuda=tr("Puntería {a}, conducción {b}, nervios {c} y lealtad {d}, de 100. Lo que cobra es una sola vez, al entrar.").format(
                                  a=f["punteria"], b=f["conduccion"], c=f["nervios"], d=f["lealtad"])))
        for k in g.conocidos():
            out.append(Opcion(tr("Pedírselo a {n}, a quien conoces: {e} euros").format(n=k["nombre"], e=p.precio("recluta_grupo_conocido", GG.AJ.entero("precio_conocido"))),
                              hacer(lambda k=k: g.pedir_a_conocido(k)), callado=True,
                              ayuda=tr("Te conoce y te es más leal, pero no todo el mundo vale para esto: depende de su carácter. Si dice que no, no cuesta nada.")))
        if len(out) == (1 if motivo else 0):
            out.append(Opcion(tr("Ahora no se ofrece nadie"), ayuda=tr("En unos días habrá gente nueva. También puedes pedírselo a quien conozcas hablando por la calle.")))
        return out + [_volver(app, lambda: m)]
    m = Menu(app, tr("Buscar a alguien de confianza"), ops)
    app.abrir(m)
    return m


# ====================================================================== los trabajos
def menu_planear(p, al_cambiar=None):
    app, g = p.app, p.sis.grupo

    def olvidar():
        g.st.plan = None
        app.decir(tr("Golpe olvidado."), True)
        m.refrescar(False)
        if al_cambiar:
            al_cambiar()

    def ops():
        out = []
        if isinstance(g.st.plan, dict) and p.lug(g.st.plan.get("lugar")) is not None:
            l = p.lug(g.st.plan["lugar"])
            out = [Opcion(tr("Lo planeado: {lugar}. Cambiar los papeles").format(lugar=l.nombre), lambda: menu_papeles(p, l, al_cambiar), ayuda=tr("El golpe que tienes planeado y quién hace qué.")),
                   Opcion(tr("Olvidar ese golpe"), olvidar, callado=True, ayuda=tr("Borra el plan. No pierdes nada."))]
        for l in g.sitios_de_golpe()[:25]:
            caja = p.caja_de_local(l)
            n = int(caja.get("guardias") or 0)
            hoy = p.atracadas.get(l.id) == p.dia or p.atracadas.get("banco:" + l.id) == p.dia
            out.append(Opcion(tr("{lugar}, a {m} metros: unos {e} euros").format(lugar=l.nombre, m=int(p._dist(l)), e=int(caja["dinero"]))
                              + (tr(". {n} de guardia").format(n=n) if n else tr(". Sin guardia")) + (tr(". Ya lo has atracado hoy") if hoy else ""), lambda l=l: menu_papeles(p, l, al_cambiar),
                              ayuda=tr("Lo que suele haber hoy en la caja y quién la guarda. Con Intro eliges el papel de cada uno.")))
        if not out:
            out.append(Opcion(tr("Por aquí no hay nada que merezca un golpe"), ayuda=tr("Prueba en otra localidad: hacen falta un banco o locales con caja.")))
        return out + [_volver(app, lambda: m)]
    m = Menu(app, tr("Planear un golpe: el sitio"), ops, intro=tr("De más cerca a más lejos"))
    app.abrir(m)
    return m


def menu_papeles(p, l, al_cambiar=None):
    app, g = p.app, p.sis.grupo
    plan = g.plan_de(l) or g.papeles_por_aptitud()

    def texto(f):
        x = golpes.papel(plan.get(f["id"]))
        if x is None:
            return tr("{n}: sin papel, va contigo").format(n=f["n"])
        return tr("{n}: {papel}. {v} de 100 en {que}").format(n=f["n"], papel=x["nombre"].lower(), v=f[x["atributo"]], que=golpes.ATRIBUTOS[x["atributo"]])

    def girar(f, d=1):
        ids = [None] + [x["id"] for x in golpes.PAPELES]
        nuevo = ids[(ids.index(plan.get(f["id"])) + (d or 1)) % len(ids)] if plan.get(f["id"]) in ids else ids[0]
        for b in [b for b, x in plan.items() if x == nuevo and nuevo is not None]:
            del plan[b]                                          # cada papel lo hace uno solo
        plan.pop(f["id"], None)
        if nuevo is not None:
            plan[f["id"]] = nuevo

    def reparto():
        total = int(sum(p.golpe_partes([golpes.papel(x)["parte"] for x in plan.values() if golpes.papel(x)])))
        return tr("Ellos se llevan el {a} por ciento y tú el {b}").format(a=total, b=100 - total)

    def listo():
        if not plan:
            app.son("error")
            return app.decir(tr("Dale un papel al menos a uno."), True)
        t = g.planear(l, plan)
        while app.pila and app.pila[-1] is not p:
            app.cerrar(app.pila[-1])
        app.decir(t, True)

    def ops():
        fichas = p.banda_fichas()
        for b in [b for b in plan if p.banda_ficha(b) is None]:
            del plan[b]
        return [Opcion(lambda f=f: texto(f), lambda f=f: (girar(f), m.refrescar()), ajuste=lambda d, f=f: girar(f, d),
                       ayuda=p.ficha_banda_txt(f) + tr(". Intro, o izquierda y derecha, cambian su papel. Cada papel lo hace uno solo.")) for f in fichas if f.get("baja", 0) < p.dia] + [
            Opcion(reparto, ayuda=tr("Según los papeles y cómo repartas en tu grupo.")),
            Opcion(tr("Listo: guardar el plan y poner el GPS"), listo, callado=True, ayuda=tr("Cuando llegues a la puerta, entra en Preparar el golpe: acuden y cada uno ya tiene su papel. Necesitarás un arma de fuego en la mano.")),
            _volver(app, lambda: m)]
    m = Menu(app, tr("El golpe en {lugar}: quién hace qué").format(lugar=l.nombre), ops, intro=tr("Cada uno tiene ya el papel que mejor se le da"))
    app.abrir(m)
    return m


def menu_traslados(p):
    app, g = p.app, p.sis.grupo

    def ops():
        pct = int(sum(GT.partes(g, [f for f in p.banda_fichas() if f.get("baja", 0) < p.dia])))
        out = [Opcion(tr("{que}: {e} euros en total").format(que=x["nombre"], e=e), lambda x=x, e=e: GT.empezar(g, x, e), callado=True,
                      ayuda=tr("Se recoge en un sitio y se entrega en otro, aquí mismo. Los tuyos vienen contigo y se llevan el {pct} por ciento. Empieza al pulsar Intro.").format(pct=pct)) for x, e in GT.ofertas(g)]
        if not out:
            out = [Opcion(tr("No hay ninguno hasta el {dia}").format(dia=p.fecha_txt(int(g.st.traslado_dia))), ayuda=tr("Salen cada pocos días."))]
        return out + [_volver(app, lambda: m)]
    m = Menu(app, tr("Traslados"), ops)
    app.abrir(m)
    return m


# ====================================================================== de grupo a banda y al revés
def menu_barrio(p):
    """Has ganado un barrio teniendo un grupo: ¿banda de verdad, o lo dejas?"""
    app, g = p.app, p.sis.grupo

    def hacer(f):
        def h():
            app.cerrar(m)
            p.decir(f(), True)
            menus_partidas.autoguardar(p)
        return h
    m = Menu(app, tr("Ya tienes un barrio. ¿Os convertís en una banda de verdad?"), [
        Opcion(tr("Sí: {n} pasa a ser una banda").format(n=g.nombre_txt()), hacer(g.hacerse_banda), callado=True,
               ayuda=tr("Te quedas el barrio, que te paga cada medianoche, y puedes tener mucha más gente. A cambio hay paga, rangos, y un barrio que defender de las demás bandas.")),
        Opcion(tr("No: dejo el barrio y seguimos en grupo"), hacer(g.dejar_el_barrio), callado=True,
               ayuda=tr("El barrio vuelve a quien lo tenía, o queda libre. Seguís como hasta ahora, sin paga ni guerras.")),
        Opcion(tr("Decidirlo luego"), lambda: app.cerrar(m), ayuda=tr("Tienes hasta medianoche. Si no dices nada, sois una banda."))])
    app.abrir(m)
    return m


def menu_quedarse(p):
    """Tu banda deja los barrios: eliges quién se queda en el grupo."""
    app, g = p.app, p.sis.grupo
    motivo = p.bp_ocupado_motivo() or ("" if g.activo() else tr("El grupo para dar golpes está apagado en Opciones."))
    if not motivo and any(str(f.get("tarea", "")).startswith(("encargo", "prestamo")) for f in p.banda_fichas()):
        motivo = tr("Alguno de los tuyos está fuera, de viaje o de encargo: espera a que vuelva.")
    if motivo:
        return _decir(p, False, motivo)
    marcados = {f["id"] for f in g.los_mejores()}
    cupo = GG.tope(p.j)

    def alternar(f):
        def h():
            if f["id"] in marcados:
                marcados.discard(f["id"])
                p.son("tarea_desmarca", cat="interfaz", vol=0.6)
                app.decir(tr("Sin marcar"), True)
            elif len(marcados) >= cupo:
                app.son("error")
                app.decir(tr("Ya has marcado a {n}, los que caben. Desmarca antes a alguien.").format(n=cupo), True)
            else:
                marcados.add(f["id"])
                p.son("tarea_marca", cat="interfaz", vol=0.6)
                app.decir(tr("Marcada"), True)
        return h

    def seguir():
        asoc = p.sis.asociacion
        if asoc.miembro():
            return asoc.preguntar(hacer, tr("Volver, no cambio nada"))
        hacer(None)

    def hacer(salir):
        t = g.quedarse_en_grupo([f for f in p.banda_fichas() if f["id"] in marcados])
        if salir is not None:
            t += " " + (p.sis.asociacion.baja() if salir else p.sis.asociacion.conservar())
        while app.pila and app.pila[-1] is not p:
            app.cerrar(app.pila[-1])
        p.decir(t, True)
        menus_partidas.autoguardar(p)

    def ops():
        return [Opcion(lambda f=f: tr("{n}, lealtad {l}. {marca}").format(n=f["n"], l=f["lealtad"], marca=tr("casilla marcada") if f["id"] in marcados else tr("casilla sin marcar")), alternar(f),
                       callado=True, ayuda=p.ficha_banda_txt(f) + tr(". Intro marca o desmarca: los marcados se quedan.")) for f in p.banda_fichas()] + [
            Opcion(lambda: tr("Dejar {b} barrios y quedaros en grupo, tú y {k} más").format(b=len(p.j.territorios), k=len(marcados)), seguir, callado=True,
                   ayuda=tr("No se puede deshacer. Los barrios vuelven a quien los tenía, las sedes se dejan, te quedas la caja y parte de lo invertido, y los que no estén marcados se van. "
                            "Desde entonces no hay paga, ni rangos, ni barrios que defender.")),
            Opcion(tr("Volver, seguimos como banda"), lambda: app.cerrar(m), ayuda=tr("No cambia nada."))]
    m = Menu(app, tr("Dejar los barrios y quedarse en grupo"), ops, intro=tr("Marca a los que se quedan: caben {n}. Ya están marcados los más leales").format(n=cupo))
    app.abrir(m)
    return m
