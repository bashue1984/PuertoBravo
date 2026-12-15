"""El palmarés de cada vehículo (issue 158): las carreras que ha ganado, legales e ilegales, y cuáles.

- Se apunta al ganar con él: las carreras de siempre, las aéreas, las regatas y las de los mods (trabajos.py), y las
  carreras ilegales de la noche y los piques de los talleres (carreras_ilegales.py). Cuenta en cualquier vehículo que
  lleves, también uno robado; no en los de una misión o un trabajo ni en los alquilados.
- Va con el vehículo, como sus mejoras: v.palmares = {"legales": {carrera: veces}, "ilegales": {sitio: veces}}. Se guarda
  en su ficha (realismo.averias_a_dict), y así viaja al garaje, a la partida guardada y al servidor en línea. Tu barco lo
  lleva en su ficha de j.barcos, como sus mejoras del astillero.
- El desguace paga más por él: cada carrera legal suma un por ciento, cada pique otro (más ante el receptador del mercado
  negro, que busca coches con fama en la calle), y repetir la misma carrera cuenta cada vez menos; con un tope en por
  ciento y otro en euros. Al tasarlo y al venderlo se dice.
- Un coche robado con piques ganados es conocido: en una carrera ilegal la policía aparece más, y una patrulla que pasa
  cerca puede reconocerlo y buscarte.

Las cifras y las frases están en vida.json, sección desguace (las que empiezan por palmares_ y frases_palmares_), y en el
editor. Dos opciones en Movimiento y conducción: palmares_valor y palmares_policia. Subsistema p.sis.palmares.
"""
import random

from .i18n import tr
from .desguace import AJ, robado
from .subsistemas import Subsistema, registrar

TIPOS = ("legales", "ilegales")
_AZAR = random.Random()                                         # sus tiradas no tocan el azar del resto del juego


def limpio(crudo):
    """El palmarés tal como se guarda, de lo que venga (una partida, el servidor, un mod): solo lo que tiene sentido."""
    out = {}
    if not isinstance(crudo, dict):
        return out
    for t in TIPOS:
        d = crudo.get(t)
        if not isinstance(d, dict):
            continue
        bien = {}
        for k, n in d.items():
            if not isinstance(k, str) or not k or isinstance(n, bool):
                continue
            try:
                n = int(n)
            except (TypeError, ValueError, OverflowError):
                continue
            if n > 0:
                bien[k] = n
        if bien:
            out[t] = bien
    return out


def cuenta(pal, tipo):
    return sum((pal or {}).get(tipo, {}).values())


def a_dict(v, d):
    """Con la ficha del vehículo que se guarda (realismo.averias_a_dict)."""
    pal = limpio(getattr(v, "palmares", None))
    if pal:
        d["palmares"] = pal


def de_dict(v, d):
    v.palmares = limpio(d.get("palmares"))


def carreras_txt(n):
    return tr("una carrera") if n == 1 else tr("{n} carreras").format(n=n)


def piques_txt(n):
    return tr("un pique") if n == 1 else tr("{n} piques").format(n=n)


def peso(veces):
    """Lo que cuentan las victorias en una misma carrera: la primera entera y cada una de las siguientes una parte de la
    anterior (palmares_repetida_pct). Así repetir siempre la misma rinde cada vez menos."""
    r = max(0.0, min(1.0, AJ("palmares_repetida_pct") / 100.0))
    if r >= 1.0:
        return float(veces)
    return (1.0 - r ** veces) / (1.0 - r)


def extra_pct(pal, receptador=False):
    """Cuánto sube el precio, por ciento, sin pasar del tope."""
    pil = AJ("palmares_receptador_pct") if receptador else AJ("palmares_ilegal_pct")
    n = (sum(peso(x) for x in pal.get("legales", {}).values()) * AJ("palmares_legal_pct")
         + sum(peso(x) for x in pal.get("ilegales", {}).values()) * pil)
    return min(AJ("palmares_tope_pct"), n)


def opciones(si_no, D):
    return [si_no("palmares_valor", tr("El palmarés de tus vehículos sube su valor"),
                  tr("Cada vehículo apunta las carreras que gana contigo: las legales, también las aéreas, las regatas y las de los mods, y los piques y "
                     "carreras ilegales de la noche, cada una con su nombre. Lo consultas en el móvil, en Mis vehículos, con Intro sobre el vehículo, en "
                     "Palmarés. Con sí, que es lo de serie, al ganar se dice que suma una más, y el desguace paga más por un vehículo con victorias: un poco "
                     "por cada carrera y cada pique, más por los piques si hoy lo busca el receptador del mercado negro, cada vez menos por repetir la misma "
                     "carrera y con un tope. Al tasarlo y al venderlo te dicen lo que ha ganado. Con no, el palmarés se sigue apuntando, pero no cuenta en el "
                     "precio ni se dice al ganar.")),
            si_no("palmares_policia", tr("Los piques ganados hacen tu coche robado más reconocible"),
                  tr("Con sí, que es lo de serie, un coche robado que ha ganado piques o carreras ilegales es conocido: en una carrera ilegal la policía "
                     "aparece más cuantos más piques lleva, y una patrulla que pase cerca puede reconocerlo y buscarte. Con un coche tuyo, comprado o "
                     "mejorado en un taller, no pasa. Con no, da igual lo que haya ganado."),
                  depende=D("sin_policia", cuando=lambda c: not c["sin_policia"]))]


@registrar
class Palmares(Subsistema):
    nombre = "palmares"

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)
        self._reloj = 0.0

    def si(self, k):
        try:
            return bool(self.p.cfg[k])
        except (KeyError, TypeError, AttributeError):
            return True

    # ------------------------------------------------------------------ de qué vehículo
    def _barco_propio(self, v):
        b = getattr(self.j, "barco_actual", None)
        return b if v is not None and v is self.j.veh and v.modelo.get("barco") and isinstance(b, dict) else None

    def de(self, cosa):
        """El palmarés de un vehículo o de su ficha (un garaje, el servidor, un barco amarrado)."""
        if isinstance(cosa, dict):
            return limpio(cosa.get("palmares"))
        b = self._barco_propio(cosa)
        return limpio(b.get("palmares") if b is not None else getattr(cosa, "palmares", None))

    def cuenta_vale(self, v):
        """¿Se apunta una victoria con este vehículo? No con uno de una misión o un trabajo, ni con uno alquilado."""
        return v is not None and not v.tag and not getattr(v, "alquilado", False) and not getattr(v, "de_trabajo", False)

    # ------------------------------------------------------------------ al ganar
    def ganada(self, tipo, clave):
        """Has ganado una carrera («legales») o un pique («ilegales») en `clave` (la carrera o el sitio de salida) con el
        vehículo que llevas. Lo apunta y devuelve lo que se dice, con un espacio delante, o cadena vacía."""
        v = self.j.veh
        if tipo not in TIPOS or not clave or not self.cuenta_vale(v):
            return ""
        pal = self.de(v)
        d = pal.setdefault(tipo, {})
        d[str(clave)] = int(d.get(str(clave), 0)) + 1
        v.palmares = pal
        b = self._barco_propio(v)
        if b is not None:
            b["palmares"] = limpio(pal)
        if not self.si("palmares_valor"):
            return ""
        if tipo == "legales":
            return " " + AJ.frase("frases_palmares_suma_carrera", vehiculo=v.nombre, carreras=carreras_txt(cuenta(pal, "legales")))
        return " " + AJ.frase("frases_palmares_suma_pique", vehiculo=v.nombre, piques=piques_txt(cuenta(pal, "ilegales")))

    # ------------------------------------------------------------------ el precio
    def receptador(self, v, l):
        return l is not None and bool(self.p.prima_receptador(v, l))

    def extra(self, v, base, l=None):
        """Lo que sube el palmarés lo que paga el desguace por `v`, sobre lo que pagaría sin él (`base`)."""
        if not self.si("palmares_valor") or base <= 0:
            return 0
        pal = self.de(v)
        if not pal:
            return 0
        n = base * extra_pct(pal, self.receptador(v, l)) / 100.0
        return int(min(AJ("palmares_tope_euros"), n))

    def frase_tasar(self, v, l=None):
        """Lo que dice quien compra al tasar un vehículo con palmarés; cadena vacía si no tiene o si no cuenta."""
        if not self.si("palmares_valor"):
            return ""
        pal = self.de(v)
        c, i = cuenta(pal, "legales"), cuenta(pal, "ilegales")
        rng = random.Random(f"{v.modelo['id']}-{c}-{i}")           # la misma cada vez que se lee la opción
        if i and self.receptador(v, l):
            return AJ.frase("frases_palmares_receptador", rng=rng, carreras=carreras_txt(c), piques=piques_txt(i))
        if c and i:
            return AJ.frase("frases_palmares", rng=rng, carreras=carreras_txt(c), piques=piques_txt(i))
        if c:
            return AJ.frase("frases_palmares_carreras", rng=rng, carreras=carreras_txt(c))
        if i:
            return AJ.frase("frases_palmares_piques", rng=rng, piques=piques_txt(i))
        return ""

    # ------------------------------------------------------------------ la ficha
    def ficha_txt(self, cosa):
        """El palmarés en frases, para la ficha del vehículo."""
        pal = self.de(cosa)
        c, i = cuenta(pal, "legales"), cuenta(pal, "ilegales")
        if not c and not i:
            return tr("Palmarés: todavía no ha ganado ninguna carrera.")
        if c and i:
            partes = [tr("Palmarés: ha ganado {carreras} y {piques}.").format(carreras=carreras_txt(c), piques=piques_txt(i))]
        elif c:
            partes = [tr("Palmarés: ha ganado {carreras}.").format(carreras=carreras_txt(c))]
        else:
            partes = [tr("Palmarés: ha ganado {piques}.").format(piques=piques_txt(i))]
        nombres = {x.get("id"): x.get("nombre") for x in (self.p.datos.get("carreras") or []) if isinstance(x, dict)}
        if c:
            partes.append(tr("Carreras: {lista}.").format(lista=self._lista(pal["legales"], lambda k: nombres.get(k) or k)))
        if i:
            partes.append(tr("Piques: {lista}.").format(lista=self._lista(pal["ilegales"], self._sitio)))
        return " ".join(partes)

    def _sitio(self, k):
        l = self.p.lug(k)
        return l.nombre if l is not None else tr("un sitio que ya no está")

    @staticmethod
    def _lista(d, nombre):
        trozos = [(tr("{nombre}, {n} veces").format(nombre=nombre(k), n=n) if n > 1 else nombre(k)) for k, n in sorted(d.items(), key=lambda e: -e[1])]
        return "; ".join(trozos)

    # ------------------------------------------------------------------ la policía
    def conocido(self, v):
        """Los piques de un coche robado, si la opción los hace contar; 0 si no."""
        if v is None or not self.si("palmares_policia") or not robado(v) or getattr(self.p, "en_servidor", False):
            return 0
        return cuenta(self.de(v), "ilegales")

    def factor_policia(self, v):
        """Cuánto más aparece la policía en una carrera ilegal con este coche."""
        n = self.conocido(v)
        return 1.0 + min(AJ("palmares_policia_tope"), n * AJ("palmares_policia_pct")) / 100.0 if n else 1.0

    def prob_reconocer(self, v):
        n = self.conocido(v)
        return min(AJ("palmares_reconocer_tope"), n * AJ("palmares_reconocer_pct")) if n else 0.0

    def _al_tiempo(self, minutos=0, dt=0.0):
        self._reloj += dt
        if self._reloj < AJ("palmares_reconocer_cada"):
            return
        self._reloj = 0.0
        self.mirar_patrulla()

    def mirar_patrulla(self, azar=_AZAR):
        """Una patrulla cerca puede reconocer el coche robado de los piques. Una vez al día por coche. Devuelve si lo ha hecho."""
        p, v = self.p, self.j.veh
        prob = self.prob_reconocer(v)
        if not prob or p.cfg["sin_policia"] or self.j.estrellas > 0 or getattr(v, "palmares_visto", None) == p.dia:
            return False
        if not p._policia_mirando(AJ("palmares_reconocer_radio")) or azar.random() * 100 >= prob:
            return False
        v.palmares_visto = p.dia
        p.son("sirena", vol=0.8)
        p.decir(AJ.frase("frases_palmares_policia", rng=azar, vehiculo=v.nombre), True)
        if AJ.entero("palmares_reconocer_busqueda") > 0:
            p.poner_busqueda(AJ.entero("palmares_reconocer_busqueda"))
        return True
