"""Elección y seguimiento locales. La nave y el GPS de la calle siguen donde se dejaron."""
import pygame

from . import menus_trucos, trucos, trucos_tiempo
from .i18n import tr
from .menus import Menu, Opcion


ESCANER = {pygame.K_w: pygame.K_UP, pygame.K_a: pygame.K_LEFT,
           pygame.K_s: pygame.K_DOWN, pygame.K_d: pygame.K_RIGHT}


def ayuda():
    return tr("Tabulador recorre paradas, personas y enemigos. F6 cambia el filtro. Q fija enemigo. "
              "Con Mayúsculas recorres las listas al revés. Inicio repite el enemigo. B marca la selección. "
              "U camina o se detiene. Mayúsculas U o acento grave saltan a la selección con el truco. "
              "W, A, S y D exploran. V da el estado. M abre el móvil local. Retroceso controla el tiempo con el truco.")


class Radar:
    def __init__(self, s):
        self.s = s
        self.filtro = 0
        self.cursor = self.seguir = None
        self.andando = False
        self.meta = None

    def gente(self):
        s = self.s
        if not getattr(s, "visita", True):
            return {}
        return {nombre: xy for nombre, (sector, xy, _, _) in s.tripulacion.posiciones() if sector == s.clave}

    def cerca(self):
        return [n for n, xy in self.gente().items() if len(self.s.camino_hasta(xy)) <= 2]

    def blancos(self):
        s = self.s
        return sorted(s.patrulla, key=lambda k: len(s.ruta(k)))

    def lista(self):
        filas = []
        if self.filtro in (0, 1):
            filas.extend(("lugar", i) for i in range(1, len(self.s.paradas) + 1))
        if self.filtro in (0, 2):
            filas.extend(("persona", k) for k in self.gente())
        if self.filtro in (0, 3):
            filas.extend(("enemigo", k) for k in self.blancos())
        return filas

    def parar(self):
        self.andando = False
        self.s.pasos.clear()

    def soltar(self):
        self.parar()
        self.cursor = self.seguir = None

    def categoria(self, paso):
        self.filtro = (self.filtro + paso) % 4
        self.soltar()
        nombre = (tr("todo"), tr("solo lugares"), tr("solo personas"), tr("solo enemigos"))[self.filtro]
        self.s.app.son("menu_mover")
        self.s.anunciar(tr("Radar: ") + nombre)

    def elegir(self, filas, paso, anterior):
        s = self.s
        self.parar()
        if not filas:
            return s.anunciar(tr("No hay contactos en esta categoría del radar."))
        indice = filas.index(anterior) + paso if anterior in filas else (0 if paso > 0 else -1)
        self.cursor = filas[indice % len(filas)]
        tipo, k = self.cursor
        self.seguir = None if tipo == "lugar" else self.cursor
        if tipo == "lugar":
            s.fijar_parada(k)
        elif tipo == "enemigo":
            s.blanco = k
        s.guia = True
        s.app.son("menu_mover")
        s.anunciar(self.indicacion())

    def posicion(self):
        s = self.s
        if self.seguir is None:
            return s.puntos.get(s.destino)
        tipo, k = self.seguir
        if tipo == "persona":
            return self.gente().get(k)
        if k in s.patrulla:
            return tuple(s.patrulla[k]["pos"])

    def indicacion(self):
        s = self.s
        if not self.seguir:
            return s.indicacion(s.destino) if s.destino is not None else s.titulo
        xy = self.posicion()
        if xy is None:
            return tr("El contacto ya no está en este sector.")
        tipo, k = self.seguir
        if tipo == "enemigo":
            return s.contacto(k)
        camino = s.camino_hasta(xy)
        return k + ". " + (tr("A {n} pasos, {rumbo}.").format(n=len(camino), rumbo=s.direcciones[camino[0]][2])
                           if camino else tr("Aquí"))

    def marcar(self):
        s = self.s
        s.guia = True
        s.app.son("menu_ok")
        s.anunciar(self.indicacion())

    def navegar(self, salto):
        s = self.s
        en_marcha = self.andando or bool(s.pasos)
        self.parar()
        if not salto and en_marcha:
            return s.leer()
        xy = self.posicion()
        if xy is None:
            self.soltar()
            return s.anunciar(tr("El contacto ya no está en este sector."))
        if salto:
            if not s.p.truco("teletransporte_u"):
                return s.anunciar(tr("Necesitas el truco de teletransporte. Pulsa U para caminar."))
            s.p.trucos_usar()
            s.app.son("teletransporte")
            s.pos = xy
            return s.llegada()
        if xy == s.pos:
            return s.leer()
        self.andando = self.seguir is not None
        self.meta = xy
        s.pasos.extend(s.camino_hasta(xy))
        s.demora = 0.

    def actualizar(self):
        s = self.s
        if not self.seguir:
            return
        xy = self.posicion()
        if xy is None:
            seguia = self.andando
            self.soltar()
            if seguia:
                s.anunciar(tr("El contacto ya no está en este sector."))
        elif self.andando:
            if s.pos == xy:
                self.parar()
                s.leer()
            elif self.meta != xy or not s.pasos:
                self.meta = xy
                s.pasos.clear()
                s.pasos.extend(s.camino_hasta(xy))

    def explorar(self, tecla):
        s = self.s
        dx, dy, rumbo = s.direcciones[ESCANER[tecla]]
        gente = self.gente()
        x, y = s.pos
        partes = [rumbo]
        for i in range(1, len(s.mapa) + 1):
            xy = x + i * dx, y + i * dy
            if xy not in s.mapa:
                partes.append(tr("Pared a {n} pasos.").format(n=i))
                break
            c = s.mapa[xy]
            fila = [s.nombre(int(c))] if c.isdigit() else []
            fila.extend(k for k, lugar in gente.items() if lugar == xy)
            fila.extend(s.contacto(k) for k, e in s.patrulla.items() if tuple(e["pos"]) == xy)
            if fila:
                partes.append(tr("A {n} pasos, {rumbo}.").format(n=i, rumbo=", ".join(fila)))
        s.anunciar(". ".join(partes))

    def tiempo(self):
        s = self.s
        if s.p.truco("velocidad_mundo"):
            return trucos_tiempo.abrir(s.p)
        s.anunciar(s.p.trucos_motivo() or tr("Pulsa M y activa Velocidad del mundo en Trucos."))

    def movil(self):
        s = self.s
        sector = s.clave

        def valido():
            return s.vigente() and s.clave == sector and s.app.pila[-2:] == [s, menu]

        def volver(accion):
            if valido():
                s.app.cerrar(menu)
                if s.vigente() and s.app.pila and s.app.pila[-1] is s:
                    accion()

        def ajustes():
            if not valido() or s.p.trucos_motivo():
                return
            ids = ("alcance_mapa", "teletransporte_u", "velocidad_mundo", "invencible", "eliminar_al_contacto",
                   "inmortal", "espiritu_vampiro", "crecer_con_bajas", "espiritu_letal",
                   "baterias_infinitas", "concentracion_infinita", "poderes_compatibles")
            filas = [menus_trucos.opcion_truco(s.p, trucos.POR_ID[k]) for k in ids]
            aviso = tr("Activar un truco marca la partida y desactiva los logros. Retroceso ajusta la velocidad cuando el truco está activo.")
            s.app.abrir(Menu(s.app, tr("Trucos"), filas, intro=aviso))

        filas = [Opcion(tr("Paradas del recorrido"), lambda: volver(s.orientar)),
                 Opcion(tr("Informe de Control de Misión"), lambda: volver(s.instrucciones)),
                 Opcion(tr("Estado del traje"), lambda: volver(lambda: s.anunciar(s.informe()))),
                 Opcion(tr("Poderes orbitales"), lambda: volver(s.equipo))]
        if not s.p.trucos_motivo():
            filas.append(Opcion(tr("Trucos"), ajustes))
        if s.p.truco("velocidad_mundo"):
            filas.append(Opcion(tr("Velocidad del mundo"), lambda: volver(self.tiempo)))
        menu = Menu(s.app, s.titulo, filas)
        s.app.abrir(menu)

    def tecla(self, k, mayus):
        s = self.s
        paso = -1 if mayus else 1
        if k == pygame.K_TAB:
            self.elegir(self.lista(), paso, self.cursor)
        elif k == pygame.K_F6:
            self.categoria(paso)
        elif k == pygame.K_q:
            if s.patrulla:
                self.elegir([("enemigo", c) for c in self.blancos()], paso, ("enemigo", s.blanco))
            else:
                s.anunciar(tr("Sector despejado."))
        elif k == pygame.K_HOME:
            s.anunciar(s.contacto(s.blanco) if s.blanco in s.patrulla else tr("No hay un enemigo fijado. Pulsa Q."))
        elif k == pygame.K_b and not mayus:
            self.marcar()
        elif k == pygame.K_u or k == pygame.K_BACKQUOTE and not mayus:
            self.navegar(k == pygame.K_BACKQUOTE or mayus)
        elif k == pygame.K_m:
            self.parar()
            self.movil()
        elif k == pygame.K_BACKSPACE:
            self.parar()
            self.tiempo()
        elif k == pygame.K_v:
            s.anunciar(s.informe())
        elif k == pygame.K_o:
            s.anunciar(s.introduccion)
        elif k in ESCANER:
            self.explorar(k)
        else:
            return False
        return True
