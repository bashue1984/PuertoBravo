"""Asaltos a casas y a comercios que puedes parar: gente armada en la puerta de un sitio del mapa.

Son sucesos callejeros de la clase «atraco» o «banda» con «en_lugar», los tipos de sitio donde pasan (vida.json, sucesos):
una casa, una tienda, o un sitio grande con más gente y mejor armada. Este módulo elige el sitio, pone su nombre en las
frases ({lugar}) y, si les paras los pies, además del premio sube lo que piensa de ti el barrio. Tumbarles, reducirles con
Intro y esperar a la policía, o llamar al 112, funciona como con cualquiera que te ataca (noqueo.py): están asaltando a
alguien, así que pararles es legítima defensa y no te buscan por ello.

Opción «asaltos_locales»: nunca, pocos, normales o muchos. Solo sin conexión: en un servidor, la calle es de todos."""
import math
import random

from .ajustes import Ajustes
from .i18n import tr
from .subsistemas import Subsistema, registrar

GRADOS = ("nunca", "pocos", "normales", "muchos")

AJ = Ajustes("asaltos_locales", {
    "metros_min": 25, "metros_max": 170, "puerta": 6, "pocos": 0.4, "muchos": 2.5, "opinion_barrio": 6, "prestigio": 2,
}, {
    "frases_barrio": [tr("En el barrio no se habla de otra cosa: ya saben a quién deberle una.")],
    "frases_tuyo": [tr("Era lo tuyo lo que asaltaban. Se correrá la voz de que contigo no se juega.")],
}, cero=("opinion_barrio", "prestigio", "metros_min"))


@registrar
class Asaltos(Subsistema):
    nombre = "asaltos"

    def __init__(self, p):
        super().__init__(p)
        self.lugar = None                        # el sitio del asalto de ahora

    def grado(self):
        g = self.p.cfg["asaltos_locales"]
        return g if g in GRADOS else "normales"

    def cerca(self, s):
        """Los sitios de los tipos de ese suceso a los que llegas a tiempo."""
        p = self.p
        x, y = p.pos()
        tipos = s.get("en_lugar") if isinstance(s.get("en_lugar"), list) else [s.get("en_lugar")]
        return [l for l in p.mundo.lugares.values() if l.tipo in tipos and AJ("metros_min") <= math.hypot(l.x - x, l.y - y) <= AJ("metros_max")]

    def vale(self, s):
        p = self.p
        return self.grado() != "nunca" and p.sis.sucesos_entorno.sin_conexion() and bool(self.cerca(s))

    def peso(self):
        g = self.grado()
        return AJ(g) if g in ("pocos", "muchos") else 1.0

    def sitio(self, s):
        """Elige el sitio y devuelve un punto a su puerta, o None si no hay ninguno cerca."""
        sitios = self.cerca(s)
        if not sitios:
            return None
        self.lugar = l = random.choice(sitios)
        r = AJ("puerta")
        return self.p.mundo.punto_libre(l.x + random.uniform(-r, r), l.y + random.uniform(-r, r))

    def texto(self, s, frase):
        """La frase de ese suceso con el nombre del sitio."""
        if not s.get("en_lugar") or self.lugar is None:
            return frase
        return str(frase).replace("{lugar}", self.p.nombre_lugar(self.lugar))

    def al_ganar(self, s):
        """Les has parado los pies: lo agradecen el dueño y el barrio. Devuelve la frase, o "" si no era un asalto a un sitio."""
        l = self.lugar
        if not s.get("en_lugar") or l is None:
            return ""
        p = self.p
        for g in p.gr_de_barrio(p.cm_barrio(l.x, l.y)):
            p.gr_cambiar(g["id"], AJ("opinion_barrio"))
        p.cambiar_ciudadania(AJ("prestigio"))
        p.j.stats["asaltos_parados"] = p.j.stats.get("asaltos_parados", 0) + 1
        frase = self.texto(s, s.get("gracias") or "")
        return (frase + " " + AJ.frase("frases_tuyo" if l.id in p.j.propiedades else "frases_barrio")).strip()


def opciones(si_no, lista_p, D):
    return [lista_p("asaltos_locales", tr("Asaltos a casas y comercios"),
                    {"nunca": tr("nunca"), "pocos": tr("pocos"), "normales": tr("normales"), "muchos": tr("muchos")},
                    tr("Uno de los sucesos callejeros: alguien asalta una casa o un comercio de los del mapa, y se te dice cuál y hacia dónde queda. Si vas, puedes echarles a golpes o a tiros, "
                       "tumbarles y reducirles hasta que llegue la policía, o llamar al 112. Pararles es legítima defensa: no te buscan por ello. En una casa son uno o dos; en un sitio grande, más y mejor "
                       "armados. Te lo agradecen con una recompensa, y el barrio te aprecia más. Con normales, que es lo de serie, salen de vez en cuando entre los demás sucesos; con nunca, ninguno. "
                       "Solo sin conexión."), depende=D("sucesos"))]
