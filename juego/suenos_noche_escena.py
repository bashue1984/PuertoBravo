"""La pantalla de un sueño que se cuenta (suenos_noche.py): paso a paso, con sus sonidos, su fondo y sus elecciones.

Se abre encima de la partida, que no se toca: aquí solo se lee de ella, y todo suena con el mezclador (app.mez), nunca
con Partida.son, que cambia cosas de la partida. Cada paso de los datos puede llevar:

    texto        lo que se cuenta (con los huecos de suenos_noche.huecos)
    sonido       un sonido al empezar el paso; bucle, el fondo que se queda sonando (otro lo cambia); parar, lo calla
    vol, pausa   el volumen del sonido y unos segundos más antes de seguir, con el sueño soñándose solo
    elegir       [{texto, ir, peso_solo}]: lo que puedes hacer; ir lleva al paso con esa etiqueta
    etiqueta     el nombre de este paso, para ir a él; ir, a qué paso se salta después de este
    corte        aquí el sueño se puede cortar de golpe; giro, aquí puede pasar algo sin lógica
    final        el sueño acaba aquí: suave, corte, muerte, ruido o humedo
    solo_adultos el paso solo se cuenta con el contenido para adultos

Teclas: Intro, Espacio o flecha abajo siguen; con elecciones, flechas arriba y abajo e Intro, o el número; flecha arriba
repite; Escape abre la pausa del sueño (seguir soñando, despertar ahora); F1, las teclas. Con el sueño soñándose solo,
cada paso sigue al rato de decirse, el juego elige por ti y lo dice, y Espacio lo para. Si la narración continua está
apagada, Intro da paso a cada parte sin cambiar las elecciones automáticas; esperar no consume su tiempo límite.
"""
import random

import pygame

from . import suenos_noche as SN
from .i18n import tr
from .menus import Menu, Opcion


class PantallaSueno:
    pausa_mundo = True
    LECTOR_BASE = 1.2
    LECTOR_LETRAS = 13.0

    def __init__(self, app, sis, ficha, ctx, modo="jugar", rng=None):
        self.app, self.sis, self.ficha, self.ctx = app, sis, ficha, ctx
        self.solo = modo == "solo"
        self.rng = rng or random.Random()
        adultos = bool(app.cfg["adultos"])
        self.pasos = [x for x in SN._lista(ficha.get("pasos")) if adultos or not x.get("solo_adultos")]
        self.etiquetas = {x["etiqueta"]: k for k, x in enumerate(self.pasos) if x.get("etiqueta")}
        self.i = 0
        self.opciones = []                 # las elecciones del paso de ahora: [(texto, ir, peso_solo)]
        self.sel = 0
        self.t = 0.0                       # segundos desde que se dijo el paso
        self.espera = 0.0                  # lo que tarda en leerse el paso, más su pausa
        self.total = 0.0
        self.parado = False
        self.empezado = False
        self.acabado = False
        self.bucle = None
        self.giros = 0
        self.texto = ""                    # lo último que se ha contado, para repetirlo

    def seguida(self):
        """El ritmo de lectura no cambia quién elige en el sueño."""
        return self.solo and bool(self.app.cfg["voces_seguidas"])

    # ------------------------------------------------------------------ sonido
    def _sonar(self, nombre, vol=0.8, bucle=False):
        if not nombre or nombre not in self.app.mez.sonidos:
            return None
        return self.app.mez.sonar(nombre, cat="interfaz", vol=vol, bucle=bucle)

    def _poner_bucle(self, nombre, vol=0.35):
        self._callar_bucle()
        self.bucle = self._sonar(nombre, vol=vol, bucle=True)

    def _callar_bucle(self):
        if self.bucle is not None:
            self.bucle.parar()
            self.bucle = None

    # ------------------------------------------------------------------ los pasos
    def al_entrar(self):
        if self.acabado:
            return
        if not self.empezado:
            self.empezado = True
            self._sonar("sueno_entrar", 0.8)
            self._poner_bucle(SN.BUCLE_TONO.get(self.ficha.get("tono"), "amb_sueno"))
            ayuda = tr(" El sueño se cuenta solo: Espacio lo para, Escape lo pone en pausa, donde puedes despertarte, y F1 dice las teclas.") if self.solo else \
                tr(" Intro sigue, Escape para el sueño y F1 dice las teclas.")
            if self.solo and not self.seguida():
                ayuda = tr(" La narración espera a Intro. El sueño sigue eligiendo por ti; Escape abre la pausa y F1 dice las teclas.")
            self._contar(SN.AJ.frase("frases_empieza") + ayuda + " ")
            return
        self._decir(self.texto)

    def _decir(self, texto):
        self.texto = texto
        self.t = 0.0
        self.app.decir(texto, True)

    def _contar(self, antes=""):
        """Dice el paso de ahora, con su sonido y su fondo, y prepara sus elecciones."""
        if self.i >= len(self.pasos):
            self.terminar(self.ficha.get("final") or "suave")
            return
        paso = self.pasos[self.i]
        if paso.get("parar"):
            self._callar_bucle()
        if paso.get("bucle"):
            self._poner_bucle(paso["bucle"], SN._n(paso.get("vol"), 0.35))
        if paso.get("sonido"):
            self._sonar(paso["sonido"], SN._n(paso.get("vol"), 0.8))
        texto = SN.huecos(paso.get("texto"), self.ctx)
        if paso.get("giro") and self.giros < SN.AJ.entero("giros_max"):
            g = self.sis.giro(self.rng)
            if g is not None:
                self.giros += 1
                self._sonar(g.get("sonido") or "sueno_giro", 0.8)
                texto = self.sis.texto_giro(g, self.ctx) + " " + texto
        self.opciones = [(SN.huecos(e.get("texto"), self.ctx), e.get("ir") or "", max(0.0, SN._n(e.get("peso_solo"), 1.0)))
                         for e in SN._lista(paso.get("elegir")) if e.get("texto")]
        self.sel = 0
        if self.opciones:
            nombres = [o[0] for o in self.opciones]
            texto += " " + tr("Puedes: {opciones}.").format(opciones=", ".join(nombres[:-1]) + (tr(" o ") if len(nombres) > 1 else "") + nombres[-1])
            if not self.solo:
                texto += " " + tr("Flechas arriba y abajo para elegir e Intro.")
        self.espera = self.LECTOR_BASE + len(texto) / self.LECTOR_LETRAS + SN._n(paso.get("pausa"), 0.0)
        self._decir((antes + texto).strip())

    def _ir(self, etiqueta):
        if etiqueta and etiqueta in self.etiquetas:
            self.i = self.etiquetas[etiqueta]
        else:
            self.i += 1
        self._contar()

    def siguiente(self):
        """El paso siguiente: acaba si el paso era un final, puede cortarse si es de los que se cortan, salta si dice ir."""
        if self.acabado or self.i >= len(self.pasos):
            return self.terminar(self.ficha.get("final") or "suave")
        paso = self.pasos[self.i]
        if paso.get("final"):
            return self.terminar(paso["final"])
        if paso.get("corte") and self.rng.uniform(0, 100) < self.sis.corte_pct():
            return self.terminar("corte")
        self._ir(paso.get("ir") or "")

    def elegir(self, k):
        if not (0 <= k < len(self.opciones)):
            return
        texto, ir, _ = self.opciones[k]
        self.app.son("menu_ok")
        self.app.decir(texto + ".", True)
        self.opciones = []
        self._ir(ir)

    def elegir_solo(self):
        """Con el sueño soñándose solo: elige el juego, según el peso de cada cosa, y lo dice."""
        pesos = [o[2] for o in self.opciones]
        if not any(pesos):
            pesos = [1.0] * len(self.opciones)
        k = SN._elegir_peso(list(range(len(self.opciones))), lambda x: pesos[x], self.rng)
        texto, ir, _ = self.opciones[k]
        self.opciones = []
        self._ir(ir)
        self.texto = tr("En el sueño, eliges: {texto}.").format(texto=texto) + " " + self.texto
        self.app.decir(self.texto, True)

    def terminar(self, pedido="suave"):
        if self.acabado:
            return
        self.acabado = True
        final = self.sis.final_de(pedido, self.rng)
        if final == "ruido":
            self.ctx["_ruido"] = self.sis.ruido(self.ctx.get("donde") or "casa", self.rng)
        self._callar_bucle()
        self.app.cerrar(self)
        self.sis.contar_despertar(self.ficha, final, self.ctx)

    # ------------------------------------------------------------------ teclas
    def ayuda(self):
        if self.solo and not self.seguida():
            return tr("Estás soñando. Intro muestra la siguiente parte; en las elecciones, el sueño decide por ti. R o punto repiten el texto. Escape abre la pausa. Nada de lo soñado cambia tu partida.")
        if self.opciones:
            t = tr("Estás soñando. Flechas arriba y abajo recorren lo que puedes hacer, Intro lo elige; también el número de cada cosa. ")
        else:
            t = tr("Estás soñando. Intro, Espacio o flecha abajo siguen; flecha arriba repite. ")
        t += tr("Escape abre la pausa del sueño, para seguir soñando o despertar ahora. Nada de lo que pase en el sueño cuenta en tu partida.")
        if self.solo:
            t += " " + tr("El sueño se sueña solo: Espacio lo para o lo sigue.")
        return t

    def pausa(self):
        app = self.app
        self.parado = True

        def seguir():
            app.cerrar(m)

        def despertar():
            app.cerrar(m)
            self.terminar("suave")
        m = Menu(app, tr("El sueño, en pausa"), [
            Opcion(tr("Seguir soñando"), seguir, ayuda=tr("Vuelves al sueño donde estabas.")),
            Opcion(tr("Despertar ahora"), despertar, ayuda=tr("Te despiertas con calma. Nada de lo soñado cuenta en tu partida.")),
            Opcion(tr("Ayuda"), lambda: app.decir(self.ayuda(), True), ayuda=tr("Las teclas del sueño."))],
            al_cerrar=self._al_volver)
        app.abrir(m)

    def _al_volver(self):
        self.parado = False

    def tecla(self, ev):
        k = ev.key
        if self.acabado:
            return
        if k == pygame.K_ESCAPE:
            self.app.son("menu_atras")
            self.pausa()
        elif k == pygame.K_F1:
            self.app.decir(self.ayuda(), True, guardar=False)
        elif k in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            self.app.voz.repasar(-1 if k == pygame.K_PAGEUP else 1)
        elif self.opciones:
            n = len(self.opciones)
            if k in (pygame.K_DOWN, pygame.K_UP):
                self.sel = (self.sel + (1 if k == pygame.K_DOWN else -1)) % n
                self.app.son("menu_mover")
                self.app.decir(tr("{texto}. {i} de {n}").format(texto=self.opciones[self.sel][0], i=self.sel + 1, n=n), True, guardar=False)
            elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if self.solo and not self.seguida():
                    self.elegir_solo()
                else:
                    self.elegir(self.sel)
            elif pygame.K_1 <= k <= pygame.K_9 and k - pygame.K_1 < n:
                self.elegir(k - pygame.K_1)
            elif k == pygame.K_SPACE and self.seguida():
                self._parar()
            elif k in (pygame.K_r, pygame.K_PERIOD):
                self._decir(self.texto)
        elif k == pygame.K_SPACE and self.seguida():
            self._parar()
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_DOWN, pygame.K_RIGHT):
            self.siguiente()
        elif k in (pygame.K_UP, pygame.K_r, pygame.K_PERIOD):
            self._decir(self.texto)

    def _parar(self):
        self.parado = not self.parado
        self.app.son("menu_atras" if self.parado else "menu_ok")
        if self.parado:
            self.app.decir(tr("Sueño parado. Espacio sigue."), True, guardar=False)
        else:
            self.t = self.espera

    def actualizar(self, dt):
        if self.acabado or self.parado or not self.app.pila or self.app.pila[-1] is not self:
            return
        if not self.seguida():
            return
        self.total += dt
        if self.total > SN.AJ("max_segundos_escena"):
            self.terminar("corte")
            return
        if not self.solo:
            return
        self.t += dt
        if self.opciones:
            if self.t >= self.espera + SN.AJ("pausa_eleccion"):
                self.elegir_solo()
        elif self.t >= self.espera:
            self.siguiente()

    def cerrado(self):
        self._callar_bucle()
