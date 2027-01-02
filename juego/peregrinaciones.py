"""Paseos voluntarios en mapas a escala de juego. El mundo conserva su posición y su GPS."""
from collections import deque

import pygame

from . import permiso_comunidades, ciclo_vida as C, estres_personas as EP, reloj_epocas as RE
from .i18n import tr
from .menus import Menu, Opcion


def rutas():
    """0 es la salida. Los números 1 a 3 son paradas y las almohadillas, zonas sin paso."""
    return (
        ("meca", tr("La Meca"),
         tr("Una peregrinación musulmana por los lugares del hach."),
         ("###1...", "###.##.", "0...##2", "###.##.", "###3..."), (
             (tr("Miná"),
              tr("Entre las tiendas, un peregrino busca a su grupo. Le ayudas a encontrarlo antes de descansar.")),
             (tr("Llanura de Arafat"),
              tr("El murmullo de las súplicas te acompaña mientras pides perdón y recuerdas a tu familia.")),
             (tr("Muzdalifa"),
              tr("Al caer la noche, compartes agua con los demás peregrinos y haces una pausa para rezar.")))),
        ("lourdes", tr("Lourdes, Francia"),
         tr("Un recorrido católico de oración y acompañamiento en el santuario."),
         ("#..2..#", "#.#.#.#", "1..0..3", "#.#.#.#", "#.....#"), (
             (tr("Punto de acogida de Lourdes"),
              tr("Una visitante te pide compañía. Camináis a su ritmo y le dejas elegir dónde descansar.")),
             (tr("Gruta de Massabielle"),
              tr("Ante la roca de la gruta, guardas silencio y rezas por una persona enferma.")),
             (tr("Velas del santuario"),
              tr("Enciendes una vela por las personas que no han podido venir. Otra familia se acerca a encender la suya.")))),
        ("jerusalen", tr("Jerusalén"),
         tr("Una peregrinación judía desde la ciudad vieja hasta el Muro Occidental."),
         ("1...###", "###.###", "0...2..", "###.##.", "###...3"), (
             (tr("Puerta de Jaffa"),
              tr("Tras la puerta de la ciudad vieja, esperas a que se reúna el grupo y ofrecéis ayuda a quien la necesita.")),
             (tr("Explanada del Muro Occidental"),
              tr("Dejas paso a una familia que llega a rezar. Al fondo se oyen las voces de un grupo recitando salmos.")),
             (tr("Piedras del Muro Occidental"),
              tr("Escribes una oración por la paz y dejas la nota en una grieta entre las piedras.")))),
        ("varanasi", tr("Benarés, India"),
         tr("Una peregrinación hindú entre el Ganges y el templo dedicado a Shiva."),
         ("0.#..1", ".##.##", "....2.", "###.#.", "3...#."), (
             (tr("Escalinatas del Ganges"),
              tr("El agua roza el último escalón. Junto a los peregrinos, das la bienvenida al amanecer.")),
             (tr("Puesto de flores"),
              tr("Eliges flores para la ofrenda y ayudas a la vendedora a recoger una cesta caída.")),
             (tr("Templo de Kashi Vishwanath"),
              tr("Las campanas suenan. Te unes a la oración a Shiva y das gracias por las personas que te acompañaron.")))),
        ("bodh_gaya", tr("Bodh Gaya, la India"),
         tr("Un recorrido budista de atención y compasión por el conjunto de Mahabodhi."),
         ("..1..", ".#.#.", "2...3", ".#.#.", "..0.."), (
             (tr("Templo de Mahabodhi"),
              tr("Disminuyes el paso junto al templo y prestas atención al sonido de cada pisada.")),
             (tr("Árbol de Bodhi"),
              tr("Al escuchar las hojas recuerdas el despertar del Buda. Dedicas un momento a desear el bien a todos los seres.")),
             (tr("Estanque de los lotos"),
              tr("Te sientas junto al agua. Cuando tu atención se distrae, vuelves a escuchar el viento.")))))


def ayuda():
    return tr("Flechas para caminar, Intro para visitar, L para elegir una parada, G para activar o desactivar la guía. Punto repite tu posición. Escape o Retroceso para volver.")


def disponible(p):
    return not p.transicion and permiso_comunidades.activo(p)


def abrir(p):
    if not disponible(p):
        p.decir(tr("Para iniciar una peregrinación necesitas libertad de movimiento y las visitas comunitarias activadas."), True)
        return
    permiso = permiso_comunidades.vigencia(p)

    def caminar(ruta):
        if permiso(menu) and not p.transicion:
            p.app.abrir(Camino(p, ruta, permiso))

    opciones = [Opcion(r[1], lambda r=r: caminar(r), ayuda=r[2]) for r in rutas()]
    menu = Menu(p.app, tr("Mapas de peregrinación"), opciones,
                intro=tr("Paseos simbólicos sin combate. Las distancias son pasos del juego. Completar cada recorrido alivia el estrés una vez al día."))
    p.app.abrir(menu)


class Camino(Menu):
    """El paseo tiene su propio cursor y sus propias indicaciones. No suplanta al jugador."""
    def __init__(self, p, ruta, permiso):
        self.p, self.permiso = p, permiso
        self.clave, nombre, self.introduccion, filas, self.paradas = ruta
        self.direcciones = {pygame.K_UP: (0, -1, tr("norte")), pygame.K_DOWN: (0, 1, tr("sur")),
                            pygame.K_LEFT: (-1, 0, tr("oeste")), pygame.K_RIGHT: (1, 0, tr("este"))}
        self.mapa = {(x, y): c for y, fila in enumerate(filas) for x, c in enumerate(fila) if c != "#"}
        self.puntos = {int(c): xy for xy, c in self.mapa.items() if c.isdigit()}
        self.pos = self.puntos[0]
        self.visitados = set()
        self.destino = 1
        self.guia = True
        self.pie = 0
        super().__init__(p.app, nombre, [])

    def salidas(self, pos):
        for tecla, (dx, dy, _) in self.direcciones.items():
            xy = pos[0] + dx, pos[1] + dy
            if xy in self.mapa:
                yield tecla, xy

    def camino(self, n):
        return self.camino_hasta(self.puntos[n])

    def camino_hasta(self, destino):
        """Camino más corto entre puntos transitables, también al rodear una barrera."""
        cola = deque([(self.pos, ())])
        vistos = {self.pos}
        while cola:
            pos, pasos = cola.popleft()
            if pos == destino:
                return pasos
            for tecla, xy in self.salidas(pos):
                if xy not in vistos:
                    vistos.add(xy)
                    cola.append((xy, pasos + (tecla,)))
        raise ValueError("Parada de peregrinación inaccesible")

    def nombre(self, n):
        return self.paradas[n - 1][0] if n else tr("Inicio del recorrido")

    def indicacion(self, n):
        pasos = self.camino(n)
        if not pasos:
            return tr("{nombre}. Estás aquí.").format(nombre=self.nombre(n))
        return tr("{nombre}. Pasos restantes, {pasos}. Sigue hacia el {rumbo}.").format(
            nombre=self.nombre(n), pasos=len(pasos), rumbo=self.direcciones[pasos[0]][2])

    def posicion(self):
        c = self.mapa[self.pos]
        partes = []
        if c.isdigit():
            n = int(c)
            partes.append(self.nombre(n) + ".")
            if n:
                partes.append(tr("Parada visitada.") if n in self.visitados else tr("Intro para visitar."))
        salidas = ", ".join(self.direcciones[k][2] for k, _ in self.salidas(self.pos))
        partes.append(tr("Caminos hacia el {salidas}.").format(salidas=salidas))
        if self.guia and self.destino is not None and self.pos != self.puntos[self.destino]:
            partes.append(self.indicacion(self.destino))
        return " ".join(partes)

    def al_entrar(self):
        inicio = self.introduccion
        self.introduccion = ""
        if inicio:
            self.app.decir(" ".join((self.titulo + ".", inicio, ayuda(), self.posicion())), True)
        else:
            self.leer()

    def leer(self):
        self.app.decir(self.posicion(), True)

    def fijar_parada(self, n):
        self.destino, self.guia = n, True

    def orientar(self):
        def elegir(n):
            if self.permiso(menu) and not self.p.transicion and self.app.pila[-2:] == [self, menu]:
                self.fijar_parada(n)
                self.app.cerrar(menu)

        filas = []
        for n in range(1, len(self.paradas) + 1):
            texto = self.indicacion(n)
            if n in self.visitados:
                texto += " " + tr("Parada visitada.")
            filas.append(Opcion(texto, lambda n=n: elegir(n), ayuda=tr("Intro activa la guía a pie para esta parada.")))
        menu = Menu(self.app, tr("Paradas del recorrido"), filas)
        self.app.abrir(menu)

    def visitar(self):
        c = self.mapa[self.pos]
        if c == "0" or not c.isdigit():
            self.leer()
            return
        n = int(c)
        nuevo = n not in self.visitados
        self.visitados.add(n)
        if self.destino in self.visitados:
            self.destino = next((i for i in range(1, len(self.paradas) + 1) if i not in self.visitados), None)
        texto = self.paradas[n - 1][1]
        self.app.son("menu_ok")
        if nuevo and len(self.visitados) == len(self.paradas):
            p = self.p
            registro = C.cuerpo(p).setdefault("peregrinaciones", {}).setdefault(RE.epoca(p), {})
            if registro.get(self.clave) != p.dia:
                registro[self.clave] = p.dia
                EP.aliviar_actividad(p, EP.preparar_alivio(p))
                p.son("estres_alivio", cat="interfaz", vol=.6)
            texto += " " + tr("Recorrido completo. Puedes seguir paseando o pulsar Escape para volver.")
        elif self.guia and self.destino is not None:
            texto += " " + self.indicacion(self.destino)
        self.app.decir(texto, True)

    def tecla(self, ev):
        if not self.app.pila or self.app.pila[-1] is not self:
            return
        k = ev.key
        if k in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            return super().tecla(ev)
        if not self.permiso(self) or self.p.transicion:
            self.app.cerrar(self)
            return
        if k in self.direcciones:
            xy = dict(self.salidas(self.pos)).get(k)
            if xy is None:
                self.app.son("menu_borde")
                self.app.decir(tr("Sin paso.") + " " + self.posicion(), True)
                return
            self.pos = xy
            self.pie = 1 - self.pie
            self.app.son(("paso_acera0", "paso_acera1")[self.pie], vol=.5)
            self.leer()
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self.visitar()
        elif k == pygame.K_l:
            self.orientar()
        elif k == pygame.K_g:
            self.guia = not self.guia
            estado = tr("Guía de peregrinación activada.") if self.guia else tr("Guía de peregrinación desactivada.")
            self.app.decir(estado + " " + self.posicion(), True)
        elif k == pygame.K_F1:
            self.app.decir(ayuda(), True)
        elif k in (pygame.K_PERIOD, pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            super().tecla(ev)
