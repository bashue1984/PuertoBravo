"""Lo común a los turnos que se trabajan de oído: una lista de trabajos seguidos, la nota de cada uno, el reloj, los
accidentes y los errores graves. Cada oficio es una clase de las suyas (oido_electricista.py, oido_cerrajero.py,
oido_veterinario.py, oido_centralita.py y oido_locutor.py) y quien cobra y apunta la jornada es oficios_oido.py.

Las teclas son las de cualquier faena (faenas.py), y además la H, que dice con palabras lo que suena: así nada depende solo
de un sonido. Con la opción «Decir con palabras lo que suena» en siempre, no hace falta pulsarla ni resta nota."""
import pygame

from . import oido_datos as D
from .faenas import Faena
from .i18n import tr
from .menus import Menu, Opcion

AJ = D.AJ


class TurnoOido(Faena):
    con_descanso = False
    reloj_clave = ""                                         # el número de los datos con los segundos de cada trabajo

    def __init__(self, p, o, al_acabar=None, semilla=None, casos=None, dif=None):
        super().__init__(p, semilla)
        self.o = o
        self.dif = dif or D.dificultad(p)
        self.al_acabar = al_acabar
        self.total = casos or self.cuantos()
        self.notas = []
        self.nota = 100.0
        self.accidentes = 0
        self.graves = 0
        self.gastos = 0
        self.resta = None                                    # los segundos que quedan, o None si no hay reloj
        self.avisado = False
        self.titulo = str(o.get("titulo") or o.get("nombre", ""))

    def cuantos(self):
        return D.segun(self.p, "casos", self.dif)

    # ------------------------------------------------------------------ los trabajos, uno detrás de otro
    def empezar(self):
        self.decir(AJ.frase("frases_" + self.o["id"], rng=self.rng) + " " + tr("F1 dice las teclas."))
        self.siguiente()

    def siguiente(self):
        if self.hecho:
            return
        if len(self.notas) >= self.total:
            return self.terminar("fin")
        self._callar()
        self.nota = 100.0
        self.avisado = False
        if self.notas:
            self.decir(AJ.frase("frases_otro_caso", rng=self.rng))
        self.nuevo()
        self.resta = None
        if self.reloj_clave and not D.sin_prisa(self.p):
            self.resta = AJ(self.reloj_clave) * D.factor_reloj(self.p, self.dif) * self.mas_tiempo()

    def nuevo(self):
        """Prepara el trabajo que toca y lo cuenta."""

    def quita(self, clave):
        self.nota = max(0.0, self.nota - AJ(clave))

    def cerrar_trabajo(self, texto="", nota=None):
        """Acaba el trabajo de ahora con su nota y pasa al siguiente."""
        self.notas.append(max(0.0, min(100.0, self.nota if nota is None else nota)))
        self.son("menu_ok" if self.notas[-1] >= AJ("bien_desde") else "error", vol=0.5)
        self.decir(texto)
        self.siguiente()

    def paso(self, dt):
        if self.resta is not None:
            self.resta -= dt
            if self.resta <= 0:
                return self.se_acaba()
            if self.resta <= AJ("aviso_reloj") and not self.avisado:
                self.avisado = True
                self.decir(AJ.frase("frases_reloj", rng=self.rng))
        self.suena(dt)

    def suena(self, dt):
        """Lo que va sonando mientras se trabaja."""

    def se_acaba(self):
        self.cerrar_trabajo(AJ.frase("frases_tarde", rng=self.rng), min(self.nota, AJ("nota_tarde")))

    # ------------------------------------------------------------------ las palabras de lo que suena
    def tecla_propia(self, k):
        if k == pygame.K_h:
            if not D.siempre_palabras(self.p):
                self.quita("nota_palabras")
            return self.decir(self.palabras(), True)
        self.tecla_oficio(k)

    def tecla_oficio(self, k):
        pass

    def palabras(self):
        return self.estado_txt()

    def dice_sonido(self, texto):
        """Lo que suena, con palabras, si así está elegido en Opciones (o siempre, si aquí no hay nada que adivinar)."""
        if D.siempre_palabras(self.p):
            self.decir(texto)

    # ------------------------------------------------------------------ lo que sale mal
    def accidente(self, clave_salud, clave_frase, sonido):
        """Te haces daño: se dice siempre; la salud y la baja, según las consecuencias elegidas."""
        self.accidentes += 1
        self.son(sonido, vol=0.7)
        j = self.p.j
        j.salud = max(1.0, float(j.salud) - AJ(clave_salud) * D.consecuencias(self.p))
        self.decir(AJ.frase(clave_frase, rng=self.rng), True)

    # ------------------------------------------------------------------ elegir de una lista
    def elegir(self, titulo, opciones, escapable=True):
        """Abre una lista encima: opciones es [(texto, función, ayuda)]. El reloj espera mientras está abierta."""
        app = self.app

        def una(f):
            def hacer():
                app.cerrar(m)
                f()
            return hacer
        m = Menu(app, titulo, [Opcion(t, una(f), ayuda=a, callado=True) for t, f, a in opciones], escapable=escapable)
        app.abrir(m)
        return m

    def resto_txt(self):
        t = tr("Trabajo {n} de {total}.").format(n=min(self.total, len(self.notas) + 1), total=self.total)
        return t + (" " + tr("Te quedan {s} segundos.").format(s=int(self.resta)) if self.resta is not None else "")

    def media(self):
        return sum(self.notas) / len(self.notas) if self.notas else 0.0

    def bien(self):
        return sum(n >= AJ("bien_desde") for n in self.notas)

    def ayuda_txt(self):
        return tr("H dice con palabras lo que suena. Tabulador, cómo vas. N repite lo último. Escape, el menú para seguir o dejarlo.")

    def fin(self, motivo):
        if self.al_acabar is not None:
            self.al_acabar(self, motivo)
