"""El turno de cocinero jugado en la cocina (turnos_hosteleria.py): llegan comandas, cada una con sus platos, y cada plato se
hace con los pasos de cocinar de casa (cocina_pasos.py), en la vitrocerámica del restaurante. La comanda sale sola en cuanto
están todos sus platos. Al acabar cobra y cuenta como cualquier jornada de los oficios que se juegan (oficios_jugados.py)."""
from .cocina_pasos import CocinaPasos
from .i18n import tr
from .menus import Opcion
from .turnos_base import AJ, MenuMesa, Turno, carta, lista_txt


class PlatoTurno(CocinaPasos):
    """Un plato de una comanda, paso a paso, con el reloj del turno corriendo."""

    def __init__(self, turno, g, plato):
        self.turno, self.g, self.plato = turno, g, plato
        super().__init__(turno.p, None, {"nombre": plato["nombre"], "fuego": plato["fuego"]}, turno.rng)
        self.con_tiempo = turno.con_tiempo
        if g["sin_sal"]:
            self.pide_sal = 0

    def factor(self):
        return self.turno.factor

    def instruccion(self, entera=False):
        if self.paso() == "sazonar" and self.g["sin_sal"]:
            if self.turno.dif == "dificil":
                aviso = tr("Sal: acuérdate de cómo lo quería esta mesa.")
            else:
                aviso = tr("Sal: esta mesa lo quiere sin sal.")
            return aviso + " " + tr("{espacio} echa una pizca; {tecla}, cuando esté.").format(espacio=self.tecla_echar(), tecla=self.tecla_seguir())
        return super().instruccion(entera)

    def nota(self):
        return AJ.entero("nota_quemado") if self.quemado else max(AJ.entero("nota_quemado"), 100 - (100 - AJ.entero("nota_plato_normal")) * self.fallos)

    def _servir(self, delante=""):
        if self.hecho:
            return
        self.hecho = True
        self.texto = " ".join(x for x in (delante, self.turno.plato_hecho(self.g, self.plato, self)) if x)
        self.app.cerrar(self)

    def _dejar(self):
        self.hecho = True
        self._callar()
        self.texto = tr("Dejas el plato a medias. La mesa {mesa} lo sigue esperando.").format(mesa=self.g["mesa"])
        self.app.cerrar(self)

    def actualizar(self, dt):
        self.turno.pasa(dt)
        if not self.hecho and self.g not in self.turno.mesas:
            self.hecho = True                                    # se han ido: el plato ya no es para nadie, y ya se ha dicho
            self._callar()
            self.app.cerrar(self)
            return
        super().actualizar(dt)


class TurnoCocina(Turno):
    sonido_llega = "sonidos_comanda"

    def __init__(self, p, o, rng=None):
        super().__init__(p, None, rng)
        self.o = o

    def _llenar(self, g):
        n = self.rng.randint(1, AJ.entero("platos_" + self.dif))
        g["platos"] = [self.rng.choice(carta(False)) for _ in range(n)]
        g["hechos"] = []                                         # la nota de cada plato que ya está en el pase
        g["sin_sal"] = self.rng.random() * 100 < AJ("sin_sal_pct")

    def _paciencia(self, g):
        return AJ("paciencia_comanda") + AJ("paciencia_plato") * len(g["platos"])

    def _dice_llega(self, g):
        t = AJ.frase("frases_comanda", self.rng, mesa=g["mesa"], cliente=g["cliente"]["nombre"], platos=lista_txt(g["platos"]))
        return t + (" " + AJ.frase("frases_sin_sal", self.rng) if g["sin_sal"] else "")

    def nota_de(self, g):
        platos = sum(g["hechos"]) / max(1, len(g["hechos"]))
        return max(0, int(round(platos - (100 - super().nota_de(g)))))

    def _opcion(self, g):
        texto = tr("Mesa {mesa}, {cliente}: {platos}").format(mesa=g["mesa"], cliente=g["cliente"]["nombre"], platos=lista_txt(g["platos"]))
        if g["sin_sal"] and self.dif != "dificil":
            texto += tr(", sin sal")
        return Opcion(texto + self.espera_txt(g), lambda: self.atender(g),
                      ayuda=tr("Intro cocina sus platos, de uno en uno. La comanda sale sola cuando están todos."))

    def atender(self, g):
        if len(g["platos"]) == 1:
            return self.app.abrir(PlatoTurno(self, g, g["platos"][0]))

        def ops():
            return [Opcion(x["nombre"], lambda x=x: self.app.abrir(PlatoTurno(self, g, x)), ayuda=tr("Lo cocinas paso a paso.")) for x in g["platos"]]
        return self.app.abrir(MenuMesa(self, g, tr("Mesa {mesa}: ¿qué plato haces?").format(mesa=g["mesa"]), ops))

    def plato_hecho(self, g, plato, pantalla):
        """Un plato terminado: al pase, o a repetir si se ha quemado. Devuelve lo que se dice."""
        if pantalla.quemado:
            g["errores"] += 1
            return AJ.frase("frases_quemado", self.rng)
        g["platos"].remove(plato)
        g["hechos"].append(pantalla.nota())
        self.app.son("plato_servido")
        if g["platos"]:
            return AJ.frase("frases_plato", self.rng) + " " + tr("A la mesa {mesa} le falta: {platos}.").format(mesa=g["mesa"], platos=lista_txt(g["platos"]))
        nota = self.nota_de(g)
        texto = AJ.frase("frases_sale", self.rng, mesa=g["mesa"], opina=self.opina(g, nota))
        return " ".join(x for x in (texto, self.acaba(g, nota)) if x)

    def _cobrar_turno(self):
        self.p.sis.oficios.cerrar_jornada(self.o, self.cuenta())
