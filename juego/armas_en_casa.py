"""Entrar armado en casa: lo que dice tu pareja, si vives en la suya y está, y cómo reaccionan tus hijos si te ven.

Tu pareja. La norma «nada de armas a la vista» de su casa (mudanza.py) solo cuenta si está en casa para verte. Un bate, una
navaja o cualquier otra arma blanca o contundente le arranca una queja, sin más. Con un arma de fuego o explosiva, la
primera vez te avisa; si lo repites, ya es una falta de las que acaban en la calle. El aviso se olvida pasados unos días.

Tus hijos. Si alguno vive en esa casa, está y no duerme, te ve: según su edad, el arma y cómo ha crecido (la confianza que os
tenéis y sus valores, familia_vida.py), se asusta, hace preguntas, se encara contigo o la quiere coger. Deja huella en cómo
crece y en lo que te quiere. Una vez al día cada uno, como mucho.

Opción «Entrar armado en casa»: según el arma, solo quejas, cualquier arma es una falta, o nadie dice nada. Subsistema
p.sis.armas_casa. Los números, las frases y las reacciones, en data/datos/pareja_dia.json (ajuste_armas_casa y
reacciones_arma_hijos). Solo sin conexión.
"""
import random

from . import relaciones_comun as RC
from .ajustes import Ajustes
from .familia_vida import crianza, sumar
from .i18n import tr
from .subsistemas import Subsistema, registrar

AJ = Ajustes("ajuste_armas_casa", {
    "aviso_dias": 30, "despierto_desde": 8, "despierto_hasta": 22, "carino_susto": 2,
}, {
    "frases_queja": [tr("{n} mira lo que llevas en la mano: «Deja eso en la entrada, anda. Aquí no te va a hacer falta.»")],
    "frases_aviso": [tr("{n} se queda mirando el arma: «En mi casa, eso no. Hoy te lo digo por las buenas. La próxima vez no habrá aviso.»")],
}, cero=("aviso_dias", "despierto_desde", "carino_susto"))

MODOS = ("segun_arma", "suave", "estricta", "no")
REACCION_SERIE = [{"id": "serie", "frases": [tr("{n} ve el arma que llevas y se queda muy quiet{o}.")], "efecto": {"confianza": -1}}]


def clase_de(p):
    """Lo que llevas en la mano: «fuego» (de fuego o explosiva), «blanca» (navajas, bates y demás) o "" (nada que asuste)."""
    if p.j.arma in ("", "punos", None):
        return ""
    return {"fuego": "fuego", "explosivo": "fuego", "cuerpo": "blanca"}.get(p.arma()["tipo"], "")


@registrar
class ArmasCasa(Subsistema):
    nombre = "armas_casa"

    def conectar(self, eventos):
        self.azar = random.Random()

    def modo(self):
        v = self.p.cfg["armas_casa"]
        return v if v in MODOS else MODOS[0]

    # ------------------------------------------------------------------ tu pareja, en su casa
    def norma(self, norma, pers):
        """Entras en su casa, está, y «nada de armas» es una de sus normas. Devuelve lo que dice, o "" si no hay nada que decir."""
        p, modo = self.p, self.modo()
        clase = clase_de(p)
        if not clase or modo == "no":
            return ""
        if modo == "estricta":
            return p.mud_falta(norma, pers, hablar=False)
        if clase == "blanca" or modo == "suave":
            return RC.frase(AJ.lista("frases_queja"), pers, rng=self.azar)
        avisos = p.mud().setdefault("aviso_arma", {})
        antes = avisos.get(pers["id"])
        avisos[pers["id"]] = p.dia
        if antes is None or p.dia - int(antes) > AJ("aviso_dias"):
            p.son("casa_pareja_enfado", cat="interfaz", vol=0.6)
            return RC.frase(AJ.lista("frases_aviso"), pers, rng=self.azar)
        return p.mud_falta(norma, pers, hablar=False)

    # ------------------------------------------------------------------ tus hijos
    def _te_ven(self, l):
        """Los hijos que viven en esa casa, están en ella y te ven entrar."""
        p = self.p
        hora = int(p.reloj // 60) % 24
        if not AJ("despierto_desde") <= hora < AJ("despierto_hasta"):
            return []
        return [h for h in p.fam_hijos() if p.fam_en_casa(h, l) and not p.sis.instituto.no_esta(h)]

    def _reaccion(self, h, clase):
        """Una de las reacciones de los datos que valen para su edad, el arma y su carácter; antes, las más concretas."""
        etapa, c = self.p.fam_etapa(h)["id"], crianza(h)
        valen = []
        for r in RC.datos(self.p, "reacciones_arma_hijos") or REACCION_SERIE:
            if r.get("etapas") and etapa not in r["etapas"] or r.get("arma") and r["arma"] != clase:
                continue
            rasgo = r.get("rasgo")
            if rasgo and not float(r.get("desde", 0)) <= c.get(rasgo, 50) <= float(r.get("hasta", 100)):
                continue
            valen.append(r)
        concretas = [r for r in valen if r.get("rasgo")]
        return self.azar.choice(concretas or valen) if valen else None

    def hijos_al_entrar(self, l):
        """Entras en casa con un arma en la mano: lo que hace el hijo que te ve. "" si nadie te ve."""
        p = self.p
        clase = clase_de(p)
        if not clase or self.modo() == "no" or p.en_servidor or not p.fam_activa():
            return ""
        for h in self._te_ven(l):
            if h.get("arma_vista") == p.dia:
                continue
            r = self._reaccion(h, clase)
            if r is None:
                continue
            h["arma_vista"] = p.dia
            sumar(h, r.get("efecto"))
            if r.get("susto"):
                h["carino"] = max(0.0, min(100.0, float(h.get("carino", 50)) - AJ("carino_susto")))
            return RC.frase(r.get("frases"), h, rng=self.azar)
        return ""


def opciones(si_no, lista_p, D):
    return [lista_p("armas_casa", tr("Entrar armado en casa"),
                    {"segun_arma": tr("según el arma"), "suave": tr("solo quejas"), "estricta": tr("cualquier arma es una falta"), "no": tr("nadie dice nada")},
                    tr("Lo que pasa si entras con un arma en la mano y hay alguien para verte. Con según el arma, que es lo de serie, si vives en casa de tu pareja y no "
                       "quiere armas, un bate o una navaja solo le arrancan una queja; con un arma de fuego te avisa la primera vez, y si lo repites es una falta. Tus "
                       "hijos también reaccionan, según su edad y su carácter. Con solo quejas, tu pareja nunca lo cuenta como falta. Con cualquier arma es una falta, "
                       "no avisa antes, lleves lo que lleves. Con nadie dice nada, ni tu pareja ni tus hijos lo miran. Guarda el arma antes de entrar y no pasa nada."))]
