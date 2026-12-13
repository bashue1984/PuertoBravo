"""Un mercado que nota lo que vendes (1.8.5, del estudio de otros juegos accesibles). Opciones «mercado_vivo» y
«bolsa_ritmo» (Opciones, Vida, reputación y consecuencias).

- Vender mucho de lo mismo en pocos días baja su precio: lo robado en las casas de empeños, la mercancía en la calle y
  las armas sueltas de tu taller. Cada día se olvida una parte y el precio se recupera. Es lo que ya hacía el desguace
  con los coches, para todo lo demás.
- Comprar o vender muchas acciones de golpe mueve su cotización: sube al comprar y baja al vender.
- El ritmo de la bolsa: tranquila, normal o loca (cuánto se mueven las cotizaciones cada día).

Subsistema p.sis.mercado; el estado en j.mercado_vivo (estado_evolucion.py). Los números, en los datos (evolucion.json,
sección mercado_vivo) y en el editor.
"""
from . import contenido
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar

AJ = Ajustes("mercado_vivo", {
    "paso_pct": 4, "minimo_pct": 55, "olvido_pct": 30, "accion_pct": 0.05, "accion_max_pct": 15, "tranquila": 0.5, "normal": 1.0, "loca": 2.0,
}, {
    "frases_satura": [tr("Con tanto de lo mismo, ya te pagan menos.")],
}, cero=("paso_pct", "accion_pct"))


def _cfg(p, k, serie):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


@registrar
class Mercado(Subsistema):
    nombre = "mercado"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    def activo(self):
        return bool(_cfg(self.p, "mercado_vivo", True)) and contenido.permite(self.p, "mercado_vivo")

    def factor(self, que):
        """Lo que se paga hoy por «robado», «droga» o «armas», según lo que has vendido estos días."""
        if not self.activo():
            return 1.0
        n = float(self.j.mercado_vivo.ventas.get(que, 0.0))
        return max(AJ("minimo_pct") / 100.0, 1.0 - n * AJ("paso_pct") / 100.0)

    def vendido(self, que, n=1):
        if self.activo() and n > 0:
            v = self.j.mercado_vivo.ventas
            v[que] = round(float(v.get(que, 0.0)) + n, 2)

    def _al_dia(self, dia):
        v = self.j.mercado_vivo.ventas
        for k in list(v):
            v[k] = round(float(v[k]) * (1 - AJ("olvido_pct") / 100.0), 2)
            if v[k] < 0.5:
                v.pop(k)

    def ritmo_bolsa(self):
        r = _cfg(self.p, "bolsa_ritmo", "normal")
        return AJ(r) if r in ("tranquila", "normal", "loca") else 1.0

    def mover_accion(self, ident, n, compra=True):
        """Comprar sube la cotización y vender la baja, según cuántas (bolsa.py)."""
        if not self.activo() or n <= 0:
            return
        j = self.p.j
        precio = self.p.precio_accion(ident)
        cambio = min(AJ("accion_max_pct"), n * AJ("accion_pct")) / 100.0
        j.bolsa[ident] = round(precio * (1 + cambio if compra else 1 - cambio), 2)


def opciones(lista_p, si_no):
    return [
        si_no("mercado_vivo", tr("El mercado nota lo que vendes"),
              tr("Con sí, que es lo de serie, vender mucho de lo mismo en pocos días baja su precio: lo robado en las casas de empeños, la mercancía en la calle y "
                 "las armas sueltas de tu taller; cada día se olvida una parte. Y comprar o vender muchas acciones de golpe mueve su cotización. Con no, los precios no "
                 "dependen de lo que vendes, como antes. En un servidor en línea no cuenta.")),
        lista_p("bolsa_ritmo", tr("El ritmo de la bolsa"),
                {"normal": tr("normal"), "tranquila": tr("tranquila"), "loca": tr("loca")},
                tr("Cuánto se mueven las cotizaciones de la bolsa cada día. Con normal, que es lo de serie, como siempre; con tranquila, la mitad; con loca, el doble.")),
    ]
