"""Los grupos de la ciudad, cada uno con su opinión de ti (1.8.3). Opción «Grupos de la ciudad» (Opciones, La calle:
gente, policía y bandas): sí, que es lo de serie, o no.

Pescadores, moteros, estudiantes, feligreses, comerciantes, taxistas... (la lista está en los datos): cada grupo tiene
sus barrios, lo que le gusta y lo que no de lo que haces (los sucesos: un atraco en su barrio, una buena acción, un
homicidio...) y sus frases. Al entrar en su zona te dicen lo que piensan («Los pescadores te tienen respeto»). Según su
opinión, te saludan, te fían en sus comercios y te cobran menos, te avisan de dónde está la policía cuando te buscan,
no corren a denunciarte si te ven (testigos.py), o te dan la espalda y te cobran más. Lo que pasa en su barrio cuenta
entero; lo de fuera, menos. Puedes hacerle un favor a un grupo desde el móvil, pero ayudar a uno puede enfadar a su
rival. Con los días, la opinión vuelve poco a poco a ser la de siempre. Igual para protagonistas hombres y mujeres. En un
servidor en línea no hay grupos.

Los números y las frases están en data/datos/crimen_memoria.json (sección grupos_ciudad_ajustes); los grupos, en la
sección grupos_ciudad.
"""
from .i18n import tr
import math
import random

from .ajustes import Ajustes
from .gente import saludos_de_la_hora
from .crimen_memoria import pares, huecos, may, activo_aqui

AJ = Ajustes("grupos_ciudad_ajustes", {
    "inicial": 0, "fuera_factor": 0.3, "respeto": 40, "aprecio": 15, "desconfianza": -15, "desprecio": -40,
    "precio_aprecio": 8, "precio_desprecio": 12, "aviso_cada": 40, "aviso_metros": 250, "favor_sube": 12, "favor_rival": 6,
    "vuelve_dia": 2, "fiado": 150, "entrar_cada": 240, "testigo_respeto": 1.0,
}, {
    "frases_respeto": [tr("{Grupo} te tienen respeto.")],
    "frases_aprecio": [tr("{Grupo} te miran con buenos ojos.")],
    "frases_neutral": [tr("{Grupo} ni te miran: para ellos eres uno más.")],
    "frases_desconfianza": [tr("{Grupo} desconfían de ti.")],
    "frases_desprecio": [tr("{Grupo} te dan la espalda al verte pasar.")],
    "frases_aviso": [tr("Alguien de {grupo} te avisa en voz baja: «{policia}»")],
    "frases_favor": [tr("{favor}. {Grupo} te lo agradecen.")],
    "frases_favor_rival": [tr("A {rival} no les ha gustado nada que ayudes a {grupo}.")],
}, cero=("inicial", "fuera_factor", "precio_aprecio", "precio_desprecio", "favor_rival", "vuelve_dia", "fiado", "testigo_respeto"), negativos=("inicial", "desconfianza", "desprecio"))

# Cada grupo: {"id", "nombre" (con artículo: «los pescadores»), "barrios" (identificadores), "gusta" (líneas «suceso=peso»:
# buena_accion=4, homicidio=-8...), "rival" (el grupo al que no le gusta que le ayudes), "favor" (lo que haces por ellos),
# "favor_euros", "favor_horas", "frases_saludo"}
GRUPOS_SERIE = [
    {"id": "pescadores", "nombre": tr("los pescadores"), "barrios": ["puerto"], "gusta": ["buena_accion=4", "homicidio=-8", "atraco_local=-4", "disparos=-3"],
     "rival": "", "favor": tr("Echas una mano descargando cajas en la lonja"), "favor_euros": 0, "favor_horas": 2,
     "frases_saludo": [tr("Un pescador te saluda desde su barca.")]},
]
GRUPOS = [dict(g) for g in GRUPOS_SERIE]


def _textos(v):
    return [str(x) for x in v if str(x).strip()] if isinstance(v, list) else []


def _num(v, serie):
    try:
        return float(v)
    except (TypeError, ValueError):
        return serie


def configurar(datos):
    lista = [g for g in (datos.get("grupos_ciudad") or []) if isinstance(g, dict) and g.get("id") and g.get("nombre")]
    GRUPOS[:] = [{"id": str(g["id"]), "nombre": str(g["nombre"]), "barrios": _textos(g.get("barrios")), "gusta": _textos(g.get("gusta")),
                  "rival": str(g.get("rival") or ""), "favor": str(g.get("favor") or ""), "favor_euros": max(0, int(_num(g.get("favor_euros"), 0))),
                  "favor_horas": max(0.0, _num(g.get("favor_horas"), 1.0)), "frases_saludo": _textos(g.get("frases_saludo"))}
                 for g in lista] or [dict(g) for g in GRUPOS_SERIE]


def activo(p):
    return bool(p.cfg["grupos_ciudad"]) and activo_aqui(p)


def grupo_def(gid):
    return next((g for g in GRUPOS if g["id"] == gid), None)


class GruposCiudad:
    """Mixin de Partida."""

    def gr_opinion(self, gid):
        return float(self.cm()["grupos"].get(gid, AJ("inicial")))

    def gr_cambiar(self, gid, n):
        if not n:
            return
        d = self.cm()["grupos"]
        d[gid] = max(-100.0, min(100.0, self.gr_opinion(gid) + n))

    def gr_tramo(self, v):
        if v >= AJ("respeto"):
            return "respeto"
        if v >= AJ("aprecio"):
            return "aprecio"
        if v <= AJ("desprecio"):
            return "desprecio"
        if v <= AJ("desconfianza"):
            return "desconfianza"
        return "neutral"

    def gr_de_barrio(self, b):
        if not activo(self) or not b:
            return []
        return [g for g in GRUPOS if b["id"] in g["barrios"]]

    def gr_suceso(self, tipo, b):
        """Lo que hace un suceso a la opinión de cada grupo: entero en su barrio, menos fuera."""
        if not activo(self):
            return
        for g in GRUPOS:
            peso = pares(g["gusta"]).get(tipo)
            if not peso:
                continue
            dentro = b is not None and b["id"] in g["barrios"]
            self.gr_cambiar(g["id"], peso * (1.0 if dentro else AJ("fuera_factor")))

    def gr_factor_barrio(self, b):
        """De -1 a 1: cuánto te aprecian los grupos de un barrio (para los testigos que no corren)."""
        gs = self.gr_de_barrio(b)
        if not gs:
            return 0.0
        v = max(self.gr_opinion(g["id"]) for g in gs) if any(self.gr_opinion(g["id"]) > 0 for g in gs) else min(self.gr_opinion(g["id"]) for g in gs)
        return max(-1.0, min(1.0, v / 100.0)) * AJ("testigo_respeto")

    def gr_trato(self):
        """Multiplica los precios de los comercios del barrio: menos donde te aprecian, más donde te dan la espalda."""
        gs = self.gr_de_barrio(self.cm_barrio())
        if not gs:
            return 1.0
        tramos = [self.gr_tramo(self.gr_opinion(g["id"])) for g in gs]
        if any(t in ("respeto", "aprecio") for t in tramos):
            return 1.0 - AJ("precio_aprecio") / 100.0
        if any(t == "desprecio" for t in tramos):
            return 1.0 + AJ("precio_desprecio") / 100.0
        return 1.0

    def gr_fiado(self):
        """Lo que te fían en los comercios del barrio de un grupo que te tiene respeto."""
        gs = self.gr_de_barrio(self.cm_barrio())
        return AJ.entero("fiado") if any(self.gr_tramo(self.gr_opinion(g["id"])) == "respeto" for g in gs) else 0

    def gr_frase(self, g):
        t = self.gr_tramo(self.gr_opinion(g["id"]))
        frase = huecos(AJ.frase("frases_" + t), "h", grupo=g["nombre"], Grupo=may(g["nombre"]))
        saludos = saludos_de_la_hora(g.get("frases_saludo") or (), self.reloj // 60 % 24) if t in ("respeto", "aprecio") else []
        if saludos:
            frase += " " + random.choice(saludos)
        return frase

    # ------------------------------------------------------------------ cada segundo
    def gr_revisar(self):
        if not activo(self) or self.mundo.tipo == "mar" or self.sis.cara_tapada.no_te_conocen():      # al descubrirte, te saludan
            return
        b = self.cm_barrio()
        bid = b["id"] if b else None
        if bid != getattr(self, "_gr_barrio", None):
            self._gr_barrio = bid
            dicho = self.cm()["grupos_dicho"]
            ahora = self.cm_ahora()
            for g in self.gr_de_barrio(b):
                if self.gr_tramo(self.gr_opinion(g["id"])) == "neutral":
                    continue                                     # si ni fu ni fa, no dicen nada: no saturar
                if ahora - float(dicho.get(g["id"], -1e9)) >= AJ("entrar_cada"):
                    dicho[g["id"]] = ahora
                    self.decir(self.gr_frase(g))
        if self.j.estrellas and b is not None:
            self._gr_aviso(b)

    def _gr_aviso(self, b):
        """Con la policía detrás, en la zona de un grupo que te aprecia: alguien te dice dónde está la patrulla."""
        if self.t - getattr(self, "_gr_t_aviso", -999.0) < AJ("aviso_cada"):
            return
        gs = [g for g in self.gr_de_barrio(b) if self.gr_tramo(self.gr_opinion(g["id"])) in ("respeto", "aprecio")]
        if not gs:
            return
        x, y = self.pos()
        cand = [(v.x, v.y) for v in self.vehiculos if self.es_patrulla(v) and not v.muerto]
        cand += [(q.x, q.y) for q in self.personas if q.tipo == "policia" and not q.muerto]
        cand = [c for c in cand if math.hypot(c[0] - x, c[1] - y) <= AJ("aviso_metros")]
        if not cand:
            return
        self._gr_t_aviso = self.t
        c = min(cand, key=lambda c: math.hypot(c[0] - x, c[1] - y))
        policia = self.situar(c[0], c[1], tr("La policía está"))
        self.son("murmullo", vol=0.6)
        self.decir(AJ.frase("frases_aviso", grupo=random.choice(gs)["nombre"], policia=policia + "."))

    def dia_grupos(self):
        """Con los días, lo bueno y lo malo se olvida un poco."""
        if not activo(self):
            return
        d = self.cm()["grupos"]
        base = AJ("inicial")
        for gid in list(d):
            v = float(d[gid])
            paso = AJ("vuelve_dia")
            d[gid] = v - min(paso, v - base) if v > base else v + min(paso, base - v)

    def gr_favor(self, g):
        """Le haces un favor a un grupo: sube su opinión y baja la de su rival."""
        if g["favor_euros"] and not self.pagar(g["favor_euros"]):
            return False
        if g["favor_horas"]:
            self.pasar_horas(g["favor_horas"])
        self.gr_cambiar(g["id"], AJ("favor_sube"))
        self.son("prestigio", cat="interfaz", vol=0.5)
        t = huecos(AJ.frase("frases_favor"), "h", favor=g["favor"] or tr("Les echas una mano"), grupo=g["nombre"], Grupo=may(g["nombre"]))
        rival = grupo_def(g.get("rival"))
        if rival is not None and AJ("favor_rival"):
            self.gr_cambiar(rival["id"], -AJ("favor_rival"))
            t += " " + AJ.frase("frases_favor_rival", rival=rival["nombre"], grupo=g["nombre"])
        self.decir(t, True)
        return True

    def gr_txt(self, g):
        v = self.gr_opinion(g["id"])
        t = self.gr_tramo(v)
        nombres = {"respeto": tr("te tienen respeto"), "aprecio": tr("te aprecian"), "neutral": tr("ni fu ni fa"), "desconfianza": tr("desconfían de ti"),
                   "desprecio": tr("te dan la espalda")}
        return tr("{grupo}: {que}").format(grupo=may(g["nombre"]), que=nombres[t])
