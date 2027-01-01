"""Paseos locales en mapas pequeños. El recorrido conserva la posición y el GPS de la calle."""
from collections import deque

import pygame

from . import equitacion, espiritu_estado as E, peregrinaciones, posesion_estado
from . import ciclo_vida as C, estado_infancia, estres_personas as EP
from . import reloj_epocas as RE, viajeros_epocas
from .i18n import tr
from .menus import Menu, Opcion


def reglas(p):
    return next((r for r in p.datos.get("historica", ()) if r.get("id") == "reglas"), {})


def permiso(p, ajuste, libre=True, *, prision_adulta=False):
    j, mundo, cuerpo = p.j, p.mundo, C.cuerpo(p)

    def vigente():
        return (p.app.partida is p and p.j is j and p.mundo is mundo and p.cfg[ajuste]
                and E.local(p) and E.puede_actuar(p) and not p.transicion and not posesion_estado.activa(p)
                and C.cuerpo(p) is cuerpo and not cuerpo.get("muerto") and not cuerpo.get("pendiente")
                and j.salud > 0 and (not estado_infancia.en_curso(p)
                                     or prision_adulta and estado_infancia.prision_jugable(p) and C.adulto(p))
                and (not libre or not p.jus_preso() and not getattr(p, "_combate_interior", None)))
    return vigente


def plano_valido(filas, n):
    """No se acepta un mapa de un mod que deje una parada aislada."""
    if not isinstance(filas, list) or not 1 <= len(filas) <= 50 or not 1 <= n <= 9:
        return False
    if not all(isinstance(f, str) and 1 <= len(f) <= 60 for f in filas):
        return False
    casillas = {(x, y): c for y, f in enumerate(filas) for x, c in enumerate(f) if c != "#"}
    if sorted(c for c in casillas.values() if c != ".") != list("0123456789"[:n + 1]):
        return False
    cola, vistas = [next(iter(casillas))], set()
    while cola:
        x, y = cola.pop()
        if (x, y) in vistas or (x, y) not in casillas:
            continue
        vistas.add((x, y))
        cola.extend(((x-1, y), (x+1, y), (x, y-1), (x, y+1)))
    return len(vistas) == len(casillas)


def ayuda():
    return tr("Flechas para avanzar, L o G para elegir parada. U inicia o detiene la marcha. Con el truco, acento grave para saltar. Intro al llegar. C indica la posición. Escape vuelve.")


class Senda(peregrinaciones.Camino):
    pausa_mundo = True

    def __init__(self, p, ruta, vigente, suelo="acera", animal=None):
        self.vigente, self.suelo, self.animal = vigente, suelo, animal
        self.pasos, self.demora = deque(), 0.
        self._parada_radar = None
        self.primera = True
        self.viajeros = None
        self.prision = None
        super().__init__(p, ruta, lambda m: vigente() and p.app.pila and p.app.pila[-1] is m)

    def ayuda_recorrido(self):
        prision = " " + self.prision.ayuda if self.prision else ""
        radar = tr("Tabulador y Mayúsculas Tabulador recorren las paradas.")
        return ayuda() + " " + radar + (self.viajeros.ayuda() if self.viajeros else "") + prision

    def al_entrar(self):
        if not self.vigente():
            return self.app.cerrar(self)
        if self.primera:
            self.primera = False
            self.app.decir(" ".join((self.titulo, self.introduccion, self.ayuda_recorrido(), self.posicion())), True)
        else:
            self.leer()

    def mover(self, tecla):
        xy = dict(self.salidas(self.pos)).get(tecla)
        if xy is None:
            self.app.son("menu_borde")
            return self.leer()
        self.pos = xy
        self.pie = 1 - self.pie
        if self.animal:
            equitacion.recorrer(self.p, self.animal, 100)
        self.app.son("paso_" + self.suelo + str(self.pie), vol=.55)
        if not self.pasos:
            self.leer()

    def actualizar(self, dt):
        if not self.app.pila or self.app.pila[-1] is not self or not (self.pasos or self.viajeros):
            return
        if not self.vigente():
            return self.app.cerrar(self)
        if self.viajeros:
            self.viajeros.actualizar(dt, self.pos)
        if not self.pasos:
            return
        self.demora -= dt
        if self.demora <= 0:
            self.demora = .18 if not self.animal else (.24 if equitacion.limite(self.p, self.animal) <= 2.5 else .10)
            self.mover(self.pasos.popleft())

    def tecla(self, ev):
        if not self.app.pila or self.app.pila[-1] is not self:
            return
        k, mod = ev.key, getattr(ev, "mod", 0)
        if not self.vigente() or k in (pygame.K_ESCAPE, pygame.K_BACKSPACE, pygame.K_f):
            return self.app.cerrar(self)
        if mod & (pygame.KMOD_CTRL | pygame.KMOD_ALT):
            return
        if k in self.direcciones:
            self.pasos.clear()
            return self.mover(k)
        if not getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False)):
            return
        if k == pygame.K_c:
            return self.leer()
        if k == pygame.K_TAB and self.paradas:
            self.pasos.clear()
            paso = -1 if mod & pygame.KMOD_SHIFT else 1
            if self._parada_radar is None:
                self._parada_radar = 1 if paso > 0 else len(self.paradas)
            else:
                self._parada_radar = 1 + (self._parada_radar - 1 + paso) % len(self.paradas)
            self.destino, self.guia = self._parada_radar, True
            self.app.son("menu_mover")
            return self.app.decir(self.indicacion(self.destino), True)
        if k == pygame.K_b and not mod & pygame.KMOD_SHIFT and self.paradas:
            if self.destino is None:
                return self.orientar()
            self.guia = True
            return self.app.decir(self.indicacion(self.destino), True)
        if k == pygame.K_F1:
            return self.app.decir(self.ayuda_recorrido(), True)
        if k in (pygame.K_j, pygame.K_n) and self.viajeros:
            return self.viajeros.localizar(self.pos)
        if k == pygame.K_BACKQUOTE and mod & pygame.KMOD_SHIFT:
            return
        andando = bool(self.pasos)
        self.pasos.clear()
        if k == pygame.K_p and self.prision:
            return self.prision.accion()
        if k in (pygame.K_g, pygame.K_l):
            return self.orientar()
        if k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            return self.visitar()
        if k not in (pygame.K_u, pygame.K_BACKQUOTE):
            return
        if self.destino is None:
            return self.orientar()
        if k == pygame.K_BACKQUOTE or mod & pygame.KMOD_SHIFT:
            if not self.p.truco("teletransporte_u"):
                return self.app.decir(tr("Necesitas el truco de teletransporte. Pulsa U para caminar."), True)
            self.p.trucos_usar()
            self.app.son("teletransporte")
            self.pos = self.puntos[self.destino]
            return self.leer()
        if not andando:
            self.pasos.extend(self.camino(self.destino))
            self.demora = 0.
        if not self.pasos:
            self.leer()

    def parada(self):
        letra = self.mapa[self.pos]
        if not letra.isdigit() or letra == "0":
            self.leer()
            return None
        n = int(letra)
        self.visitados.add(n)
        if self.destino == n:
            self.destino = next((i for i in range(1, len(self.paradas)+1) if i not in self.visitados), None)
        return n

    def visitar(self):
        n = self.parada()
        if not n:
            return
        texto = self.paradas[n - 1][1]
        if n == 1 and self.animal:
            equitacion.cuidar(self.p, self.animal, "agua")
            texto += " " + equitacion.cuidar(self.p, self.animal, "pienso")
        if self.destino is None:
            p = self.p
            dias = C.cuerpo(p).setdefault("senderos", {})
            if dias.get(self.clave) != p.dia:
                dias[self.clave] = p.dia
                EP.aliviar_actividad(p, EP.preparar_alivio(p))
                p.son("estres_alivio", cat="interfaz", vol=.6)
            texto += " " + tr("Recorrido completo. Puedes seguir paseando o pulsar Escape para volver.")
        else:
            texto += " " + self.indicacion(self.destino)
        self.app.decir(texto, True)


def paisajes(p):
    for f in reglas(p).get("paisajes", ()):
        if not isinstance(f, dict) or f.get("suelo") not in ("arena", "hierba", "muelle"):
            continue
        if not all(isinstance(f.get(c), str) and f[c] for c in ("id", "nombre", "descripcion", "ambiente")):
            continue
        if not all(isinstance(f.get(c), list) and len(f[c]) == 3 and all(isinstance(s, str) for s in f[c])
                   for c in ("paradas", "relatos")) or not plano_valido(f.get("filas"), 3):
            continue
        paradas = [(tr(n), tr(s)) for n, s in zip(f["paradas"], f["relatos"])]
        yield (f["id"], tr(f["nombre"]), tr(f["descripcion"]), f["filas"], paradas), f


def opciones(p, acceso_prision=None):
    libre = permiso(p, "epoca_senderos")
    if not libre():
        return []
    v = p.j.veh

    def vigente():
        return libre() and p.j.veh is v and (not v or not v.muerto and p.cfg["epoca_caballos"] and equitacion.tipo(v))

    def abrir():
        if not vigente():
            return p.decir(tr("Ven a pie, a caballo, en camello o en carruaje."), True)

        def viajar(ruta, datos):
            if vigente() and p.app.pila[-1] is menu:
                p.app.son(datos["ambiente"], vol=.25)
                senda = Senda(p, ruta, lambda: vigente() and menu in p.app.pila, datos["suelo"], v)
                if acceso_prision:
                    senda.prision = acceso_prision(p, RE.epoca(p), senda, senda.vigente)
                senda.viajeros = viajeros_epocas.Ronda(p, "senderos_" + RE.epoca(p), senda.clave,
                                                       reglas(p).get("viajeros_epocas"), (r for r, _ in paisajes(p)))
                p.app.abrir(senda)

        filas = [Opcion(r[1], lambda r=r, f=f: viajar(r, f), ayuda=r[2]) for r, f in paisajes(p)]
        menu = Menu(p.app, tr("Senderos y climas"), filas,
                    intro=tr("La primera parada de cada ruta tiene agua y pienso. Pulsa Intro al llegar para atender a tu animal."))
        p.app.abrir(menu)

    return [Opcion(tr("Senderos y climas"), abrir, ayuda=ayuda())]
