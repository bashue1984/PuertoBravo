"""Visitas de la red municipal. El pasaporte, el concurso y el turno de cuidado son locales."""
from . import conservacion_urbana, ecologia_local, estado_redes as ER, redes_urbanas
from . import saneamiento, senderos, viajeros_epocas
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


PARQUES = ("parque_marino", "zoo_safari", "zoo_montana")
CENTROS = ("museo_historia", "museo_tecnologia", "museo_vehiculos", "museo_extincion", *PARQUES)


def activo(p):
    return (saneamiento.activo(p) and p.cfg["colecciones_vivas"] and p.app.partida is p
            and not p.transicion and not p.jus_preso() and not getattr(p, "_combate_interior", None)
            and p.mundo.tipo not in ("mar", "recinto"))


def destinos(p):
    def textos(d, claves):
        return isinstance(d, dict) and all(isinstance(d.get(k), str) and d[k].strip() for k in claves)

    def valida(f):
        if (not textos(f, ("id", "nombre", "guia")) or f["id"] not in CENTROS
                or type(f.get("paga")) is not int or not 1 <= f["paga"] <= 10000):
            return False
        lista = f.get("muestras")
        return (isinstance(lista, list) and len(lista) == 4
                and all(textos(m, ("id", "nombre", "sonido", "texto", "pista")) for m in lista)
                and len({m["id"] for m in lista}) == 4 and senderos.plano_valido(f.get("filas"), 4))

    return {f["id"]: f for f in p.datos.get("colecciones_vivas", ()) if valida(f)}


def opcion(p):
    return Opcion(tr("Museos y parques de fauna"), lambda: abrir(p),
                  ayuda=tr("Elige un centro para ir con el GPS. Al llegar entra en su menú. Entrada libre."))


def abrir(p):
    if not activo(p):
        return
    mundo, j, app = p.mundo, p.j, p.app

    def visitar(f):
        if not (activo(p) and p.mundo is mundo and p.j is j and app.pila and app.pila[-1] is guia):
            return
        k = f["id"]
        if not conservacion_urbana.abierto(p, k):
            return p.decir(tr("Centro cerrado por avería. Solicita una reparación en mantenimiento."), True)
        if not redes_urbanas.alcance(p, k):
            if saneamiento._calle(p):
                p.fijar_gps(*ER.punto(p, k), tr(f["nombre"]), radio=redes_urbanas.regla(p, "radio", 8))
                p.repetir_gps_suave()
            return
        app.abrir(Visita(p, f, guia))

    def filas():
        for k, f in destinos(p).items():
            nombre = tr(f["nombre"])
            if not conservacion_urbana.abierto(p, k):
                nombre = tr("{nombre}. Cerrado por avería").format(nombre=nombre)
            elif not redes_urbanas.alcance(p, k):
                nombre = p.situar(*ER.punto(p, k), nombre)
            yield Opcion(nombre, lambda f=f: visitar(f), ayuda=tr("Intro localiza el centro o abre la visita si ya estás allí."))

    guia = Menu(app, tr("Museos y parques de fauna"), filas)
    app.abrir(guia)


class Visita(Menu):
    def __init__(self, p, f, guia):
        self.p, self.j, self.mundo = p, p.j, p.mundo
        self.guia, self.f, self.k = guia, f, f["id"]
        self.parque = self.k in PARQUES
        self.d = ER.zona(p).setdefault("colecciones", {}).setdefault(self.k, {"vistas": []})
        self.ids = {m["id"] for m in f["muestras"]}
        super().__init__(p.app, tr(f["nombre"]), self.filas)

    def vigente(self):
        p = self.p
        return (activo(p) and p.j is self.j and p.mundo is self.mundo
                and self.guia in p.app.pila and self in p.app.pila
                and conservacion_urbana.abierto(p, self.k) and redes_urbanas.alcance(p, self.k))

    def completo(self):
        return self.ids.issubset(self.d["vistas"])

    def paseo(self):
        if self.vigente() and self.app.pila[-1] is self:
            self.app.abrir(Recorrido(self))

    def filas(self):
        n = len(self.ids.intersection(self.d["vistas"]))
        ayuda = tr("Visita las cuatro paradas con Intro para sellar el pasaporte. Conservas las que ya has visitado.")
        yield Opcion(tr("Recorrer la exposición. {n} de 4 paradas").format(n=n), self.paseo, ayuda=ayuda)
        if self.completo() and self.d.get("turno") != self.p.dia:
            titulo = tr("Ayudar al equipo de cuidadores") if self.parque else tr("Concurso de cartelas")
            yield Opcion(titulo, self.turno, ayuda=tr("Recibe {paga} por completar una actividad al día en este centro.").format(paga=euros(self.f["paga"])))
        for m in self.f["muestras"]:
            if m["id"] in self.d["vistas"]:
                yield Opcion(tr(m["nombre"]), lambda m=m: self.repetir(m),
                             ayuda=tr("Volver a escuchar la pieza y su descripción."))

    def escuchar(self, m):
        voz, sonido = tr(m["texto"]), m["sonido"]
        if self.k == "museo_vehiculos":
            modelo = next((v for v in self.p.datos.get("vehiculos", ()) if v["id"] == m["id"]), None)
            if modelo:
                sonido = modelo.get("motor") or sonido
                voz += " " + tr(modelo["nombre"]) + ". " + tr(modelo.get("desc", ""))
        if self.parque:
            e = ecologia_local.Paraje(self.p)
            if m["id"] in e.fichas:
                voz += " " + e.etiqueta(m["id"]) + "."
        self.p.son(sonido, cat="interfaz", vol=.45)
        return voz

    def repetir(self, m):
        if self.vigente() and self.app.pila[-1] is self:
            self.p.decir(self.escuchar(m), True)

    def cuidar(self, m):
        e, k = ecologia_local.Paraje(self.p), m["id"]
        e._apoyo(1)
        if k in e.fichas and 0 < e.actual(k) < e.cabida(e.fichas[k]):
            e.d["poblaciones"][k] = e.actual(k) + 1
            e.d.setdefault("refugio", {})[k] = self.p.dia
            return tr("El equipo devuelve un ejemplar a su hábitat.")
        return tr("Preparas el recinto con los cuidadores y mejoras la confianza del poblado.")

    def turno(self):
        if not self.vigente() or self.app.pila[-1] is not self or not self.completo():
            return
        p, dia, piezas = self.p, self.p.dia, self.f["muestras"]
        correcta = piezas[dia % len(piezas)]
        if self.parque:
            titulo = tr("Elige el recinto para tu turno")
            ayuda = tr("Ayuda a los cuidadores. Devuelven un ejemplar si queda población silvestre y hay sitio.")
        else:
            titulo = tr("¿A qué pieza pertenece la pista? {pista}.").format(pista=tr(correcta["pista"]))
            ayuda = tr("Elige la pieza o pulsa Escape para consultar la audioguía.")

        def elegir(m):
            if (not self.vigente() or self.app.pila[-2:] != [self, menu] or p.dia != dia
                    or self.d.get("turno") == dia):
                return
            if not self.parque and m is not correcta:
                return p.decir(tr("Prueba otra pieza.") + " " + titulo, True)
            self.d["turno"] = dia
            texto = self.cuidar(m) if self.parque else tr("La cartela está en su sitio.")
            p.dar_dinero(self.f["paga"])
            self.app.cerrar(menu)
            self.refrescar(False)
            p.son("menu_ok", cat="interfaz")
            p.decir(texto + " " + tr("Recibes {paga}. Vuelve mañana.").format(paga=euros(self.f["paga"])), True)

        menu = Menu(self.app, titulo, [Opcion(tr(m["nombre"]), lambda m=m: elegir(m), ayuda=ayuda) for m in piezas])
        self.app.abrir(menu)


class Recorrido(senderos.Senda):
    def __init__(self, visita):
        self.visita = visita
        f, p, k = visita.f, visita.p, visita.k
        paradas = [(tr(m["nombre"]), tr(m["texto"])) for m in f["muestras"]]
        titulo = tr("Pulsa Intro en cada parada para escuchar la audioguía.")
        ruta = (k, tr(f["nombre"]), titulo, f["filas"], paradas)
        super().__init__(p, ruta, visita.vigente, "hierba" if visita.parque else "acera")
        guia = dict(id=k, nombre=tr(f["guia"]), lugar="aire", espera=5, parada=4)
        self.viajeros = viajeros_epocas.Ronda(p, k, k, [guia], [ruta])
        self.visitados = {n for n, m in enumerate(f["muestras"], 1) if m["id"] in visita.d["vistas"]}
        self.destino = next((n for n in range(1, 5) if n not in self.visitados), 1)
        if len(self.visitados) == 4:
            self.visitados.clear()

    def visitar(self):
        if not self.vigente():
            return
        n = self.parada()
        if n is None:
            return
        v, p = self.visita, self.p
        m = v.f["muestras"][n - 1]
        texto = v.escuchar(m)
        if m["id"] not in v.d["vistas"]:
            v.d["vistas"].append(m["id"])
        if len(self.visitados) == 4:
            if v.d.get("sello") != p.dia:
                v.d["sello"] = p.dia
                if not v.parque:
                    p.j.stats["visitas_museo"] = p.j.stats.get("visitas_museo", 0) + 1
                if p.mus_una_vez("visita"):
                    p.cambiar_animo(1)
            texto += " " + tr("Pasaporte sellado. Escape vuelve a las actividades.")
        elif self.destino:
            texto += " " + self.indicacion(self.destino)
        v.refrescar(False)
        self.app.decir(texto, True)
