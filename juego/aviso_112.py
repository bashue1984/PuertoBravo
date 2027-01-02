"""Llamar al 112 por un atraco del que te acaban de avisar, aunque estés lejos (foro 1589).

Antes, la llamada solo miraba si tenías a alguien atacándote a menos de sesenta metros: te avisaban de que asaltaban tu
tienda, llamabas y te contestaban que no pasaba nada. Ahora, con un atraco, un asalto a una casa o un comercio o unos
pandilleros en la calle en curso, la patrulla va a ese sitio, no a donde estés tú. Si te acercas, lo que pasa allí lo ves
y lo oyes como siempre. Si te quedas lejos, lo resuelven ellos cuando llegan: casi siempre los detienen, y a veces se les
escapan. No cobras la recompensa, que es para quien se mete, pero tu barrio lo agradece. Si es tu casa o tu negocio, se
dice al avisarte y al llamar. Si ya ha pasado, también se puede llamar: toman nota.

Los números y las frases, en calle_cielo.json (aviso_112). No se guarda nada: un suceso no sigue al cargar."""
import math
import random

from .ajustes import Ajustes, quien_es
from .i18n import tr
from .subsistemas import Subsistema, registrar
from . import noqueo

AJ = Ajustes("aviso_112", {
    "cerca_metros": 60, "llega_metros": 45, "detienen_pct": 80, "prestigio": 1, "prestigio_nota": 0.5, "nota_segundos": 300, "margen_segundos": 20,
}, {
    "frases_llamas": [tr("Llamas al 112 y cuentas lo que pasa en {lugar}. «Una patrulla va para allá: llegará en {tiempo}.»")],
    "frases_llamas_tuyo": [tr("Llamas al 112: están asaltando {lugar}, y es tuyo. «Tranquilice a quien esté dentro. Una patrulla va para allá: llegará en {tiempo}.»")],
    "frases_llamas_calle": [tr("Llamas al 112 y das la dirección de lo que está pasando en la calle. «Una patrulla va para allá: llegará en {tiempo}.»")],
    "frases_ya": [tr("Llamas al 112 otra vez. «La patrulla ya va hacia allí: llegará en {tiempo}.»")],
    "frases_detienen": [tr("Te llaman del 112: la patrulla ha llegado a tiempo y se los ha llevado detenidos."), tr("Del 112: los han detenido allí mismo. Gracias por avisar.")],
    "frases_escapan": [tr("Te llaman del 112: cuando ha llegado la patrulla ya se iban. Se les han escapado."), tr("Del 112: han salido corriendo al oír la sirena. Nadie ha salido herido.")],
    "frases_tuyo_bien": [tr("En lo tuyo no falta nada.")],
    "frases_es_tuyo": [tr("¡Es tuyo! Ve para allá, o llama al 112 desde el móvil.")],
    "frases_nota": [tr("Llamas al 112 y cuentas el asalto de hace un rato. Toman nota y pasarán más por la zona.")],
    "frases_nota_robo": [tr("Llamas al 112 y denuncias el robo en {lugar}. Toman nota de lo que falta y te dan un número de denuncia.")],
}, cero=("detienen_pct", "prestigio", "prestigio_nota", "margen_segundos"))


@registrar
class Aviso112(Subsistema):
    nombre = "aviso_112"

    def __init__(self, p):
        super().__init__(p)
        self.ultimo = None                       # (cuándo, el sitio si fue un robo en tu casa): de lo que aún puedes dar parte

    # ------------------------------------------------------------------ qué está pasando
    def malos(self, ev):
        return [q for q in ev.get("personas", []) if q.tipo == "enemigo" and not q.muerto and not noqueo.fuera_de_combate(q)]

    def en_curso(self):
        """El suceso con gente armada que hay ahora en la calle, o None. Quien te sigue de noche lo lleva defensa.py."""
        ev = self.p.evento
        return ev if ev and ev.get("clase") in ("atraco", "banda") and self.malos(ev) else None

    def sitio(self, ev):
        """El sitio del mapa que asaltan, o None si es en plena calle."""
        return self.p.sis.asaltos.lugar if (ev.get("suceso") or {}).get("en_lugar") else None

    def centro(self, ev):
        qs = self.malos(ev)
        return sum(q.x for q in qs) / len(qs), sum(q.y for q in qs) / len(qs)

    def es_tuyo(self, l):
        return l is not None and l.id in self.j.propiedades

    def pista(self):
        """Al anunciarse un asalto: si es tu casa o tu negocio, se dice, y que se puede llamar. Cadena vacía si no."""
        ev = self.en_curso()
        return " " + quien_es(AJ.frase("frases_es_tuyo")) if ev and self.es_tuyo(self.sitio(ev)) else ""

    # ------------------------------------------------------------------ la llamada
    def llamar(self):
        """Desde defensa.llamar_112, sin nadie atacándote a ti: lo que contestan, o "" si no hay nada de lo que avisar."""
        p = self.p
        ev = self.en_curso()
        if ev is None:
            return self._nota()
        x, y = self.centro(ev)
        ya = ev.get("patrulla_112")
        ya = ya if ya is not None and ya in p.vehiculos and not ya.muerto and ya.auxilio else None
        v = ya or p.pedir_auxilio(forzado=True, donde=(x, y))
        if v is None or isinstance(v, str):
            return p.sis.noqueo.sin_patrulla(v)
        segundos = v.dist(x, y) / max(1.0, noqueo.AJ("vel_patrulla"))
        tiempo = p.sis.noqueo._tiempo(segundos)
        if ya is not None:
            return quien_es(AJ.frase("frases_ya", tiempo=tiempo))
        ev["patrulla_112"] = v
        ev["hasta_112"] = p.t + p.sis.noqueo.plazo_auxilio(v, (x, y))
        ev["t"] = max(ev["t"], ev["hasta_112"] - p.t + AJ("margen_segundos"))      # no se acaba antes de que lleguen
        l = self.sitio(ev)
        if l is None:
            return quien_es(AJ.frase("frases_llamas_calle", tiempo=tiempo))
        return quien_es(AJ.frase("frases_llamas_tuyo" if self.es_tuyo(l) else "frases_llamas", lugar=p.nombre_lugar(l), tiempo=tiempo))

    def _nota(self):
        """No pasa nada ahora, pero hace poco sí: das parte, una vez."""
        u, p = self.ultimo, self.p
        if u is None or p.t - u[0] > AJ("nota_segundos"):
            return ""
        self.ultimo = None
        if p.cfg["sin_policia"] or not p.mundo.policia:
            return ""
        p.cambiar_ciudadania(AJ("prestigio_nota"))
        return quien_es(AJ.frase("frases_nota_robo", lugar=u[1]) if u[1] else AJ.frase("frases_nota"))

    def acabado(self):
        """extras2: el asalto se ha acabado solo y nadie lo ha parado. Aún se puede dar parte."""
        self.ultimo = (self.p.t, "")

    def robado(self, casa):
        """capo: han entrado a robar en una casa tuya mientras no estabas."""
        self.ultimo = (self.p.t, casa)

    # ------------------------------------------------------------------ la patrulla que va
    def paso(self, ev):
        """extras2._eventos, cada fotograma. Con la patrulla allí y tú lejos, lo resuelven ellos. True si se ha cerrado."""
        if "hasta_112" not in ev or not self.malos(ev):
            return False
        p = self.p
        x, y = self.centro(ev)
        px, py = p.pos()
        if math.hypot(px - x, py - y) <= AJ("cerca_metros"):
            return False                                         # estás delante: se ve lo que pasa de verdad
        v = ev["patrulla_112"]
        aqui = v in p.vehiculos and not v.muerto and v.dist(x, y) <= AJ("llega_metros")
        if not aqui and p.t < ev["hasta_112"]:
            return False
        detenidos = random.random() * 100 < AJ("detienen_pct")
        tuyo = self.es_tuyo(self.sitio(ev))
        texto = quien_es(AJ.frase("frases_detienen" if detenidos else "frases_escapan"))
        if tuyo and detenidos:
            texto += " " + quien_es(AJ.frase("frases_tuyo_bien"))
        for q in list(ev["personas"]):
            if q.tipo == "enemigo" and q in p.personas:
                p.personas.remove(q)
        for q in [q for q in p.personas if q.tipo == "policia" and getattr(q, "coche", None) is v]:
            p.personas.remove(q)                                 # los agentes, otra vez a su coche
        v.auxilio, v.auxilio_xy, v.desplegado, v.ronda, v.ocupado = None, None, False, True, True
        p.son("emisora", cat="interfaz", vol=0.6)
        p.cambiar_ciudadania(AJ("prestigio"))
        p._fin_evento(texto)
        return True
