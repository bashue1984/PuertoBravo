"""Los menús de la joyería (joyeria.py): el mostrador, el tasador, comprar y vender, los encargos con grabado, tallar,
el taller del oficio, tu joyero, las joyas como regalo y el perista de las casas de empeños. Todo con su ayuda F1."""
from .i18n import tr
from .formato import euros as _euros
from .ajustes import quien_es
from .menus import Menu, Opcion, EntradaTexto
from . import amistades, joyeria as J, menus_industrias


def _elegir(p, titulo, opciones, al_elegir, intro=None):
    """Un menú para elegir una cosa: [(texto, valor, ayuda)]. Al elegir, se cierra y llama a al_elegir(valor)."""
    app = p.app

    def tomar(v):
        def f():
            app.cerrar(m)
            al_elegir(v)
        return f
    ops = [Opcion(t, tomar(v), ayuda=a) for t, v, a in opciones] + [Opcion(tr("Volver"), lambda: app.cerrar(m))]
    m = Menu(app, titulo, ops, intro=intro)
    app.abrir(m)
    return m


def _ratio(gana, puntos, objetivo):
    """Cómo te ha salido el juego de oído, de 0 a 1. Con los reflejos que se resuelven solos, ganar o perder."""
    if puntos > 1 and objetivo:
        return max(0.0, min(1.0, puntos / float(objetivo)))
    return 0.75 if gana else 0.35


def _juego_banco(p, titulo, intro, al_acabar):
    """El juego de oído del banco del taller: Intro a cada golpe del martillo, al compás (rituales.py)."""
    from . import rituales
    n = J.AJ.entero("compas_golpes")
    rituales.jugar(p, titulo, "compas", lambda gana, pts: al_acabar(_ratio(gana, pts, n)), intro=intro, sonido="pico_roca", fondo="taller_ambiente", objetivo=n)


# ====================================================================== el mostrador
def menu_lugar(p, l):
    app = p.app
    from .menus_juego import _menu_lugar
    jo = J.joyero_de(l)
    p.son("campanilla_tienda", cat="interfaz", vol=0.6)

    def ops():
        lista = [Opcion(l.desc or l.nombre, ayuda=tr("Cómo es este sitio. Intro lo vuelve a leer."))]
        lista += menus_industrias.tienda(p, "joyas")
        aqui = J.encargos_aqui(p, l)
        listos = [e for e in aqui if int(e.get("listo", 0)) <= p.dia]
        if listos:
            lista.append(Opcion(tr("Recoger tu encargo"), lambda: (J.recoger_encargos(p, l), m.refrescar(False)), callado=True,
                                ayuda=tr("Lo que encargaste aquí ya está hecho. Va a tu joyero, con su certificado.")))
        elif aqui:
            e = min(aqui, key=lambda x: int(x.get("listo", 0)))
            lista.append(Opcion(tr("Tu encargo estará listo el {f}").format(f=p.fecha_txt(int(e["listo"]))),
                                ayuda=tr("Vuelve ese día o después a esta misma joyería a recogerlo.")))
        lista.append(Opcion(tr("Que {j} tase lo que llevas").format(j=jo.lower() if jo[:3] in ("El ", "La ") else jo), lambda: J.tasar(p, l), callado=True,
                            ayuda=tr("El tasador mira tu joyero y dice lo que vale cada cosa: las piedras, el metal y las joyas. Es gratis. Las joyas robadas las reconoce.")))
        lista.append(Opcion(lambda: J.joyero_txt(p) + tr(". Intro lo abre"), lambda: menu_joyero(p),
                            ayuda=tr("Lo que tienes: joyas, piedras en bruto o talladas y gramos de oro y plata.")))
        lista.append(Opcion(tr("Vender a la joyería"), lambda: menu_vender(p, l),
                            ayuda=tr("Te compran las piedras, el metal y las joyas con certificado, a un {v} por ciento de lo que valen; el metal, a un {m} por ciento.").format(
                                v=J.AJ.entero("venta_pct"), m=J.AJ.entero("metal_venta_pct"))))
        lista.append(Opcion(tr("Comprar una joya"), lambda: menu_comprar(p, l),
                            ayuda=tr("Anillos de pedida, alianzas, sortijas, pulseras, gemelos, pendientes, collares y relojes, para regalar o para ti, con su certificado de autenticidad.")))
        lista.append(Opcion(tr("Encargar una joya a medida, con grabado"), lambda: encargo(p, l),
                            ayuda=tr("Eliges la pieza, el metal, la piedra (tuya o de la casa) y un nombre o un mensaje que grabar. Se paga ahora y se recoge aquí en {d} días.").format(d=J.AJ.entero("encargo_dias"))))
        lista.append(Opcion(tr("Comprar oro o plata"), lambda: menu_metal(p),
                            ayuda=tr("Gramos de metal para hacer tus joyas en el banco del taller.")))
        lista.append(Opcion(tr("Tallar una piedra en bruto"), lambda: menu_tallar(p, l),
                            ayuda=tr("Una piedra en bruto vale poco: tallada, mucho más. La talla la casa, sin riesgo, o tú, si tienes mano, y puede romperse.")))
        lista.append(Opcion(tr("Grabar una joya tuya"), lambda: menu_grabar(p),
                            ayuda=tr("Un nombre o un mensaje por dentro, por {e}. Un regalo con su nombre grabado le llega más.").format(e=_euros(J.AJ.entero("grabado_precio")))))
        lista.append(Opcion(lambda: quien_es(tr("Trabajar un turno de joyer[o|a] en el taller. Tu mano: {h} de 100")).format(h=int(J.habilidad(p))), lambda: turno(p, l), callado=True,
                            ayuda=tr("Un encargo de un cliente en el banco del taller: Intro a cada golpe del martillo, al compás. Cuanto mejor sale, más cobras y más sube tu mano. "
                                     "Un turno al día. Con la mano, el rango del oficio y el valor de lo que haces.")))
        lista.append(Opcion(tr("Hacer tú una joya en el banco del taller"), lambda: hacer(p, l),
                            ayuda=tr("Con tu metal y tu piedra tallada: cada pieza pide su mano. Cuesta {e} el banco. La calidad sale de tu mano y de cómo te salga el compás. Lleva su certificado.").format(
                                e=_euros(J.AJ.entero("banco_precio")))))
        lista.append(Opcion(tr("Salir"), lambda: app.cerrar(m)))
        return lista
    m = _menu_lugar(p, l, ops, intro=J.AJ.frase("frases_entrar", joyero=jo))
    return m


# ====================================================================== tu joyero
def opciones_joyero(p):
    d = J.estado(p)
    lista = []
    for pz in d["piezas"]:
        pdef = J.pieza_def(pz.get("pieza")) or {}
        lista.append(Opcion(J.pieza_txt(pz), ayuda=(pdef.get("desc") or "") + " " + tr("Vale unos {e} euros.").format(e=int(pz.get("valor") or J.valor_pieza(pz)))))
    for pd in d["piedras"]:
        lista.append(Opcion(J.piedra_txt(pd), ayuda=tr("Vale unos {e} euros así. Se talla en una joyería.").format(e=J.valor_piedra(pd)) if not pd.get("tallada") else
                            tr("Vale unos {e} euros. Va en una joya, encargada o hecha por ti.").format(e=J.valor_piedra(pd))))
    for mid, g in d["metales"].items():
        if g:
            lista.append(Opcion(J.metal_txt(mid, g), ayuda=tr("Vale unos {e} euros.").format(e=J.valor_metal(mid, g))))
    lista.append(Opcion(tr("Tu mano de joyero: {h} de 100").format(h=int(J.habilidad(p))),
                        ayuda=tr("Sube con cada turno en el taller y cada pieza o talla que haces. Con más mano, más piezas y mejores.")))
    return lista


def menu_joyero(p):
    app = p.app
    m = Menu(app, lambda: J.joyero_txt(p), lambda: opciones_joyero(p) + [Opcion(tr("Volver"), lambda: app.cerrar(m))])
    app.abrir(m)


def opciones_inventario(p):
    """La línea del joyero en el inventario del móvil."""
    if not J.activo(p):
        return []
    return [Opcion(lambda: J.joyero_txt(p) + tr(". Intro lo abre"), lambda: menu_joyero(p),
                   ayuda=tr("Tus joyas, tus piedras y tu metal: lo que sale de la mina, lo que compras o encargas en la joyería y lo que haces tú."))] + p.sis.joyas.opcion_menu(Opcion)


# ====================================================================== vender y comprar
def menu_vender(p, l):
    app = p.app

    def ops():
        d = J.estado(p)
        lista = []
        for pz in list(d["piezas"]):
            if pz.get("robada"):
                lista.append(Opcion(tr("{cosa}: no tiene certificado a tu nombre").format(cosa=J.pieza_txt(pz, corto=True)), lambda uid=pz["uid"]: (J.vender_pieza(p, l, uid), m.refrescar(False)),
                                    callado=True, ayuda=tr("Es robada. En una joyería la reconocen y pueden llamar a la policía. Eso, al perista de una casa de empeños.")))
            else:
                lista.append(Opcion(tr("{cosa}: {e}").format(cosa=J.pieza_txt(pz), e=_euros(J.precio_venta_pieza(pz))), lambda uid=pz["uid"]: (J.vender_pieza(p, l, uid), m.refrescar(False)),
                                    callado=True, ayuda=tr("La vendes con su certificado.")))
        for pd in list(d["piedras"]):
            lista.append(Opcion(tr("{cosa}: {e}").format(cosa=J.piedra_txt(pd), e=_euros(J.precio_venta_piedra(pd))), lambda uid=pd["uid"]: (J.vender_piedra(p, uid), m.refrescar(False)),
                                callado=True, ayuda=tr("En bruto vale bastante menos que tallada.") if not pd.get("tallada") else None))
        for mid, g in list(d["metales"].items()):
            if g:
                lista.append(Opcion(tr("{cosa}: {e}").format(cosa=J.metal_txt(mid, g), e=_euros(J.precio_venta_metal(mid, g))), lambda mid=mid: (J.vender_metal(p, mid), m.refrescar(False)),
                                    callado=True, ayuda=tr("Vendes todo el que tienes de ese metal.")))
        if not lista:
            lista.append(Opcion(tr("No tienes nada que vender"), ayuda=tr("Las piedras y el metal salen de la mina de Monteferro; las joyas se compran, se encargan o se hacen en el taller.")))
        lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
        return lista
    m = Menu(app, lambda: tr("Vender a la joyería. Tienes {d} euros").format(d=p.j.dinero), ops)
    app.abrir(m)


def menu_comprar(p, l):
    def variantes(pdef):
        out = []
        for me in J.metales():
            pz = {"pieza": pdef["id"], "metal": me["id"], "piedra": None, "calidad": J.AJ.entero("casa_calidad")}
            out.append((tr("En {metal}: {e}").format(metal=me["nombre"], e=_euros(J.precio_compra_pieza(pz))), (me["id"], None), pdef.get("desc")))
            if pdef.get("piedra"):
                for pm in J.piedras_def():
                    pz = {"pieza": pdef["id"], "metal": me["id"], "piedra": J.piedra_de_la_casa(pm["id"]), "calidad": J.AJ.entero("casa_calidad")}
                    out.append((tr("En {metal} con {piedra}: {e}").format(metal=me["nombre"], piedra=pm.get("un", pm["nombre"]), e=_euros(J.precio_compra_pieza(pz))),
                                (me["id"], pm["id"]), tr("La piedra es de {q}, tallada.").format(q=J.quilates_txt(J.AJ("casa_quilates")))))
        return out

    def pieza(pdef):
        _elegir(p, tr("{pieza}. Tienes {d} euros").format(pieza=pdef["nombre"], d=p.j.dinero), variantes(pdef),
                lambda v: J.comprar_pieza(p, l, pdef["id"], v[0], v[1]))
    _elegir(p, tr("Comprar una joya"), [(x.get("nombre", x["id"]), x, x.get("desc")) for x in J.PIEZAS], pieza)


def menu_metal(p):
    ops = []
    for me in J.metales():
        for g in (5, 10, 25):
            ops.append((tr("{cosa}: {e}").format(cosa=J.metal_txt(me["id"], g), e=_euros(J.precio_compra_metal(me["id"], g))), (me["id"], g), None))
    _elegir(p, lambda: tr("Comprar oro o plata. Tienes {d} euros").format(d=p.j.dinero), ops, lambda v: J.comprar_metal(p, v[0], v[1]))


# ====================================================================== tallar y grabar
def menu_tallar(p, l):
    brutas = [pd for pd in J.estado(p)["piedras"] if not pd.get("tallada")]
    if not brutas:
        p.app.son("error")
        p.decir(tr("No tienes piedras en bruto. Salen a veces en la mina de Monteferro, al acabar un turno entero."), True)
        return

    def una(pd):
        ops = [(tr("Que la talle la casa: {e}").format(e=_euros(J.precio_talla(pd))), "casa", tr("Sin riesgo. Sale con la calidad que tenga la piedra."))]
        if J.puede_tallar(p):
            ops.append((tr("Tallarla tú en la rueda"), "tu", tr("Gratis, pero con poca mano se puede romper. Si te sale bien el compás, la piedra gana calidad. Tu mano: {h} de 100.").format(h=int(J.habilidad(p)))))
        else:
            ops.append((tr("Tallarla tú: aún no tienes mano"), None, tr("Hace falta {n} de mano, y tienes {h}. Trabaja turnos en el taller.").format(n=J.AJ.entero("talla_min"), h=int(J.habilidad(p)))))

        def hecho(v):
            if v == "casa":
                J.tallar_casa(p, pd["uid"])
            elif v == "tu":
                _juego_banco(p, tr("Tallar en la rueda"), tr("Intro a cada vuelta de la rueda, al compás."), lambda r: J.tallar_tu(p, pd["uid"], r))
            else:
                p.app.son("error")
        _elegir(p, J.piedra_txt(pd), ops, hecho)
    _elegir(p, tr("Tallar una piedra"), [(J.piedra_txt(pd), pd, tr("Tallada vale unos {e} euros.").format(e=J.valor_piedra(pd, tallada=True))) for pd in brutas], una)


def _pedir_grabado(p, al_acabar):
    def hecho(t):
        al_acabar(str(t or "").strip()[:40])
    p.app.abrir(EntradaTexto(p.app, tr("Qué quieres grabar. Déjalo vacío para no grabar nada"), hecho, maximo=40,
                             ayuda=tr("Un nombre, una fecha o un mensaje corto: hasta cuarenta letras. Si lleva el nombre de quien lo recibe, el regalo le llega más.")))


def menu_grabar(p):
    piezas = [pz for pz in J.estado(p)["piezas"] if not pz.get("robada")]
    if not piezas:
        p.app.son("error")
        p.decir(tr("No tienes joyas que grabar."), True)
        return
    _elegir(p, tr("Grabar una joya: {e}").format(e=_euros(J.AJ.entero("grabado_precio"))), [(J.pieza_txt(pz), pz["uid"], None) for pz in piezas],
            lambda uid: _pedir_grabado(p, lambda t: J.grabar(p, uid, t) if t else p.decir(tr("No grabas nada."), True)))


# ====================================================================== encargos y piezas tuyas
def encargo(p, l):
    """Encargar una pieza: la pieza, el metal, la piedra, el grabado y el precio."""
    def con_pieza(pdef):
        def con_metal(metal):
            def con_piedra(pied):
                def con_grabado(texto):
                    tuya = pied[0] == "tuya"
                    piedra = next((x for x in J.estado(p)["piedras"] if x.get("uid") == pied[1]), None) if tuya else (J.piedra_de_la_casa(pied[1]) if pied[0] == "casa" else None)
                    euros = J.precio_encargo(pdef["id"], metal, piedra, de_la_casa=not tuya, grabado=texto)
                    desc = J.pieza_txt({"pieza": pdef["id"], "metal": metal, "piedra": piedra, "grabado": texto, "calidad": J.AJ("encargo_calidad")}, corto=True)
                    _elegir(p, tr("{cosa}{g}. Cuesta {e}").format(cosa=desc, g=tr(", con el grabado «{t}»").format(t=texto) if texto else "", e=_euros(euros)),
                            [(tr("Encargarla por {e}").format(e=_euros(euros)), True, tr("Se paga ahora y se recoge aquí dentro de {d} días.").format(d=J.AJ.entero("encargo_dias")))],
                            lambda _v: J.encargar(p, l, pdef["id"], metal, pied[1] if tuya else None, pied[1] if pied[0] == "casa" else None, texto))
                _pedir_grabado(p, con_grabado)
            if not pdef.get("piedra"):
                return con_piedra(("no", None))
            ops = [(tr("Sin piedra"), ("no", None), None)]
            for pm in J.piedras_def():
                ops.append((tr("Con {piedra} de la casa").format(piedra=pm.get("un", pm["nombre"])), ("casa", pm["id"]), tr("De {q}, tallada.").format(q=J.quilates_txt(J.AJ("casa_quilates")))))
            for pd in J.estado(p)["piedras"]:
                ops.append((tr("Con tu piedra: {p}").format(p=J.piedra_txt(pd)), ("tuya", pd["uid"]), tr("Si está en bruto, te la tallan y se suma la talla al precio.")))
            _elegir(p, tr("La piedra"), ops, con_piedra)
        _elegir(p, tr("El metal"), [(me["nombre"], me["id"], None) for me in J.metales()], con_metal)
    _elegir(p, tr("Encargar una joya: la pieza"), [(x.get("nombre", x["id"]), x, x.get("desc")) for x in J.PIEZAS], con_pieza)


def hacer(p, l):
    """Hacer tú una pieza en el banco del taller."""
    mot = J.motivo_taller(p)
    if mot:
        p.app.son("error")
        return p.decir(mot, True)

    def con_pieza(pdef):
        def con_metal(metal):
            def con_piedra(uid):
                mot = J.motivo_hacer(p, pdef["id"], metal, uid)
                if mot:
                    p.app.son("error")
                    return p.decir(mot, True)
                if not p.pagar(J.AJ.entero("banco_precio")):
                    return None
                _juego_banco(p, tr("El banco del taller"), tr("Intro a cada golpe del martillo, al compás: cuantos más a tiempo, mejor sale."),
                             lambda r: J.hacer_pieza(p, l, pdef["id"], metal, uid, r))
            talladas = [pd for pd in J.estado(p)["piedras"] if pd.get("tallada")]
            if not pdef.get("piedra") or not talladas:
                return con_piedra(None)
            _elegir(p, tr("La piedra"), [(tr("Sin piedra"), None, None)] + [(J.piedra_txt(pd), pd["uid"], None) for pd in talladas], con_piedra)
        ops = []
        for me in J.metales():
            g = int(J.estado(p)["metales"].get(me["id"], 0))
            ops.append((tr("{metal}: tienes {g} gramos").format(metal=me["nombre"], g=g), me["id"], tr("Esta pieza lleva {n} gramos.").format(n=int(J._num(pdef.get("gramos"), 5)))))
        _elegir(p, tr("El metal"), ops, con_metal)
    ops = [(tr("{pieza}: pide {n} de mano").format(pieza=x.get("nombre", x["id"]), n=int(J._num(x.get("habilidad"), 0))), x,
            tr("Lleva {g} gramos de metal{piedra}. Tu mano: {h} de 100.").format(g=int(J._num(x.get("gramos"), 5)), piedra=tr(" y, si quieres, una piedra tallada") if x.get("piedra") else "", h=int(J.habilidad(p))))
           for x in J.PIEZAS]
    _elegir(p, tr("Hacer una joya: la pieza"), ops, con_pieza)


def turno(p, l):
    mot = J.motivo_taller(p)
    if not mot and J.turno_hecho_hoy(p):
        mot = tr("Hoy ya has hecho tu turno en el taller. Vuelve mañana.")
    if mot:
        p.app.son("error")
        return p.decir(mot, True)
    pieza, metal = J.encargo_cliente(p)
    intro = quien_es(tr("Un cliente quiere {pieza} de {metal}. Intro a cada golpe del martillo, al compás.")).format(pieza=pieza.get("un", pieza["nombre"]), metal=metal["nombre"])
    _juego_banco(p, tr("Turno en el taller de joyería"), intro, lambda r: J.turno_taller(p, pieza, metal, r))


# ====================================================================== regalar y el perista
def opciones_regalo(p, pid, pers, en_mano, cerca, lejos):
    """Las joyas comparten el límite diario de los demás regalos fuera del núcleo."""
    if not J.activo(p):
        return []
    out = []
    for pz in J.estado(p)["piezas"]:
        def dar(uid=pz["uid"]):
            r = p.relacion(pid)
            mano = en_mano()
            if not cerca():
                return lejos()
            hoy = r.setdefault("hoy", {})
            if hoy.get("regalo") == p.dia and not amistades.miembro_nucleo(p, pid):
                return p.decir(tr("Ya le has hecho un regalo hoy. No hay que agobiar."), True)
            if J.regalar(p, pid, pers, uid, mano=mano) is not None:
                hoy["regalo"] = p.dia
                p.app.cerrar()
        out.append(Opcion(tr("De tu joyero: {cosa}").format(cosa=J.pieza_txt(pz)), dar, callado=True,
                          ayuda=tr("Sin pagar nada: es tuya. Cuanto más vale, más le llega, y más si lleva su nombre grabado o es su cumpleaños.")))
    return out


def opciones_empenos(p, l, refrescar):
    """En la casa de empeños, el perista compra las joyas robadas (con el mercado negro, al precio del barrio)."""
    if not J.activo(p):
        return []
    out = []
    for pz in J.robadas(p):
        out.append(Opcion(tr("Vender al perista {cosa}: {e}").format(cosa=J.pieza_txt(pz, corto=True), e=_euros(J.precio_perista(p, pz, l))),
                          lambda uid=pz["uid"]: (J.vender_perista(p, l, uid), refrescar()), callado=True,
                          ayuda=tr("Una joya robada: aquí no preguntan, pero pagan poco. Puede acabar en una investigación por receptación, y si te detienen con ella, te la quitan.")))
    return out
