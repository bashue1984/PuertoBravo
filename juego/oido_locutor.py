"""El programa del locutor de radio, en directo y por tramos:

- Una canción que se acaba: Espacio abre el micrófono justo al terminar. Antes, la pisas; después, hay silencio en antena.
  Los últimos segundos los marca una cuenta atrás de pitidos (y de palabras).
- El nivel de la voz: arriba y abajo hasta que suene igual que la música, e Intro.
- Un oyente en directo: va hablando por trozos y, si se tuerce, hay que cortarle con Espacio antes de que lo diga. Cortar a
  quien no decía nada malo también se paga.
- Un oyente que pregunta: se elige qué contestarle."""
import pygame

from . import oido_datos as D
from .faenas import ABA, ARR, INTRO
from .i18n import tr
from .oido_base import AJ, TurnoOido

NIVELES, JUSTO = 9, 5


class TurnoLocutor(TurnoOido):
    def cuantos(self):
        return D.segun(self.p, "tramos", self.dif)

    def empezar(self):
        """El guion de hoy: se alternan las clases de tramo, sin repetir ninguno mientras queden."""
        clases = {}
        for x in D.tabla("tramos_radio"):
            clases.setdefault(x.get("clase", "oyente"), []).append(x)
        for lista in clases.values():
            self.rng.shuffle(lista)
        orden = [c for c in ("cancion", "nivel", "directo", "oyente") if clases.get(c)]
        self.guion = []
        while len(self.guion) < self.total and any(clases.values()):
            for c in orden:
                if clases[c] and len(self.guion) < self.total:
                    self.guion.append(clases[c].pop())
        self.total = len(self.guion)
        self.son("emisora_sintonia", vol=0.5)
        super().empezar()

    def nuevo(self):
        self.x = self.guion[len(self.notas)]
        self.clase = self.x.get("clase", "oyente")
        self.tt = 0.0
        self.pitos = 0
        getattr(self, "_" + self.clase)()

    # ------------------------------------------------------------------ cada clase de tramo
    def _cancion(self):
        self.dura = AJ("cancion_segundos") + self.rng.uniform(-2.0, 3.0)
        self.decir(tr("Suena {cancion}. Abre el micrófono con Espacio cuando acabe.").format(cancion=self.x.get("nombre", "")))
        self.bucle("cancion", str(self.x.get("sonido") or "karaoke_base_1"), vol=0.5)

    def _nivel(self):
        self.nivel = self.rng.choice([n for n in range(1, NIVELES + 1) if n != JUSTO])
        self.decir(tr("Prueba de voz. Arriba y abajo hasta que tu voz suene igual que la música, e Intro."))
        self.probar(False)

    def _directo(self):
        self.trozos = [str(t) for t in self.x.get("trozos") or []]
        self.corta = int(D.num(self.x, "corta_en", -1))
        self.n = 0
        self.tt = 0.0
        self.son("tertulia_llamada", vol=0.5)
        self.decir(tr("{nombre}, en directo. Espacio le corta.").format(nombre=self.x.get("nombre", "")))
        self._trozo()

    def _oyente(self):
        self.son("tertulia_llamada", vol=0.5)
        ops = [o for o in self.x.get("opciones") or [] if isinstance(o, dict)]
        self.rng.shuffle(ops)
        self.elegir(tr("{nombre}: {dice}").format(nombre=self.x.get("nombre", ""), dice=self.x.get("dice", "")),
                    [(str(o.get("texto", "")), (lambda o=o: self.cerrar_trabajo(str(o.get("dice", "")), D.num(o, "nota", 50))), None) for o in ops], escapable=False)

    # ------------------------------------------------------------------ lo que va pasando
    def suena(self, dt):
        self.tt += dt
        if self.clase == "cancion":
            return self._suena_cancion()
        if self.clase == "directo" and self.tt >= AJ("fragmento_segundos") * self.mas_tiempo() * (1.5 if D.sin_prisa(self.p) else 1.0):
            self.tt = 0.0
            self.n += 1
            self._trozo()

    def _suena_cancion(self):
        queda = self.dura - self.tt
        cuenta = {"facil": 5, "dificil": 1}.get(self.dif, 3)
        if 0 < queda <= cuenta - self.pitos:
            self.pitos += 1
            self.son("menu_ajuste", vol=0.5, tono=1.0 + 0.15 * self.pitos)
            self.app.decir(str(cuenta - self.pitos + 1), True, guardar=False)
        if queda <= 0:
            self.parar("cancion")
        if -queda >= AJ("silencio_max") and not D.sin_prisa(self.p):
            self.cerrar_trabajo(AJ.frase("frases_silencio", rng=self.rng), 0)

    def _trozo(self):
        if self.n >= len(self.trozos):
            return self.cerrar_trabajo(AJ.frase("frases_escuchas", rng=self.rng))
        self.decir(self.trozos[self.n])
        if 0 <= self.corta <= self.n:
            self.graves += 1
            self.cerrar_trabajo(AJ.frase("frases_no_cortas", rng=self.rng), 0)

    # ------------------------------------------------------------------ las teclas
    def tecla_oficio(self, k):
        if k == pygame.K_SPACE and self.clase == "cancion":
            return self.entrar()
        if k == pygame.K_SPACE and self.clase == "directo":
            self.son("radio_cambio", vol=0.5)
            if self.corta >= 0 and self.n >= self.corta - 1:
                return self.cerrar_trabajo(AJ.frase("frases_cortas_bien", rng=self.rng))
            return self.cerrar_trabajo(AJ.frase("frases_cortas_mal", rng=self.rng), 25)
        if self.clase == "nivel":
            if k in (ARR, ABA):
                nuevo = self.nivel + (1 if k == ARR else -1)
                if not 1 <= nuevo <= NIVELES:
                    return self.son("menu_borde")
                self.nivel = nuevo
                return self.probar()
            if k in INTRO:
                return self.fijar_nivel()

    def entrar(self):
        self.parar("cancion")
        self.son("luz_roja", vol=0.6)
        fallo = self.tt - self.dura
        margen = self.mas_tiempo()
        if abs(fallo) <= AJ("entrada_bien") * margen:
            return self.cerrar_trabajo(AJ.frase("frases_entrada_bien", rng=self.rng) + " " + str(self.x.get("dice", "")))
        if abs(fallo) <= AJ("entrada_regular") * margen or (fallo > 0 and D.sin_prisa(self.p)):
            return self.cerrar_trabajo(AJ.frase("frases_entrada_regular", rng=self.rng), 65)
        self.cerrar_trabajo(AJ.frase("frases_pisas" if fallo < 0 else "frases_silencio", rng=self.rng), 15)

    def probar(self, hablar=True):
        """Suena la música y, encima, tu voz al nivel que llevas: cuando van iguales, es ese."""
        self.son("punteria_tono", vol=JUSTO / 10.0, pan=-0.5)
        self.son("punteria_tono", vol=self.nivel / 10.0, pan=0.5, tono=1.26)
        if self.nivel >= JUSTO + 3:
            self.son("radio_cambio", vol=0.25, pan=0.5)
        if hablar or D.siempre_palabras(self.p):
            self.decir(tr("{n}.").format(n=self.nivel) + (" " + self.palabras() if D.siempre_palabras(self.p) else ""), hablar)

    def fijar_nivel(self):
        d = self.nivel - JUSTO
        if d == 0:
            return self.cerrar_trabajo(AJ.frase("frases_nivel_bien", rng=self.rng))
        self.cerrar_trabajo(AJ.frase("frases_nivel_alto" if d > 0 else "frases_nivel_bajo", rng=self.rng), 65 if abs(d) == 1 else 25)

    def palabras(self):
        if self.clase == "nivel":
            d = self.nivel - JUSTO
            return tr("Tu voz y la música suenan igual.") if d == 0 else tr("Tu voz suena más baja que la música.") if d < 0 else tr("Tu voz suena más alta que la música.")
        if self.clase == "cancion":
            queda = self.dura - self.tt
            return tr("A la canción le quedan {s} segundos.").format(s=int(queda) + 1) if queda > 0 else tr("La canción ha acabado. Abre el micrófono.")
        return self.ultimo

    def resto_txt(self):
        return tr("Tramo {n} de {total} del programa.").format(n=min(self.total, len(self.notas) + 1), total=self.total)

    def estado_txt(self):
        return self.resto_txt() + " " + {"cancion": tr("Suena una canción: Espacio cuando acabe."), "nivel": tr("Ajustas tu voz: arriba, abajo e Intro."),
                                         "directo": tr("Un oyente en directo: Espacio le corta.")}.get(self.clase, "")

    def ayuda_txt(self):
        return (tr("Espacio abre el micrófono al acabar la canción, o corta a un oyente antes de que diga una barbaridad. Arriba y abajo, el nivel de tu voz, e Intro lo fija.") + " "
                + super().ayuda_txt())
