"""Más combate (1.8.6, issue 143): rehenes y escudo humano, y remates con lo que hay alrededor.

- Rehenes: con la policía buscándote, a pie y con un arma de fuego en la mano, Intro junto a alguien de la calle lo
  agarra. Te sigue pegad[o|a] a ti, la policía apenas dispara por no darle y no se acerca, pero tú vas más despacio y
  es un delito muy grave. Intro otra vez lo suelta; si pasa mucho rato, se te escapa.
- Remates: en el cuerpo a cuerpo, si a quien golpeas le queda poca vida y hay un coche al lado, lo estampas contra él:
  el golpe hace más daño y se oye.
- El perro policía: la aturdidora o el espray lo paran unos segundos, como a cualquiera (persecucion.py).

Los números y las frases están en los datos (evolucion.json, ajuste_combate_mas) y en el editor. Cada parte con su
opción (Opciones, Combate y dificultad). Solo sin conexión. Subsistema p.sis.combate_mas.
"""
from . import nucleo_estado as NE
from . import pacifismo
from . import contenido
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar

AJ = Ajustes("combate_mas", {
    "rehen_metros": 2.5, "rehen_segundos": 150, "rehen_velocidad": 0.7, "rehen_policia": 0.1, "rehen_delito": 6,
    "remate_vida": 35, "remate_metros": 2.5, "remate_dano": 1.6,
}, {
    "frases_rehen": [tr("Agarras a {nombre} y le pones el arma delante. «¡Que nadie se acerque!»")],
    "frases_suelta": [tr("Sueltas a {nombre}, que sale corriendo.")],
    "frases_escapa": [tr("{nombre} se te escurre y huye.")],
    "frases_remate": [tr("Le estampas contra el coche.")],
})


def _cfg(p, k, serie=True):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


@registrar
class CombateMas(Subsistema):
    nombre = "combate_mas"

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)
        self.rehen = None
        self._desde = 0.0

    def si(self, k):
        return _cfg(self.p, k) is not False and contenido.permite(self.p, "combate_mas")

    # ------------------------------------------------------------------ rehenes
    def intro(self):
        """partida.interactuar: agarrar o soltar a un rehén, o reducir a quien te ha atacado. Devuelve True si ha hecho algo."""
        p, j = self.p, self.j
        if self.rehen is not None:
            self.soltar()
            return True
        if p.sis.noqueo.intro():                                 # reducir a quien te ha atacado, o soltarle (noqueo.py)
            return True
        if not self.si("rehenes") or j.veh is not None or j.estrellas <= 0 or (p.arma() or {}).get("tipo") != "fuego":
            return False
        x, y = p.pos()
        cerca = [q for q in p.personas if not q.muerto and q.tipo == "civil" and q.dist(x, y) < AJ("rehen_metros")]
        if not cerca:
            return False
        if pacifismo.avisar(p):
            return False
        q = min(cerca, key=lambda q: q.dist(x, y))
        self.rehen, self._desde = q, p.t
        q.rehen = True
        q.estado = "quieto"
        p.son("dolor", xy=(q.x, q.y), vol=0.5, tono=q.tono)
        p.decir(AJ.frase("frases_rehen", nombre=q.nombre), True)
        p.delito(AJ("rehen_delito"), tr("tomar un rehén"), siempre=True)
        j.stats["rehenes"] = j.stats.get("rehenes", 0) + 1
        return True

    def soltar(self, frase="frases_suelta"):
        q, p = self.rehen, self.p
        self.rehen = None
        if q is None:
            return
        q.rehen = False
        if not NE.mantiene_calma(p, q):
            q.estado = "huye"
        p.decir(AJ.frase(frase, nombre=q.nombre), True)

    def _al_tiempo(self, minutos, dt=0.0):
        q, p = self.rehen, self.p
        if q is None or not dt:
            return
        if q.muerto or q not in p.personas or p.j.veh is not None or not self.si("rehenes"):
            self.rehen = None
            q.rehen = False
            return
        if p.t - self._desde > AJ("rehen_segundos"):
            self.soltar("frases_escapa")
            return
        x, y = p.pos()
        q.x, q.y = x + 0.6, y + 0.3                              # pegad[o|a] a ti

    def velocidad(self):
        return AJ("rehen_velocidad") if self.rehen is not None else 1.0

    def punteria_policia(self, e):
        """Con un rehén delante, la policía apenas dispara."""
        return AJ("rehen_policia") if self.rehen is not None and getattr(e, "tipo", "") == "policia" else 1.0

    # ------------------------------------------------------------------ remates
    def remate(self, o):
        """Factor del golpe cuerpo a cuerpo: contra un coche, a quien le queda poca vida."""
        p = self.p
        if not self.si("remates") or getattr(o, "salud_max", 0) <= 0:
            return 1.0
        if o.salud > o.salud_max * AJ("remate_vida") / 100:
            return 1.0
        if not any(not v.muerto and v.dist(o.x, o.y) < AJ("remate_metros") for v in getattr(p, "vehiculos", [])):
            return 1.0
        p.son("choque", xy=(o.x, o.y), ref=6, vol=0.7)
        p.decir(AJ.frase("frases_remate"))
        return AJ("remate_dano")


def opciones(si_no):
    return [si_no("rehenes", tr("Rehenes y escudo humano"),
                  tr("Con sí, que es lo de serie, con la policía buscándote, a pie y con un arma de fuego, Intro junto a alguien de la calle lo agarra: la policía apenas "
                     "dispara y no se acerca, pero vas más despacio y es un delito muy grave. Intro otra vez lo suelta. Con no, no se puede.")),
            si_no("remates", tr("Remates contra lo que hay alrededor"),
                  tr("Con sí, que es lo de serie, en el cuerpo a cuerpo, si a quien golpeas le queda poca vida y hay un coche al lado, lo estampas contra él y hace más daño. "
                     "Con no, un golpe es un golpe."))]
