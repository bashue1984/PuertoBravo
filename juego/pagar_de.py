"""De dónde sale el dinero de tus negocios: lo que llevas encima o la cuenta del banco, y cuál se usa primero.

- Comprar un negocio, mejorarlo, sus máquinas y los sobornos: opción «Pagar negocios y sobornos» (pagar_negocios). Con
  «bolsillo», primero lo que llevas y lo que falte, del banco; con «banco», al revés; con «encima», solo lo que llevas.
  Un soborno pagado desde el banco deja un apunte: la gente sospecha algo más de ti (honrado.hon_sospechar).
- Lo que se cobra solo a medianoche (la escolta, la banda, los guardias, los impuestos y suministros): opción «Gastos de
  medianoche» (pagar_medianoche). Con «banco», primero el banco y luego lo que llevas; con «bolsillo», al revés; con
  «antes», cada gasto como ha sido siempre.

En un servidor en línea el banco lo lleva el servidor: allí se paga con lo que llevas, como siempre. Subsistema
p.sis.pagos; los números y las frases, en negocios_ampliar.json (ajuste_pagos).
"""
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .subsistemas import Subsistema, registrar

AJ = Ajustes("ajuste_pagos", {"soborno_rastro": 2}, {
    "frases_de_los_dos": [tr("Pagas {total}: {mano} de lo que llevas y {banco} del banco.")],
    "frases_del_banco": [tr("Pagas {total} desde el banco.")],
    "frases_no_llega": [tr("No te llega: cuesta {total}. Llevas {mano} y en el banco tienes {banco}.")],
    "frases_rastro": [tr("Ese dinero ha salido del banco: queda un apunte que alguien puede mirar.")],
}, cero=("soborno_rastro",))

MODOS_NEGOCIOS = ("bolsillo", "banco", "encima")
MODOS_MEDIANOCHE = ("banco", "bolsillo", "antes")


@registrar
class Pagos(Subsistema):
    nombre = "pagos"

    def modo(self):
        v = self.p.cfg["pagar_negocios"]
        return v if v in MODOS_NEGOCIOS and not self.p.en_servidor else "encima"

    def modo_medianoche(self):
        v = self.p.cfg["pagar_medianoche"]
        return v if v in MODOS_MEDIANOCHE and not self.p.en_servidor else "antes"

    def _partes(self, n, primero):
        """(de lo que llevas, del banco) para pagar n empezando por ahí. Lo que no llegue no está en ninguna de las dos."""
        mano, banco = max(0, int(self.j.dinero)), max(0, int(self.j.banco))
        if primero == "banco":
            b = min(banco, n)
            return min(mano, n - b), b
        m = min(mano, n)
        return m, min(banco, n - m)

    # ------------------------------------------------------------------ negocios y sobornos
    def hay(self, n):
        """¿Puedes pagar n ahora, con la opción que tienes?"""
        if self.modo() == "encima":
            return self.j.dinero >= n
        return sum(self._partes(int(n), self.modo())) >= n

    def pagar(self, n):
        """Paga algo de tus negocios. False, dicho y sin cobrar nada, si no llega."""
        p, j, n = self.p, self.j, int(n)
        if self.modo() == "encima" or n <= 0:
            return p.pagar_sin_fiar(n)
        mano, banco = self._partes(n, self.modo())
        if mano + banco < n:
            p.app.son("error")
            p.decir(AJ.frase("frases_no_llega", total=euros(n), mano=euros(j.dinero), banco=euros(j.banco)), True)
            return False
        j.dinero -= mano
        j.banco -= banco
        p.son("caja", cat="interfaz", vol=0.6)
        if banco:
            p.decir(AJ.frase("frases_de_los_dos" if mano else "frases_del_banco", total=euros(n), mano=euros(mano), banco=euros(banco)))
        return True

    def pagar_soborno(self, n):
        """Como pagar; si sale algo del banco, queda rastro."""
        antes = self.j.banco
        if not self.pagar(n):
            return False
        if self.j.banco < antes and AJ("soborno_rastro"):
            self.p.hon_sospechar(AJ("soborno_rastro"))
            self.p.decir(AJ.frase("frases_rastro"))
        return True

    # ------------------------------------------------------------------ lo que se cobra solo
    def cobrar_noche(self, n):
        """Un cobro que se hace sí o sí (impuestos, suministros, multas): lo que haya. Devuelve lo que falta."""
        mano, banco = self._partes(int(n), "bolsillo" if self.modo_medianoche() == "bolsillo" else "banco")
        self.j.banco -= banco
        self.j.dinero -= mano
        return int(n) - mano - banco

    def pagar_noche(self, n):
        """La paga de quien trabaja para ti: entera o nada. Con «antes», solo de lo que llevas encima."""
        modo, n = self.modo_medianoche(), int(n)
        if modo == "antes":
            if self.j.dinero < n:
                return False
            self.j.dinero -= n
            return True
        mano, banco = self._partes(n, modo)
        if mano + banco < n:
            return False
        self.j.dinero -= mano
        self.j.banco -= banco
        return True


def opciones(si_no, lista_p, D):
    """Las dos opciones, en Vida, reputación y consecuencias (opciones_mas.py)."""
    return [
        lista_p("pagar_negocios", tr("Pagar negocios y sobornos"),
                {"bolsillo": tr("primero lo que llevas, y lo que falte del banco"), "banco": tr("primero el banco, y lo que falte de lo que llevas"),
                 "encima": tr("solo lo que llevas encima")},
                tr("De dónde sale el dinero al comprar un negocio, mejorarlo, comprarle máquinas o pagar un soborno. Lo de serie es usar primero lo que llevas encima y sacar del "
                   "banco lo que falte, sin tener que ir a por ello. También puede ser al revés, o solo lo que llevas encima, como antes. Un soborno que sale del "
                   "banco deja un apunte, y se sospecha algo más de ti. En la cárcel y en un servidor en línea se paga siempre con lo que llevas. Cámbialo con las flechas izquierda y derecha.")),
        lista_p("pagar_medianoche", tr("Gastos de medianoche"),
                {"banco": tr("primero el banco"), "bolsillo": tr("primero lo que llevas encima"), "antes": tr("cada gasto como antes")},
                tr("De dónde se cobra lo que se paga solo cada noche: tu escolta, tu banda, los guardias de tus barrios, los impuestos, la luz y el agua. Con primero el banco, que es lo de serie, "
                   "sale de tu cuenta y, si no llega, de lo que llevas: nadie se te marcha por no llevar el dinero encima. Con primero lo que llevas encima, al revés. "
                   "Con cada gasto como antes, la gente que trabaja para ti cobra solo de lo que llevas, y los impuestos, del banco.")),
    ]
