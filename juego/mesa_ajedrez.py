"""La pantalla del ajedrez (1.8.3): el tablero se recorre de oído, casilla a casilla, con las flechas.

Cada casilla se dice con su nombre y lo que hay («e4, peón blanco»), y suena más aguda cuanto más arriba y desde su lado
(izquierda o derecha). Intro sobre una pieza tuya la coge y dice adónde puede ir; Intro sobre una de esas casillas la
mueve; Escape la suelta, o, sin pieza cogida, pulsado dos veces, te rindes. El Tabulador dice el material y de quién es
el turno, la N la última jugada y si hay jaque, la D tus piezas y las suyas, y F1 las teclas. Son las mismas que las de
los demás juegos del tiempo libre, así que con el mando ya tienen su botón (mando.PANTALLA). Las reglas y la inteligencia
están en ajedrez.py; los niveles y el tiempo que piensa el rival, en data/datos/ocio_mesa.json (ocio_mesa).
"""
from .i18n import tr
import random

import pygame

from . import ajedrez as A
from .ocio_mesa import AJ, comenta, nivel_de, terminar

INTRO = (pygame.K_RETURN, pygame.K_KP_ENTER)


class PantallaAjedrez:
    pausa_mundo = True

    def __init__(self, p, ctx, rng=None):
        self.p = p
        self.app = p.app
        self.ctx = ctx
        self.rng = rng or random.Random()
        self.rival = ctx.get("rival") or {"nombre": tr("tu rival"), "nivel": "normal"}
        color = ctx.get("color", "azar")
        self.yo = color if color in ("w", "b") else self.rng.choice("wb")
        self.el = "b" if self.yo == "w" else "w"
        self.partida = A.Ajedrez(ctx.get("fen"))
        self.cursor = 12 if self.yo == "w" else 52                # e2 o e7: delante del rey
        self.cogida = None
        self.destinos = []
        self.ultima = ""
        self.t_rival = None
        self.acabado = False
        self.entrado = False
        self.rendirse_hasta = 0.0
        self.reloj = 0.0
        nivel = nivel_de(p, self.rival)
        self.prof = max(1, AJ.entero(f"ajedrez_prof_{nivel}"))
        self.error = AJ(f"ajedrez_error_{nivel}")
        if self.partida.turno == self.el:
            self.t_rival = AJ("ajedrez_pausa") + 0.6

    # ------------------------------------------------------------------ utilidades
    def decir(self, t, interrumpir=True):
        self.app.decir(t, interrumpir)

    def son(self, nombre, **kw):
        return self.app.son(nombre, **kw)

    def casilla_txt(self, s):
        pz = self.partida.tablero[s]
        nombre = A.casilla_txt(s)
        if not pz:
            return tr("{c}, vacía").format(c=nombre)
        de = tr("tuyo") if A.color_de(pz) == self.yo else tr("suyo")
        if pz.lower() in "qr":
            de = tr("tuya") if A.color_de(pz) == self.yo else tr("suya")
        color = tr("blanco") if pz.isupper() else tr("negro")
        if pz.lower() in "qr":
            color = tr("blanca") if pz.isupper() else tr("negra")
        return tr("{c}, {p} {col}, {de}").format(c=nombre, p=A.pieza_txt(pz), col=color, de=de)

    def _ping(self, s):
        f, r = s % 8, s // 8
        if self.yo == "b":
            f, r = 7 - f, 7 - r
        self.son("menu_mover", pan=(f - 3.5) / 4.0, tono=0.75 + r * 0.08, vol=0.6)

    # ------------------------------------------------------------------ bucle
    def al_entrar(self):
        if self.entrado:
            if not self.acabado:
                self.decir(self.situacion())
            return
        self.entrado = True
        self.son("mesa_barajar", vol=0.3)
        quien = self.rival["nombre"]
        t = tr("Ajedrez contra {r}. Juegas con {c}.").format(r=quien, c=A.color_txt(self.yo)) + " "
        t += tr("Las flechas recorren el tablero, Intro coge una pieza tuya y la mueve, F1 dice las teclas.") + " "
        t += tr("Empiezas tú. Estás en {c}.").format(c=self.casilla_txt(self.cursor)) if self.partida.turno == self.yo else tr("Empieza {r}, con las blancas.").format(r=quien)
        self.decir(t)

    def actualizar(self, dt):
        self.reloj += dt
        if self.acabado or self.t_rival is None:
            return
        self.t_rival -= dt
        if self.t_rival <= 0:
            self.t_rival = None
            self.juega_rival()

    def cerrado(self):
        pass

    # ------------------------------------------------------------------ el rival
    def juega_rival(self):
        if self.acabado or self.partida.turno != self.el:
            return
        m = self.partida.mejor(self.prof, AJ("ajedrez_segundos"), self.error, self.rng)
        if m is None:
            self.fin_si_toca()
            return
        captura = bool(self.partida.tablero[m[1]]) or (self.partida.tablero[m[0]].lower() == "p" and m[1] == self.partida.al_paso)
        txt = self.partida.mover(m)
        self.ultima = tr("{r}: {j}").format(r=self.rival["nombre"], j=txt)
        self.son("ajedrez_captura" if captura else "ajedrez_mueve", vol=0.8, pan=0.3)
        partes = [self.ultima + "."]
        if self.partida.en_jaque():
            self.son("ajedrez_jaque", vol=0.8)
        if captura or self.partida.en_jaque():
            c = comenta(self.p, self.rival, "frases_buena")
            if c:
                partes.append(c)
        if not self.fin_si_toca(partes):
            partes.append(tr("Te toca."))
            self.decir(" ".join(partes))

    def fin_si_toca(self, partes=None):
        """Si la partida se ha acabado, lo dice y cierra. Devuelve True si se ha acabado."""
        e = self.partida.estado()
        if e == "jugando":
            return False
        partes = list(partes or [])
        if e == "mate":
            gana_yo = self.partida.turno == self.el
            partes.append(tr("Jaque mate: ganas la partida.") if gana_yo else tr("Jaque mate: gana {r}.").format(r=self.rival["nombre"]))
            self.acabar("gana" if gana_yo else "pierde", partes)
        else:
            motivo = {"ahogado": tr("el rey está ahogado: no puede mover y no está en jaque"), "material": tr("no queda material para dar mate"),
                      "cincuenta": tr("cincuenta jugadas sin mover un peón ni comer"), "repeticion": tr("la misma posición tres veces")}[e]
            partes.append(tr("Tablas: {m}.").format(m=motivo))
            self.acabar("empate", partes)
        return True

    def acabar(self, resultado, partes):
        if self.acabado:
            return
        self.acabado = True
        self.app.cerrar(self)
        terminar(self.p, self.ctx, resultado, " ".join(partes))

    # ------------------------------------------------------------------ teclas
    def tecla(self, ev):
        k = ev.key
        if self.acabado:
            return
        if k == pygame.K_F1:
            self.decir(self.ayuda())
        elif k == pygame.K_TAB:
            self.decir(self.marcador())
        elif k == pygame.K_n:
            self.decir(self.situacion())
        elif k == pygame.K_d:
            self.decir(tr("Tus piezas: {a}. Las suyas: {b}.").format(a=self.partida.piezas_txt(self.yo), b=self.partida.piezas_txt(self.el)))
        elif k == pygame.K_ESCAPE:
            if self.cogida is not None:
                self.cogida = None
                self.destinos = []
                self.son("menu_atras", vol=0.6)
                self.decir(tr("Sueltas la pieza."))
            elif self.reloj < self.rendirse_hasta:
                self.acabar("abandona", [tr("Te rindes.")])
            else:
                self.rendirse_hasta = self.reloj + 3.0
                self.son("menu_borde")
                self.decir(tr("Pulsa Escape otra vez para rendirte."))
        elif k in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
            self.mover_cursor(k)
        elif k in INTRO:
            self.intro()

    def mover_cursor(self, k):
        f, r = self.cursor % 8, self.cursor // 8
        df, dr = {pygame.K_UP: (0, 1), pygame.K_DOWN: (0, -1), pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0)}[k]
        if self.yo == "b":                                        # con las negras, el tablero se ve desde su lado
            df, dr = -df, -dr
        nf, nr = f + df, r + dr
        if not (0 <= nf < 8 and 0 <= nr < 8):
            self.son("menu_borde")
            return
        self.cursor = nr * 8 + nf
        self._ping(self.cursor)
        t = self.casilla_txt(self.cursor)
        if self.cogida is not None and any(m[1] == self.cursor for m in self.destinos):
            t += ". " + tr("Puedes mover aquí")
        self.decir(t)

    def intro(self):
        if self.partida.turno != self.yo:
            self.son("error")
            self.decir(tr("Espera: piensa {r}.").format(r=self.rival["nombre"]))
            return
        s = self.cursor
        pz = self.partida.tablero[s]
        if self.cogida is not None:
            if s == self.cogida:
                self.cogida = None
                self.destinos = []
                self.decir(tr("Sueltas la pieza."))
                return
            movs = [m for m in self.destinos if m[1] == s]
            if movs:
                if len(movs) > 1:                                  # promoción: elegir pieza
                    self.elegir_promocion(movs)
                    return
                self.hacer(movs[0])
                return
            if pz and A.color_de(pz) == self.yo:
                self.coger(s)
                return
            self.son("error")
            self.decir(tr("Esa pieza no puede ir a {c}. Movimiento ilegal.").format(c=A.casilla_txt(s)))
            return
        if not pz or A.color_de(pz) != self.yo:
            self.son("error")
            self.decir(tr("En {c} no hay ninguna pieza tuya.").format(c=A.casilla_txt(s)))
            return
        self.coger(s)

    def coger(self, s):
        movs = self.partida.legales_desde(s)
        pz = self.partida.tablero[s]
        if not movs:
            self.son("error")
            self.decir(tr("El {p} de {c} no puede moverse.").format(p=A.pieza_txt(pz), c=A.casilla_txt(s)) +
                       (" " + tr("Estás en jaque: tienes que salir de él.") if self.partida.en_jaque() else ""))
            return
        self.cogida = s
        self.destinos = movs
        destinos = sorted({A.casilla_txt(m[1]) for m in movs})
        self.son("menu_ok", vol=0.6)
        self.decir(tr("Coges el {p} de {c}. Puede ir a: {d}.").format(p=A.pieza_txt(pz), c=A.casilla_txt(s), d=", ".join(destinos)))

    def elegir_promocion(self, movs):
        from .menus import Menu, Opcion
        app = self.app

        def elegir(m):
            def f():
                app.cerrar(menu)
                self.hacer(m)
            return f
        orden = {"q": 0, "r": 1, "b": 2, "n": 3}
        menu = Menu(app, tr("Tu peón corona. ¿En qué pieza?"), [Opcion(A.NOMBRE[m[2]], elegir(m), ayuda=tr("La dama es casi siempre la mejor.")) for m in sorted(movs, key=lambda m: orden[m[2]])])
        app.abrir(menu)

    def hacer(self, m):
        captura = bool(self.partida.tablero[m[1]]) or (self.partida.tablero[m[0]].lower() == "p" and m[1] == self.partida.al_paso)
        txt = self.partida.mover(m)
        if txt is None:
            self.son("error")
            self.decir(tr("Movimiento ilegal."))
            return
        self.cogida = None
        self.destinos = []
        self.ultima = tr("Tú: {j}").format(j=txt)
        self.son("ajedrez_captura" if captura else "ajedrez_mueve", vol=0.8, pan=-0.3)
        partes = [txt.capitalize() + "."]
        if self.partida.en_jaque():
            self.son("ajedrez_jaque", vol=0.7)
        if captura:
            c = comenta(self.p, self.rival, "frases_mala")
            if c:
                partes.append(c)
        if self.fin_si_toca(partes):
            return
        partes.append(tr("Piensa {r}.").format(r=self.rival["nombre"]))
        self.decir(" ".join(partes))
        self.t_rival = AJ("ajedrez_pausa")

    # ------------------------------------------------------------------ textos
    def marcador(self):
        mio, suyo = self.partida.material(self.yo), self.partida.material(self.el)
        t = tr("Material: tú, {a}; {r}, {b}.").format(a=mio, r=self.rival["nombre"], b=suyo)
        perdidas = self.partida.capturadas[self.yo]
        ganadas = self.partida.capturadas[self.el]
        if ganadas:
            t += " " + tr("Le has comido: {v}.").format(v=", ".join(A.NOMBRE[x] for x in ganadas))
        if perdidas:
            t += " " + tr("Te ha comido: {v}.").format(v=", ".join(A.NOMBRE[x] for x in perdidas))
        t += " " + tr("Jugada {n}.").format(n=self.partida.jugada) + " " + (tr("Te toca.") if self.partida.turno == self.yo else tr("Le toca a {r}.").format(r=self.rival["nombre"]))
        return t

    def situacion(self):
        partes = []
        if self.ultima:
            partes.append(tr("Última jugada: {j}.").format(j=self.ultima))
        if self.partida.en_jaque():
            partes.append(tr("Estás en jaque.") if self.partida.turno == self.yo else tr("Su rey está en jaque."))
        if self.cogida is not None:
            partes.append(tr("Tienes cogido el {p} de {c}.").format(p=A.pieza_txt(self.partida.tablero[self.cogida]), c=A.casilla_txt(self.cogida)))
        partes.append(tr("Estás en {c}.").format(c=self.casilla_txt(self.cursor)))
        partes.append(tr("Te toca.") if self.partida.turno == self.yo else tr("Le toca a {r}.").format(r=self.rival["nombre"]))
        return " ".join(partes)

    def ayuda(self):
        from . import ayuda as AY
        lineas = AY.TECLAS_OCIO.get("ajedrez", [])
        t = ". ".join(f"{tecla}: {que}" for tecla, que in lineas) + "."
        mando = getattr(self.app, "mando", None)
        if mando is not None and mando.habla_botones():
            t += " " + tr("Con el mando: la cruceta son las flechas; {a}, Intro; {b}, Escape; {x}, el Tabulador; {y}, la N; {rb}, la D; y {back}, esta ayuda.").format(
                a=mando.boton_pantalla(pygame.K_RETURN, "Intro"), b=mando.boton_pantalla(pygame.K_ESCAPE, "Escape"), x=mando.boton_pantalla(pygame.K_TAB, "Tabulador"),
                y=mando.boton_pantalla(pygame.K_n, "N"), rb=mando.boton_pantalla(pygame.K_d, "D"), back=mando.boton_pantalla(pygame.K_F1, "F1"))
        return t
