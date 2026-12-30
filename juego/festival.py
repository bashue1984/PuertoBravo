"""Encuentros por turnos. El aprendizaje viaja con el personaje y las introducciones pertenecen a cada época."""
import random

from . import alivio_actividades as AA, comedor_local, comercio_fauna, deportes_mundo, espiritu_estado
from . import estado_infancia, estado_redes as ER, ingresos_juegos, juegos_aurora, juegos_plaza, posesion_estado, tableros_mundo, trucos_juegos
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


MOTORES = {"deporte": deportes_mundo, "tablero": tableros_mundo, "plaza": juegos_plaza,
           "aurora_fisico": juegos_aurora, "aurora_ingenio": juegos_aurora}
SECCIONES = ("encuentros_mundo", "sabores_mundo", "relatos_mundo")
FISICOS = ("deporte", "aurora_fisico")


def _titulos():
    return {"deporte": tr("Deportes del mundo"), "tablero": tr("Tableros y juegos de ingenio"),
            "plaza": tr("Juegos de plaza"), "aurora_fisico": tr("Deportes de Aurora"),
            "aurora_ingenio": tr("Juegos de ingenio de Aurora"),
            "plato": tr("Sabores del mundo"), "escena": tr("Escenario y tradición oral"),
            "cine": tr("Cine del mundo")}


def _activo(p):
    return (espiritu_estado.local(p) and espiritu_estado.puede_actuar(p) and not estado_infancia.activa(p)
            and not posesion_estado.activa(p) and not p.transicion and p.j.salud > 0)


def _habilitado(p, seccion):
    return getattr(p.cfg, "v", p.cfg).get(seccion, True)


def _valida(f, seccion):
    if not (isinstance(f, dict) and all(isinstance(f.get(k), str) and f[k].strip() for k in ("id", "nombre", "origen", "motor"))
            and type(f.get("desde")) is int and -250000000 <= f["desde"] <= 9999):
        return False
    m = f["motor"]
    if seccion == "encuentros_mundo":
        return (m in MOTORES and isinstance(f.get("modalidad"), str) and f.get("modalidad") in MOTORES[m].MODALIDADES
                and isinstance(f.get("reglas"), str) and f["reglas"].strip())
    if not (type(f.get("precio")) is int and 0 < f["precio"] <= 10000 and type(f.get("alien")) is bool):
        return False
    if seccion == "sabores_mundo":
        return (m == "plato" and isinstance(f.get("detalle"), str) and f["detalle"].strip()
                and all(type(f.get(k)) is int and 0 <= f[k] <= 100 for k in ("hambre", "sed", "salud")))
    return (m in ("cine", "escena") and isinstance(f.get("escenas"), list) and 2 <= len(f["escenas"]) <= 20
            and all(isinstance(s, str) and s.strip() for s in f["escenas"]))


def catalogo(p):
    vistos = set()
    for seccion in SECCIONES:
        if not _habilitado(p, seccion):
            continue
        for f in p.datos.get(seccion, ()):
            if _valida(f, seccion) and f["id"] not in vistos:
                vistos.add(f["id"])
                yield f


def _deporte(f):
    return f["motor"] in FISICOS or f["motor"] == "plaza" and f["modalidad"] != "palmas"


def _permite(p, f, anio):
    if f["motor"] in MOTORES:
        deporte = _deporte(f)
        return (_habilitado(p, "encuentros_mundo") and
                (not deporte or p.sis.deportes.activo() and (anio is not None or not p.jus_preso() and not p.j.veh)))
    return _habilitado(p, "sabores_mundo" if f["motor"] == "plato" else "relatos_mundo")


def _tabla(d, k):
    if not isinstance(d.get(k), dict):
        d[k] = {}
    return d[k]


def archivo(p):
    return _tabla(ER.cuenta(p), "festival")


def _cuenta(d, k):
    valor = d.get(k)
    return valor if type(valor) is int and valor > 0 else 0


def _sumar(d, k):
    d[k] = _cuenta(d, k) + 1


class Festival(Menu):
    def __init__(self, p, anio, aurora, vigente, grupo=None, factor=None):
        self.p, self.anio, self.aurora, self.vigente = p, anio, aurora, vigente
        self.grupo, self.factor = grupo, factor
        self.fecha = ER.era(p) if anio is None else anio
        self.zona = "aurora" if aurora else str(self.fecha)
        self.fichas = [f for f in catalogo(p) if not grupo or f["motor"] in grupo]
        d = archivo(p)
        self.aprendidos = _tabla(d, "aprendidos")
        lugar = _tabla(_tabla(d, "sedes"), self.zona)
        self.importados = _tabla(lugar, "introducidos")
        self.marcas = _tabla(lugar, "resultados")
        self.orden = _titulos()
        donde = tr("Aurora") if aurora else tr("Año {n}").format(n=self.fecha)
        super().__init__(p.app, tr("Deportes, juegos y culturas. {lugar}").format(lugar=donde),
                         self.filas, intro=tr("Termina una partida, prueba un plato o sigue un relato hasta el final para enseñarlo en otra época."))

    def activa(self, menu):
        return self.vigente() and self in self.app.pila and self.app.pila[-1] is menu

    def nativo(self, f):
        alien = f["motor"].startswith("aurora_") or f.get("alien", False)
        return self.aurora if alien else not self.aurora and self.fecha >= f["desde"]

    def disponible(self, f):
        return _permite(self.p, f, self.anio) and (self.nativo(f) or f["id"] in self.importados)

    def pendientes(self):
        return [f for f in self.fichas if f["id"] in self.aprendidos and not self.nativo(f)
                and f["id"] not in self.importados and _permite(self.p, f, self.anio)]

    def anotar(self, f):
        self.aprendidos.setdefault(f["id"], self.zona)
        d = _tabla(self.marcas, f["id"])
        _sumar(d, "total")
        return d

    def ensenar(self, menu, fila, elegidas):
        if not self.activa(menu) or fila not in menu.opciones:
            return
        nuevas = [f for f in self.pendientes() if f["id"] in elegidas]
        if not nuevas:
            return
        for f in nuevas:
            self.importados[f["id"]] = self.aprendidos[f["id"]]
        self.p.son("aplausos", cat="interfaz", vol=.45)
        self.app.cerrar(menu)
        self.i = 0
        self.refrescar(False)
        self.p.decir(tr("La comunidad ha aprendido estas actividades. {lista}.").format(
            lista=", ".join(tr(f["nombre"]) for f in nuevas) if len(nuevas) <= 4 else str(len(nuevas))), True)

    def intercambiar(self):
        if not self.activa(self):
            return

        def opcion(titulo, claves):
            fila = Opcion(titulo, lambda: self.ensenar(menu, fila, claves),
                          ayuda=tr("Quedará disponible en esta época, también en visitas futuras."))
            return fila

        def filas():
            lista = self.pendientes()
            if len(lista) > 1:
                yield opcion(tr("Enseñar todo lo aprendido"), {f["id"] for f in lista})
            for f in lista:
                yield opcion(tr(f["nombre"]) + ". " + tr(f["origen"]), {f["id"]})

        menu = Menu(self.app, tr("Introducir en esta época"), filas)
        self.app.abrir(menu)

    def historial(self, f):
        d = self.marcas.get(f["id"], {})
        if not isinstance(d, dict) or not _cuenta(d, "total"):
            return ""
        if f["motor"] not in MOTORES:
            return tr("Veces aquí, {n}.").format(n=d["total"])
        return tr("Victorias, {v}. Empates, {e}. Derrotas, {d}. Prácticas, {p}.").format(
            v=_cuenta(d, "victoria"), e=_cuenta(d, "empate"), d=_cuenta(d, "derrota"), p=_cuenta(d, "practica"))

    def precio(self, f):
        return max(1, int(f["precio"] * (self.factor() if self.factor else 1)))

    def abrir(self, menu, fila, f, precio):
        if not self.activa(menu) or fila not in menu.opciones or not self.disponible(f):
            return
        p = self.p
        if f["motor"] in MOTORES:
            self.app.abrir(PartidaCorta(self, f))
            return
        if precio != self.precio(f):
            menu.refrescar()
            return
        if f["motor"] == "plato":
            def cobrar(n):
                if not p.pagar(n):
                    return False
                self.anotar(f)
                menu.refrescar(False)
                return True
            comedor_local.comprar(p, dict(f, nombre=tr(f["nombre"]), precio=precio), cobrar=cobrar)()
        elif p.pagar(precio):
            self.app.abrir(Funcion(self, f))

    def elegir(self, grupo):
        if not self.activa(self):
            return

        def opcion(f):
            precio = self.precio(f) if f["motor"] not in MOTORES else None
            nombre = tr(f["nombre"]) + ". " + tr(f["origen"])
            if precio:
                nombre += ". " + euros(precio)
            if f["id"] in self.importados:
                nombre += ". " + tr("Introducido por ti")
            ayuda = tr(f.get("reglas") or f.get("detalle") or f["escenas"][0]) + " " + self.historial(f)
            fila = Opcion(nombre, lambda: self.abrir(menu, fila, f, precio), ayuda=ayuda.strip())
            return fila

        def filas():
            return [opcion(f) for f in self.fichas if f["motor"] == grupo and self.disponible(f)]
        menu = Menu(self.app, self.orden[grupo], filas)
        self.app.abrir(menu)

    def filas(self):
        grupos = {f["motor"] for f in self.fichas if self.disponible(f)}
        for k, titulo in self.orden.items():
            if k in grupos:
                yield Opcion(titulo, lambda k=k: self.elegir(k),
                             ayuda=tr("F1 explica cada actividad. Intro empieza la partida o paga la entrada o el plato."))
        if self.pendientes():
            yield Opcion(tr("Introducir en esta época"), self.intercambiar,
                         ayuda=tr("Enseña una actividad o todas a la vez. No se cobra por enseñar."))
        if not self.grupo:
            yield from ingresos_juegos.ingresos(self.p, self, self.anio, self.aurora)
        yield Opcion(tr("Aprendizajes, {n}. Introducciones aquí, {m}.").format(
            n=len(self.aprendidos), m=len(self.importados)),
            ayuda=tr("Lleva lo que aprendas a otra época o a Aurora. Las marcas se guardan por separado."))


class PartidaCorta(Menu):
    """Ninguna jugada depende del tiempo que tarde el lector de pantalla."""
    def __init__(self, sede, ficha):
        self.sede, self.f = sede, ficha
        self.motor = MOTORES[ficha["motor"]]
        self.azar = random.Random()
        self.estado = self.motor.iniciar(ficha, self.azar)
        self.ultimo = self.final = ""
        super().__init__(sede.app, self.titulo_turno, self.filas)

    def titulo_turno(self):
        if self.final:
            return self.ultimo + " " + self.final
        return (self.ultimo + " " + self.motor.situacion(self.f, self.estado)).strip()

    def filas(self):
        ayuda = tr(self.f["reglas"])
        if self.final:
            yield Opcion(tr("Jugar de nuevo"), self.repetir, ayuda=ayuda)
        else:
            for clave, nombre in self.motor.acciones(self.f, self.estado):
                yield self.fila(clave, nombre, ayuda)
        yield Opcion(tr("Escuchar la situación"), lambda: self.app.decir(self.titulo_turno(), True), ayuda=ayuda)
        yield Opcion(tr("Escuchar las reglas"), lambda: self.app.decir(ayuda, True), ayuda=ayuda)

    def fila(self, clave, nombre, ayuda):
        def actuar():
            if self.sede.activa(self) and opcion in self.opciones and not self.final and self.sede.disponible(self.f):
                self.ultimo, resultado = self.motor.jugar(self.f, self.estado, clave, self.azar)
                if resultado:
                    self.terminar(resultado)
                self.i = 0
                self.al_entrar()
        opcion = Opcion(nombre, actuar, ayuda=ayuda)
        return opcion

    def repetir(self):
        if self.final and self.sede.activa(self) and self.sede.disponible(self.f):
            self.app.cerrar(self)
            self.app.abrir(PartidaCorta(self.sede, self.f))

    def terminar(self, resultado):
        p = self.sede.p
        if self.final or not self.sede.activa(self):
            return
        texto = {"victoria": tr("Victoria."), "empate": tr("Partida empatada."),
                 "derrota": tr("Has perdido esta partida.")}[resultado]
        d = self.sede.anotar(self.f)
        practica = trucos_juegos.resultado(p, "festival_" + self.f["id"], None if resultado == "empate" else resultado == "victoria")
        _sumar(d, "practica" if practica else resultado)
        self.final = (practica or texto) + " " + self.sede.historial(self.f)
        if not practica:
            aviso = ingresos_juegos.liquidar(p, tr(self.f["nombre"]), resultado, deporte=_deporte(self.f),
                                             festival=True, anio=self.sede.anio, aurora=self.sede.aurora)
            if aviso:
                self.final += " " + aviso
        self.app.son("aplausos" if resultado == "victoria" else "notificacion", cat="interfaz", vol=.5)
        recibo = AA.preparar(p)
        p.cambiar_animo(3 if resultado == "victoria" else 1)
        if _deporte(self.f):
            p.ganar_xp("resistencia", 1)
        AA.terminar(p, recibo)


class Funcion(Menu):
    """El billete cubre todas las escenas. Se puede volver a oír la última sin repetir el premio."""
    def __init__(self, sede, f):
        self.sede, self.f, self.indice = sede, f, 0
        self.terminada = False
        sede.app.son("lugar_cine" if f["motor"] == "cine" else "aplausos", cat="interfaz", vol=.4)
        super().__init__(sede.app, self.lectura, self.filas)

    def lectura(self):
        return tr("Escena {i} de {n}. {texto}").format(
            i=self.indice+1, n=len(self.f["escenas"]), texto=tr(self.f["escenas"][self.indice]))

    def filas(self):
        def avanzar():
            if (self.terminada or not self.sede.activa(self) or fila not in self.opciones or not self.sede.disponible(self.f)):
                return
            self.indice += 1
            if self.indice == len(self.f["escenas"]) - 1:
                self.terminada = True
                self.sede.anotar(self.f)
                p = self.sede.p
                recibo = AA.preparar(p)
                p.cambiar_animo(3)
                AA.terminar(p, recibo)
                self.app.son("aplausos", cat="interfaz", vol=.5)
            self.i = 0
            self.al_entrar()
        if not self.terminada:
            fila = Opcion(tr("Siguiente escena"), avanzar,
                          ayuda=tr("Pasa a la siguiente escena. La última te permite contar la historia en otro lugar."))
            yield fila
        else:
            yield Opcion(tr("Fin de la función"), self._volver, ayuda=tr("Vuelve a la cartelera."))
        yield Opcion(tr("Repetir escena"), lambda: self.app.decir(self.lectura(), True), ayuda=self.lectura())


def opciones(p, anio=None, vigente=None, *, aurora=False, grupo=None, factor=None, titulo=None):
    if not _activo(p) or not any(_habilitado(p, s) for s in SECCIONES):
        return []
    mundo, j, app = p.mundo, p.j, p.app
    cuerpo = j.comunidad.ciclo_vida.get("jugador")

    def valido():
        return (p.mundo is mundo and p.j is j and j.comunidad.ciclo_vida.get("jugador") is cuerpo and _activo(p)
                and (vigente is None or vigente()))

    def abrir():
        if not valido() or not app.pila:
            return
        padre = app.pila[-1]
        if entrada in getattr(padre, "opciones", ()):
            app.abrir(Festival(p, anio, aurora, lambda: padre in app.pila and valido(), grupo, factor))

    entrada = Opcion(titulo or tr("Deportes, juegos y culturas"), abrir,
                     ayuda=tr("Actividades breves sin límite de tiempo. Aprende aquí y enseña en otras épocas."))
    return [entrada]


def local(p, l, menu, factor):
    if not menu.escapable or getattr(p, "_local", None) is not l:
        return []

    def vigente():
        return menu in p.app.pila and p._local is l
    if l.tipo == "cine" and _habilitado(p, "relatos_mundo"):
        return opciones(p, vigente=vigente, grupo=("cine", "escena"), titulo=tr("Cartelera del mundo"))
    if _habilitado(p, "sabores_mundo") and comercio_fauna.restaurante(p, l):
        return opciones(p, vigente=vigente, grupo=("plato",), factor=lambda: factor(p, l),
                        titulo=tr("Carta de otras culturas"))
    if l.tipo in ("gimnasio", "polideportivo", "club_deportivo", "estadio") and _habilitado(p, "encuentros_mundo"):
        return opciones(p, vigente=vigente, grupo=tuple(MOTORES), titulo=tr("Juegos del mundo"))
    return []
