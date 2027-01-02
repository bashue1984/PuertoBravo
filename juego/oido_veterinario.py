"""El turno de veterinario: un animal en la mesa. Izquierda y derecha mueven el fonendo por el cuerpo y Espacio escucha: el
corazón, los pulmones, la barriga, las patas y la boca. Una sola parte está mal. Cada vez que se le toca se pone más
nervioso; abajo lo calma. Si no aguanta más, muerde o cocea. Cuando se sabe qué tiene, Intro: el diagnóstico y luego la
dosis, que depende de lo que pesa. Equivocarse con un mal grave puede costarle la vida."""
import pygame

from . import oido_datos as D
from .faenas import ABA, DER, INTRO, IZQ
from .i18n import tr
from .oido_base import AJ, TurnoOido

ZONAS = ("corazon", "pulmones", "barriga", "patas", "boca")


def zona_txt(z):
    return {"corazon": tr("El corazón"), "pulmones": tr("Los pulmones"), "barriga": tr("La barriga"), "patas": tr("Las patas"), "boca": tr("La boca")}.get(z, z)


def sana(z):
    """Cómo suena cada parte cuando está bien: (sonido, tono, cada cuántos segundos)."""
    return {"corazon": ("latido", 1.0, 0.9), "pulmones": ("animal_respira", 1.0, 2.2), "barriga": ("animal_tripas", 1.0, 2.4)}.get(z, ("", 1.0, 0.0))


def sana_txt(z):
    return {"corazon": tr("Late firme y parejo."), "pulmones": tr("El aire entra y sale limpio."), "barriga": tr("Hace los ruidos de siempre."),
            "patas": tr("Mueve las patas sin quejarse."), "boca": tr("Dientes y encías, bien.")}.get(z, "")


class TurnoVeterinario(TurnoOido):
    reloj_clave = "reloj_veterinario"

    def nuevo(self):
        rng = self.rng
        self.paciente = rng.choice(D.tabla("pacientes_veterinario"))
        males = [m for m in D.tabla("males_animales") if not m.get("animales") or self.paciente["id"] in m["animales"]]
        self.mal = rng.choice(males)
        self.peso = max(1, int(round(rng.uniform(D.num(self.paciente, "peso_min", 5), D.num(self.paciente, "peso_max", 20)))))
        self.nervios = D.num(self.paciente, "nervios", 20)
        self.i = 0
        self.oye = None                                      # la parte que se está escuchando
        self.t_oye = self.t_golpe = 0.0
        self.son(str(self.paciente.get("sonido") or ""), vol=0.7) if self.paciente.get("sonido") else None
        self.decir(tr("{animal}, {n} kilos. {queja}").format(animal=self.paciente.get("nombre", ""), n=self.peso, queja=self.mal.get("queja", "")))
        self.decir(zona_txt(ZONAS[0]) + ".")

    # ------------------------------------------------------------------ escuchar y calmar
    def tecla_oficio(self, k):
        if k in (IZQ, DER):
            nuevo = self.i + (1 if k == DER else -1)
            if not 0 <= nuevo < len(ZONAS):
                return self.son("menu_borde")
            self.i, self.oye = nuevo, None
            return self.decir(zona_txt(ZONAS[self.i]) + ".", True)
        if k == pygame.K_SPACE:
            return self.escuchar()
        if k == ABA:
            self.nervios = max(0.0, self.nervios - AJ("nervios_calma"))
            self.son("caricia_animal", vol=0.5)
            return self.decir(AJ.frase("frases_calma", rng=self.rng), True)
        if k in INTRO:
            return self.diagnosticar()

    def _nervioso(self):
        """Tocarle lo pone nervioso. Devuelve si se revuelve."""
        antes = self.nervios
        self.nervios += AJ("nervios_accion") * (1.0 if self.dif != "facil" else 0.6)
        if self.nervios >= 100:
            self.nervios = 40.0
            self.oye = None
            self.quita("nota_mordisco")
            self.accidente("mordisco_salud", "frases_ataque", str(self.paciente.get("ataque") or "mordisco"))
            return True
        if antes < 70 <= self.nervios:
            self.decir(AJ.frase("frases_nervioso", rng=self.rng))
        return False

    def escuchar(self):
        z = ZONAS[self.i]
        if self._nervioso():
            return
        self.oye, self.t_oye, self.t_golpe = z, 5.0, 0.0
        if D.siempre_palabras(self.p) or z in ("patas", "boca"):      # lo que se ve y se palpa se dice siempre: no suena
            self.decir(self.palabras(), True)

    def suena(self, dt):
        if not self.oye:
            return
        self.t_oye -= dt
        self.t_golpe -= dt
        if self.t_oye <= 0:
            self.oye = None
            return
        if self.t_golpe > 0:
            return
        sonido, tono, cada = sana(self.oye)
        if self.mal.get("zona") == self.oye:
            sonido, tono, cada = str(self.mal.get("sonido") or ""), D.num(self.mal, "tono", 1.0), D.num(self.mal, "cada", 1.0)
            if self.mal.get("irregular"):
                cada *= self.rng.choice((0.5, 1.0, 1.9))
        self.t_golpe = cada or 9.0
        if sonido:
            self.son(sonido, vol=0.7, tono=tono)

    def palabras(self):
        z = ZONAS[self.i]
        return str(self.mal.get("dice", "")) if self.mal.get("zona") == z else sana_txt(z)

    # ------------------------------------------------------------------ decidir
    def diagnosticar(self):
        males = [m for m in D.tabla("males_animales") if m["id"] != self.mal["id"] and (not m.get("animales") or self.paciente["id"] in m["animales"])]
        n = {"facil": 2, "dificil": 5}.get(self.dif, 3)
        lista = self.rng.sample(males, min(n, len(males))) + [self.mal]
        self.rng.shuffle(lista)
        self.elegir(tr("¿Qué tiene?"), [(str(m.get("nombre", m["id"])), (lambda m=m: self.dosis(m)), tr("Cómo se nota: {dice}").format(dice=m.get("dice", "")) if self.dif == "facil" else None) for m in lista])

    def dosis(self, m):
        por_kilo = max(1, int(D.num(m, "dosis", 2)))
        bien = por_kilo * self.peso
        otras = {bien * 10, max(1, bien // 2), bien + por_kilo * max(2, self.peso // 2), bien * 2} - {bien}
        lista = self.rng.sample(sorted(otras), 2) + [bien]
        self.rng.shuffle(lista)
        self.elegir(tr("{medicina}: {d} miligramos por kilo, y pesa {n} kilos. ¿Cuánto le pones?").format(medicina=m.get("medicina", ""), d=por_kilo, n=self.peso),
                    [(tr("{n} miligramos").format(n=x), (lambda x=x: self.tratar(m, x == bien)), None) for x in lista])

    def tratar(self, m, dosis_bien):
        self.son("vacuna", vol=0.6)
        if m["id"] != self.mal["id"]:
            if self.mal.get("grave") and self.dif != "facil":
                self.graves += 1
                return self.cerrar_trabajo(AJ.frase("frases_muere", rng=self.rng) + " " + tr("Tenía {mal}.").format(mal=self.mal.get("nombre", "")), 0)
            return self.cerrar_trabajo(AJ.frase("frases_cura_mal", rng=self.rng) + " " + tr("Tenía {mal}.").format(mal=self.mal.get("nombre", "")), min(self.nota, AJ("nota_tarde")))
        if not dosis_bien:
            self.quita("nota_error")
            self.quita("nota_error")
            return self.cerrar_trabajo(AJ.frase("frases_dosis_mal", rng=self.rng))
        self.cerrar_trabajo(AJ.frase("frases_cura_bien", rng=self.rng))

    def nervios_txt(self):
        return tr("tranquilo") if self.nervios < 40 else tr("inquieto") if self.nervios < 70 else tr("muy nervioso")

    def estado_txt(self):
        return self.resto_txt() + " " + tr("{animal}, {n} kilos, {nervios}. {queja}").format(
            animal=self.paciente.get("nombre", ""), n=self.peso, nervios=self.nervios_txt(), queja=self.mal.get("queja", ""))

    def ayuda_txt(self):
        return tr("Izquierda y derecha, cambiar de parte del cuerpo. Espacio, escucharla o tocarla. Abajo, calmar al animal. Intro, decir qué tiene y tratarlo.") + " " + super().ayuda_txt()
