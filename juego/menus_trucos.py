"""Las pantallas de los trucos (versión 1.8.2): la sección de Opciones, la sección Trucos del móvil, por categorías, y los
pequeños menús para elegir (un arma, una hora, un vehículo, un lugar, la gente de alrededor...). La lógica está en
trucos.py y trucos_mundo.py; los textos de cada truco, en trucos.json."""
from .entidades import Objeto, Persona
from .combate import UMBRAL, ayuda_arma
from . import maquinas_limpieza, menus_equipo_fs, seleccion_robo, trucos_armas, modo_banda
from . import afecto_cotidiano as AC
from .i18n import tr
import math
import random

from .menus import Menu, Opcion
from . import trucos as T, progreso_protegido as PP
from . import trucos_servicios as TSU
from . import gente, justicia, espiritu_estado as E, espiritu_guardas as G, identidad_prision as IP
from . import trucos_mundo as TM
from . import trucos_juegos
from . import charla
from . import ficha_vehiculo, flota_local
from . import ajustes_vehiculo
from . import azar
from . import trucos_tiempo
from . import tienda_portatil
from . import guardar_escaso
from . import mochila
from . import world_news, epocas, pacifismo, acompanantes_comunidad


# ====================================================================== Opciones
def seccion_opciones(seccion, si_no):
    """La sección Trucos de Opciones (menus_juego.opciones)."""
    return seccion(tr("Trucos"), [
        si_no("permitir_trucos", tr("Permitir trucos"),
              tr("Con no, que es lo de serie, no hay trucos y el juego es como siempre. Con sí, aparece en el móvil, la M, la sección Trucos: interruptores que "
                 "se quedan puestos en la partida, como la munición infinita o que la policía no te busque, y acciones al momento, como dar dinero, curarte, "
                 "reparar el vehículo o ir al destino del GPS. Cada truco explica con F1 lo que hace. La partida en la que uses uno queda marcada con trucos "
                 "y ya no gana logros; se avisa antes. Ni permitirlos ni usarlos guarda la partida: la marca llega a tu partida guardada cuando la guardas, "
                 "también con el guardado automático o el rápido; si sales sin guardar, tu ranura queda como estaba, sin la marca. En un servidor en línea solo valen si su dueño los permite, y nunca los que dan dinero ni ventaja.")),
        si_no("trucos_amigos", tr("Dejar usar trucos en la partida que abres a tus amigos"),
              tr("Solo cuenta jugando con amigos. Con no, que es lo de serie, mientras tu partida esté abierta a tus amigos nadie usa trucos, ni tú. "
                 "Con sí, tus amigos y tú podéis usar los trucos que no cambian el mundo de todos, si cada uno los tiene permitidos en sus opciones.")),
        si_no("inicio_sin_discapacidad_fisica", tr("Partidas nuevas sin discapacidad física"),
              tr("Con Permitir trucos, activa la protección física antes de nacer o de empezar como adulto. Marca la partida nueva con trucos y desactiva sus logros. No cambia la partida en curso ni las guardadas.")),
        si_no("inicio_sin_discapacidad_mental", tr("Partidas nuevas sin discapacidad mental"),
              tr("Con Permitir trucos, activa la protección mental antes de nacer o de empezar como adulto. Marca la partida nueva con trucos y desactiva sus logros. No cambia la partida en curso ni las guardadas.")),
    ], tr("Permitir los trucos en tus partidas y en la que abres a tus amigos."))


# ====================================================================== el móvil
def opciones_movil(p, Opcion_=Opcion):
    if not p.cfg["permitir_trucos"]:
        return []
    motivo = p.trucos_motivo()
    if motivo:
        return [Opcion_(tr("Trucos: no disponibles aquí"), lambda: (p.app.son("error"), p.app.decir(motivo, True)), ayuda=motivo)]
    return [Opcion_(lambda: tr("Trucos") + (tr(": {n} puestos").format(n=_puestos(p)) if _puestos(p) else ""), lambda: abrir(p),
                    ayuda=tr("Interruptores que se quedan puestos y acciones al momento, por categorías. F1 explica cada truco. Usar uno marca la partida con trucos y deja de ganar logros."))]


def _puestos(p):
    return len(T.puestos(p))


def abrir(p):
    """Entra en los trucos. La primera vez, en una partida sin marcar, avisa de lo que supone."""
    app = p.app
    d = p.tru()
    if d["marcada"] or d["avisado"]:
        return menu_principal(p)

    def seguir():
        d["avisado"] = True
        app.cerrar(m)
        menu_principal(p)
    m = Menu(app, tr("Aviso: si usas un truco, esta partida quedará marcada con trucos y ya no ganará logros. Los que ya tienes se quedan. ¿Entrar?"), [
        Opcion(tr("Sí, ver los trucos"), seguir, ayuda=tr("Mirar no marca nada: la partida se marca al poner un truco o usar una acción, y la marca llega a tu partida guardada cuando la guardas.")),
        Opcion(tr("No, volver"), lambda: app.cerrar(m), ayuda=tr("Sales sin tocar nada."))])
    app.abrir(m)


def menu_principal(p):
    app = p.app

    def categoria(c):
        def titulo():
            n = _puestos_cat(p, c["id"])
            return tr("{nombre}: {n} puestos").format(nombre=c["nombre"], n=n) if n else c["nombre"]
        return Opcion(titulo, lambda: menu_categoria(p, c), ayuda=c.get("ayuda", ""))

    def ops():
        lista = [Opcion(lambda: _estado_txt(p), ayuda=tr("Si la partida está marcada con trucos, cuántos tienes puestos, tu Espíritu y lo ganado con los trucos de crecer."))]
        lista.extend(modo_banda.selector(p, lambda: menu))
        categorias = T.categorias_con_trucos()
        lista.extend(categoria(c) for c in categorias if c["id"] != "servicios_ciudad")
        lista += menus_equipo_fs.opcion(p, truco=True)
        if _puestos(p):
            lista.append(Opcion(tr("Lo que tienes puesto"), lambda: menu_puestos(p), ayuda=tr("Solo los interruptores que tienes puestos, para quitarlos de uno en uno.")))
        lista.extend(categoria(c) for c in categorias if c["id"] == "servicios_ciudad")
        lista.append(Opcion(tr("Volver"), lambda: app.cerrar(), ayuda=tr("Vuelve al móvil. También sirve Escape.")))
        return lista
    menu = Menu(app, tr("Trucos"), ops, intro=tr("Elige una categoría. Dentro, F1 explica cada truco; los interruptores se ponen y se quitan con Intro o con las flechas izquierda y derecha"))
    app.abrir(menu)


def _estado_txt(p):
    d = p.tru()
    partes = [tr("Partida marcada con trucos: no gana logros.") if d["marcada"] else tr("Partida sin trucos todavía: gana logros.")]
    partes.append(tr("Trucos puestos: {n}.").format(n=_puestos(p)))
    esp = p.truco_espiritu_txt()
    if esp:
        partes.append(esp)
    if d.get("bajas") or d.get("comidas"):
        partes.append(p.truco_crecer_txt())
    from .trucos_mundo import deuda_total
    if deuda_total(p):
        partes.append(tr("Debes {n} euros de negocios a plazos.").format(n=deuda_total(p)))
    juegos = trucos_juegos.resumen(p)
    if juegos:
        partes.append(juegos)
    return " ".join(partes)


def _puestos_cat(p, cat):
    return sum(1 for t in T.de_categoria(cat) if t["tipo"] == T.I and p.truco_guardado(t["id"]))


def opcion_truco(p, t, refrescar=None):
    """La opción de un truco en su lista: un interruptor (sí o no), una acción o un pequeño menú."""
    app = p.app

    def motivo():
        return p.trucos_motivo(t) or (TSU.motivo(p, t["id"]) if t["id"] in TSU.LOCALES else "")

    def sufijo():
        return tr(". No disponible aquí") if motivo() else ""
    if t["tipo"] == T.I:
        def alternar(d=1):
            app.decir(p.truco_alternar(t["id"]), True)
            if refrescar:
                refrescar()
        return Opcion(lambda: "{n}: {v}".format(n=t["nombre"], v=tr("sí") if p.truco_guardado(t["id"]) else tr("no")) + sufijo(), alternar, ajuste=alternar,
                      ayuda=t.get("ayuda", ""), callado=True)
    if t["tipo"] == T.A:
        return Opcion(lambda: t["nombre"] + sufijo(), lambda: p.truco_hacer(t["id"]), ayuda=t.get("ayuda", ""), callado=True)

    def submenu():
        configuracion = t['id'] in ('elegir_categoria_objetivo', 'elegir_categoria_atraco')
        if E.observador(p) and not configuracion:
            return G.denegar(app)
        m = motivo()
        if m:
            app.son("error")
            app.decir(m, True)
            return
        f = SUBMENUS.get(t["id"])
        if f:
            return (G.permitir if configuracion else G.fisico)(app, f, p, t)
    return Opcion(lambda: t["nombre"] + sufijo(), submenu, ayuda=t.get("ayuda", ""))


def menu_categoria(p, c):
    app = p.app
    m = None

    def ops():
        lista = [opcion_truco(p, t, lambda: m.refrescar(False)) for t in T.de_categoria(c["id"])]
        lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve a las categorías de trucos. También sirve Escape.")))
        return lista
    m = Menu(app, c["nombre"], ops)
    app.abrir(m)


def menu_puestos(p):
    app = p.app
    m = None

    def ops():
        lista = [opcion_truco(p, T.POR_ID[i], lambda: m.refrescar(False)) for i in T.puestos(p)]
        return (lista or [Opcion(tr("No tienes ningún truco puesto"), ayuda=tr("Los interruptores se ponen dentro de cada categoría."))]) + \
            [Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve a las categorías de trucos."))]
    m = Menu(app, tr("Lo que tienes puesto"), ops)
    app.abrir(m)


# ====================================================================== los pequeños menús
def _volver(app, m):
    return Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve a la lista de trucos. También sirve Escape."))


def _lista(p, titulo, ops, intro=None):
    app = p.app
    caja = {}
    m = Menu(app, titulo, lambda: (ops() if callable(ops) else ops) + [Opcion(tr("Volver"), lambda: app.cerrar(caja["m"]),
                                                                              ayuda=tr("Vuelve a la lista de trucos. También sirve Escape."))], intro=intro)
    caja["m"] = m
    app.abrir(m)
    return m


def _dar_arma(p, t):

    def dar(a):
        def f():
            if a.get("especial") == "limpieza" and (not E.local(p) or not p.cfg["servicios_urbanos"] or trucos_armas.pendiente(p, a["id"])):
                return
            n = T.cantidad(t, 200)
            p.dar_arma(a["id"], n if a.get("tipo") in ("fuego", "explosivo") else 0)
            p.j.arma = a["id"]
            p.truco_hecho(tr("{nombre} en la mano.").format(nombre=a["nombre"]))
        return f
    extras = [a for a in maquinas_limpieza.portatiles(p) if not trucos_armas.pendiente(p, a["id"])] if E.local(p) and p.cfg["servicios_urbanos"] else []
    armas = sorted(T._armas_de_verdad(p) + extras, key=lambda a: a["nombre"])
    _lista(p, tr("Darte un arma"), [Opcion(a["nombre"] + (tr(", ya la tienes") if a["id"] in p.j.armas else ""), dar(a), ayuda=ayuda_arma(a), callado=True) for a in armas])


def _dar_objeto_valor(p, t):

    def dar(ident, it):
        def f():
            if p.moc_meter(ident, False, callar=True):
                p.truco_hecho(tr("A la mochila: {nombre}. {moc}.").format(nombre=it["nombre"], moc=p.moc_txt()))
        return f
    _lista(p, tr("Meter un objeto de valor en la mochila"),
           lambda: [Opcion(tr("{nombre}, vale unos {valor} euros").format(nombre=it["nombre"], valor=it.get("valor", 0)), dar(k, it), ayuda=it.get("desc", ""), callado=True)
                    for k, it in sorted(mochila.CATALOGO.items(), key=lambda kv: kv[1]["nombre"])])


def _dar_sustancias(p, t):
    if not p.modo_adulto():
        p.app.son("error")
        p.app.decir(tr("Solo con el contenido para adultos activado."), True)
        return

    def dar(s):
        def f():
            n = max(1, T.cantidad(t, 5))
            p.j.sustancias[s["id"]] = int(p.j.sustancias.get(s["id"], 0)) + n
            p.truco_hecho(tr("Tienes {n} más de {nombre}.").format(n=n, nombre=s.get("nombre", s["id"])))
        return f
    _lista(p, tr("Darte sustancias"), [Opcion(s.get("nombre", s["id"]), dar(s), ayuda=s.get("desc", ""), callado=True) for s in p.dato_adulto("sustancias") if s.get("id")])


def _habilidades(p, t):
    from .extras2 import HABILIDADES

    def nombre(k):
        return HABILIDADES[k][0] if k in HABILIDADES else k.replace("_", " ")

    def op(k):
        def texto():
            base = tr("{nombre}: nivel {n}").format(nombre=nombre(k), n=p.nivel(k))
            if PP.minimo(p, "hab." + k) is not None:
                base += tr("; experiencia {n}, nivel máximo diez").format(n=round(p.j.hab.get(k, 0.0), 2))
            return base + PP.sufijo(p, "hab." + k)

        def aj(d):
            actual = float(p.j.hab.get(k, 0.0))
            n = max(0, min(10, p.nivel(k) + d))
            valor = float(60 * n * n)
            if d > 0:
                valor = max(actual, valor)
                if PP.minimo(p, "hab." + k) is not None:
                    valor = max(valor, actual + 600.0 * d)
            p.j.hab[k] = valor
            p.trucos_usar()
            p.app.decir(texto(), True)
        return Opcion(texto, ajuste=aj, ayuda=HABILIDADES.get(k, ("", tr("Una de tus habilidades.")))[1]
                      + tr(" Con la protección del progreso puesta, un mínimo guardado no se puede reducir. Desde el nivel diez, derecha suma seiscientos puntos de experiencia; el nivel y sus efectos siguen limitados a diez."))
    claves = list(HABILIDADES) + [k for k in p.j.hab if k not in HABILIDADES]
    _lista(p, tr("Nivel de cada habilidad"), [op(k) for k in claves], intro=tr("Cambia el nivel con las flechas izquierda y derecha"))


ESTADISTICAS = (
    ("salud", tr("Salud"), 1, 2000, 10), ("salud_max", tr("Salud máxima"), 10, 2000, 10), ("blindaje", tr("Blindaje"), 0, 100, 10), ("foco", tr("Concentración"), 0, 100, 10),
    ("animo", tr("Ánimo"), 0, 100, 10), ("ciudadania", tr("Prestigio entre los vecinos"), 0, 100, 5), ("reputacion", tr("Fama en la calle"), 0, 100, 5),
    ("vida_prot.forma", tr("Forma física"), 0, 100, 10), ("joyeria.habilidad", tr("Práctica de joyería"), 0, 100, 10),
    ("trucos.espiritu", tr("Espíritu"), 0, 100, 10),
    ("carne_puntos", tr("Puntos del carné"), 0, 12, 1), ("cocina_practica", tr("Práctica de cocina"), 0, 100, 10), ("banda", tr("Gente de tu banda"), 0, 40, 1),
)


def _estadisticas(p, t):
    j = p.j

    def op(attr, nombre, lo, hi, paso):
        entero = isinstance(PP.valor(p, attr), int) and not isinstance(PP.valor(p, attr), bool)

        def texto():
            return "{n}: {v}".format(n=nombre, v=int(float(PP.valor(p, attr)))) + PP.sufijo(p, attr)

        def aj(d):
            actual = float(PP.valor(p, attr))
            v = max(lo, min(hi, actual + paso * d))
            if d > 0:
                v = max(actual, v)
                if PP.minimo(p, attr) is not None:
                    v = max(v, actual + paso * d)
            if attr == "salud":
                v = min(v, float(j.salud_max))
            elif attr == "salud_max":
                minimo_salud = PP.minimo(p, "salud")
                if minimo_salud is not None and v < minimo_salud:
                    # Un máximo ya menor se puede subir por pasos, nunca bajar más.
                    v = max(actual, v) if actual < minimo_salud else minimo_salud
            PP.poner(p, attr, int(v) if entero else v)
            if attr == "salud_max":
                j.salud = min(j.salud, j.salud_max)
            if attr == "ciudadania":
                j.prestigio.sobre = 0.0                  # lo que se pone es el prestigio entero, sin nada por encima de 100
            p.trucos_usar()
            p.app.decir(texto(), True)
        return Opcion(texto, ajuste=aj, ayuda=tr(
            "Se cambia con las flechas izquierda y derecha, de {paso} en {paso}, entre {lo} y {hi}.").format(
                paso=paso, lo=lo, hi=hi) + tr(
            " Con la protección del progreso puesta, un mínimo guardado no se puede reducir y derecha permite seguir aumentando el valor.")
            + (tr(" La salud actual no se puede aumentar por encima de la salud máxima: sube primero el máximo. Un mínimo de salud protegido no se rebaja; tampoco se baja el máximo por debajo de ese mínimo.") if attr in ("salud", "salud_max") else ""))

    _lista(p, tr("Tus estadísticas"), [op(*e) for e in ESTADISTICAS
                                      if "." in e[0] or hasattr(j, e[0])],
           intro=tr("Cambia cada una con las flechas izquierda y derecha"))


def _guardaespaldas(p, t):
    j = p.j

    def actuales():
        return [q for q in p.personas if q.tipo == "aliado" and not q.muerto and not getattr(q, "de_banda", False)
                and not IP.escolta_voluntaria(p, q)]

    def aj(d):
        n = max(0, min(10, len(actuales()) + d))
        lista = actuales()
        while len(lista) < n:
            lista.append(p.crear_aliado())
        while len(lista) > n:
            q = lista.pop()
            if q in p.personas:
                p.personas.remove(q)
        j.guardaespaldas = n
        p.trucos_usar()
        p.app.decir(tr("Guardaespaldas: {n}").format(n=n), True)
    if p.mundo.tipo == "mar":
        p.app.son("error")
        p.app.decir(tr("En mitad del mar no te acompaña nadie."), True)
        return
    _lista(p, tr("Guardaespaldas"), [Opcion(lambda: tr("Guardaespaldas: {n}").format(n=len(actuales())), ajuste=aj, ayuda=t.get("ayuda", ""))],
           intro=tr("Cambia cuántos con las flechas izquierda y derecha"))


def _poner_estrellas(p, t):

    def poner(n):
        def f():
            if n == 0:
                p.limpiar_busqueda(hablar=False)
            else:
                p.j.puntos_busqueda = float(UMBRAL[n - 1])
            p.truco_hecho(tr("Nivel de búsqueda: {n}.").format(n=n))
            p.app.cerrar(m)
        return f
    m = _lista(p, tr("Poner el nivel de búsqueda"), [Opcion(tr("{n} estrellas").format(n=n) if n != 1 else tr("Una estrella"), poner(n), callado=True,
                                                                        ayuda=tr("Intro: la policía te busca con ese nivel. Cero lo borra.")) for n in range(6)])


def _personas_cercanas(p, t):
    app = p.app

    def lista():
        x, y = p.pos()
        gente = sorted((q for q in p.personas if q.dist(x, y) < 90), key=lambda q: q.dist(x, y))
        return [Opcion(lambda q=q: "{n}, {e}. {s}".format(n=q.nombre, e=tr("caído") if q.muerto else tr("te ataca") if q.hostil else tr("tranquilo"),
                                                         s=p.situar(q.x, q.y, "")).strip(), (lambda q=q: _persona(p, q, m)),
                       ayuda=tr("Intro: curarla, traerla, que te ataque, que se calme, derribarla o que se vaya.")) for q in gente] or \
            [Opcion(tr("No hay nadie cerca"), ayuda=tr("A noventa metros no hay nadie."))]
    m = _lista(p, tr("La gente de alrededor"), lista)


def _persona(p, q, padre):
    app = p.app

    def hecho(texto):
        p.truco_hecho(texto)
        app.cerrar(mm)
        padre.refrescar(False)

    def curar():
        q.muerto = False
        q.salud = max(100.0, float(q.salud))
        hecho(tr("{n} se levanta como nuevo.").format(n=q.nombre))

    def traer():
        x, y = p.pos()
        q.x, q.y = p.mundo.punto_libre(x + 2.0, y + 2.0)
        hecho(tr("{n} aparece a tu lado.").format(n=q.nombre))

    def hostil():
        if pacifismo.avisar(p):
            return
        q.hostil, q.activo, q.estado = True, True, "ataca"
        hecho(tr("{n} va a por ti.").format(n=q.nombre))

    def calmar():
        q.hostil, q.agresor, q.estado = False, False, "quieto"
        hecho(tr("{n} se calma.").format(n=q.nombre))

    def derribar():
        if pacifismo.avisar(p):
            return
        q.muerto, q.salud = True, 0.0
        if p.objetivo is q:
            p.objetivo = None
        hecho(tr("{n} cae al suelo.").format(n=q.nombre))

    def quitar():
        if pacifismo.avisar(p):
            return
        if p.objetivo is q:
            p.objetivo = None
        if q in p.personas:
            q.muerto, q.salud = True, 0.0     # que cuente como fuera en las misiones y las guerras (1.8.3)
            p.personas.remove(q)
        hecho(tr("{n} se va.").format(n=q.nombre))
    mm = Menu(app, q.nombre, [Opcion(tr("Curarla o levantarla"), curar, callado=True, ayuda=tr("Le devuelve la salud entera; si estaba caída, se levanta.")), Opcion(tr("Traerla a tu lado"), traer, callado=True, ayuda=tr("La pone a un par de metros de ti.")),
                              Opcion(tr("Que te ataque"), hostil, callado=True, ayuda=tr("Se vuelve hostil y va a por ti.")), Opcion(tr("Que se calme"), calmar, callado=True, ayuda=tr("Deja de atacar y se queda quieta.")),
                              Opcion(tr("Derribarla"), derribar, callado=True, ayuda=tr("Cae al suelo al momento, sin pelear.")), Opcion(tr("Que se vaya"), quitar, callado=True, ayuda=tr("Desaparece de la calle.")),
                              Opcion(tr("Volver"), lambda: app.cerrar(mm))])
    app.abrir(mm)


def _hacer_aparecer(p, t):
    estado = {"n": 1}

    def crear(modo, en_veh=False):
        def f():
            if modo in ("enemigo", "pandillero") and pacifismo.avisar(p):
                return
            if p.mundo.tipo == "mar":
                p.app.son("error")
                p.app.decir(tr("En mitad del mar no aparece nadie."), True)
                return
            n = estado["n"]
            x, y = p.pos()
            if modo == "perro":
                try:
                    T._a_adoptar_perro(p, t)
                except T._NoSePuede as e:                        # lo que no se puede se dice, nunca cierra el juego
                    p.app.son("error")
                    p.app.decir(str(e), True)
                    return
                p.truco_hecho(tr("Tu perro viene a tu lado."))
                return
            if modo == "aliado":
                for _ in range(n):
                    p.crear_aliado()
                p.truco_hecho(tr("Llegan {n} aliados.").format(n=n))
                return
            nuevos = []
            for _ in range(n):
                if modo == "civil":
                    q = Persona("civil", *p.mundo.punto_libre(x + random.uniform(-15, 15), y + random.uniform(-15, 15)), None)
                    q.nombre = charla.ficha(q)["nombre"]
                    q.estado = "pasea"
                else:
                    tipo = "policia" if modo == "policia" else "banda" if modo == "pandillero" else "enemigo"
                    clase = "pandillero_calle" if modo == "pandillero" else ""
                    ficha = gente.enemigo(gente.grupo(clase, tipo=tr("Pandillero") if modo == "pandillero" else tr("Policía") if modo == "policia" else tr("Enemigo"),
                                                      arma="pistola", salud=70))
                    ang = random.uniform(0, 2 * math.pi)
                    q = gente.vestir(Persona(tipo, *p.mundo.punto_libre(x + math.sin(ang) * random.uniform(8, 18), y + math.cos(ang) * random.uniform(8, 18)), ficha["nombre"]), ficha)
                    q.hostil = modo != "policia"
                    q.estado = "ataca" if q.hostil else "quieto"
                    q.activo = True
                    q.agresor = q.hostil
                    if q.tipo == "banda":
                        q.avisado = True
                nuevos.append(q)
            if en_veh and modo in ("enemigo", "pandillero"):
                mod = "sedan" if "sedan" in p.modelos else next(iter(p.modelos))
                v = p.llegar_en_vehiculo(mod, nuevos)
                if v is not None:
                    p.truco_hecho(tr("Llegan {n} en un vehículo.").format(n=n))
                    return
            p.personas.extend(nuevos)
            p.truco_hecho(tr("Aparecen {n} cerca de ti.").format(n=n))
        return f

    def cuantos(d):
        estado["n"] = max(1, min(10, estado["n"] + d))
        p.app.decir(tr("Cuántos: {n}").format(n=estado["n"]), True)
    _lista(p, tr("Hacer aparecer gente"), [
        Opcion(lambda: tr("Cuántos: {n}").format(n=estado["n"]), ajuste=cuantos, ayuda=tr("De uno a diez, con las flechas izquierda y derecha.")),
        Opcion(tr("Enemigos que te atacan"), crear("enemigo"), callado=True, ayuda=tr("Aparecen cerca de ti, armados y hostiles.")), Opcion(tr("Enemigos que llegan en un vehículo"), crear("enemigo", True), callado=True, ayuda=tr("Llegan en un coche, se bajan y van a por ti.")),
        Opcion(tr("Pandilleros"), crear("pandillero"), callado=True, ayuda=tr("Gente de una banda que aparece cerca y te ataca.")), Opcion(tr("Pandilleros que llegan en un vehículo"), crear("pandillero", True), callado=True, ayuda=tr("Gente de una banda que llega en un coche y se baja a pelear.")),
        Opcion(tr("Policías, tranquilos"), crear("policia"), callado=True, ayuda=tr("Agentes que aparecen cerca y se quedan quietos, sin buscarte.")), Opcion(tr("Aliados que te acompañan"), crear("aliado"), callado=True, ayuda=tr("Te siguen y pelean de tu lado.")),
        Opcion(tr("Gente de la calle"), crear("civil"), callado=True, ayuda=tr("Viandantes normales alrededor de ti.")), Opcion(tr("Un perro"), crear("perro"), callado=True, ayuda=tr("Aparece un perro cerca de ti."))])


def _traer_vehiculo(p, t):
    local, j, mundo = flota_local.local(p), p.j, p.mundo

    def vigente(menu):
        return (p.app.partida is p and p.j is j and p.mundo is mundo and p.app.pila and p.app.pila[-1] is menu
                and flota_local.local(p) == local and not p.trucos_motivo(t))

    def traer(ident, sub=None):
        if not vigente(sub or m) or (sub and p.app.pila[-2:] != [m, sub]):
            return
        mo = p.modelos.get(ident)
        if not mo or mo["id"] != ident:
            return p.app.decir(tr("Este pedido ya no está disponible."), True)
        x, y = p.pos()
        px, py = p.mundo.punto_libre(x + 4.0, y + 2.0)
        v = p.crear_vehiculo(ident, px, py, 0, None)
        v.cerrado = False
        v.propio = True
        p.hacer_mio(v, callar=True)
        if mo.get("vuela"):
            p.vuelo_prep(v)
        if local and mundo.tipo == "mar" and not mo.get("barco") and p.truco("navegar_con_cualquiera"):
            v._agua_libre = True
        p.truco_hecho(tr("{nombre} aparece a tu lado. {situar}.").format(nombre=mo["nombre"], situar=p.situar(v.x, v.y, tr("Está"))))
        if sub:
            p.app.cerrar(sub)
        p.app.cerrar(m)

    def variantes(base, nombres, ayuda):
        if not vigente(m):
            return
        filas = [Opcion(nombre, lambda k=k: traer(k, sub), ayuda=ayuda, callado=True) for k, nombre in nombres]
        sub = _lista(p, base["nombre"], filas)

    if local:
        modelos = p.modelos.catalogo_completo()
    else:
        # En red solo se traen modelos compartidos y compatibles con el terreno.
        mar = mundo.tipo == "mar"
        modelos = [mo for mo in p.datos["vehiculos"] if not mo.get("solo_sin_conexion")
                   and (mo.get("barco") or mo.get("vuela") if mar else not mo.get("barco"))]
    ops = []
    for mo in sorted(modelos, key=lambda mo: (mo["nombre"].casefold(), mo["id"])):
        ayuda = ficha_vehiculo.ayuda_compra(p, mo)
        ops.append(Opcion(mo["nombre"], lambda k=mo["id"]: traer(k), ayuda=ayuda, callado=True))
        if local and mo.get("familia_local") in flota_local.TIPOS:
            nombres = p.modelos.etiquetas(mo["id"])
            if nombres:
                texto = tr("Nombres personales para {nombre}: {n}").format(nombre=mo["nombre"], n=len(nombres))
                ops.append(Opcion(texto, lambda mo=mo, n=nombres, a=ayuda: variantes(mo, n, a), ayuda=ayuda))
    m = _lista(p, tr("Traer un vehículo"), ops)


def _vehiculos_cercanos(p, t):
    def lista():
        x, y = p.pos()
        vs = sorted((v for v in p.vehiculos if not v.muerto and not getattr(v, "volando", False) and v.dist(x, y) < 150), key=lambda v: v.dist(x, y))
        return [Opcion(lambda v=v: "{n}{t}. {s}".format(n=v.nombre, t=tr(", el tuyo") if v is p.j.veh else "", s=p.situar(v.x, v.y, "")).strip(), (lambda v=v: _vehiculo(p, v, m)),
                       ayuda=tr("Intro: subirte, traerlo, hacerlo tuyo, repararlo, hacerlo explotar o quitarlo.")) for v in vs] or \
            [Opcion(tr("No hay vehículos cerca"), ayuda=tr("A ciento cincuenta metros no hay ninguno."))]
    m = _lista(p, tr("Los vehículos de alrededor"), lista)


def _vehiculo(p, v, padre):
    app = p.app

    def hecho(texto):
        p.truco_hecho(texto)
        app.cerrar(mm)
        padre.refrescar(False)

    def subir():
        if v is p.j.veh:
            return hecho("")
        pacifico = pacifismo.activo(p)
        if pacifico and not p._vehiculo_autorizado(v):
            pacifismo.avisar(p)
            return
        if p.j.veh is not None:
            p.salir_vehiculo(forzado=True)
        if not pacifico and getattr(v, "pasajeros", None):
            p.bajar_enemigos(v)
        p.j.x, p.j.y = p.mundo.punto_libre(v.x, v.y)
        p._subir(v, not pacifico and not p.es_mio(v))
        hecho(tr("Te subes a {n}.").format(n=v.nombre))

    def traer():
        if pacifismo.activo(p) and not p._vehiculo_autorizado(v):
            pacifismo.avisar(p)
            return
        x, y = p.pos()
        v.x, v.y = p.mundo.punto_libre(x + 4.0, y)
        v.vel = 0.0
        hecho(tr("{n} aparece a tu lado.").format(n=v.nombre))

    def mio():
        if p.es_mio(v):
            return app.decir(tr("Ese vehículo ya es tuyo."), True)
        if pacifismo.avisar(p):
            return
        if not p.hacer_mio(v, callar=True):
            app.son("error")
            return app.decir(tr("Ese vehículo no puede ser tuyo."), True)
        hecho(tr("{n} ya es tuyo.").format(n=v.nombre))

    def reparar():
        T.reparar(v)
        hecho(tr("{n} queda como nuevo.").format(n=v.nombre))

    def explotar():
        if pacifismo.avisar(p):
            return
        if getattr(v, "vehiculo_inventario", None) or getattr(v, "_prestamo_nucleo", None):
            return app.decir(p.motivo_ajeno(v), True)
        if v is p.j.veh:
            app.son("error")
            return app.decir(tr("Bájate antes."), True)
        app.cerrar(mm)
        p.explotar(v)
        p.trucos_usar()
        padre.refrescar(False)

    def quitar():
        if pacifismo.avisar(p):
            return
        if getattr(v, "vehiculo_inventario", None) or getattr(v, "_prestamo_nucleo", None):
            return app.decir(p.motivo_ajeno(v), True)
        if v is p.j.veh:
            p.salir_vehiculo(forzado=True)
        v.mio = False
        p.quitar_vehiculo(v)
        hecho(tr("{n} desaparece.").format(n=v.nombre))
    mm = Menu(app, v.nombre, [Opcion(tr("Subirte"), subir, callado=True, ayuda=tr("Te pone al volante; si lleva enemigos, se bajan.")), Opcion(tr("Traerlo a tu lado"), traer, callado=True, ayuda=tr("Lo pone parado a unos metros de ti.")),
                              Opcion(tr("Hacerlo tuyo"), mio, callado=True, ayuda=tr("Pasa a ser tuyo, como si lo hubieras comprado.")), Opcion(tr("Repararlo"), reparar, callado=True, ayuda=tr("Lo deja sin daños ni averías.")),
                              Opcion(tr("Hacerlo explotar"), explotar, callado=True, ayuda=tr("Estalla donde está. Apártate antes; si vas dentro, bájate.")), Opcion(tr("Quitarlo"), quitar, callado=True, ayuda=tr("Desaparece del mundo; si ibas dentro, te bajas.")),
                              Opcion(tr("Volver"), lambda: app.cerrar(mm))])
    app.abrir(mm)


def _ajustar_vehiculo(p, t):
    v = p.j.veh
    if v is None:
        p.app.son("error")
        p.app.decir(tr("Súbete antes al vehículo que quieras ajustar."), True)
        return

    return ajustes_vehiculo.abrir(p, v)


def _ir_a_lugar(p, t):
    from . import menus_juego as mj

    def ir(l):
        if l.id == justicia.PRISION and p.jus_preso():
            p.decir(tr("Estás en la Prisión de Monteferro."), True)
            return
        app = p.app
        if app.partida is not p or p not in app.pila or not epocas.comprobar_destino(p, l):
            return
        for pantalla in reversed(app.pila[app.pila.index(p) + 1:]):
            if app.partida is not p or not app.pila or app.pila[-1] is not pantalla:
                return
            app.cerrar(pantalla)
        if app.partida is not p or not app.pila or app.pila[-1] is not p:
            return
        if not epocas.comprobar_destino(p, l):
            return
        if l.mapa != p.mundo.id:
            p.llevarte_a(l.mapa, l.x, l.y)
            if p.mundo.id != l.mapa:
                return
        else:
            v = p.j.veh
            if v is not None and (v.modelo.get("vuela") or p.mundo.transitable(l.x, l.y)):
                v.x, v.y = p.mundo.punto_libre(l.x, l.y)
                v.vel = 0.0
            else:
                p.teletransportar(l.x, l.y)
        p.son("teletransporte", cat="interfaz")
        p.trucos_usar()
        p.decir(tr("Apareces en {nombre}.").format(nombre=l.nombre) + acompanantes_comunidad.reunir(p), True)
    mj.lista_lugares(p, ir, tr("Ir al momento: elige un lugar"))


def _poner_hora(p, t):
    estado = {"h": int(p.reloj // 60)}

    def aj(d):
        estado["h"] = (estado["h"] + d) % 24
        p.app.decir("{h}:00".format(h=estado["h"]), True)

    def poner():
        if getattr(p, "en_servidor", False):
            # En un servidor el reloj es de todos: la hora cambia solo para ti, con un desfase sobre la del servidor que se
            # mantiene cuando el servidor manda la suya (enlinea.py). Los demás siguen con la de siempre (1.8.3).
            servidor = (p.reloj - float(getattr(p, "tr_hora_desfase", 0.0))) % 1440.0
            p.tr_hora_desfase = (estado["h"] * 60.0 - servidor) % 1440.0
            p.reloj = estado["h"] * 60.0
            p.truco_hecho(tr("Son las {hora} para ti; en el servidor siguen con su hora.").format(hora=p.hora_txt()))
        else:
            p.reloj = estado["h"] * 60.0
            p.truco_hecho(tr("Son las {hora}.").format(hora=p.hora_txt()))
        p.app.cerrar(m)

    def volver():
        p.reloj = (p.reloj - float(getattr(p, "tr_hora_desfase", 0.0))) % 1440.0
        p.tr_hora_desfase = 0.0
        p.app.son("menu_ok")
        p.decir(tr("Vuelves a la hora del servidor: son las {hora}.").format(hora=p.hora_txt()), True)
        p.app.cerrar(m)
    ops = [Opcion(lambda: tr("Hora: {h}:00. Intro la pone").format(h=estado["h"]), poner, ajuste=aj, ayuda=t.get("ayuda", ""), callado=True)]
    if getattr(p, "en_servidor", False) and getattr(p, "tr_hora_desfase", 0.0):
        ops.append(Opcion(tr("Volver a la hora del servidor"), volver, ayuda=tr("Quita la hora que te pusiste con el truco: vuelves a tener la misma que los demás jugadores.")))
    m = _lista(p, tr("Poner la hora"), ops)


def _pasar_horas(p, t):
    estado = {"n": 1}

    def aj(d):
        estado["n"] = max(1, min(24, estado["n"] + d))
        p.app.decir(str(estado["n"]), True)

    def pasar():
        p.app.cerrar(m)
        p.pasar_horas(estado["n"])
        p.son("pasan_horas", cat="interfaz")
        p.truco_hecho(tr("Pasan {n} horas. Son las {hora}.").format(n=estado["n"], hora=p.hora_txt()), None)
    m = _lista(p, tr("Hacer pasar unas horas"), [Opcion(lambda: tr("Horas: {n}. Intro las hace pasar").format(n=estado["n"]), pasar, ajuste=aj, ayuda=t.get("ayuda", ""), callado=True)])


def _tipo_de_dia(p, t):

    def poner(d):
        def f():
            p.dia_azar = {"id": d[0], "texto": d[2], "efectos": dict(d[3]), "dia": p.dia}
            p.truco_hecho(d[2] or tr("Hoy es un día normal."))
            p.app.cerrar(m)
        return f
    m = _lista(p, tr("Cambiar el tipo de día"), [Opcion(d[2] or tr("Un día normal"), poner(d), callado=True,
                                                        ayuda=tr("Intro: hoy es este día, con lo que cambia en los precios y en la calle.")) for d in azar.DIAS])


def _ajustar_velocidad(p, t):
    return trucos_tiempo.abrir(p)


def _provocar_suceso(p, t):
    app = p.app

    def cerrar_todo():
        while app.pila and app.pila[-1] is not p:
            app.cerrar(app.pila[-1])

    def hecho(texto):
        cerrar_todo()
        p.truco_hecho(texto)

    def calle(tipo):
        def f():
            if tipo != "maletin" and pacifismo.avisar(p):
                return
            if p.mundo.tipo != "ciudad" and tipo != "maletin":
                app.son("error")
                return app.decir(tr("Esto solo pasa en una ciudad."), True)
            px, py = p.pos()
            if p.evento:
                p._fin_evento()
            ex, ey = p._punto_cercano(22, 55) or p.mundo.punto_libre(px + 25.0, py + 10.0)
            if tipo == "maletin":
                o = Objeto("dinero", tr("Maletín perdido"), ex, ey)
                o.valor = random.randint(250, 900)
                p.objetos.append(o)
                p.evento = {"tipo": "maletin", "t": 180.0, "objeto": o}
                return hecho(tr("Alguien ha perdido un maletín cerca. {situar}.").format(situar=p.situar(ex, ey, tr("Está"))))
            personas = []
            if tipo == "atraco":
                vic = Persona("civil", ex, ey, tr("Víctima del atraco"))
                vic.estado, vic.tag = "quieto", "evento"
                personas.append(vic)
                n, clase, nombre = 1, "atracador", tr("Atracador")
            else:
                n, clase, nombre = 3, "pandillero_calle", tr("Pandillero")
            for _ in range(n):
                fi = gente.enemigo(gente.grupo(clase, tipo=nombre, arma=random.choice(["navaja", "pistola", "bate"]), salud=55))
                e = gente.vestir(Persona("enemigo", *p.mundo.punto_libre(ex + random.uniform(-3, 3), ey + random.uniform(-3, 3)), fi["nombre"]), fi)
                e.hostil, e.estado, e.activo, e.tag, e.agresor = True, "ataca", False, "evento", True
                personas.append(e)
            p.personas += personas
            p.evento = {"tipo": tipo, "t": 150.0, "personas": personas, "premio": 300 * n}
            hecho((tr("Un atraco en la calle, cerca. {situar}.") if tipo == "atraco" else tr("Una pelea de bandas, cerca. {situar}.")).format(situar=p.situar(ex, ey, tr("Está"))))
        return f

    def persecucion():
        modelo = "deportivo" if "deportivo" in p.modelos else "sedan"
        px, py = p.pos()
        pos = p._punto_llegada(px, py) or (*p.mundo.punto_libre(px + 30, py), 0)
        v = p.crear_vehiculo(modelo, pos[0], pos[1], pos[2], ia="huida", nombre=tr("Fugitivo"), tag="persecucion")
        v.hostil = v.ocupado = True
        v.vel_obj, v.vel = 24.0, 10.0
        g = p.fijar_gps(v.x, v.y, v.nombre, sigue=v, auto=False, callar=True)
        seleccion_robo.marcar_ruta(p, g)
        hecho(tr("Un fugitivo sale a toda velocidad: lo tienes en el GPS."))

    def guerra():
        if pacifismo.avisar(p):
            return
        if p.mundo.tipo != "ciudad":
            app.son("error")
            return app.decir(tr("Esto solo pasa en una ciudad."), True)
        b = p.mundo.barrio(*p.pos())
        cerrar_todo()
        if not p.empezar_guerra(b, banda=p.banda_de_barrio(b) or None):
            app.son("error")
            app.decir(tr("Ahora no puede empezar una guerra de barrio."), True)
            return
        p.trucos_usar()

    def pelea():
        if pacifismo.avisar(p):
            return
        bandas = gente.nombres_bandas()
        cerrar_todo()
        if not bandas or not p.buscar_pelea(bandas[0]):
            app.son("error")
            app.decir(tr("Ahora no hay pelea que buscar."), True)
            return
        p.trucos_usar()

    def terminar():
        if not p.guerra:
            app.son("error")
            return app.decir(tr("No hay ninguna guerra en marcha."), True)
        p.guerra_retirada(callar=True, definitiva=True)
        hecho(tr("La guerra de barrio se acaba."))

    def atraco_local():
        if pacifismo.avisar(p):
            return
        px, py = p.pos()
        cand = [l for l in p.mundo.lugares.values() if p.local_atracable(l)]
        if not cand:
            app.son("error")
            return app.decir(tr("No hay locales que atracar en esta localidad."), True)
        l = min(cand, key=lambda l: math.hypot(l.x - px, l.y - py))
        p.atracadas.pop(l.id, None)
        p.j.locales_vetados.pop(l.id, None)
        if p.arma().get("tipo") != "fuego":
            p.dar_arma("pistola", 60)
            p.j.arma = "pistola"
        cerrar_todo()
        p.teletransportar(l.x, l.y)
        acompanantes_comunidad.reunir(p)
        p.trucos_usar()
        p.atracar_local(l)

    def atraco_banco():
        if pacifismo.avisar(p):
            return
        px, py = p.pos()
        bancos = [l for l in p.mundo.lugares.values() if l.tipo == "banco"]
        if not bancos:
            app.son("error")
            return app.decir(tr("No hay bancos en esta localidad."), True)
        l = min(bancos, key=lambda l: math.hypot(l.x - px, l.y - py))
        p.atracadas.pop("banco:" + l.id, None)
        if p.arma().get("tipo") != "fuego":
            p.dar_arma("pistola", 60)
            p.j.arma = "pistola"
        cerrar_todo()
        p.teletransportar(l.x, l.y)
        acompanantes_comunidad.reunir(p)
        p.trucos_usar()
        p.empezar_atraco_banco(l)

    def ambulancia():
        px, py = p.pos()
        p.ambulancia, p.t_ambulancia = None, 0.0
        p.ambulancia = {"estado": "espera", "t": 0.2, "x": px, "y": py, "limite": 150.0, "veh": None}
        hecho(tr("Viene una ambulancia."))

    def encargo(cual):
        def f():
            if pacifismo.avisar(p):
                return
            if p.mision or p.trabajo:
                app.son("error")
                return app.decir(tr("Termina antes lo que tienes entre manos."), True)
            px, py = p.pos()
            cand = [l for l in p.mundo.lugares.values() if l.tipo not in ("salida", "embarcadero")]
            if not cand:
                app.son("error")
                return app.decir(tr("Aquí no hay dónde empezarlo."), True)
            l = min(cand, key=lambda q: math.hypot(q.x - px, q.y - py))
            cerrar_todo()
            p.trucos_usar()
            (p.empezar_contrato if cual == "contrato" else p.empezar_encargo_coche)(l)
        return f
    _lista(p, tr("Hacer que pase algo"), [
        Opcion(tr("Un atraco en la calle"), calle("atraco"), callado=True, ayuda=tr("Unos atracadores cerca de ti; si los paras, hay premio.")), Opcion(tr("Una pelea de bandas"), calle("banda"), callado=True, ayuda=tr("Dos grupos pelean cerca de ti; si los paras, hay premio.")),
        Opcion(tr("Un maletín perdido"), calle("maletin"), callado=True, ayuda=tr("Aparece cerca un maletín que buscar.")), Opcion(tr("Un fugitivo en coche"), persecucion, callado=True, ayuda=tr("Un coche huye a toda velocidad y lo tienes en el GPS para seguirlo.")),
        Opcion(tr("Una guerra por este barrio"), guerra, callado=True, ayuda=tr("Empieza una guerra con la banda del barrio en el que estás. Solo en una ciudad.")), Opcion(tr("Buscar pelea con una banda"), pelea, callado=True, ayuda=tr("Una banda viene a por ti para pelear.")),
        Opcion(tr("Terminar la guerra de barrio"), terminar, callado=True, ayuda=tr("Acaba la guerra de barrio que haya en marcha.")), Opcion(tr("Atracar el local más cercano"), atraco_local, callado=True, ayuda=tr("Te lleva al local más cercano que se pueda atracar y empieza el atraco; si no llevas arma de fuego, te da una pistola.")),
        Opcion(tr("Atracar el banco más cercano"), atraco_banco, callado=True, ayuda=tr("Te lleva al banco más cercano y empieza el atraco; si no llevas arma de fuego, te da una pistola.")), Opcion(tr("Que venga una ambulancia"), ambulancia, callado=True, ayuda=tr("Una ambulancia viene a donde estás.")),
        Opcion(tr("Un contrato"), encargo("contrato"), callado=True, ayuda=tr("Empieza un contrato de asesinato cerca de ti.")), Opcion(tr("Un encargo de coche"), encargo("coche"), callado=True, ayuda=tr("Empieza un encargo de robar un coche cerca de ti."))])


def _reputacion_bandas(p, t):
    j = p.j

    def op(b):
        def aj(d):
            j.rep_bandas[b] = max(-100.0, min(100.0, float(j.rep_bandas.get(b, 0.0)) + 10 * d))
            p.trucos_usar()
            p.app.decir("{b}: {v}".format(b=b, v=int(j.rep_bandas[b])), True)
        return Opcion(lambda: "{b}: {v}".format(b=b, v=int(float(j.rep_bandas.get(b, 0.0)))), ajuste=aj, ayuda=tr("De menos cien a cien, de diez en diez."))

    def todas(d):
        for b in gente.nombres_bandas():
            j.rep_bandas[b] = max(-100.0, min(100.0, float(j.rep_bandas.get(b, 0.0)) + 10 * d))
        p.trucos_usar()
        p.app.decir(tr("Todas las bandas cambian."), True)
    _lista(p, tr("Cómo te ven las bandas"), lambda: [Opcion(tr("Todas a la vez"), ajuste=todas, ayuda=tr("Suben o bajan todas de diez en diez."))] + [op(b) for b in gente.nombres_bandas()])


def _categoria(p, clave, nombres, nombre_fn, titulo):
    def poner(k):
        def g():
            p.tru()[clave] = k
            p.app.decir(tr("Elegido: {n}.").format(n=nombre_fn(k)), True)
            p.app.cerrar(m)
        return g
    actual = p.tru().get(clave, nombres[0])
    m = _lista(p, titulo, [Opcion(nombre_fn(k) + (tr(", elegida") if k == actual else ""), poner(k), ayuda=tr("Intro: la elige y vuelve al menú de trucos.")) for k in nombres])


class _Tienda:
    """La tienda de campaña, como lugar para su armario (mochila.menu_armario)."""
    id = "tienda_trucos"
    tipo = "tienda_campana"

    def __init__(self, mapa):
        self.mapa = mapa                                         # donde la montas: en la localidad en la que estás

    @property
    def nombre(self):
        return tr("Tu tienda de campaña")

    def get(self, k, serie=None):
        return serie


def _tienda_campana(p, t):
    app = p.app
    j = p.j
    if not tienda_portatil.check(p):
        return

    def descansar():
        horas = T.AJ("tienda_horas")
        app.cerrar(m)
        AC.descansar(p, horas)
        if p.app.partida is not p or p.j is not j or j.salud <= 0 or (getattr(j, "ciclo_vida", None) or {}).get("muerte_pendiente"):
            return
        j.salud = j.salud_max
        p.son("pasan_horas", cat="interfaz")
        p.truco_hecho(tr("Duermes {n} horas en la tienda. Salud al máximo. Son las {hora}.").format(n=int(horas), hora=p.hora_txt()), None)
        guardado = guardar_escaso.al_dormir(p, tienda=True)      # con el modo exigente de guardar, la tienda cuenta como sitio (1.8.3)
        if guardado:
            app.decir(guardado.strip())

    def guardar():
        from . import menus_juego as mj
        mj.menu_guardar(p)
        if app.pila[-1] is not m:
            tienda_portatil.guard_menu(p, app.pila[-1], saving=True)

    def armario():
        mochila.menu_armario(p, _Tienda(p.mundo.id))

    def ducha():
        from . import sistemas
        if app.pila and app.pila[-1] is m:
            sistemas.ducha_casa(p)

    def recoger():
        app.cerrar(m)

    def opciones():
        ops = []
        if not tienda_portatil.reason(p, dormir=True):
            ops.append(Opcion(tr("Descansar"), descansar, ayuda=tr("Duermes unas horas y te recuperas, como en casa."), callado=True))
        if not j.estrellas:
            ops.append(Opcion(tr("Guardar la partida"), guardar, ayuda=tr("Eliges la ranura, como desde el menú de pausa.")))
        ops.extend(p.sis.bano.opcion_casa(Opcion, siempre=True))
        return ops + [Opcion(tr("El armario de la tienda"), armario, ayuda=tr("Guardar y sacar objetos, mercancía y armas, como en el armario de una casa.")),
                      Opcion(tr("Ducharte"), ducha, ayuda=tr("Una ducha caliente. Sales como nuev[o|a].")),
                      Opcion(tr("Recoger la tienda"), recoger, ayuda=tr("La recoges y sigues."))]

    p.son("menu_ok", cat="interfaz")
    m = Menu(app, tr("Tu tienda de campaña"), opciones)
    m._sanitario_tienda = p
    app.abrir(m)
    tienda_portatil.guard_menu(p, m, descansar=descansar, guardar=guardar)


def _mis_periodicos(p, t):

    def lista():
        ops = [Opcion(tr("Lo último que ha pasado"), lambda: p.app.decir(" ".join(TM.titulares(p, 7)) or tr("No ha pasado nada que contar."), True),
                      ayuda=tr("Lo que ha pasado en los últimos días en tu partida."))]
        ops.extend(world_news.archive_options(p, Opcion))
        return ops
    _lista(p, tr("Tus periódicos"), lista)


def _vida_conocidos(p, t):
    _lista(p, tr("La vida de tus conocidos"), lambda: [Opcion(TM.vida_txt(p, c), ayuda=tr("Cómo le va: su dinero, lo que estudia, su forma y su negocio."))
                                                         for c in TM.conocidos(p)] or [Opcion(tr("Aún no tienes conocidos"), ayuda=tr("La gente de la calle te da su número cuando habláis con la J."))])


def _fondos_ayuntamiento(p, t):
    """Poner dinero en las arcas de un ayuntamiento, para obras y servicios sin gastar el tuyo (foro 988)."""
    PASOS = (1000, 5000, 10000, 50000, 100000, 500000)
    estado = {"k": 2}

    def aj(d):
        estado["k"] = max(0, min(len(PASOS) - 1, estado["k"] + d))
        p.app.decir(tr("{n} euros").format(n=PASOS[estado["k"]]), True)

    def poner(mid):
        def f():
            l = p.alc_l(mid)
            l["arcas"] = int(l.get("arcas") or 0) + PASOS[estado["k"]]
            p.truco_hecho(tr("Las arcas de {loc} reciben {n} euros: ahora tienen {a}.").format(loc=p.alc_nombre_loc(mid), n=PASOS[estado["k"]], a=l["arcas"]))
        return f

    def ops():
        lista = [Opcion(lambda: tr("Cuánto: {n} euros").format(n=PASOS[estado["k"]]), ajuste=aj, ayuda=tr("Con las flechas izquierda y derecha, de mil a quinientos mil."))]
        for mid in p.alc_localidades():
            lista.append(Opcion(lambda mid=mid: tr("{loc}: {a} euros en las arcas").format(loc=p.alc_nombre_loc(mid), a=int(p.alc_l(mid).get("arcas") or 0)), poner(mid),
                                ayuda=t.get("ayuda", ""), callado=True))
        return lista if len(lista) > 1 else lista + [Opcion(tr("No hay ayuntamientos en esta partida"), ayuda=tr("Con la alcaldía apagada en Opciones no hay arcas."))]
    _lista(p, tr("Fondos del ayuntamiento"), ops)


SUBMENUS = {
    "dar_arma": _dar_arma, "dar_objeto_valor": _dar_objeto_valor, "dar_sustancias": _dar_sustancias, "habilidades": _habilidades,
    "estadisticas": _estadisticas, "guardaespaldas": _guardaespaldas, "poner_estrellas": _poner_estrellas, "personas_cercanas": _personas_cercanas,
    "hacer_aparecer": _hacer_aparecer, "traer_vehiculo": _traer_vehiculo, "vehiculos_cercanos": _vehiculos_cercanos, "ajustar_vehiculo": _ajustar_vehiculo,
    "ir_a_lugar": _ir_a_lugar, "poner_hora": _poner_hora, "pasar_horas": _pasar_horas, "tipo_de_dia": _tipo_de_dia, "ajustar_velocidad": _ajustar_velocidad,
    "provocar_suceso": _provocar_suceso, "reputacion_bandas": _reputacion_bandas, "tienda_campana": _tienda_campana, "mis_periodicos": _mis_periodicos,
    "vida_conocidos": _vida_conocidos, "fondos_ayuntamiento": _fondos_ayuntamiento,
    # El catálogo y el idioma se consultan al abrir el menú, una vez cargado trucos.
    "elegir_categoria_objetivo": lambda p, t: _categoria(p, "cat_objetivo", T.CATEGORIAS_OBJETIVO, T.nombre_categoria_objetivo, tr("Qué recorre la Q")),
    "elegir_categoria_atraco": lambda p, t: _categoria(p, "cat_atraco", T.CATEGORIAS_ATRACO, T.nombre_categoria_atraco, tr("A quién atraca la E")),
}
