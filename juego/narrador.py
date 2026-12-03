"""El narrador de los sucesos y la calma después del peligro (1.8.3). Opciones, El tiempo, las noticias y las fiestas:
«Cómo vienen los sucesos», «Buenos días del narrador» y «Calma después del peligro».

- El narrador decide el ritmo de los sucesos callejeros (extras2.py), por encima de la lista de sucesos de siempre:
  como hoy (de serie: todo igual que antes); tranquilo (pocos y espaciados); en escalada (la tensión sube y baja en una
  curva de unas horas del reloj del juego: en lo alto, más seguidos y más atracos y peleas; en lo bajo, más objetos
  perdidos; y al final de cada curva, un respiro sin sucesos); y loco (azar puro: a veces dos seguidos, a veces nada en
  mucho rato). Cada narrador puede dar los buenos días por la mañana, con su frase y su sonido.
- Calma después del peligro: tras una persecución larga o un tiroteo, durante unos minutos del reloj del juego no sale
  ningún suceso callejero nuevo, para que el oído descanse. Con corta o larga, los minutos de los datos.

En un servidor en línea funciona igual: los sucesos callejeros son de tu juego.
Los números, las frases y los narradores están en data/datos/mundo_cuenta.json (secciones narrador_sucesos y narradores).
"""
from .i18n import tr
import math
import random

from .ajustes import Ajustes

AJ = Ajustes("narrador_sucesos", {
    "tranquilo_factor": 2.6, "tranquilo_violentos": 0.5,
    "escalada_ciclo": 240, "escalada_alto": 0.5, "escalada_bajo": 1.7, "escalada_respiro_pct": 15,
    "loco_min": 0.1, "loco_max": 3.2,
    "buenos_dias_hora": 8,
    "calma_corta": 30, "calma_larga": 75, "calma_persecucion": 60, "calma_abatidos": 3, "calma_ventana": 90,
}, {
    "clases_violentas": ["atraco", "banda", "acoso"],
    "frases_calma": [tr("Respiras hondo. Por un rato, la calle te deja en paz."), tr("Se acabó el jaleo. La ciudad parece darte un respiro.")],
    "frases_calma_fin": [tr("La calle vuelve a su ritmo de siempre.")],
}, cero=("escalada_respiro_pct", "calma_corta", "calma_larga", "calma_abatidos", "tranquilo_violentos"))

# Cada narrador: {"id" (el valor de la opción), "nombre", "frases_buenos_dias" (vacío: no saluda), "sonido"}
NARRADORES_SERIE = [
    {"id": "tranquilo", "nombre": tr("La vecina del quinto"), "sonido": "narrador_buenos_dias",
     "frases_buenos_dias": [tr("Buenos días. Hoy la ciudad amanece sin prisa: date un paseo, que no pasará gran cosa."),
                            tr("Buenos días, vecin[o|a]. Hoy, café con calma: Puerto Bravo está tranquilo.")]},
    {"id": "escalada", "nombre": tr("El cronista del puerto"), "sonido": "narrador_buenos_dias",
     "frases_buenos_dias": [tr("Buenos días. La mañana empieza suave, pero ya sabes cómo es esta ciudad: a lo largo del día, las cosas se calientan."),
                            tr("Buenos días. Respira ahora, que luego vendrán curvas.")]},
    {"id": "loco", "nombre": tr("La voz de la madrugada"), "sonido": "narrador_buenos_dias",
     "frases_buenos_dias": [tr("¡Buenos días! O no. Quién sabe lo que traerá hoy: ni yo lo sé."),
                            tr("Buenos días. Hoy puede pasar de todo, o nada. Tira una moneda.")]},
]
NARRADORES = {n["id"]: dict(n) for n in NARRADORES_SERIE}
MODOS = ("como_hoy", "tranquilo", "escalada", "loco")


def configurar(datos):
    lista = [n for n in (datos.get("narradores") or []) if isinstance(n, dict) and n.get("id") in MODOS]
    NARRADORES.clear()
    for n in (lista or NARRADORES_SERIE):
        NARRADORES[str(n["id"])] = {"id": str(n["id"]), "nombre": str(n.get("nombre") or n["id"]), "sonido": str(n.get("sonido") or ""),
                                    "frases_buenos_dias": [str(x) for x in (n.get("frases_buenos_dias") or []) if str(x).strip()]}


class Narrador:
    """Mixin de Partida."""

    def nar_modo(self):
        m = self.cfg["narrador_sucesos"]
        return m if m in MODOS else "como_hoy"

    def nar_tension(self):
        """De 0 a 1, cómo va la curva del narrador en escalada; None si estás en el respiro del final de la curva."""
        ciclo = max(10.0, AJ("escalada_ciclo"))
        fase = ((self.dia * 1440 + self.reloj) % ciclo) / ciclo
        respiro = AJ("escalada_respiro_pct") / 100.0
        if fase >= 1.0 - respiro:
            return None
        return math.sin(math.pi * fase / max(0.01, 1.0 - respiro)) ** 2

    def nar_espera(self, base):
        """Los segundos hasta el próximo suceso callejero, según el narrador. Con «como hoy», los de siempre."""
        modo = self.nar_modo()
        if modo == "tranquilo":
            return base * AJ("tranquilo_factor")
        if modo == "escalada":
            t = self.nar_tension()
            t = 0.0 if t is None else t
            return base * (AJ("escalada_bajo") + (AJ("escalada_alto") - AJ("escalada_bajo")) * t)
        if modo == "loco":
            a, b = sorted((AJ("loco_min"), AJ("loco_max")))
            return base * random.uniform(a, b)
        return base

    def nar_peso(self, s):
        """El peso de un suceso al sortear cuál sale, según el narrador. Con «como hoy», el de los datos."""
        peso = max(0.0, float(s.get("peso", 1) or 0)) or 0.01
        modo = self.nar_modo()
        violento = s.get("clase") in AJ.lista("clases_violentas")
        if modo == "tranquilo" and violento:
            return max(0.01, peso * AJ("tranquilo_violentos"))
        if modo == "escalada":
            t = self.nar_tension() or 0.0
            return max(0.01, peso * ((0.4 + 1.2 * t) if violento else (1.5 - t)))
        if modo == "loco":
            return max(0.01, peso * random.uniform(0.2, 2.0))
        return peso

    def nar_bloquea(self):
        """True si ahora no debe salir ningún suceso callejero: la calma después del peligro o el respiro de la escalada."""
        if self.nar_calma_activa():
            return True
        return self.nar_modo() == "escalada" and self.nar_tension() is None

    # ------------------------------------------------------------------ la calma después del peligro
    def nar_calma_minutos(self):
        v = self.cfg["calma_peligro"]
        return AJ("calma_corta") if v == "corta" else AJ("calma_larga") if v == "larga" else 0.0

    def nar_calma_activa(self):
        hasta = self.mc().get("calma_hasta") or 0
        return self.cfg["calma_peligro"] != "no" and self.dia * 1440 + self.reloj < hasta

    def nar_calmar(self, por=""):
        """Empieza la calma: durante los minutos de la opción no salen sucesos callejeros nuevos."""
        minutos = self.nar_calma_minutos()
        if not self.azar_activo() and not getattr(self, "mc_forzado", False):      # como el resto del mundo que cuenta: en la partida de verdad
            return False
        if minutos <= 0 or self.evento:
            return False
        ahora = self.dia * 1440 + self.reloj
        d = self.mc()
        ya = (d.get("calma_hasta") or 0) > ahora
        d["calma_hasta"] = max(d.get("calma_hasta") or 0, ahora + minutos)
        self.t_evento = max(self.t_evento, 5.0)
        if not ya:
            self.son("calma_respiro", cat="interfaz", vol=0.45)
            self.decir(AJ.frase("frases_calma"))
        return True

    def nar_paso(self, dt):
        """Cada fotograma: mide el peligro (la persecución y los abatidos) y da los buenos días."""
        j = self.j
        if j.estrellas:
            self._nar_persigue = getattr(self, "_nar_persigue", 0.0) + dt
        elif getattr(self, "_nar_persigue", 0.0):
            if self._nar_persigue >= AJ("calma_persecucion"):
                self.nar_calmar("persecucion")
            self._nar_persigue = 0.0
        abatidos = int(j.stats.get("enemigos", 0) or 0)
        antes = getattr(self, "_nar_abatidos", None)
        self._nar_abatidos = abatidos
        if antes is not None and abatidos > antes:
            ventana = [t for t in getattr(self, "_nar_bajas", []) if self.t - t < AJ("calma_ventana")]
            ventana += [self.t] * (abatidos - antes)
            self._nar_bajas = ventana
            if AJ("calma_abatidos") > 0 and len(ventana) >= AJ("calma_abatidos") and not j.estrellas:
                self._nar_bajas = []
                self._nar_tiroteo = True
        if getattr(self, "_nar_tiroteo", False) and not j.estrellas and not any(
                q.hostil and not q.muerto and getattr(q, "activo", True) and q.dist(*self.pos()) < 60 for q in self.personas):
            self._nar_tiroteo = False
            self.nar_calmar("tiroteo")
        d = self.mc()
        if d.get("calma_hasta") and not self.nar_calma_activa() and d.get("calma_dicha") != d["calma_hasta"] and self.cfg["calma_peligro"] != "no":
            d["calma_dicha"] = d["calma_hasta"]
            if self.dia * 1440 + self.reloj - d["calma_hasta"] < 5:
                self.decir(AJ.frase("frases_calma_fin"))
        self._nar_buenos_dias()

    def _nar_buenos_dias(self):
        if not self.cfg["narrador_buenos_dias"] or self.nar_modo() == "como_hoy" or self.transicion:
            return
        if int(self.reloj // 60) != AJ.entero("buenos_dias_hora"):
            return
        d = self.mc()
        if d.get("buenos_dias") == self.dia:
            return
        d["buenos_dias"] = self.dia
        n = NARRADORES.get(self.nar_modo())
        if not n or not n["frases_buenos_dias"]:
            return
        if n["sonido"]:
            self.son(n["sonido"], cat="interfaz", vol=0.5)
        self.decir(random.choice(n["frases_buenos_dias"]))
