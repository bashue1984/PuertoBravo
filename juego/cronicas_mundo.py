"""Los capítulos del tomo tienen mapas propios. Roma admite un desenlace alternativo."""
import pygame

from . import archivo_epocas, armas_epocas, ciclo_vida as C, corona, magia, moda_historica, pacifismo, senderos
from . import expediciones, grimorio_marli, psionica, redes_epocas
from .i18n import tr
from . import viajeros_epocas
from . import prisiones_epocas, reliquias
from .menus import Menu, Opcion


def rutas(p):
    for f in senderos.reglas(p).get("viajes", ()):
        if (not isinstance(f, dict) or type(f.get("anio")) is not int
                or not all(isinstance(f.get(k), str) and f[k] for k in ("nombre", "descripcion"))
                or not senderos.plano_valido(f.get("filas"), 3)):
            continue
        if all(isinstance(f.get(k), list) and len(f[k]) == 3 and all(isinstance(s, str) and s for s in f[k])
               for k in ("paradas", "relatos", "acciones")):
            yield f


def equipo(p, anio, menu, vigente):
    if not armas_epocas.disponible(p) or anio < -300000:
        return []

    def recoger():
        if p.app.pila and p.app.pila[-1] is menu and vigente():
            mensaje = armas_epocas.entregar(p, anio)
            if mensaje:
                p.decir(mensaje, True)

    return [Opcion(tr("Recoger equipo de época"), recoger,
                   ayuda=tr("Recibes un lote por época para tu inventario. Solo para personas adultas fuera del modo pacifista."))]


def ayuda():
    return tr("Explora el Jurásico y la Edad de Hielo, conoce la vida cotidiana de otras épocas o decide el destino de Roma.")


def opciones(p):
    vigente = senderos.permiso(p, "epoca_cronicas")
    if not vigente() or not C.adulto(p):
        return []
    return [Opcion(tr("Viajes por la historia"), lambda: abrir(p) if vigente() else None, ayuda=ayuda())]


def abrir(p):
    libre = senderos.permiso(p, "epoca_cronicas")
    if not libre() or not C.adulto(p):
        return

    def pagina(f):
        if not libre() or p.app.pila[-1] is not tomo:
            return
        viajes = p.sis.bienestar.estado().setdefault("viajes", {})
        d = viajes.setdefault(str(f["anio"]), {"paso": 0})
        p.app.abrir(Capitulo(p, f, d, lambda: libre() and tomo in p.app.pila))

    filas = [Opcion(tr(f["nombre"]), lambda f=f: pagina(f), ayuda=tr(f["descripcion"])) for f in rutas(p)]
    filas.extend(corona.opciones(p, lambda: p.app.pila[-1] is tomo))
    tomo = Menu(p.app, tr("Tomo del tiempo"), filas,
                intro=tr("Reconstrucciones jugables. Las voces y decisiones son ficción. Los mapas conservan tu posición y tu fecha al volver."))
    p.app.abrir(tomo)


class Recorrido(senderos.Senda):
    def __init__(self, pagina):
        self.pagina = pagina
        f = pagina.f
        paradas = [(tr(n), tr(s)) for n, s in zip(f["paradas"], f["relatos"])]
        ruta = (str(f["anio"]), tr(f["nombre"]), tr(f["descripcion"]), f["filas"], paradas)
        super().__init__(pagina.p, ruta, pagina.vigente, "acera" if f["anio"] > 0 else "hierba")
        self.prision = prisiones_epocas.acceso(self.p, self.clave, self, self.vigente)
        self.viajeros = viajeros_epocas.Ronda(self.p, "cronica_" + self.clave, self.clave,
                                             senderos.reglas(self.p).get("viajeros_epocas"), [ruta])
        paso = pagina.d["paso"]
        self.visitados.update(range(1, paso + 1))
        self.destino = paso + 1 if paso < 3 else 1
        self.niebla = False
        self.cuaderno = pagina.cuaderno
        if self.cuaderno:
            xy = pagina.d.get("posicion")
            if (isinstance(xy, list) and len(xy) == 2 and all(type(i) is int for i in xy)
                    and tuple(xy) in self.mapa):
                self.pos = tuple(xy)

    def al_entrar(self):
        if self.primera and self.cuaderno and self.vigente():
            self.introduccion += " " + self.cuaderno.abrir()
        super().al_entrar()

    def ayuda_recorrido(self):
        return super().ayuda_recorrido() + (" " + expediciones.ayuda() if self.cuaderno else "")

    def mover(self, tecla):
        super().mover(tecla)
        if self.cuaderno and self.pasos:
            self.pagina.d["posicion"] = list(self.pos)

    def leer(self):
        # También se llega aquí al saltar directamente con una reliquia o un truco.
        if self.cuaderno:
            self.pagina.d["posicion"] = list(self.pos)
        return super().leer()

    def tecla(self, ev):
        propias = (pygame.K_v, pygame.K_F1, pygame.K_COMMA, pygame.K_SPACE)
        if self.cuaderno:
            propias += (pygame.K_i, pygame.K_r)
        if (ev.key not in propias
                or not self.app.pila or self.app.pila[-1] is not self or not self.vigente()
                or getattr(ev, "mod", 0) & (pygame.KMOD_ALT | pygame.KMOD_CTRL)):
            return super().tecla(ev)
        if not getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False)):
            return
        if ev.key == pygame.K_i:
            return self.app.decir(self.cuaderno.resumen(), True)
        if ev.key == pygame.K_r:
            self.pasos.clear()
            return self.app.decir(self.cuaderno.reponer(), True)
        anio = self.pagina.f["anio"]
        if ev.key == pygame.K_v:
            n = self.pagina.d["paso"] + 1
            if n <= 3 and self.pos != self.puntos[n]:
                if not reliquias.activar(self.p, anio):
                    return
                self.pasos.clear()
                self.destino = n
                self.pos = self.puntos[n]
            return self.leer()
        a = magia.paso_en_relato(self.p) if anio >= -300000 else None
        if ev.key == pygame.K_F1:
            paso = " " + magia.guia_paso() if a else ""
            return self.app.decir(self.ayuda_recorrido() + paso + reliquias.ayuda(self.p, anio), True)
        if a:
            if ev.key == pygame.K_COMMA:
                self.niebla = not self.niebla
                return self.app.decir(a["nombre"] if self.niebla else tr("Guardas el hechizo."), True)
            if self.niebla:
                if self.destino is None:
                    return self.orientar()
                camino = self.camino(self.destino)
                if not camino:
                    return self.leer()
                self.pasos.clear()
                lance = magia.intento(self.p, magia.PASO, relato=True)
                pasos = camino if lance.pleno else camino[:lance.fuerza(a["fuerza"])]
                for tecla in pasos:
                    self.pos = dict(self.salidas(self.pos))[tecla]
                if self.cuaderno:
                    self.pagina.d["posicion"] = list(self.pos)
                self.app.son("teletransporte")
                return self.app.decir(magia.anotar(self.p, magia.PASO, lance, uso_real=True) + " " + self.posicion(), True)
        return super().tecla(ev)

    def visitar(self):
        c = self.mapa[self.pos]
        if not c.isdigit() or c == "0":
            return self.leer()
        n = int(c)
        pagina, f = self.pagina, self.pagina.f
        paso = pagina.d["paso"]
        if n > paso + 1:
            self.destino = paso + 1
            return self.app.decir(tr("Primero visita {nombre}.").format(nombre=self.nombre(paso + 1)), True)
        if n <= paso:
            return self.app.decir(self.paradas[n - 1][1], True)

        def hacer(rescate=False):
            if (self.vigente() and self.app.pila[-2:] == [self, menu] and pagina.d["paso"] == paso
                    and self.pos == self.puntos[n]):
                extra = ""
                if self.cuaderno:
                    ok, extra = self.cuaderno.resolver(n, rescate)
                    if not ok:
                        return self.app.decir(extra, True)
                pagina.d["paso"] = n
                self.visitados.add(n)
                self.destino = n + 1 if n < 3 else None
                self.app.cerrar(menu)
                self.app.son("menu_ok")
                pista = self.indicacion(n + 1) if n < 3 else tr("El relato conserva tus decisiones. Para volver, pulsa Escape.")
                self.app.decir(" ".join(filter(None, (self.paradas[n - 1][1], extra, pista))), True)

        filas = [Opcion(tr(f["acciones"][n - 1]), hacer, ayuda=self.paradas[n - 1][1])]
        if self.cuaderno and n == 2:
            filas.append(Opcion(tr(f["rescate"]), lambda: hacer(True), ayuda=expediciones.ayuda()))
        menu = Menu(self.app, self.nombre(n), filas)
        self.app.abrir(menu)


class Capitulo(Menu):
    def __init__(self, p, f, d, permiso):
        self.p, self.f, self.d, self.permiso = p, f, d, permiso
        self.cuaderno = expediciones.Cuaderno(self) if expediciones.valida(f) else None
        super().__init__(p.app, tr(f["nombre"]), self.filas, intro=tr(f["descripcion"]))

    def vigente(self):
        return self.permiso() and self in self.app.pila and C.adulto(self.p)

    def pasear(self):
        if self.vigente() and self.app.pila[-1] is self:
            self.app.abrir(Recorrido(self))

    def filas(self):
        f, d = self.f, self.d
        yield Opcion(tr("Explorar el mapa") + ". " + tr("Pasajes completados: {n} de 3.").format(n=d["paso"]),
                     self.pasear, ayuda=senderos.ayuda())
        if self.cuaderno:
            yield Opcion(self.cuaderno.resumen(), ayuda=expediciones.ayuda())
        if f["anio"] == 410 and d["paso"] == 3:
            yield from self.roma()
        yield from reliquias.opcion(self.p, f["anio"], self.vigente)
        yield from redes_epocas.opciones(self.p, f["anio"], self.vigente)
        yield from prisiones_epocas.opciones(self.p, f["anio"], self, self.vigente)
        if f["anio"] >= -300000:
            yield from moda_historica.opciones(self.p, f["anio"])
            # El campamento del glaciar comparte equipo con la Edad de Piedra.
            lote = -300000 if f["anio"] < -5000 else f["anio"]
            yield from equipo(self.p, lote, self, self.vigente)
            yield from magia.opciones(self.p, f["anio"], self.vigente, lambda: d["paso"] == 3)
        yield from grimorio_marli.opcion(self.p, contexto=self.vigente)
        yield from psionica.opcion(self.p, contexto=self.vigente, estudio=True)
        yield from archivo_epocas.opciones(self.p)

    def roma(self):
        if self.d.get("roma"):
            texto = (tr("Roma está bajo tu mando por acuerdo de los barrios.") if self.d["roma"] == "acuerdo"
                     else tr("Has conquistado Roma. La guarnición te entrega las puertas."))
            yield Opcion(tr("Gobernar Roma"), self.gobernar, ayuda=texto)
            yield Opcion(texto, ayuda=texto)
            return
        yield Opcion(tr("Asumir el mando por acuerdo"), lambda: self.mando("acuerdo", self),
                     ayuda=tr("Los barrios te confían el gobierno a cambio de mantener el reparto de pan."))
        if armas_epocas.disponible(self.p):
            yield Opcion(tr("Disputar el mando a la guarnición"), self.contienda,
                         ayuda=tr("Comienza un enfrentamiento por turnos. Puedes retirarte o negociar hasta el final."))

    def mando(self, modo, pantalla):
        if not self.vigente() or self.app.pila[-1] is not pantalla or self.d.get("roma") or self.d["paso"] != 3:
            return
        if modo == "conquista" and not armas_epocas.disponible(self.p):
            return
        self.d["roma"] = modo
        self.i = 2
        if pantalla is not self:
            self.app.cerrar(pantalla)
        else:
            self.al_entrar()

    def contienda(self):
        if not self.vigente() or self.app.pila[-1] is not self or self.d.get("roma") or not armas_epocas.disponible(self.p):
            return
        turno = 0

        def paso(accion, antes):
            nonlocal turno
            if not self.vigente() or self.app.pila[-1] is not m or turno != antes or self.d.get("roma"):
                return
            if accion == "retirada":
                return self.app.cerrar(m)
            if accion == "acuerdo":
                return self.mando("acuerdo", m)
            if not armas_epocas.disponible(self.p) or pacifismo.activo(self.p):
                return self.app.cerrar(m)
            if accion == "reagrupar":
                turno = 0
            elif (accion == "escudo") == (turno % 2 == 0):
                turno += 1
            else:
                turno = -1
            if turno == 4:
                return self.mando("conquista", m)
            m.i = 0
            m.al_entrar()

        def titulo():
            if turno == -1:
                return tr("Has perdido terreno. Puedes volver a intentarlo.")
            return tr("La guarnición avanza. Usa el escudo.") if turno % 2 == 0 else tr("La guarnición retrocede. Avanza hacia el foro.")

        def filas():
            opciones = [(tr("Reagruparte"), "reagrupar")] if turno == -1 else [
                (tr("Levantar el escudo"), "escudo"), (tr("Avanzar hacia el foro"), "avanzar")]
            opciones.extend([(tr("Asumir el mando por acuerdo"), "acuerdo"), (tr("Retirarte de la contienda"), "retirada")])
            return [Opcion(t, lambda k=k, s=turno: paso(k, s), ayuda=titulo) for t, k in opciones]

        m = Menu(self.app, titulo, filas)
        self.app.abrir(m)

    def gobernar(self):
        if not self.vigente() or self.app.pila[-1] is not self or not self.d.get("roma"):
            return

        def decidir(clave):
            if self.vigente() and self.app.pila[-1] is m and "gobierno" not in self.d:
                self.d["gobierno"] = clave
                m.i = 0
                m.al_entrar()

        def filas():
            for k, accion, resultado in (
                    ("repartir", tr("Compartir las reservas con los barrios"), tr("Los barrios abren comedores y acogen a las familias desplazadas.")),
                    ("invierno", tr("Conservar una reserva para el invierno"), tr("Los graneros guardan trigo para el invierno. Los panaderos piden una nueva asamblea."))):
                if self.d.get("gobierno") == k:
                    yield Opcion(resultado, ayuda=resultado)
                elif "gobierno" not in self.d:
                    yield Opcion(accion, lambda k=k: decidir(k), ayuda=resultado)

        m = Menu(self.app, tr("Gobernar Roma"), filas)
        self.app.abrir(m)
