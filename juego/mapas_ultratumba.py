"""Dos paseos conectados. Ninguno sustituye el mapa, el reloj ni el cuerpo mortal."""
import pygame

from . import espiritu_estado as E, posesion_estado as PE
from .i18n import tr
from .menus import Menu, Opcion
from .peregrinaciones import Camino


ZONAS = ("portal", "cristiana", "musulmana", "judia", "hindu", "budista", "servicio", "testamento", "cuspide", "creacion", "aurora")
PLANOS = {
    "cielo": ("1...7...2",
              ".##.6.##.",
              ".#.#.#.#.",
              "3...0...4",
              ".#.###.#.",
              ".#.....#.",
              "8...5...A",
              "########9"),
    "infierno": ("#1..7..2#",
                 "#.#...#.#",
                 "A.#.#.#..",
                 "3...6...4",
                 ".##.#.##.",
                 "...#0#...",
                 "##8.5..##",
                 "######9##"),
}


def nombres(reino):
    cuspide = tr("La cúspide de la luz y la oscuridad")
    if reino == "cielo":
        return (tr("Portal de la aurora"), tr("Atrio cristiano de las lámparas"),
                tr("Jardín musulmán de los arroyos"), tr("Patio judío de los olivos"),
                tr("Terraza hindú de las guirnaldas"), tr("Estanque budista de los lotos"),
                tr("Casa de acogida de los espíritus"), tr("Reino de luz de Madre/Padre Dios"), cuspide,
                tr("Puerta trasera del Cielo"), tr("Observatorio de los cielos de Aurora"))
    return (tr("Portal de las cenizas"), tr("Refugio cristiano de la vigilia"),
            tr("Pozo musulmán de la misericordia"), tr("Sala judía de la reparación"),
            tr("Puente hindú de los retornos"), tr("Campana budista de la compasión"),
            tr("Casa de auxilio de los espíritus"), tr("Trono del Poder Soberano Oscuro, la serpiente"), cuspide,
            tr("Yermos helados"), tr("Fosa de las señales perdidas"))


def ayuda(salto):
    texto = tr("Flechas para caminar. Intro o J para interactuar. L elige un destino y G cambia la guía. U da un paso hacia el destino. Punto repite tu posición. M abre las opciones del espíritu. Escape vuelve al menú anterior.")
    texto += " " + tr("Tabulador y Mayúsculas Tabulador recorren las paradas.")
    if salto:
        texto += " " + tr("Acento grave o Mayúsculas U para ir directamente al destino.")
    return texto


def abrir(p, reino, permitido, visitar, acciones, *, teletransporte=False):
    """Las reglas de entrada y las acciones de cada visita pertenecen al alma."""
    if not (reino in PLANOS and E.local(p) and not p.transicion and not PE.activa(p)
            and p in p.app.pila and permitido()):
        return None
    s = Mapa(p, reino, permitido, visitar, acciones, teletransporte)
    p.app.abrir(s)
    return s


class Mapa(Camino):
    """Comparte las rutas a pie de las peregrinaciones, nunca sus premios ni permisos."""
    def __init__(self, p, reino, permitido, visitar, acciones, salto):
        self._jugador, self._mundo = p.j, p.mundo
        self._origen = (PE.firma(p), E.en_espiritu(p))
        self._cuerpo = p.j.comunidad.ciclo_vida.get("jugador", {}).get("id")
        self._permitido, self._visitar, self._acciones, self._salto = permitido, visitar, acciones, salto
        self._recuerdos = {}
        self._cargar(p, reino)

    def _cargar(self, p, reino):
        self.reino = reino
        self.nombres = nombres(reino)
        titulo = tr("Cielo, mapa del más allá") if reino == "cielo" else tr("Infierno, mapa del más allá")
        ruta = (reino, titulo, "", PLANOS[reino], [(nombre, "") for nombre in self.nombres[1:]])
        super().__init__(p, ruta, lambda _: self.vigente())
        # Camino reconoce los dígitos 0–9. Ampliamos el índice después
        # de construirlo para mantener todas las rutas antiguas.
        i = ZONAS.index("aurora")
        self.puntos[i] = next(xy for xy, c in self.mapa.items() if c == "A")
        self.mapa[self.puntos[i]] = str(i)
        self.espiritu = True
        self._fuente = self._opciones
        self._radar = None
        self.pos, self.visitados, self.destino, self.guia = self._recuerdos.get(reino, (self.pos, set(), 6, True))
        self._presentar = True

    def vigente(self):
        p = self.p
        return (self in self.app.pila and p in self.app.pila and E.local(p) and not p.transicion
                and p.j is self._jugador and p.mundo is self._mundo
                and self._origen == (PE.firma(p), E.en_espiritu(p))
                and self._cuerpo == p.j.comunidad.ciclo_vida.get("jugador", {}).get("id")
                and not PE.activa(p) and self._permitido())

    def _cerrar_encima(self):
        if self not in self.app.pila:
            return False
        for m in reversed(self.app.pila[self.app.pila.index(self) + 1:]):
            if not self.app.pila or self.app.pila[-1] is not m:
                break
            self.app.cerrar(m)
        return bool(self.app.pila and self.app.pila[-1] is self)

    def salir(self):
        if self._cerrar_encima():
            self.app.cerrar(self)

    def cambiar(self, reino, llegada=None):
        if reino not in PLANOS or llegada is not None and llegada not in self.puntos:
            return False
        if not self.vigente() or not self._cerrar_encima() or not self.vigente():
            return False
        anterior = self.reino
        if reino != self.reino:
            self._recuerdos[self.reino] = (self.pos, self.visitados, self.destino, self.guia)
            self._cargar(self.p, reino)
        if llegada is not None:
            self.pos = self.puntos[llegada]
            self.destino = self._radar = llegada
            self._llegar()
        elif reino != anterior:
            self.al_entrar()
        return True

    def nombre(self, n):
        return self.nombres[n]

    def _puede_saltar(self):
        return self._salto() if callable(self._salto) else self._salto

    def _opciones(self):
        # La pantalla táctil usa las mismas acciones que las teclas.
        def fila(texto, accion, **kw):
            def pulsar():
                if self.vigente() and self.app.pila[-1] is self and opcion in self.opciones:
                    accion()
            opcion = Opcion(texto, pulsar, **kw)
            return opcion

        yield fila(tr("Explorar este lugar"), self.visitar, ayuda=ayuda(self._puede_saltar()))
        for k, _ in self.salidas(self.pos):
            yield fila(tr("Caminar hacia el {rumbo}").format(rumbo=self.direcciones[k][2]),
                       lambda k=k: self._andar(k), callado=True)
        yield fila(tr("Elegir destino en este mapa"), self.orientar)
        if self.destino is not None and self.pos != self.puntos[self.destino]:
            yield fila(self.indicacion(self.destino), self._seguir, callado=True)
            if self._puede_saltar():
                yield fila(tr("Teletransportarte al destino elegido"), lambda: self._seguir(True), callado=True)
        yield fila(tr("Cambiar la guía de pasos"), self._guiar)
        yield fila(tr("Opciones del espíritu"), lambda: self._acciones(self))

    def posicion(self):
        c = self.mapa[self.pos]
        frases = []
        if c.isdigit():
            frases.append(self.nombre(int(c)) + ".")
            frases.append(tr("Intro para interactuar."))
        salidas = ", ".join(self.direcciones[k][2] for k, _ in self.salidas(self.pos))
        frases.append(tr("Caminos hacia el {salidas}.").format(salidas=salidas))
        if self.guia and self.destino is not None and self.pos != self.puntos[self.destino]:
            frases.append(self.indicacion(self.destino))
        return " ".join(frases)

    def al_entrar(self):
        self.i = 0
        self.refrescar(False)
        if self._presentar:
            self._presentar = False
            self.app.son("menu_ok")
            marco = tr("Este mapa de ficción reúne cinco comunidades. Cada una ofrece un lugar de encuentro.")
            self.app.decir(" ".join((self.titulo + ".", marco, ayuda(self._puede_saltar()), self.posicion())), True)
        else:
            self.leer()

    def orientar(self):
        def elegir(n):
            if self.vigente() and self.app.pila[-2:] == [self, menu]:
                self.destino, self.guia = n, True
                self._radar = n
                self.app.cerrar(menu)
        ops = []
        for n in range(len(ZONAS)):
            texto = self.indicacion(n)
            if n in self.visitados:
                texto += " " + tr("Lugar visitado.")
            ops.append(Opcion(texto, lambda n=n: elegir(n), ayuda=tr("Intro activa la guía a pie para esta parada.")))
        menu = Menu(self.app, tr("Destinos del más allá"), ops, espiritu=True)
        self.app.abrir(menu)

    def visitar(self):
        c = self.mapa[self.pos]
        if c.isdigit():
            n = int(c)
            self.visitados.add(n)
            self._visitar(self, ZONAS[n])
        else:
            self.orientar()

    def _llegar(self):
        # La misma brisa identifica la cúspide desde ambos lados.
        if self.pos == self.puntos[7]:
            self.app.son("pajaro" if self.reino == "cielo" else "trueno", cat="ambiente", vol=.35)
        elif self.pos == self.puntos[8]:
            self.app.son("viento_playa", cat="ambiente", vol=.3)
        elif self.pos == self.puntos[9]:
            self.app.son("puerta_entrar" if self.reino == "cielo" else "viento_playa", cat="ambiente", vol=.35)
        elif self.pos == self.puntos[ZONAS.index("aurora")]:
            self.app.son("notificacion", cat="interfaz", vol=.35, tono=1.18 if self.reino == "cielo" else .72)
        self.al_entrar()

    def _andar(self, k):
        xy = dict(self.salidas(self.pos)).get(k)
        if xy is None:
            self.app.son("menu_borde")
            self.app.decir(tr("Sin paso.") + " " + self.posicion(), True)
            return
        self.pos = xy
        self.pie = 1 - self.pie
        suelo = "hierba" if self.reino == "cielo" else "arena"
        self.app.son("paso_" + suelo + str(self.pie), vol=.5)
        self._llegar()

    def _seguir(self, salto=False):
        pasos = self.camino(self.destino)
        if not pasos:
            self.leer()
        elif salto and self._puede_saltar():
            self.pos = self.puntos[self.destino]
            self.app.son("teletransporte")
            self._llegar()
        elif salto:
            self.app.decir(tr("Usa U para avanzar de paso en paso."), True)
        else:
            self._andar(pasos[0])

    def _guiar(self):
        self.guia = not self.guia
        aviso = tr("Guía activada.") if self.guia else tr("Guía desactivada.")
        self.app.decir(aviso + " " + self.posicion(), True)

    def tecla(self, ev):
        if not self.app.pila or self.app.pila[-1] is not self:
            return
        if not self.vigente():
            return self.salir()
        k = ev.key
        mod = getattr(ev, "mod", 0)
        if mod & (pygame.KMOD_ALT | pygame.KMOD_CTRL) and k not in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            return
        if k in self.direcciones:
            self._andar(k)
        elif k == pygame.K_l:
            self.orientar()
        elif k == pygame.K_TAB:
            paso = -1 if mod & pygame.KMOD_SHIFT else 1
            self._radar = ((self._radar or 0) + paso) % len(ZONAS)
            self.destino, self.guia = self._radar, True
            self.i = 0
            self.refrescar(False)
            self.app.son("menu_mover")
            self.app.decir(self.indicacion(self.destino), True)
        elif k == pygame.K_c:
            self.leer()
        elif k == pygame.K_m:
            self._acciones(self)
        elif k == pygame.K_j:
            self.visitar()
        elif k == pygame.K_g:
            self._guiar()
        elif k == pygame.K_u:
            self._seguir(bool(mod & pygame.KMOD_SHIFT))
        elif k == pygame.K_BACKQUOTE and not mod & pygame.KMOD_SHIFT:
            self._seguir(True)
        elif k == pygame.K_F1:
            self.app.decir(ayuda(self._puede_saltar()), True)
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_ESCAPE, pygame.K_BACKSPACE):
            Menu.tecla(self, ev)
        elif k in (pygame.K_PERIOD, pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            Menu.tecla(self, ev)
