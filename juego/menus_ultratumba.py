"""Opciones del alma y encuentros de los dos mapas. No se modifica el lugar de partida."""
from . import armonia_espiritus, ciclo_vida as C, espiritu_estado as E, karma_vidas as K
from . import mapas_ultratumba as Mapas, menus_armonia, ultratumba as U
from . import combate_espiritus as B, pacifismo, visiones_ultratumba
from . import fuego_creacion, relatos_jardin, relatos_oriente, relatos_patio
from .i18n import tr
from .menus import Menu, Opcion


def _relato(reino, zona):
    if zona == "aurora":
        if reino == "cielo":
            return tr("Una navegante de Aurora te enseña a reconocer su hogar de oído. Dos pulsos cortos anuncian el amanecer. En el tercero responden las voces de quienes han vuelto.")
        return tr("Entre los restos de una nave, una baliza de Aurora repite una llamada de auxilio. Una voz alienígena intenta responder, pero solo oye su propio eco.")
    if reino == "cielo":
        return {
            "cristiana": tr("Junto a las lámparas una familia deja sitio en su mesa para alguien que nunca conoció. Su anfitriona habla de la comunión con Cristo."),
            "musulmana": tr("El agua corre bajo los árboles del jardín. Un viajero recuerda el perdón que recibió cuando aprendió a contener su ira."),
            "judia": tr("Bajo los olivos, dos personas debaten qué significa el mundo venidero. Una habla del Gan Eden. La otra deja la pregunta abierta."),
            "hindu": tr("Junto a las guirnaldas, una voz recuerda que la alegría de Svarga no es la liberación del ciclo de renacimientos."),
            "budista": tr("En el estanque un loto pierde un pétalo. Tu guía te invita a observar que hasta los mundos felices cambian."),
        }[zona]
    return {
        "cristiana": tr("En la vigilia, una persona oye a los demás cenar tras una puerta que cerró por dentro. Pide compañía para atreverse a abrirla."),
        "musulmana": tr("En el pozo se oye el eco de una vieja ofensa. El guardián recuerda la misericordia y pregunta quién renunciará primero a la venganza."),
        "judia": tr("En la sala se habla de Guehinom y de reparación. Un visitante trata de devolver un nombre que borró de un libro."),
        "hindu": tr("En el puente, una voz evoca Naraka. Cada paso devuelve el eco de una decisión y alguien espera ayuda para dar el siguiente."),
        "budista": tr("La campana repite el eco de una discusión. Una persona te pide ayuda para interrumpir la cadena de ira y sufrimiento."),
    }[zona]


def _aviso():
    return tr("Estos dos mapas son ficción. Reúnen cinco tradiciones distintas. La ayuda entre mundos y la reencarnación son reglas del juego.")


def _estado(p):
    e = U.consultar(p)
    return tr("Espíritus ayudados: {n}. Amparo: {a} de 5. Influencia hostil restante: {r} por ciento.").format(
        n=e.get("auxilios", 0), a=e.get("amparo", 0), r=round(100 * U.presion(p)))


def _cerrar(p):
    while p in p.app.pila and p.app.pila[-1] is not p:
        p.app.cerrar(p.app.pila[-1])


def _confirmar(s):
    p = s.p

    def aceptar():
        if not s.vigente() or p.app.pila[-1] is not menu:
            return
        if not E.en_espiritu(p) and not (U.con_trucos(p) and p.sis.espiritu.entrar(truco=True)):
            return
        if p.sis.espiritu.reencarnar():
            _cerrar(p)
            U.retornos(p)
    menu = Menu(p.app, tr("¿Volver a la vida a los dieciocho años?"), [
        Opcion(tr("Sí, reencarnar"), aceptar, ayuda=tr("Si estás de visita en tu cuerpo, primero lo dejarás. Mantendrás este mundo y el recuerdo de tus vidas.")),
        Opcion(tr("Seguir aquí"), lambda: p.app.cerrar(menu))], espiritu=True)
    p.app.abrir(menu)


def acciones(s):
    p = s.p

    def valida():
        return s.vigente() and p.app.pila[-1] is menu

    def regresar():
        if valida():
            _cerrar(p)
            U.retornos(p)

    otro = "cielo" if s.reino == "infierno" else "infierno"
    def cruzar():
        if not valida():
            return
        if U.entrada(p, otro):
            s.cambiar(otro)
        else:
            p.decir(tr("Ayuda a un espíritu a reparar el daño antes de cruzar al Cielo."), True)

    boletin = tr("Noticias de rescates entre espíritus")

    def noticias():
        if valida() and (lista := U.consultar(p).get("noticias_rescate")):
            p.app.abrir(Menu(p.app, boletin, [Opcion(t) for t in reversed(lista[-10:])], espiritu=True))

    ops = [
        Opcion(_estado(p)), Opcion(K.descripcion(p)), Opcion(B.resumen(p)),
        Opcion(tr("Viajar al Cielo") if otro == "cielo" else tr("Viajar al Infierno"), cruzar),
        Opcion(tr("Regresar al mundo mortal"), regresar,
               ayuda=tr("Conservas tu forma y vuelves al mismo lugar sin reencarnarte.")),
        Opcion(tr("Reencarnar desde aquí"), lambda: valida() and _confirmar(s)),
        Opcion(_aviso())]
    if U.consultar(p).get("noticias_rescate"):
        ops.append(Opcion(boletin, noticias, ayuda=tr("Escucha hasta diez noticias, empezando por la más reciente. Pulsa Intro para repetir una.")))
    menu = Menu(p.app, tr("Opciones del más allá"), ops, espiritu=True)
    p.app.abrir(menu)


def _servicio(s):
    p = s.p
    nombres = Mapas.nombres(s.reino)
    def guiar(i):
        if s.vigente() and p.app.pila[-1] is menu:
            s.destino, s.guia = i, True
            p.app.cerrar(menu)
    ops = [Opcion(_estado(p))]
    for zona in (*U.ZONAS, "aurora"):
        i = Mapas.ZONAS.index(zona)
        personas = [a["nombre"] for a in U.consultar(p)["almas"].values()
                    if a["reino"] == s.reino and a["zona"] == zona]
        if personas:
            ops.append(Opcion(tr("Guiarme a {sitio}. {n}").format(
                sitio=nombres[i], n=", ".join(personas)), lambda i=i: guiar(i)))
    if len(ops) == 1:
        ops.append(Opcion(tr("No hay peticiones pendientes aquí.")))
    def duelo():
        if s.vigente() and p.app.pila[-1] is menu:
            texto = B.duelo(p)
            if texto:
                menu.refrescar(False)
                p.decir(texto, True)
    if s.reino == "infierno":
        ops.append(Opcion(lambda: B.resumen(p)))
        if not pacifismo.activo(p) and len(B.rivales(p)) >= 2:
            ops.append(Opcion(tr("Presenciar un duelo entre espíritus hostiles"), duelo))
    menu = Menu(p.app, nombres[6], ops, espiritu=True)
    p.app.abrir(menu)


def visitar(s, zona):
    if not s.vigente() or s.app.pila[-1] is not s or s.puntos[Mapas.ZONAS.index(zona)] != s.pos:
        return
    if zona == "portal":
        return acciones(s)
    if zona == "servicio":
        return _servicio(s)
    if zona == "creacion":
        return fuego_creacion.abrir(s)
    if zona in ("testamento", "cuspide"):
        return visiones_ultratumba.abrir(s, zona)
    p, reino, posicion = s.p, s.reino, s.pos
    if zona == "aurora":
        U.aurora(p)
    e = U.consultar(p)

    def valida():
        return (s.vigente() and p.app.pila[-1] is menu and reino == s.reino and posicion == s.pos
                and U.consultar(p) is e)

    def respuesta(texto):
        if texto:
            menu.refrescar(False)
            p.son("mision_ok", cat="interfaz", vol=.45)
            p.decir(texto, True)

    def aplicar(callback):
        def ejecutar():
            if valida():
                respuesta(callback())
        return ejecutar

    def actuar(clave, opcion):
        if not valida():
            return
        a = e["almas"].get(clave)
        if a and a["reino"] == reino and a["zona"] == zona:
            if opcion == "combatir":
                return respuesta(B.atacar(p, clave))
            respuesta(U.ofrecer_vida(p, clave) if opcion == "vida" else U.auxilio(p, clave, opcion))

    def reproche(clave, a, guia):
        if not valida():
            return
        if (e["almas"].get(clave) is not a or a["zona"] != zona
                or U.guia_en_infierno(p, clave) is not guia):
            menu.refrescar(False)
            return
        p.decir(tr("El eco lleva la voz de {persona} hasta {guia}. «Te creí. ¡Míranos, los dos en el Infierno! ¿Por qué difundiste esas mentiras?»").format(
            persona=a["nombre"], guia=guia["nombre"]), True)

    def oferta(clave, guia, objetivo):
        destino = e["almas"][objetivo]

        def presenciar():
            if not valida():
                return
            if (e["almas"].get(clave) is not guia or e["almas"].get(objetivo) is not destino
                    or guia["zona"] != zona or guia["reino"] != reino or destino["reino"] != reino
                    or U.siguiente_rescate(p, clave) != objetivo):
                menu.refrescar(False)
                return
            texto = U.rescatar_en_cadena(p, clave, objetivo)
            menu.refrescar(False)
            if texto:
                p.decir(texto, True)

        return Opcion(tr("Presenciar cómo {guia} ofrece ayuda a {objetivo}").format(
            guia=guia["nombre"], objetivo=destino["nombre"]), presenciar,
            ayuda=tr("El otro espíritu decide si acepta. El mérito del rescate corresponde a quien ayuda."))

    def descansar():
        if valida() and zona not in e.get("visitadas", []):
            e.setdefault("visitadas", []).append(zona)
            e["amparo"] = min(5, e.get("amparo", 0) + 1)
            respuesta(tr("Compartes un momento de paz. Tu amparo detendrá una influencia hostil al volver."))

    def opciones():
        ops = [Opcion(_relato(reino, zona))]
        if reino == "cielo" and zona not in e.get("visitadas", []):
            ops.append(Opcion(tr("Compartir un momento de paz"), descansar))
        rescates = U.oportunidades(p) if reino == "infierno" else {}
        for clave, a in e["almas"].items():
            if a["reino"] != reino or a["zona"] != zona:
                continue
            def fila(texto, comando, ident=clave):
                return Opcion(texto.format(n=e["almas"][ident]["nombre"]), lambda: actuar(ident, comando))
            if reino == "cielo":
                if a.get("decision") == "quedarse":
                    ops.append(Opcion(tr("{n} da la bienvenida a otros espíritus.").format(n=a["nombre"])))
                else:
                    ops.append(fila(tr("Preguntar a {n} si desea reencarnarse"), "vida"))
            elif a.get("enemiga"):
                ops.append(fila(tr("Enemigo: {n}. Ofrecer perdón"), "perdonar"))
                ops.append(fila(tr("Protegerte y cortar la influencia de {n}"), "proteger"))
            elif a["paso"]:
                ops.append(fila(tr("Acompañar a {n} al Cielo"), "guiar"))
            else:
                ops.append(fila(tr("Escuchar a {n} y aliviar su castigo"), "escuchar"))
            if reino == "infierno" and (guia := U.guia_en_infierno(p, clave)):
                ops.append(Opcion(tr("Oír el reproche de {persona} a {guia}").format(
                    persona=a["nombre"], guia=guia["nombre"]), lambda k=clave, f=a, g=guia: reproche(k, f, g)))
            if objetivo := rescates.get(clave):
                ops.append(oferta(clave, a, objetivo))
            if reino == "infierno" and not pacifismo.activo(p):
                ops.append(fila(tr("Combatir con {n}"), "combatir"))
        if len(ops) == 1 and reino == "infierno":
            ops.append(Opcion(tr("Ya no quedan espíritus que necesiten ayuda en este lugar.")))
        relato = {"cristiana": relatos_patio, "judia": relatos_patio, "musulmana": relatos_jardin,
                  "hindu": relatos_oriente, "budista": relatos_oriente}.get(zona)
        if relato:
            ops.extend(relato.opciones(p, reino, zona, e, aplicar))
        # Los títulos que empiezan por «Seguir» o «Volver a» son actividades.
        ops.append(Opcion(tr("Volver"), lambda: valida() and p.app.cerrar(menu)))
        return ops
    menu = Menu(p.app, s.nombre(Mapas.ZONAS.index(zona)), opciones, espiritu=True)
    p.app.abrir(menu)


def opciones(p, valida):
    def entrar(reino):
        if not valida() or not U.entrada(p, reino):
            return
        U.inicializar(p)
        Mapas.abrir(p, reino, lambda: U.puede(p), visitar, acciones, teletransporte=lambda: U.con_trucos(p))

    ops = [Opcion(lambda: K.descripcion(p), ayuda=tr("Importan los actos de muchos años. Hacer daño, incluso en respuesta, pesa en el karma. La ayuda y la misericordia también cuentan."))]
    e = U.consultar(p)
    if (caso := e.get("influencia")) and e.get("influencia_origen") not in dict(armonia_espiritus.atacantes(p)):
        ops.append(Opcion(U.aviso(caso) + " " + tr("Rezar las oraciones de la Estrella"), lambda: valida() and U.resistir(p)))
    ops.extend(menus_armonia.opciones(p, valida))
    if U.puede(p):
        if U.entrada(p, "cielo"):
            ops.append(Opcion(tr("Viajar al Cielo"), lambda: entrar("cielo"), ayuda=_aviso()))
        else:
            ops.append(Opcion(tr("Para cruzar al Cielo, ayuda a un espíritu en el Infierno.")))
        ops.append(Opcion(tr("Viajar al Infierno"), lambda: entrar("infierno"),
                          ayuda=tr("También puedes ir voluntariamente a ayudar. Al volver conservas tu forma.")))
    return ops
