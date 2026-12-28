"""Cuánto tarda la policía en un atraco y cuánto botín hay, con grados. Subsistema p.sis.alarma_golpes.

Dos opciones (Opciones, La calle: gente, policía y bandas), las dos apagadas de serie:

- «La alarma en los atracos» (golpes_alarma). Con «margen», cuanto más limpio sea el trabajo, más tarda la policía: cuentan
  los tiros que se oyen, la gente que sale herida, los testigos, los agentes de la zona, lo que te entretienes, el apagón y
  la hora. En un local pequeño sin guardia, un trabajo redondo puede quedar sin que nadie llame. Con «sin_margen», la alarma
  salta nada más empezar y ni el vigilante ni el plan de entrada la retrasan. El juego dice siempre por qué.
- «El botín de los atracos» (golpes_botin). Más dinero en las cajas y, a cambio, más nivel de búsqueda y más tiempo sin que
  te vean para despistar a la policía, sobre todo en los sitios grandes (bancos, casinos y joyerías).

Se combinan con lo demás: el retraso se suma al del vigilante y al plan de entrada (golpes.py, reconocimiento.py), el tope de
nivel de la localidad manda (policia_mapa.py), y cómo te detienen y lo que te cae siguen en policia_golpes.py. El asalto a un
proveedor no cambia: allí no viene la policía y tiene sus propias consecuencias (atracos.py). En un servidor en línea no
cuenta: el botín y la policía los lleva él. Los números y las frases, en policia_golpes.json, sección alarma_golpes.
"""
import random

from . import golpes_comun as C
from .ajustes import Ajustes, quien_es
from .i18n import tr
from .subsistemas import Estado, Subsistema, registrar

ALARMAS = ("como_ahora", "margen", "sin_margen")
BOTINES = ("como_ahora", "alto", "muy_alto")
MISIONES = ("atraco_local", "atraco_banco")

AJ = Ajustes("alarma_golpes", {
    # con margen: los segundos de más de un trabajo del todo limpio, según el sitio
    "margen_local": 60, "margen_guardia": 50, "margen_grande": 40, "margen_minimo": 5,
    "redondo_desde": 90, "redondo_pct": 45, "redondo_nivel": 2,
    # lo que resta y lo que suma a la limpieza, de 0 a 100
    "tiro": 6, "tiros_tope": 45, "herido": 25, "heridos_tope": 50, "testigo": 7, "testigos_tope": 35, "agente": 60,
    "alarma_antes": 30, "lento_cada": 3, "lento_tope": 25, "apagon": 30, "noche": 10,
    "testigos_metros": 25, "agentes_metros": 70, "tiempo_libre": 75, "ruido_segundos": 60, "noche_desde": 0, "noche_hasta": 6,
    # sin margen
    "sin_margen_alarma": 6, "sin_margen_llegan": 12, "sin_margen_patrulla": 1.5,
    # el botín, por ciento del normal; los niveles de búsqueda de más, y por ciento de más de tiempo para despistar
    "botin_alto": 160, "botin_muy_alto": 250,
    "nivel_alto": 0, "nivel_muy_alto": 1, "nivel_grande_alto": 1, "nivel_grande_muy_alto": 1,
    "despiste_alto": 15, "despiste_muy_alto": 35, "despiste_grande_alto": 40, "despiste_grande_muy_alto": 90,
}, {
    "tipos_grandes": ["banco", "casino", "joyeria"],
    "frases_limpio": [tr("Trabajo limpio: sin ruido, sin testigos y sin entretenerte. Tardarán en dar el aviso."),
                      tr("Nadie ha oído nada ni ha visto nada. La llamada a la policía tardará.")],
    "frases_regular": [tr("Tienes algo de margen, pero podía ser más: {motivos}."), tr("Alguien acabará llamando antes de lo que te gustaría: {motivos}.")],
    "frases_ya": [tr("La policía viene ya, sin margen: {motivos}."), tr("Ni un minuto de ventaja: {motivos}.")],
    "frases_nadie": [tr("Un golpe redondo: ni ruido ni testigos. Nadie ha llamado a la policía."),
                     tr("Ha salido redondo. Cuando se den cuenta, estarás muy lejos: nadie da el aviso.")],
    "frases_salta": [tr("Se acabó el margen: han dado el aviso y la policía viene a por ti."), tr("Ya han llamado. La policía sale a buscarte.")],
    "frases_tiro_espera": [tr("Ese tiro lo ha oído todo el barrio: se acabó la ventaja."), tr("Con ese disparo te delatas: la policía deja de tardar.")],
    "frases_sin_margen": [tr("La alarma salta nada más empezar. La policía está de camino: date prisa."),
                          tr("Alguien ha pulsado la alarma en cuanto has sacado el arma. No va a haber margen.")],
    "frases_botin": [tr("Es mucho dinero, y te buscan con más ganas: te costará más despistarlos."),
                     tr("Con lo que te llevas, la policía no lo va a dejar correr: tendrás que pasar más tiempo sin que te vean.")],
    "motivo_tiros": [tr("se han oído los tiros")],
    "motivo_heridos": [tr("ha salido gente herida")],
    "motivo_testigos": [tr("hay gente mirando")],
    "motivo_agentes": [tr("había policía cerca")],
    "motivo_alarma": [tr("la alarma ha saltado antes de tiempo")],
    "motivo_lento": [tr("te has entretenido demasiado")],
    "motivo_buscado": [tr("ya te estaban buscando")],
}, cero=("margen_local", "margen_guardia", "margen_grande", "margen_minimo", "redondo_pct", "tiro", "herido", "testigo", "agente", "alarma_antes",
         "lento_tope", "apagon", "noche", "noche_desde", "noche_hasta", "sin_margen_alarma", "sin_margen_llegan", "nivel_alto", "nivel_muy_alto",
         "nivel_grande_alto", "nivel_grande_muy_alto", "despiste_alto", "despiste_muy_alto", "despiste_grande_alto", "despiste_grande_muy_alto"))


class EstadoAlarmaGolpes(Estado):
    """j.alarma_golpes: la policía que aún no ha recibido el aviso, {"nivel", "falta"}, y lo que cuesta de más despistarla."""
    CAMPOS = (("pendiente", "ag_pendiente", {}), ("duro", "ag_duro", 0.0))


@registrar
class AlarmaGolpes(Subsistema):
    nombre = "alarma_golpes"

    def __init__(self, p):
        super().__init__(p)
        self.ms = None                                           # la misión del atraco que se está midiendo, y desde cuándo
        self.t0 = 0.0
        self.tiros = []                                          # cuándo ha sonado cada tiro sin silenciador
        self.heridos = {}                                        # {persona: cuándo}
        self.prisa = False                                       # sin margen: la primera patrulla sale enseguida
        self.avisada = False                                     # sin margen: la alarma de este atraco ya ha saltado
        self.duro_dicho = False

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)

    # ------------------------------------------------------------------ las opciones
    def alarma(self):
        m = self.p.cfg["golpes_alarma"]
        return m if m in ALARMAS and not self.p.en_servidor else "como_ahora"

    def botin(self):
        m = self.p.cfg["golpes_botin"]
        return m if m in BOTINES and not self.p.en_servidor else "como_ahora"

    def hay_policia(self):
        return not self.p.cfg["sin_policia"] and not self.p.truco_sin_busqueda()

    # ------------------------------------------------------------------ el botín
    def _grande(self, tipo):
        return "grande_" if tipo in AJ.lista("tipos_grandes") else ""

    def factor_botin(self, tipo):
        """Por cuánto se multiplica lo que hay en la caja de ese tipo de local."""
        b = self.botin()
        return 1.0 if b == "como_ahora" or tipo == "proveedor" else AJ("botin_" + b) / 100.0

    def nivel_mas(self, tipo):
        """Los niveles de búsqueda de más por llevarte tanto de ese tipo de local."""
        b = self.botin()
        return 0 if b == "como_ahora" or tipo == "proveedor" else AJ.entero("nivel_" + self._grande(tipo) + b)

    def caja(self, c, tipo):
        """La caja de un local (extras2.caja_de_local) con el botín y la búsqueda que tocan."""
        if self.botin() != "como_ahora":
            c["dinero"] = int(round(c["dinero"] * self.factor_botin(tipo)))
            if c.get("busqueda"):
                c["busqueda"] = min(5, int(c["busqueda"]) + self.nivel_mas(tipo))
        return c

    def factor_despiste(self):
        """Por cuánto se multiplica el tiempo sin que te vean para perder a la policía (tactica.despiste_total)."""
        return 1.0 + max(0.0, float(self.j.alarma_golpes.duro or 0)) / 100.0

    def empezar(self, l):
        """Empieza un atraco en ese local, con guardia o sin ella: lo que costará despistar a la policía."""
        b = self.botin()
        self.j.alarma_golpes.pendiente = {}
        self.j.alarma_golpes.duro = 0.0 if b == "como_ahora" else AJ("despiste_" + self._grande(l.tipo) + b)
        self.duro_dicho = False

    # ------------------------------------------------------------------ lo limpio que va
    def ruido(self):
        """Ha sonado un tiro sin silenciador, o una explosión (combate.py)."""
        p, st = self.p, self.j.alarma_golpes
        self.tiros.append(p.t)
        if self.alarma() != "margen":
            return
        if st.pendiente:
            st.pendiente["falta"] = 0.0
        elif p.golpe and p.golpe["alarma"] is not None and not p.golpe["llegado"] and p.golpe["llegan"] > p.t:
            p.golpe["llegan"] = p.t
        elif self._mision() and p.mision.get("policia_en") is not None and not p.golpe and p.mision["policia_en"] > p.t:
            p.mision["policia_en"] = p.t
        else:
            return
        p.decir(AJ.frase("frases_tiro_espera"))

    def al_herir(self, e):
        """Has hecho daño a alguien: en un atraco, cuentan los que pasaban por allí (combate.danar_persona)."""
        if e.tipo == "civil":
            self.heridos.setdefault(id(e), self.p.t)

    def _mision(self):
        ms = self.p.mision
        return ms if ms and ms["def"].get("id") in MISIONES else None

    def limpieza(self, l, alarma_antes=False):
        """Lo limpio que ha sido el trabajo, de 0 a 100, y lo que lo ha estropeado, de más a menos: (puntos, [motivos])."""
        p = self.p
        en_mision = self._mision() is not None and self.ms is p.mision
        desde = self.t0 if en_mision else p.t - AJ("ruido_segundos")
        resta = {
            "tiros": min(AJ("tiros_tope"), AJ("tiro") * sum(1 for t in self.tiros if t >= desde)),
            "heridos": min(AJ("heridos_tope"), AJ("herido") * sum(1 for t in self.heridos.values() if t >= desde)),
            "testigos": min(AJ("testigos_tope"), AJ("testigo") * sum(1 for e in p.personas if e.tipo == "civil" and not e.muerto and e.dist(l.x, l.y) <= AJ("testigos_metros"))),
            "agentes": AJ("agente") if any(e.tipo == "policia" and not e.muerto and e.dist(l.x, l.y) <= AJ("agentes_metros") for e in p.personas)
            or any(p.es_patrulla(v) and v.dist(l.x, l.y) <= AJ("agentes_metros") for v in p.vehiculos) else 0,
            "alarma": AJ("alarma_antes") if alarma_antes else 0,
            "lento": min(AJ("lento_tope"), max(0.0, p.t - self.t0 - self._sin_prisa()) / AJ("lento_cada")) if en_mision else 0,
        }
        suma = AJ("apagon") if p.sis.apagones.menos_busqueda(l) else 0
        suma += AJ("noche") if C.en_franja(p, AJ("noche_desde"), AJ("noche_hasta")) else 0
        puntos = max(0.0, min(100.0, 100.0 - sum(resta.values()) + suma))
        return puntos, [k for k in sorted(resta, key=resta.get, reverse=True) if resta[k] > 0]

    def _sin_prisa(self):
        """Lo que se puede tardar sin que cuente: un rato y lo que cueste abrir la caja."""
        return AJ("tiempo_libre") + sum(self.p._segundos_recoger(x) for x in self.p.mision["def"]["pasos"])

    def _margen(self, l, puntos, guardia):
        clase = "margen_grande" if self._grande(l.tipo) else "margen_guardia" if guardia else "margen_local"
        s = AJ(clase) * puntos / 100.0
        return s if s >= AJ("margen_minimo") else 0.0

    def _redondo(self, l, puntos, nivel):
        """¿No se entera nadie? Solo en un local pequeño y con un trabajo casi perfecto."""
        return puntos >= AJ("redondo_desde") and nivel <= AJ("redondo_nivel") and not self._grande(l.tipo) and random.random() * 100 < AJ("redondo_pct")

    def _porque(self, motivos, hay_margen):
        if not motivos:
            return AJ.frase("frases_limpio")
        return AJ.frase("frases_regular" if hay_margen else "frases_ya", motivos=C.lista_txt([AJ.frase("motivo_" + k) for k in motivos[:3]]))

    # ------------------------------------------------------------------ cuándo llega la policía
    def esperando(self):
        """¿Hay un atraco hecho del que la policía aún no sabe nada?"""
        return bool(self.j.alarma_golpes.pendiente)

    def local_sin_guardia(self, l, nivel):
        """Has vaciado una caja sin guardia: la policía te busca ya, dentro de un rato o nunca (atracos.atracar_local)."""
        p, modo = self.p, self.alarma()
        if modo != "margen" or not self.hay_policia():
            self.prisa = modo == "sin_margen"
            return p.poner_busqueda(nivel)
        if p.j.estrellas > 0:
            p.decir(self._porque(["buscado"], False))
            return p.poner_busqueda(nivel)
        puntos, motivos = self.limpieza(l)
        if self._redondo(l, puntos, nivel):
            p.decir(AJ.frase("frases_nadie"))
            self.j.stats["golpes_redondos"] = self.j.stats.get("golpes_redondos", 0) + 1
            return None
        s = self._margen(l, puntos, False)
        p.decir(self._porque(motivos, s > 0) + (" " + self._tardara(s) if s else ""))
        if not s:
            return p.poner_busqueda(nivel)
        self.j.alarma_golpes.pendiente = {"nivel": int(nivel), "falta": s}
        return None

    def _tardara(self, s):
        return tr('La policía tardará unos {int} segundos en llegar.').format(int=(int(round(s))))

    def retraso(self, ms, serie):
        """En un atraco con guardia, sin plan: los segundos que tarda la policía al llegar a ese paso de la misión (misiones.py).
        En cualquier otra misión, los que diga el paso."""
        p = self.p
        if ms["def"].get("id") not in MISIONES or self.alarma() != "margen" or not self.hay_policia():
            return serie
        l = p.lug(ms["def"].get("lugar"))
        if p.j.estrellas > 0 or l is None:
            p.decir(self._porque(["buscado"], False))
            return serie
        puntos, motivos = self.limpieza(l)
        s = self._margen(l, puntos, True)
        p.decir(self._porque(motivos, s > 0))
        return serie + s

    def golpe(self, g, retraso, antes=False):
        """En un golpe preparado, salta la alarma: los segundos hasta que llega la policía (golpes._golpe_alarma). Los de
        siempre, `retraso`, son los del vigilante y el plan de entrada."""
        p, modo, l = self.p, self.alarma(), g["lugar"]
        if modo == "como_ahora" or not g["nivel"] or l is None or not self.hay_policia():
            return retraso
        if modo == "sin_margen":
            self.prisa = True
            return AJ("sin_margen_llegan")
        puntos, motivos = self.limpieza(l, alarma_antes=antes)
        if p.j.estrellas > 0:
            p.decir(self._porque(["buscado"], False))
            return retraso
        if not antes and not g["guardias"] and self._redondo(l, puntos, g["nivel"]):
            p.decir(AJ.frase("frases_nadie"))
            self.j.stats["golpes_redondos"] = self.j.stats.get("golpes_redondos", 0) + 1
            g["nadie"] = True                                    # el golpe se acaba solo, sin búsqueda (golpes._golpe_llegan)
            return 1.0
        s = self._margen(l, puntos, g["guardias"])
        p.decir(self._porque(motivos, s > 0) + (" " + self._tardara(s + retraso) if s + retraso > 0 else ""))
        return retraso + s

    # ------------------------------------------------------------------ el tiempo
    def _al_tiempo(self, minutos, dt=0.0):
        p, st = self.p, self.j.alarma_golpes
        ms = self._mision()
        if ms is not self.ms:
            self.ms, self.t0, self.avisada = ms, p.t, False
            self.tiros, self.heridos = [], {}
        if st.pendiente:
            st.pendiente["falta"] = float(st.pendiente.get("falta", 0)) - dt
            if st.pendiente["falta"] <= 0:
                nivel = int(st.pendiente.get("nivel", 1))
                st.pendiente = {}
                if p.j.estrellas == 0 and self.hay_policia():
                    p.decir(AJ.frase("frases_salta"))
                p.poner_busqueda(nivel)
        if ms is not None and self.alarma() == "sin_margen" and self.hay_policia():
            self._sin_margen(ms)
        if self.prisa and p.j.estrellas > 0:
            self.prisa = False
            p.t_policia = min(p.t_policia, AJ("sin_margen_patrulla"))
        if st.duro:
            if p.j.estrellas > 0 and not self.duro_dicho:
                self.duro_dicho = True
                p.decir(AJ.frase("frases_botin"))
            elif p.j.estrellas == 0 and p.j.puntos_busqueda <= 0 and ms is None and not st.pendiente:
                st.duro = 0.0                                    # los has despistado, o no te buscaba nadie
        self.tiros = [t for t in self.tiros if p.t - t <= 600]

    def _sin_margen(self, ms):
        """La alarma salta con el atraco empezado, y la policía llega mientras aún estás dentro."""
        p, g = self.p, self.p.golpe
        nivel = next((int(x.get("nivel", 1)) for x in ms["def"]["pasos"] if x["tipo"] == "policia"), 0)
        pasado = p.t - self.t0
        if not self.avisada and nivel and pasado >= AJ("sin_margen_alarma"):
            self.avisada = True
            p.decir(quien_es(AJ.frase("frases_sin_margen")))
            if g is None:
                p.son("alarma", vol=0.4)
            elif g["alarma"] is None:
                g["alarma_antes"], g["evitado"]["alarma"] = None, False
                p._golpe_alarma(g, antes=True)
        if self.avisada and g is None and ms.get("sin_margen") is None and pasado >= AJ("sin_margen_alarma") + AJ("sin_margen_llegan"):
            ms["sin_margen"] = True
            self.prisa = p.j.estrellas == 0
            p.poner_busqueda(max(1, nivel - 1))                  # con la caja en la mano, el paso de la policía sube al suyo


def opciones(si_no, lista_p, D):
    con = D("sin_policia", cuando=lambda c: not c["sin_policia"])
    return [
        lista_p("golpes_alarma", tr("La alarma en los atracos"),
                {"como_ahora": tr("como siempre"), "margen": tr("con margen, si lo haces bien"), "sin_margen": tr("sin margen")},
                tr("Cuándo se entera la policía de un atraco a un local o a un banco, preparado con tu banda o no. Con como siempre, que es lo de serie, te buscan en cuanto "
                   "tienes el dinero, y solo los retrasan el vigilante de tu banda y el plan de entrada. Con margen, cuanto más limpio sea el trabajo, más tardan: resta "
                   "que se oigan tiros sin silenciador, que salga gente herida, que haya testigos o policía cerca y que te entretengas; ayudan la noche y los apagones. En un "
                   "local pequeño y sin guardia, si sale redondo, a veces nadie llama. Mientras no llegan, un tiro acaba con la ventaja. Sin margen, la alarma salta "
                   "nada más empezar y la policía llega mientras aún estás dentro. El juego dice siempre por qué tardan más o menos. Se suma a «La policía en los golpes», que "
                   "es cómo te detienen. En un servidor en línea no cuenta."), depende=con),
        lista_p("golpes_botin", tr("El botín de los atracos"),
                {"como_ahora": tr("como siempre"), "alto": tr("alto"), "muy_alto": tr("muy alto")},
                tr("Cuánto dinero hay en las cajas de los locales y de los bancos. Con como siempre, que es lo de serie, lo de siempre. Con alto, un {a} por ciento de lo normal; con "
                   "muy alto, un {m} por ciento. A cambio, cuanto más te llevas, más dura es la búsqueda: hay que pasar más tiempo sin que te vean para despistar a la policía y, "
                   "según el sitio, sube un nivel. Donde más se nota es en un banco, un casino o una joyería: con el nivel 5 puede llegar la unidad especial, que "
                   "dispara a matar. Los proveedores no cambian. En un servidor en línea no cuenta.").format(a=AJ.entero("botin_alto"), m=AJ.entero("botin_muy_alto"))),
    ]
