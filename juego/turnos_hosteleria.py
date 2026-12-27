"""El turno de cocinero y el de camarero, jugados de principio a fin: lo común a los dos. Subsistema p.sis.turnos.

- El de cocinero (turno_cocina.py) es la jornada de cocinero de los oficios que se juegan (oficios_jugados.py): llegan
  comandas con sus platos, y cada plato se cocina con los pasos de la cocina (cocina_pasos.py).
- El de camarero (turno_sala.py) se trabaja en bares, tabernas, pizzerías y restaurantes: tomar nota, llevar la comanda,
  servir a cada uno lo suyo y cobrar, con propinas. Es la jornada del día, como las demás (vida.py), y cuenta para el contrato
  fijo de hostelería.

Tres opciones (Opciones, Vida, reputación y consecuencias): «Los turnos de cocinero y de camarero» (turnos_hosteleria: por pasos
o casos, que es resolver casos de cocinero y la jornada rápida de camarero), «Lo difíciles que son» (turnos_dificultad: cuánta
gente, cuántos platos y cuánto hay que recordar) y «El reloj de los turnos» (turnos_reloj: con tiempo, con el doble o sin
prisas, y entonces nadie se va ni protesta por esperar). El tiempo de más de Accesibilidad también cuenta.

Lo común a los dos turnos, y sus datos, en turnos_base.py.
"""
from . import contenido, venta_lugares
from .dependiente import puede_trabajar
from .i18n import tr
from .menus import Opcion
from .subsistemas import Subsistema, registrar
from .turno_cocina import TurnoCocina
from .turno_sala import TurnoSala
from .turnos_base import AJ, frase


@registrar
class TurnosHosteleria(Subsistema):
    nombre = "turnos"

    def por_pasos(self):
        return self.p.cfg["turnos_hosteleria"] != "casos"

    # ------------------------------------------------------------------ el de cocinero
    def de_cocina(self, o):
        """¿La jornada de ese oficio se juega en la cocina? Con la opción por pasos y el oficio marcado en los datos."""
        return o.get("turno") == "cocina" and self.por_pasos()

    def ayuda_cocina(self):
        return tr("Llegan comandas y cocinas cada plato paso a paso: cortar, el fuego, la sal y sacarlo en su punto. Cuantas más mesas contentas, más cobras, y con las "
                  "jornadas bien hechas subes de nivel. Una al día. La dificultad y el reloj se cambian en Opciones, Vida, reputación y consecuencias.")

    def cocina(self, o, azar=None):
        """La jornada de un oficio con «turno»: «cocina» en los datos, jugada en la cocina (oficios_jugados.jornada)."""
        t = TurnoCocina(self.p, o, azar)
        return t.abrir(lambda: tr("La cocina. {va}").format(va=t.como_va()), frase(AJ.lista("frases_cocina"), t.rng))

    # ------------------------------------------------------------------ el de camarero
    def se_sirve(self, l):
        """¿Se puede trabajar de camarero en ese sitio? En el tuyo no: allí atiendes la barra (dependiente.py)."""
        return l is not None and getattr(l, "tipo", "") in AJ.lista("tipos_sala") and not venta_lugares.es_tuyo(self.p, l)

    def paga_sala(self):
        x = next((x for x in self.p.datos.get("jornadas", []) if x.get("id") == "camarero"), {})
        return int(float(x.get("paga", 70) or 0) * self.p.mult_trabajo("jornada"))

    def sala(self, l, rng=None):
        p = self.p
        motivo = puede_trabajar(p)
        if motivo:
            p.app.son("error")
            p.app.decir(motivo, True)
            return None
        p.j.jornada_dia = p.dia
        t = TurnoSala(p, l, rng)
        return t.abrir(lambda: tr("La sala. {va}").format(va=t.como_va()), frase(AJ.lista("frases_sala"), t.rng, lugar=l.nombre))

    def opciones_lugar(self, l):
        if not self.por_pasos() or not self.se_sirve(l):
            return []
        return [Opcion(tr("Trabajar aquí de camarer[o|a], jugando el turno: unos {n} euros y propinas").format(n=self.paga_sala()), lambda: self.sala(l), callado=True,
                       ayuda=tr("Tomas nota en cada mesa, llevas la comanda a la cocina, sirves a cada uno lo suyo y cobras. Cuanto mejor lo haces, más propina. "
                                "Una jornada al día, y cuenta para el contrato fijo de hostelería. La dificultad y el reloj se cambian en Opciones, Vida, reputación y consecuencias."))]

    def opciones_empleo(self):
        """En la oficina de empleo: dónde hacer el turno jugado más cerca."""
        if not self.por_pasos():
            return []
        p = self.p
        x, y = p.pos()
        sitios = [l for l in p.mundo.lugares.values() if self.se_sirve(l)]
        if not sitios:
            return []
        l = min(sitios, key=lambda s: (s.x - x) ** 2 + (s.y - y) ** 2)

        def ir():
            while len(p.app.pila) > 1 and p.app.pila[-1] is not p:
                p.app.pila.pop()
            p.app.teclas.clear()
            p.salir_interior()
            p.gps_a_lugar(l)
        return [Opcion(tr("Jornada de camarer[o|a], jugando el turno: en {lugar}, unos {n} euros y propinas").format(lugar=l.nombre, n=self.paga_sala()), ir,
                       ayuda=tr("Intro te lleva con el GPS. Se trabaja en cualquier bar, taberna, pizzería o restaurante, con la opción Trabajar aquí de camarer[o|a] de su menú."))]


def opciones(si_no, lista_p, D):
    con = D("turnos_hosteleria", cuando=lambda c: c["turnos_hosteleria"] != "casos")
    return [
        lista_p("turnos_hosteleria", tr("Los turnos de cocinero y de camarero"), {"pasos": tr("por pasos, el turno entero"), "casos": tr("casos y jornada rápida, como antes")},
                tr("Con por pasos, que es lo de serie, el turno de cocinero se juega en la cocina: llegan comandas y haces cada plato cortando, eligiendo el fuego, echando la sal "
                   "y sacándolo en su punto. El de camarero se juega en bares, tabernas, pizzerías y restaurantes: tomas nota, llevas la comanda, sirves a cada uno "
                   "lo suyo y cobras, con propinas. Con casos y jornada rápida, el cocinero resuelve casos eligiendo una respuesta y la jornada de camarero se hace de una vez en la "
                   "oficina de empleo, que sigue estando con las dos.")),
        lista_p("turnos_dificultad", tr("Lo difíciles que son los turnos de cocinero y de camarero"), {"facil": tr("fácil"), "normal": tr("normal"), "dificil": tr("difícil")},
                tr("Con normal, que es lo de serie, {n} mesas. Con fácil, {f} mesas, comandas cortas, más paciencia, y el juego te recuerda lo que han pedido y te da la cuenta hecha. "
                   "Con difícil, {d} mesas con más gente y más platos, menos paciencia, y lo que piden solo se oye una vez: para volver a oírlo hay que preguntar. "
                   "De cocinero, a más mesas bien servidas, más paga.").format(
                       n=AJ.entero("mesas_normal"), f=AJ.entero("mesas_facil"), d=AJ.entero("mesas_dificil")), depende=con),
        lista_p("turnos_reloj", tr("El reloj de los turnos de cocinero y de camarero"),
                {"con_tiempo": tr("con tiempo"), "mucho": tr("con el doble de tiempo"), "sin_prisa": tr("sin prisas")},
                tr("Con tiempo, que es lo de serie, las mesas se impacientan y, si tardas mucho, se van. Con el doble de tiempo, aguantan el doble. Sin prisas no hay relojes: nadie "
                   "protesta ni se va, nada se quema y las mesas llegan de una en una. Se cobra igual. El tiempo de más de Accesibilidad se suma a esto."), depende=con),
    ]
