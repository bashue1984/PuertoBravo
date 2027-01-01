"""Turnos del diario histórico. La fecha pertenece al relato, la paga a la vida de New Calder."""
from . import ciclo_vida as C, cronicas_mundo, espiritu_estado as E, frentes_plano, magia, moda_historica, refugios_epocas, menus_partidas, pacifismo, vidas_epocas as V
from . import grimorio_marli, psionica, redes_epocas
from .i18n import tr
from . import prisiones_epocas, reliquias
from .menus import Menu, Opcion


def _fichas(p):
    reglas = next((r for r in p.datos.get("historica", []) if r.get("id") == "reglas"), {})
    filas = reglas.get("guerras")
    if not isinstance(filas, list):
        return {}
    return {f["anio"]: f for f in filas if isinstance(f, dict) and type(f.get("anio")) is int
            and (1914 <= f["anio"] <= 1918 or 1939 <= f["anio"] <= 1945)
            and f.get("mapa") in ("puerto", "via")
            and type(f.get("paga")) is int and 0 < f["paga"] <= 1000000
            and type(f.get("cupos")) is int and 0 <= f["cupos"] <= 100
            and all(isinstance(f.get(k), str) and f[k].strip() for k in ("titular", "alimento"))
            and all(isinstance(f.get(k), list) and len(f[k]) == 3
                    and all(isinstance(x, str) and x.strip() for x in f[k]) for k in ("civil", "combatiente"))}


def _disponible(p):
    return (p.cfg["epoca_guerras"] and E.local(p) and E.puede_actuar(p) and not p.transicion
            and V.epoca(p) == V.PASADO and C.adulto(p))


def opciones(p, origen, anio=None):
    """En el anuario solo se ve el año en curso. Al desembarcar se abre el índice completo."""
    if origen is None or not _disponible(p):
        return []
    linea = V.actual(p)
    if linea is None or anio is None and not linea.get("titanic", {}).get("terminada", True):
        return []
    fichas = _fichas(p)
    if not fichas or anio is not None and anio not in fichas:
        return []
    j, cuerpo, mundo = p.j, C.cuerpo(p), p.mundo

    def vigente():
        return (p.app.partida is p and p.j is j and p.mundo is mundo and origen in p.app.pila
                and C.cuerpo(p) is cuerpo and V.actual(p) is linea and _disponible(p)
                and (anio is None or origen.vigente() and origen.t["anio"] == anio))

    def abrir():
        if vigente() and p.app.pila[-1] is origen:
            if anio is None:
                _indice(p, linea, fichas, vigente)
            else:
                p.app.abrir(Pagina(p, linea, fichas[anio], vigente))

    return [Opcion(tr("Diario de guerra"), abrir,
                   ayuda=tr("Elige una tarea civil o de combate cada año. El diario guarda tu avance sin cambiar la fecha ni tu edad."))]


def _indice(p, linea, fichas, vigente):
    def resumen(anios):
        datos = [linea.get("guerras", {}).get(str(a), {}) for a in anios]
        return tr("Turnos cumplidos: {hechos} de {total}. Comidas en casa: {casa}. Comidas compartidas: {vecinos}.").format(
            hechos=sum(bool(d.get("cumplido")) for d in datos), total=len(datos),
            casa=sum(d.get("casa", 0) for d in datos), vecinos=sum(d.get("vecinos", 0) for d in datos))

    def campana(titulo, anios):
        if not vigente() or p.app.pila[-1] is not indice:
            return

        def jugar(a):
            if vigente() and p.app.pila[-1] is lista:
                p.app.abrir(Pagina(p, linea, fichas[a], vigente))

        def fechas():
            for a in anios:
                hecho = linea.get("guerras", {}).get(str(a), {}).get("cumplido")
                texto = str(a) + ". " + tr(fichas[a]["titular"])
                if hecho:
                    texto += " " + tr("Ya has cumplido este servicio. La paga solo se cobra una vez.")
                yield Opcion(texto, lambda a=a: jugar(a), ayuda=texto)

        lista = Menu(p.app, lambda: titulo + ". " + resumen(anios), fechas)
        p.app.abrir(lista)

    def opciones_indice():
        for titulo, intervalo in ((tr("Primera Guerra Mundial, de 1914 a 1918"), range(1914, 1919)),
                                  (tr("Segunda Guerra Mundial, de 1939 a 1945"), range(1939, 1946))):
            anios = [a for a in intervalo if a in fichas]
            if anios:
                yield Opcion(titulo + ". " + resumen(anios), lambda t=titulo, a=anios: campana(t, a),
                             ayuda=tr("Abre cualquier año. También puedes repasar los que ya has completado."))

    indice = Menu(p.app, tr("Diario de guerra"), opciones_indice,
                  intro=tr("En 1929, Inés volvió a abrir la cantina del muelle. Entre las recetas hay hojas fechadas hasta 1945. Puedes leerlas y volver aquí."))
    p.app.abrir(indice)


def _nombre(rol):
    return tr("Vida civil") if rol == "civil" else tr("Servicio combatiente")


class Pagina(Menu):
    def __init__(self, p, linea, ficha, vigente):
        self.p, self.linea, self.ficha, self.vigente = p, linea, ficha, vigente
        self.anio = str(ficha["anio"])
        self.d = linea.get("guerras", {}).get(self.anio)
        super().__init__(p.app, self.anio + ". " + tr(ficha["titular"]), self.filas)

    def activa(self):
        return (self.vigente() and self.app.pila[-1] is self
                and self.linea.get("guerras", {}).get(self.anio) is self.d
                and not (self.d and self.d.get("cumplido")))

    def elegir(self, rol):
        if not self.activa() or rol == "combatiente" and pacifismo.activo(self.p):
            return
        if self.d and self.d["turno"].get("paso") and not pacifismo.activo(self.p):
            return
        if self.d is None:
            self.d = {"casa": 0, "vecinos": 0}
            self.linea.setdefault("guerras", {})[self.anio] = self.d
        if self.d.get("rol") != rol:
            self.d.update(rol=rol, turno={})
        self.i = 0
        self.al_entrar()

    def quedan(self):
        return max(0, (self.ficha["cupos"] or 2) - self.d["casa"] - self.d["vecinos"])

    def distribuir(self, quien, quedan):
        if not self.activa() or not quedan or self.quedan() != quedan:
            return
        self.d[quien] += 1
        if quien == "casa":
            self.p.j.hambre = max(0., self.p.j.hambre - 20)
        else:
            self.p.cambiar_animo(2)
        self.i = 0
        self.al_entrar()

    def reparto(self):
        return tr("Comidas en casa: {casa}. Comidas compartidas: {vecinos}.").format(
            casa=self.d["casa"], vecinos=self.d["vecinos"])

    def salir(self, rol, turno):
        d = self.d

        def valida():
            return (self.vigente() and self in self.app.pila and self.linea["guerras"].get(self.anio) is d
                    and d["turno"] is turno and d["rol"] == rol and not d.get("cumplido")
                    and (rol == "civil" or not pacifismo.activo(self.p)))

        def terminar():
            if valida() and self.activa() and turno.get("paso") == 2:
                d.update(cumplido=True, paga=self.ficha["paga"])
                refugios_epocas.servicio(self.p, int(self.anio))
                self.p.j.dinero += d["paga"]
                self.i = 0
                self.al_entrar()

        if self.activa() and valida() and d["casa"] + d["vecinos"] > 0:
            frentes_plano.abrir(self.p, self.ficha, rol, turno, valida, terminar)

    def guardar(self):
        if self.vigente() and self.app.pila[-1] is self:
            menus_partidas.menu_guardar(self.p)

    def filas(self):
        yield from self.servicios()
        yield from redes_epocas.opciones(self.p, int(self.anio), self.vigente)
        yield from refugios_epocas.opciones(self.p, int(self.anio), lambda: self.vigente() and self in self.app.pila)
        yield from moda_historica.opciones(self.p, int(self.anio))
        yield from cronicas_mundo.equipo(self.p, int(self.anio), self, self.vigente)
        yield from reliquias.opcion(self.p, int(self.anio), self.vigente)
        yield from prisiones_epocas.opciones(self.p, int(self.anio), self, self.vigente)
        yield from grimorio_marli.opcion(self.p, contexto=self.vigente)
        yield from psionica.opcion(self.p, contexto=self.vigente, estudio=True)
        yield from magia.opciones(self.p, int(self.anio), self.vigente,
                                  lambda: self.d and self.d.get("cumplido") and self.linea["guerras"].get(self.anio) is self.d)

    def servicios(self):
        f, d = self.ficha, self.d
        guardar = Opcion(tr("Guardar partida"), self.guardar,
                         ayuda=tr("Guarda el año, el reparto y la posición del turno. Para retomarlo, abre la misma página del diario."))
        if d and d.get("cumplido"):
            texto = tr("Servicio cumplido. {rol}. {final} Paga recibida: {paga}.").format(
                rol=_nombre(d["rol"]), final=tr(f[d["rol"]][2]), paga=d["paga"])
            yield Opcion(texto, ayuda=tr("Ya has cumplido este servicio. La paga solo se cobra una vez."))
            yield Opcion(self.reparto(), ayuda=self.reparto())
            yield guardar
            return
        if not d or d["rol"] == "combatiente" and pacifismo.activo(self.p):
            yield Opcion(_nombre("civil") + ". " + tr(f["civil"][0]), lambda: self.elegir("civil"),
                         ayuda=tr("Cumple los dos encargos sin disparar."))
            if not pacifismo.activo(self.p):
                yield Opcion(_nombre("combatiente") + ". " + tr(f["combatiente"][0]), lambda: self.elegir("combatiente"),
                             ayuda=tr("Cumple el primer encargo y defiende el segundo puesto usando la cobertura."))
            return
        quedan = self.quedan()
        texto = (tr("Cartilla de racionamiento. {alimento}. Cupones disponibles: {n}.") if f["cupos"]
                 else tr("Mercado sin cartilla. {alimento}. Porciones disponibles: {n}."))
        yield Opcion(texto.format(alimento=tr(f["alimento"]), n=quedan) + " " + self.reparto(),
                     ayuda=tr("Reserva o comparte al menos una porción antes de salir. El reparto de este año se cierra al terminar el servicio."))
        if quedan:
            yield Opcion(tr("Reservar una porción para casa"), lambda: self.distribuir("casa", quedan),
                         ayuda=tr("Comer en casa reduce el hambre. Con cartilla se gasta un cupón."))
            yield Opcion(tr("Compartir una porción con el vecindario"), lambda: self.distribuir("vecinos", quedan),
                         ayuda=tr("Llevar comida a la cantina mejora tu ánimo. Con cartilla se gasta un cupón."))
        if d["casa"] + d["vecinos"]:
            rol, turno = d["rol"], d["turno"]
            accion = tr(f[rol][min(turno.get("paso", 0), 1)])
            yield Opcion(tr("Ir al puesto. {rol}. {accion}").format(rol=_nombre(rol), accion=accion),
                         lambda: self.salir(rol, turno),
                         ayuda=tr("Recorre el plano con flechas o con U. Intro cumple el encargo. F o Escape vuelve aquí sin perder el avance."))
        if not d["turno"].get("paso") and not pacifismo.activo(self.p):
            otro = "civil" if d["rol"] == "combatiente" else "combatiente"
            yield Opcion(tr("Cambiar a {rol}").format(rol=_nombre(otro)), lambda: self.elegir(otro),
                         ayuda=tr("Hasta completar el primer objetivo puedes cambiar de servicio sin perder el reparto."))
        yield guardar
