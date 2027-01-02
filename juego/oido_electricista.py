"""El turno de electricista: un cuadro con varios circuitos que zumban, de izquierda a derecha. El que está mal suena distinto:
chisporrotea, late, se queja más agudo o calla. Hay que cortar la corriente antes de meter la mano, arreglarlo y volver a dar
la luz. Con la corriente cortada nada suena: hay que acordarse de cuál era."""
import pygame

from . import oido_datos as D
from .faenas import ARR, DER, INTRO, IZQ
from .i18n import tr
from .oido_base import AJ, TurnoOido

SANO = {"sonido": "circuito_zumbido", "tono": 1.0, "ritmo": "seguido"}


class TurnoElectricista(TurnoOido):
    reloj_clave = "reloj_electricista"

    def nuevo(self):
        n = D.segun(self.p, "circuitos", self.dif)
        nombres = [str(x) for x in self.o.get("circuitos") or []] or [tr("circuito")]
        self.nombres = self.rng.sample(nombres, min(n, len(nombres)))
        n = len(self.nombres)
        tipos = D.tabla("averias_electricas")
        malos = self.rng.sample(range(n), min(D.segun(self.p, "averias", self.dif), n, max(1, n - 1)))
        self.averias = {i: self.rng.choice(tipos) for i in malos}
        self.i = 0
        self.luz = True
        self.avisado_luz = False
        self.t_golpe = 0.0
        sitio = self.rng.choice([str(x) for x in self.o.get("sitios") or []] or [tr("una casa")])
        self.decir(tr("Avería en {sitio}. El cuadro tiene {n} circuitos y suenan mal {m}.").format(sitio=sitio, n=n, m=len(malos)))
        self.escuchar()

    # ------------------------------------------------------------------ oír
    def _pan(self):
        n = len(self.nombres)
        return 0.0 if n < 2 else -0.85 + 1.7 * self.i / (n - 1)

    def escuchar(self):
        self.parar("circuito")
        self.t_golpe = 0.0
        nombre = tr("{n}, {circuito}.").format(n=self.i + 1, circuito=self.nombres[self.i])
        if not self.luz:
            return self.decir(nombre + " " + tr("Sin corriente."), True)
        self.decir(nombre + (" " + self.palabras() if D.siempre_palabras(self.p) else ""), True)
        av = self.averias.get(self.i, SANO)
        if av.get("ritmo", "seguido") == "seguido" and av.get("sonido"):
            self.bucle("circuito", str(av["sonido"]), vol=0.5, pan=self._pan(), tono=D.num(av, "tono", 1.0))

    def suena(self, dt):
        av = self.averias.get(self.i, SANO) if self.luz else SANO
        if av.get("ritmo") not in ("irregular", "a_golpes") or not av.get("sonido"):
            return
        self.t_golpe -= dt
        if self.t_golpe <= 0:
            self.t_golpe = self.rng.uniform(0.3, 1.6) if av["ritmo"] == "irregular" else 0.7
            self.son(str(av["sonido"]), vol=0.6, pan=self._pan(), tono=D.num(av, "tono", 1.0))

    def palabras(self):
        if not self.luz:
            return tr("No hay corriente: no suena nada.")
        av = self.averias.get(self.i)
        return str(av.get("dice", "")) if av else tr("Zumba parejo, como debe.")

    # ------------------------------------------------------------------ trabajar
    def tecla_oficio(self, k):
        if k in (IZQ, DER):
            nuevo = self.i + (1 if k == DER else -1)
            if not 0 <= nuevo < len(self.nombres):
                return self.son("menu_borde")
            self.i = nuevo
            return self.escuchar()
        if k == ARR:
            return self.escuchar()
        if k == pygame.K_SPACE:
            return self.corriente()
        if k in INTRO:
            return self.tocar()

    def corriente(self):
        self.parar("circuito")
        self.son("interruptor_cuadro", vol=0.8)
        self.luz = not self.luz
        if not self.luz:
            return self.decir(tr("Corriente cortada. Ya puedes tocar."), True)
        if self.averias:
            self.decir(AJ.frase("frases_luz_mal", rng=self.rng), True)
            return self.escuchar_luego()
        self.cerrar_trabajo(AJ.frase("frases_luz_bien", rng=self.rng))

    def escuchar_luego(self):
        """Vuelve a sonar el circuito en el que estás, sin tapar lo que se acaba de decir."""
        av = self.averias.get(self.i, SANO)
        if av.get("ritmo", "seguido") == "seguido" and av.get("sonido"):
            self.bucle("circuito", str(av["sonido"]), vol=0.5, pan=self._pan(), tono=D.num(av, "tono", 1.0))

    def tocar(self):
        if self.luz:
            if self.dif == "facil" and not self.avisado_luz:
                self.avisado_luz = True
                return self.decir(tr("¡Quieto todo! Hay corriente. Córtala antes con Espacio."), True)
            self.quita("nota_calambre")
            return self.accidente("calambre_salud", "frases_calambre", "chispas_cable")
        av = self.averias.get(self.i)
        if av is None:
            self.quita("nota_sano")
            return self.decir(tr("Lo desmontas y está bien. Has perdido el tiempo."), True)
        tipos = list(D.tabla("averias_electricas"))
        self.rng.shuffle(tipos)
        self.elegir(tr("¿Qué le haces a {circuito}?").format(circuito=self.nombres[self.i]),
                    [(str(x.get("arreglo", x["id"])), (lambda x=x: self.arreglar(x)), tr("Lo que pide un circuito que suena así: {dice}").format(dice=x.get("dice", "")) if self.dif == "facil" else None)
                     for x in tipos])

    def arreglar(self, tipo):
        av = self.averias.get(self.i)
        self.son("herramienta_banco", vol=0.6)
        if av is None:
            return
        if tipo["id"] != av["id"]:
            self.quita("nota_error")
            return self.decir(tr("Lo haces, pero no era eso. Sigue averiado."), True)
        del self.averias[self.i]
        self.decir(tr("Arreglado: era {averia}.").format(averia=av.get("nombre", "")) + " " + tr("Da la luz con Espacio cuando acabes."), True)

    def estado_txt(self):
        return (self.resto_txt() + " " + (tr("Hay corriente.") if self.luz else tr("La corriente está cortada.")) + " "
                + tr("Circuito {n} de {total}, {circuito}. Averías que quedan: {m}.").format(n=self.i + 1, total=len(self.nombres), circuito=self.nombres[self.i], m=len(self.averias)))

    def ayuda_txt(self):
        return tr("Izquierda y derecha, cambiar de circuito. Arriba, oírlo otra vez. Espacio corta o da la corriente. Intro, arreglar el circuito, siempre sin corriente.") + " " + super().ayuda_txt()
