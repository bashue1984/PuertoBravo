"""El móvil: La calle y la policía, lo que se sabe de ti (1.8.3). Las pantallas de crimen_memoria.py y sus mecánicas:
la vigilancia de fondo, las pruebas que has dejado (y limpiarlas), quién te la tiene jurada, lo que se dice por la calle
(desmentirlo o vender un chisme), lo que traman las bandas y los grupos de la ciudad."""
from . import contenido
from .i18n import tr

from . import gente as G
from .menus import Menu, Opcion
from . import (conspiraciones as CS, grupos_ciudad as GR, pruebas_crimen as PC, rivales as RV, rumores as RU, testigos as TM,
               vigilancia as VG)
from .crimen_memoria import may
from . import familia_peligro as FP


def algo_activo(p):
    return contenido.permite(p, "menus_crimen") and (VG.nivel(p) != "no" or PC.nivel(p) != "no" or RV.nivel(p) != "nunca" or RU.nivel(p) != "nunca"
                                                     or CS.nivel(p) != "nunca" or GR.activo(p) or FP.activo(p) or bool(p.j.captura.cosas))


def opciones_movil(p, Opcion_):
    if not contenido.permite(p, "menus_crimen"):
        return contenido.opciones_fuera(p, "menus_crimen", Opcion_, tr("La calle y la policía: lo que se sabe de ti"))
    if not algo_activo(p):
        return []
    return [Opcion_(tr("La calle y la policía: lo que se sabe de ti"), lambda: menu(p),
                    ayuda=tr("La vigilancia de la policía, las pruebas que has dejado, quién te la tiene jurada, lo que se dice de ti por la calle, "
                             "lo que traman las bandas y lo que piensan de ti los grupos de la ciudad."))]


def _al_juego(p):
    while len(p.app.pila) > 1 and p.app.pila[-1] is not p:
        p.app.pila.pop()


def _hecho(p, m, f):
    """Hace f y vuelve a leer el menú. «m» puede ser una función que lo devuelve: el menú aún no existe mientras se
    construyen sus opciones (1.8.4, foro: «Lo que traman las bandas» cerraba el juego con una pista)."""
    def g():
        f()
        (m() if callable(m) and not hasattr(m, "refrescar") else m).refrescar(False)
    return g


def menu(p):
    app = p.app

    def ops():
        lista = []
        if VG.nivel(p) != "no":
            lista.append(Opcion(lambda: tr("Vigilancia de fondo: ") + (p.vg_estado_txt().strip() or tr("La policía no se fija en ti.")),
                                lambda: menu_vigilancia(p),
                                ayuda=tr("Cuánto se fija en ti la policía aunque no te busque. Sube con la mercancía que mueves, los delitos que nadie ve y los sucesos graves. "
                                         "Intro: sobornar para que miren a otro lado.")))
        if PC.nivel(p) != "no":
            lista.append(Opcion(lambda: tr("Pruebas que has dejado: {n}").format(n=len(p.pc_lista())), lambda: menu_pruebas(p),
                                ayuda=tr("Huellas, casquillos, cámaras y el vehículo que usaste. Mientras la policía no las encuentre, puedes limpiarlas.")))
        if RV.nivel(p) != "nunca" or RU.nivel(p) != "nunca":
            lista.append(Opcion(lambda: tr("Quién te la tiene jurada: {n}").format(n=len(p.rv_lista()) + len(_familiares(p))), lambda: menu_rivales(p),
                                ayuda=tr("Los rivales que se te escaparon y te recuerdan, y los familiares de quienes heriste que te buscan.")))
        if RU.nivel(p) != "nunca":
            lista.append(Opcion(lambda: tr("Lo que se dice por la calle: {n}").format(n=len(p.ru_lista()) + len(p.ru_chismes())), lambda: menu_rumores(p),
                                ayuda=tr("Lo que se cuenta de ti, con la versión de cada barrio, y los chismes de las bandas, que se pueden vender.")))
        if CS.nivel(p) != "nunca":
            lista.append(Opcion(lambda: tr("Lo que traman las bandas: ") + p.cs_txt(), lambda: menu_conspiracion(p),
                                ayuda=tr("Si una banda prepara un golpe contra lo tuyo y te ha llegado alguna pista, aquí puedes adelantarte, sobornar a uno o poner una trampa.")))
        o = FP.opcion_movil(p, Opcion)                           # tu familia en peligro (familia_peligro.py, issue 83)
        if o is not None:
            lista.append(o)
        lista += p.sis.captura.opcion_movil()                    # lo que te quitó la banda que te secuestró (captura.py)
        if GR.activo(p):
            lista.append(Opcion(tr("Grupos de la ciudad"), lambda: menu_grupos(p), ayuda=tr("Lo que piensa de ti cada grupo, y hacerles un favor.")))
        lista.append(Opcion(lambda: tr("Los testigos: ") + {"corren": tr("corren a denunciar"), "momento": tr("denuncian al momento"), "no": tr("no denuncian")}[TM.modo(p)],
                            ayuda=tr("Se cambia en Opciones, La calle: gente, policía y bandas.")))
        lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
        return lista
    m = Menu(app, tr("La calle y la policía"), ops)
    app.abrir(m)


def menu_vigilancia(p):
    app = p.app
    precio = VG.AJ.entero("soborno_euros")

    def sobornar():
        app.cerrar(m)
        p.vg_sobornar()
    m = Menu(app, lambda: tr("Vigilancia de fondo: ") + (p.vg_estado_txt().strip() or tr("La policía no se fija en ti.")), [
        Opcion(tr("Sobornar para que miren a otro lado: {e} euros").format(e=precio), sobornar,
               ayuda=tr("Casi siempre baja mucho la vigilancia; si sale mal, sube. También baja sola cada día, y más si no haces nada.")),
        Opcion(tr("Volver"), lambda: app.cerrar(m))])
    app.abrir(m)


def menu_pruebas(p):
    app = p.app

    def ops():
        lista = []
        for pr in p.pc_lista():
            estado = tr("la policía ya la tiene") if pr.get("hallada") else tr("la policía aún no la ha encontrado")
            texto = may(p.pc_nombre(pr)) + ", " + tr("del día {d}").format(d=pr.get("dia", p.dia)) + ": " + estado
            lista.append(Opcion(texto, (lambda pr=pr: accion(pr)), ayuda=_ayuda_prueba(pr)))
        if not lista:
            lista.append(Opcion(tr("No hay pruebas contra ti"), ayuda=tr("Lo que hagas sin guantes, disparando o con cámaras delante dejará alguna.")))
        lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
        return lista

    def accion(pr):
        if pr.get("hallada"):
            app.son("error")
            return p.decir(tr("Ya no se puede hacer nada: está en manos de la policía."), True)
        if pr["tipo"] == "casquillos":
            o = p.pc_casquillos_cerca(pr)
            if o is not None:
                p.pc_recoger(o)
                return m.refrescar(False)
            if pr.get("mapa") == p.mundo.id:
                p.fijar_gps(pr["x"], pr["y"], tr("los casquillos"), radio=3)
            return p.decir(tr("Los casquillos siguen en {d}. Ve allí y pulsa Intro sobre ellos.").format(d=pr.get("donde", "")) +
                           (tr(" Te lo marco en el GPS.") if pr.get("mapa") == p.mundo.id else ""), True)
        if pr["tipo"] == "coche":
            if p.pc_quemar(pr):
                _al_juego(p)
            return
        if pr["tipo"] == "camara":
            if p.pc_sobornar(pr):
                m.refrescar(False)
            return
        p.decir(tr("Las huellas no se pueden limpiar: la próxima vez, ponte guantes. Se compran en la ferretería."), True)
    m = Menu(app, tr("Pruebas que has dejado"), ops)
    app.abrir(m)


def _ayuda_prueba(pr):
    if pr["tipo"] == "casquillos":
        return tr("Intro: si estás al lado, los recoges; si no, el GPS te lleva hasta ellos.")
    if pr["tipo"] == "coche":
        return tr("Intro, a su lado y a pie: lo quemas. Arde unos segundos y explota: aléjate. Si es tuyo, lo pierdes.")
    if pr["tipo"] == "camara":
        return tr("Intro, cerca del local: sobornas al dueño para que borre la grabación por {e} euros. Si se niega, llama a la policía.").format(e=PC.AJ.entero("soborno_camara"))
    return tr("Una huella no se borra. Con guantes de la ferretería no las dejas.")


def _familiares(p):
    return [f for f in p.cm()["familiares"] if isinstance(f, dict) and f.get("estado") in ("espera", "busca")]


def menu_rivales(p):
    app = p.app

    def ops():
        lista = [Opcion(p.rv_txt(r), ayuda=tr("Lo que se sabe de este rival. Vuelve cuando menos te lo esperas: en un tiroteo, en un golpe, de noche por la calle o en la cárcel."))
                 for r in p.rv_lista(todos=True)[::-1]]
        for f in _familiares(p):
            que = tr("quiere vengarse") if f.get("tipo") == "venganza" else tr("no quiere ni verte en su trabajo")
            lista.append(Opcion(tr("{n}, {parentesco} de {victima}: {que}").format(n=f["nombre"], parentesco=f["parentesco"], victima=f["victima"], que=que),
                                ayuda=tr("Por lo que le pasó en {d}. Con los días se le pasará.").format(d=f.get("donde", ""))))
        if not lista:
            lista.append(Opcion(tr("Nadie te la tiene jurada, de momento"), ayuda=tr("Ahora mismo nadie tiene ganas de vengarse de ti.")))
        lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
        return lista
    m = Menu(app, tr("Quién te la tiene jurada"), ops)
    app.abrir(m)


def menu_rumores(p):
    app = p.app

    def ops():
        lista = []
        b = p.cm_barrio()
        for r in p.ru_lista():
            texto = p.ru_texto(r, b["id"] if b else None) or p.ru_texto(r)
            lista.append(Opcion(tr("{t} En {d}, {f}").format(t=texto, d=r.get("donde", ""), f=p.ru_fuerza_txt(r)), (lambda r=r: desmentir(r)),
                                ayuda=tr("Así lo cuentan donde estás; cada barrio lo cuenta a su manera. Intro: desmentirlo; sale bien {n} de cada 100 veces, según lo bien que te ven los vecinos.")
                                .format(n=int(p.ru_prob_desmentir()))))
        for c in p.ru_chismes():
            lista.append(Opcion(c["texto"] + (tr(" Ya lo has vendido.") if c.get("vendido") else ""), (lambda c=c: vender(c)),
                                ayuda=tr("Un chisme de la calle. Intro: vendérselo a una banda, que te lo agradecerá; si es de otra banda y se entera, no le gustará.")))
        if not lista:
            lista.append(Opcion(tr("Hoy no se dice nada de ti"), ayuda=tr("Lo que hagas se contará por la calle, cada barrio a su manera. Cuanta más gente conozcas, más te enterarás.")))
        lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
        return lista

    def desmentir(r):
        p.ru_desmentir(r)
        m.refrescar(False)

    def vender(c):
        if c.get("vendido"):
            app.son("error")
            return p.decir(tr("Ese chisme ya lo has vendido."), True)
        bandas = [n for n in G.nombres_bandas() if n != p.j.banda_nombre]

        def a(banda):
            def f():
                app.cerrar(mb)
                p.ru_vender(c, banda)
                m.refrescar(False)
            return f
        mb = Menu(app, tr("¿A qué banda se lo vendes?"), [Opcion(f"{n}: {p.rep_banda_txt(p.rep_banda(n))}", a(n), ayuda=tr("Le vendes la mercancía a esta banda; el texto dice cómo te ve.")) for n in bandas] + [Opcion(tr("Volver"), lambda: app.cerrar(mb))])
        app.abrir(mb)
    m = Menu(app, tr("Lo que se dice por la calle"), ops)
    app.abrir(m)


def menu_conspiracion(p):
    app = p.app

    def ops():
        lista = [Opcion(lambda: p.cs_txt(), ayuda=tr("Con informantes (Territorios, Defensa de tus barrios) o con el barrio de tu parte te llegan más pistas, y antes."))]
        c = p.cs()
        if c is not None and c.get("pistas"):
            lista.append(Opcion(tr("Adelantarte: asaltar su escondite"), p.cs_adelantar,
                                ayuda=tr("Una misión contra su escondite. Si la cumples, no hay golpe; y si cae su jefe, su barrio entra en guerra de sucesión.")))
            lista.append(Opcion(tr("Sobornar a uno de ellos: {e} euros").format(e=CS.AJ.entero("soborno_euros")), _hecho(p, lambda: m, p.cs_sobornar),
                                ayuda=tr("Si acepta, convence a los suyos de dejarlo. Si no, adelantan el golpe.")))
            if not c.get("trampa"):
                lista.append(Opcion(tr("Poner una trampa: más guardias, {e} euros").format(e=CS.AJ.entero("trampa_euros")), _hecho(p, lambda: m, p.cs_trampa),
                                    ayuda=tr("Tu gente vigila lo que van a atacar. Cuando vengan, les estarán esperando, y la calle se reirá de ellos.")))
        lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
        return lista
    m = Menu(app, tr("Lo que traman las bandas"), ops)
    app.abrir(m)


def menu_grupos(p):
    app = p.app

    def ops():
        lista = []
        for g in GR.GRUPOS:
            barrios = [b["nombre"] for mp in p.mapas.values() for b in getattr(mp, "barrios", []) or [] if b["id"] in g["barrios"]]
            ayuda = tr("Están en {b}.").format(b=", ".join(barrios)) if barrios else ""
            if g.get("favor"):
                ayuda += " " + tr("Intro: {f}").format(f=g["favor"]) + (tr(", por {e} euros").format(e=g["favor_euros"]) if g["favor_euros"] else "") + "."
                rival = GR.grupo_def(g.get("rival"))
                if rival is not None:
                    ayuda += " " + tr("A {r} no les gustará.").format(r=rival["nombre"])
            lista.append(Opcion((lambda g=g: p.gr_txt(g)), (lambda g=g: (p.gr_favor(g), m.refrescar(False))) if g.get("favor") else None, ayuda=ayuda.strip() or None))
        lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
        return lista
    m = Menu(app, tr("Grupos de la ciudad"), ops)
    app.abrir(m)
