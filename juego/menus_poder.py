"""El móvil: Lo que sé de la gente y Política municipal (1.8.3). Las pantallas de poder.py (los secretos y favores de
los poderosos, y quien te chantajea a ti) y de politica.py (las elecciones, la campaña y el pleno)."""
from .i18n import tr

from .menus import Menu, Opcion
from . import menus_alcaldia_red, poder as PO, politica as PL


def opciones_movil(p, Opcion_):
    if getattr(p, "en_servidor", False):                        # en un servidor, solo la alcaldía del servidor, o por qué no la hay
        return menus_alcaldia_red.opciones_movil(p, Opcion_) if p.cfg["alcaldia"] != "no" else []
    lista = []
    if PO.activo(p):
        lista.append(Opcion_(lambda: tr("Lo que sé de la gente: {n}").format(n=_cuantos(p)), lambda: menu_gente(p),
                             ayuda=tr("Los que mandan en la ciudad, lo que sabes de cada uno y los favores que te deben. Desde aquí se descubren sus secretos "
                                      "(siguiéndoles, grabándoles o pagando a un informante) y se usan: chantajear, vender a la prensa o callar. "
                                      "Y si alguien te ha visto hacer algo y te pide dinero, también está aquí.")))
    if PL.nivel(p) != "no":
        lista.append(Opcion_(lambda: tr("Política municipal: ") + _resumen(p), lambda: menu_politica(p),
                             ayuda=tr("Quién manda en el ayuntamiento y qué ha cambiado en la ciudad por ello, la campaña y las elecciones, el próximo pleno y las ordenanzas en vigor.")))
    from . import menus_alcaldia
    lista += menus_alcaldia.opciones_movil(p, Opcion_)          # ser alcalde o alcaldesa (alcaldia.py, 1.8.4, issue 87)
    return lista


def _cuantos(p):
    n = sum(len(p.po_sabe(q["id"])) for q in p.po_personas())
    t = tr("{n} secretos, {f} favores").format(n=n, f=len(p.po_favores()))
    if p.po().get("testigo"):
        t += tr(", y alguien te chantajea")
    return t


def _decir(p, t, error=False):
    if error:
        p.app.son("error")
    if t:
        p.decir(t, True)


def _al_juego(p):
    while len(p.app.pila) > 1 and p.app.pila[-1] is not p:
        p.app.pila.pop()


# ====================================================================== Lo que sé de la gente
def menu_gente(p):
    app = p.app

    def ops():
        lista = []
        if p.po().get("testigo"):
            lista.append(Opcion(lambda: p.po_testigo_txt(), lambda: menu_testigo(p),
                                ayuda=tr("Alguien te vio hacer algo, o tiene una prueba contra ti, y te pide dinero por callar. Intro: pagar, hacerle un recado, amenazarle o negarte.")))
        lista.append(Opcion(lambda: tr("Favores que te deben: {n}").format(n=len(p.po_favores())), lambda: menu_favores(p),
                            ayuda=tr("Cada favor se gasta una vez, cuando lo necesites. Si ahora no sirve, no se gasta.")))
        for q in p.po_personas():
            lista.append(Opcion(lambda q=q: _persona_txt(p, q["id"]), (lambda q=q: menu_persona(p, q["id"])),
                                ayuda=tr("Intro: lo que sabes, cómo descubrir más y qué hacer con ello.")))
        lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
        return lista
    m = Menu(app, tr("Lo que sé de la gente"), ops)
    app.abrir(m)


def _persona_txt(p, pid):
    q = p.po_persona(pid)
    t = p.po_txt(q)
    if p.po_caida(pid):
        return t + ". " + tr("Ha dejado el cargo")
    sabe = p.po_sabe(pid)
    t += ". " + (tr("Sabes {n} cosas de {el}").format(n=len(sabe), el=tr("ella") if q["genero"] == "m" else tr("él")) if sabe else tr("No sabes nada"))
    if p.po_debil(pid):
        t += ". " + tr("Está tocad{o}").replace("{o}", "a" if q["genero"] == "m" else "o")
    return t


def menu_persona(p, pid):
    app = p.app

    def hecho(f):
        def g():
            t = f()
            _decir(p, t, not t)
            if app.pila[-1] is m:
                m.refrescar(False)
        return g

    def seguir(grabar):
        def g():
            if p.po_seguir(pid, grabar):
                _al_juego(p)
        return g

    def ops():
        q = p.po_persona(pid)
        car = p.po_caracter(pid)
        favs = ", ".join(PO.favor_def(f)["nombre"] for f in q["favores"]) or tr("nada")
        lista = [Opcion(tr("{c}. Teme {miedo}. Es {car}. Puede: {favs}.").format(c=PO.may(p.po_txt(q)), miedo=q.get("miedo", ""), car=car.get("nombre", ""), favs=favs),
                        ayuda=tr("Su miedo y su carácter dicen cómo reacciona: quien es recto denuncia más; quien es rencoroso se venga días después; quien es cobarde cede."))]
        if p.po_caida(pid):
            lista.append(Opcion(tr("Ha dejado el cargo. Su relevo llegará en unos días."), ayuda=tr("Hasta entonces no puede hacer favores.")))
        else:
            for sid, est in p.po_sabe(pid).items():
                s = p.po_secreto(pid, sid)
                if s:
                    lista.append(Opcion(PO.may(s["texto"]) + (tr(". Ya l{o} chantajeaste con esto").replace("{o}", "a" if q["genero"] == "m" else "o") if est == "chantajeado" else ""),
                                        (lambda sid=sid: menu_secreto(p, pid, sid)), ayuda=tr("Intro: chantajear, venderlo a la prensa o callar para siempre.")))
            if p.po_por_saber(pid):
                lista.append(Opcion(tr("Seguirl{o}").replace("{o}", "a" if q["genero"] == "m" else "o"), seguir(False),
                                    ayuda=tr("Una misión corta: sale de su sitio y le sigues a pie, de oído, sin pegarte ni perderle. Al llegar adonde va, descubres algo.")))
                lista.append(Opcion(tr("Grabarl{o} con el móvil").replace("{o}", "a" if q["genero"] == "m" else "o"), seguir(True),
                                    ayuda=tr("Una misión corta: vigilas desde cerca el sitio donde se ve con alguien, grabando, y quiet[o|a] o agachad[o|a] cuando pasa la ronda.")))
                lista.append(Opcion(tr("Pagar a un informante: {e} euros").format(e=p.po_coste_informante(pid)), hecho(lambda: p.po_informante(pid)),
                                    ayuda=tr("Al momento, sin moverte. A veces el informante no sabe nada y el dinero se pierde.")))
            if q["favores"]:
                lista.append(Opcion(tr("Sobornarl{o}: {e} euros").replace("{o}", "a" if q["genero"] == "m" else "o").format(e=p.po_precio(pid)),
                                    lambda: menu_soborno(p, pid), ayuda=tr("Comprar un favor sin secreto. Según su carácter lo acepta o no; si se niega, puede denunciarte.")))
        lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
        return lista
    m = Menu(app, lambda: p.po_txt(p.po_persona(pid)), ops)
    app.abrir(m)


def _menu_tipo_favor(p, pid, titulo, hacer):
    app = p.app
    q = p.po_persona(pid)

    def elegir(tipo):
        def f():
            app.cerrar(m)
            t = hacer(tipo)
            _decir(p, t, not t)
            cima = app.pila[-1]
            if hasattr(cima, "refrescar"):
                cima.refrescar(False)
        return f
    m = Menu(app, titulo, [Opcion(PO.may(PO.favor_def(t)["nombre"]), elegir(t), ayuda=PO.favor_def(t).get("desc") or None) for t in q["favores"]] +
             [Opcion(tr("Volver"), lambda: app.cerrar(m))])
    app.abrir(m)


def menu_soborno(p, pid):
    _menu_tipo_favor(p, pid, tr("¿Qué favor le compras?"), lambda tipo: p.po_sobornar(pid, tipo))


def menu_secreto(p, pid, sid):
    app = p.app

    def fin(t):
        while app.pila[-1] is not mp and len(app.pila) > 1:
            app.pila.pop()
        _decir(p, t, not t)
        if hasattr(app.pila[-1], "refrescar"):
            app.pila[-1].refrescar(False)

    def chantajear():
        _menu_tipo_favor(p, pid, tr("¿Qué favor le pides a cambio de callar?"), lambda tipo: p.po_chantajear(pid, sid, tipo))

    mp = app.pila[-1]
    q = p.po_persona(pid)
    s = p.po_secreto(pid, sid)
    ops = []
    if p.po_sabe(pid).get(sid) == "sabido" and q["favores"]:
        ops.append(Opcion(tr("Chantajear: un favor a cambio de callar"), chantajear,
                          ayuda=tr("Te deberá un favor de los que puede hacer. Según su carácter, puede denunciarte en el acto o vengarse días después.")))
    ops.append(Opcion(tr("Vendérselo a la prensa: {e} euros").format(e=p.po_euros_prensa(pid, sid)), lambda: fin(p.po_prensa(pid, sid)),
                      ayuda=tr("Se publica. Si es grave, deja el cargo y llega otra persona; si no, queda tocad[o|a] unos días. Cobras, y los vecinos lo agradecen.")))
    ops.append(Opcion(tr("Callar para siempre"), lambda: fin(p.po_callar(pid, sid)),
                      ayuda=tr("Lo olvidas: ya no podrás usarlo. Tu prestigio entre los vecinos sube un poco.")))
    ops.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
    m = Menu(app, PO.may(s["texto"]), ops)
    app.abrir(m)


def menu_favores(p):
    app = p.app

    def usar(f, lado=1):
        def g():
            ok, t = p.po_usar(f, lado)
            _decir(p, t, not ok)
            while app.pila[-1] is not m and len(app.pila) > 1:
                app.pila.pop()
            m.refrescar(False)
        return g

    def pleno(f):
        def g():
            mm = Menu(app, tr("¿Cómo quieres que voten?"), [Opcion(tr("A favor"), usar(f, 1), ayuda=tr("Los concejales que te deben el favor votan a favor.")), Opcion(tr("En contra"), usar(f, -1), ayuda=tr("Los concejales que te deben el favor votan en contra.")),
                                                            Opcion(tr("Volver"), lambda: app.cerrar(mm))])
            app.abrir(mm)
        return g

    def ops():
        lista = []
        for f in p.po_favores():
            lista.append(Opcion(p.po_favor_txt(f), pleno(f) if f["tipo"] == "pleno" else usar(f),
                                ayuda=(PO.favor_def(f["tipo"]).get("desc") or "") + " " + tr("Intro lo gasta.")))
        if p.po().get("juicio"):
            q = p.po_persona(p.po()["juicio"])
            lista.append(Opcion(tr("Guardado para tu próximo juicio: la ayuda de {n}").format(n=q["nombre"] if q else "?"),
                                ayuda=tr("Se aplica solo cuando te juzguen.")))
        if not lista:
            lista.append(Opcion(tr("Nadie te debe nada"), ayuda=tr("Se consiguen chantajeando con un secreto o con un soborno.")))
        lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
        return lista
    m = Menu(app, tr("Favores que te deben"), ops)
    app.abrir(m)


def menu_testigo(p):
    app = p.app

    def hecho(f):
        def g():
            app.cerrar(m)
            t = f()
            _decir(p, t, not t)
            cima = app.pila[-1]
            if hasattr(cima, "refrescar"):
                cima.refrescar(False)
        return g

    def recado():
        if p.po_testigo_recado():
            _al_juego(p)
    t = p.po().get("testigo") or {}
    m = Menu(app, lambda: p.po_testigo_txt() or tr("Ya nadie te chantajea"), [
        Opcion(tr("Pagarle {e} euros").format(e=t.get("euros", 0)), hecho(p.po_testigo_pagar), ayuda=tr("Se olvida de lo que vio, y si tenía una prueba, te la da.")),
        Opcion(tr("Hacerle un recado"), recado, ayuda=tr("Llevar un paquete a un sitio de esta localidad. Al llegar, se olvida de lo que vio.")),
        Opcion(tr("Amenazarle"), hecho(p.po_testigo_asustar), ayuda=tr("Con más fama, más fácil. Si no se asusta, va a la policía.")),
        Opcion(tr("Negarte"), hecho(p.po_testigo_negar), ayuda=tr("Va a la policía con lo que tiene: te buscan, o la policía se queda con la prueba.")),
        Opcion(tr("Volver"), lambda: app.cerrar(m))])
    app.abrir(m)


# ====================================================================== Política municipal
def _resumen(p):
    a = p.po_alcalde()
    if p.po_en_campana():
        return tr("en campaña. ") + p.po_campana_txt()
    if not a:
        return tr("sin alcalde")
    return tr("manda {n}").format(n=a["nombre"])


def efectos_txt(p):
    ef = p.po_efectos()
    partes = []
    if ef["patrullas"]:
        partes.append(tr("{n} patrullas de más por la calle").format(n=ef["patrullas"]) if ef["patrullas"] > 0 else tr("{n} patrullas de menos por la calle").format(n=-ef["patrullas"]))
    for k, mas, menos in (("impuestos", tr("impuestos y facturas un {n} por ciento más caros"), tr("impuestos y facturas un {n} por ciento más baratos")),
                          ("licencias", tr("licencias un {n} por ciento más caras"), tr("licencias un {n} por ciento más baratas")),
                          ("precios", tr("las tiendas un {n} por ciento más caras"), tr("las tiendas un {n} por ciento más baratas"))):
        n = int(round((ef[k] - 1.0) * 100))
        if n:
            partes.append((mas if n > 0 else menos).format(n=abs(n)))
    if ef["cierre_bares"]:
        partes.append(tr("los bares cierran {n} horas más tarde").format(n=ef["cierre_bares"]) if ef["cierre_bares"] > 0 else tr("los bares cierran {n} horas antes").format(n=-ef["cierre_bares"]))
    if ef["camaras_puerto"]:
        partes.append(tr("cámaras de vigilancia en el puerto"))
    return (PO.may("; ".join(partes)) + ".") if partes else tr("La ciudad está como siempre.")


def menu_politica(p):
    app = p.app

    def hecho(f):
        def g():
            t = f()
            _decir(p, t, not t)
            while app.pila[-1] is not m and len(app.pila) > 1:
                app.pila.pop()
            m.refrescar(False)
        return g

    def ops():
        lista = []
        a = p.po_alcalde()
        pr = p.po_programa()
        if a:
            lista.append(Opcion(tr("Manda {n}, con la alcaldía {programa}. {efectos}").format(n=a["nombre"], programa=pr["nombre"] if pr else "", efectos=efectos_txt(p)),
                                ayuda=tr("Lo que ha cambiado en la ciudad por quien manda y por las ordenanzas en vigor.")))
        if p.po_en_campana():
            lista.append(Opcion(lambda: p.po_campana_txt(), ayuda=tr("La encuesta de El Faro. Se vota a medianoche del día de las elecciones.")))
            if PL.interviene(p):
                ca = p.poc()["campana"]
                for c in ca["cands"]:
                    q = p.po_persona(c)
                    if q and c != PL.JUG:                        # tu campaña está en La alcaldía (menus_alcaldia.py)
                        prog = p._po_prog(c)
                        lista.append(Opcion(tr("{n}, candidat{o} {programa}: «{lema}»").format(n=q["nombre"], o="a" if q["genero"] == "m" else "o",
                                                                                          programa=prog["nombre"] if prog else "", lema=prog["lema"] if prog else ""),
                                            (lambda c=c: menu_candidato(p, c, m)), ayuda=tr("Intro: financiar su campaña, comprarle votos o destapar un escándalo.")))
                if not ca.get("interventor"):
                    lista.append(Opcion(tr("Hacer de interventor[|a] en el recuento"), hecho(p.po_interventor),
                                        ayuda=tr("Si alguien intenta hacer trampa en el recuento, lo ves y se anula. Te pagan una dieta.")))
                lista += p.sis.votar.opciones_movil(Opcion, hecho, Menu)     # votar por correo y la mesa electoral (votar.py, issue 114)
        else:
            e = p.poc().get("eleccion")
            if e is not None:
                lista.append(Opcion(tr("Próximas elecciones: dentro de {d} días").format(d=max(0, int(e) - p.dia)),
                                    ayuda=tr("La campaña empieza unos días antes.")))
        if p.po_pleno_pendiente():
            lista.append(Opcion(lambda: p.po_pleno_txt(), ayuda=tr("Se vota a medianoche del día del pleno.")))
            if PL.interviene(p):
                euros = p.po_coste_soborno_pleno()
                lista.append(Opcion(tr("Sobornar a un concejal para que vote a favor: {e} euros").format(e=euros), hecho(lambda: p.po_sobornar_pleno(1, 1)),
                                    ayuda=tr("Un voto más a favor. Si alguno lo cuenta, se anula todo lo comprado y la policía se fija en ti.")))
                lista.append(Opcion(tr("Sobornar a un concejal para que vote en contra: {e} euros").format(e=euros), hecho(lambda: p.po_sobornar_pleno(1, -1)),
                                    ayuda=tr("Un voto más en contra. Si alguno lo cuenta, se anula todo lo comprado y la policía se fija en ti.")))
                if any(f["tipo"] == "pleno" for f in p.po_favores()):
                    lista.append(Opcion(tr("Presionar con un favor que te deben"), lambda: menu_favores(p), ayuda=tr("En Favores que te deben, los de votos en el pleno.")))
        for o in p.poc()["ordenanzas"]:
            od = PL.ordenanza_def(o.get("id"))
            if od and int(o.get("hasta", 0)) >= p.dia:
                lista.append(Opcion(tr("En vigor hasta el día {d}: {ordenanza}. {lema}.").format(d=o["hasta"], ordenanza=od["nombre"], lema=od["lema"]), ayuda=tr("Una ordenanza del ayuntamiento que sigue en vigor hasta el día que se dice.")))
        for n in list(reversed(p.poc()["noticias"]))[:5]:
            lista.append(Opcion(tr("Día {d}: {texto}").format(d=n.get("dia", ""), texto=n.get("texto", "")), ayuda=tr("Una noticia reciente del ayuntamiento.")))
        lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
        return lista
    m = Menu(app, tr("Política municipal"), ops)
    app.abrir(m)


def menu_candidato(p, cid, padre):
    app = p.app

    def hecho(f):
        def g():
            t = f()
            app.cerrar(m)
            _decir(p, t, not t)
            padre.refrescar(False)
        return g
    q = p.po_persona(cid)
    ops = [Opcion(tr("Financiar su campaña: {e} euros").format(e=PL.AJP.entero("financiar_euros")), hecho(lambda: p.po_financiar(cid)),
                  ayuda=tr("Sube en las encuestas. Legal, aunque no barato.")),
           Opcion(tr("Comprar votos: {e} euros").format(e=PL.AJP.entero("comprar_euros")), hecho(lambda: p.po_comprar_votos(cid)),
                  ayuda=tr("Sube más, pero si te pillan se hunde y la policía se fija en ti."))]
    for sid in p.po_sabe(cid):
        s = p.po_secreto(cid, sid)
        if s:
            ops.append(Opcion(tr("Destapar un escándalo: {s}").format(s=s["texto"]), hecho(lambda sid=sid: p.po_escandalo(cid, sid)),
                              ayuda=tr("Se publica lo que sabes y se le hunde la campaña. Si es grave, deja el cargo y la carrera.")))
    ops.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
    m = Menu(app, q["nombre"] if q else "", ops)
    app.abrir(m)
