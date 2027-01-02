"""Ir por la calle con la cara tapada (mascaras.py), visto por los demás (foro 1582).

Antes, con el pasamontañas puesto, te seguían saludando por tu nombre y dándote las gracias. Ahora:

- nadie te reconoce: ni los vecinos del barrio, ni la gente de un negocio que cediste, ni tus seguidores, ni quien te la
  tenía jurada, ni tus conocidos, que te piden que te descubras para hablar. Al quitártela, todo vuelve a ser como era;
- la gente de alrededor lo comenta de vez en cuando;
- un agente que se te acerca no te busca sin más: te pide que te descubras, y eliges. Descubrirte y seguir, poner una excusa
  (con frío cuela más) o no hacerle caso. En un control, lo mismo: con la cara tapada no se pasa.

Opciones: «mascaras_gente» (normal, callada o no) y «mascaras_agente» (pide o busca). Solo sin conexión, como las máscaras.
Los números y las frases, en calle_cielo.json (cara_tapada)."""
import random

from .ajustes import Ajustes, quien_es
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("cara_tapada", {
    "comenta_metros": 12, "comenta_min": 45, "comenta_max": 120, "se_aparta_pct": 35,
    "tregua_segundos": 180, "excusa_pct": 25, "excusa_frio_pct": 70, "se_queda_pct": 15, "se_queda_prestigio": 1, "control_busqueda": 2,
}, {
    "frases_comenta": [tr("«¿Has visto a [ese|esa]? Va con la cara tapada.»"), tr("Alguien baja la voz al pasar por tu lado: «Con esa pinta, nada bueno»."), tr("«¿Hoy es carnaval o qué?», se oye detrás de ti."),
                       tr("Una persona te mira la cara tapada y agarra más fuerte sus cosas.")],
    "frases_comenta_frio": [tr("«Con este frío, yo también me taparía así.»"), tr("«Anda que no hay que abrigarse», comenta alguien al verte la cara tapada.")],
    "frases_aparta": [tr("Alguien te ve venir con la cara tapada y se cambia de acera."), tr("Una persona te ve la cara tapada y aprieta el paso para alejarse de ti.")],
    "frases_conocido": [tr("{nombre} te mira sin saber quién eres: «¿Nos conocemos? Con eso puesto no te veo la cara». Quítatelo, en el móvil, y te reconocerá.")],
    "frases_agente_pide": [tr("«Buenas. Descúbrase la cara, por favor.» El agente se ha plantado delante de ti."), tr("Un agente te corta el paso: «A ver, la cara. Quítese eso».")],
    "frases_descubierto": [tr("El agente te mira la cara, asiente y te deja seguir."), tr("«Gracias. Vaya con la cara descubierta y no le pararemos.» Sigues tu camino.")],
    "frases_se_queda": [tr("El agente te mira la cara un momento de más, como para acordarse de ti, y te deja seguir.")],
    "frases_excusa_cuela": [tr("Dices que tienes la garganta fatal. El agente se encoge de hombros: «Cuídese»."), tr("Le hablas del frío. «Ya, ya. Circule.»")],
    "frases_excusa_no": [tr("«Eso se lo cuenta a otro. La cara.»"), tr("El agente no se lo cree ni por un momento: «Que se descubra».")],
    "frases_ni_caso": [tr("Le das la espalda y sigues andando. «¡Eh, usted, alto!»")],
    "frases_control": [tr("Es un control, y vas con la cara tapada. «Antes de nada, descúbrase.»")],
    "frases_control_bien": [tr("Te descubres. El agente te compara con tus papeles y sigue con lo suyo.")],
    "frases_control_mal": [tr("Te niegas a enseñar la cara en un control: la policía va a por ti.")],
}, cero=("se_aparta_pct", "excusa_pct", "excusa_frio_pct", "se_queda_pct", "se_queda_prestigio", "tregua_segundos"))

GENTE = ("normal", "callada", "no")
AGENTE = ("pide", "busca")
FRIO = ("invierno",)                             # identificador de la estación en los datos: no se traduce


@registrar
class CaraTapada(Subsistema):
    nombre = "cara_tapada"

    def __init__(self, p):
        super().__init__(p)
        self.t = 20.0                            # segundos hasta el próximo comentario
        self.tregua = -9999.0                    # cuándo te dejó ir un agente

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)

    # ------------------------------------------------------------------ lo que preguntan los demás
    def no_te_conocen(self):
        """¿Vas con la cara tapada y la gente no sabe quién eres? Lo miran los saludos, los agradecimientos y los rencores."""
        return self.p.cfg["mascaras_gente"] != "no" and self.p.sis.mascaras.puesta() is not None

    def conocido(self, nombre):
        """Alguien que conoces y a quien hablas con la cara tapada: lo que contesta, o "" si te reconoce."""
        return quien_es(AJ.frase("frases_conocido", nombre=nombre)) if self.no_te_conocen() else ""

    def control_rutina(self, minutos, frase):
        """El control al que te paran por tus antecedentes (honrado.py): si vas con la cara tapada, primero te piden que te descubras."""
        def seguir():
            self.p.reloj += minutos
            self.p.son("emisora", cat="interfaz", vol=0.5)
            self.p.decir(frase)
        if not self.en_control(seguir):
            seguir()

    def _hace_frio(self):
        from .trabajos_mundo import estacion
        return estacion(self.p) in FRIO

    # ------------------------------------------------------------------ la gente lo comenta
    def _al_tiempo(self, minutos=0, dt=0.0):
        p = self.p
        if p.cfg["mascaras_gente"] != "normal" or p.j.veh is not None or p.sis.mascaras.puesta() is None or p.transicion or p.j.estrellas or p.mision_en_escena():
            return
        self.t -= dt
        if self.t > 0:
            return
        x, y = p.pos()
        cerca = [q for q in p.personas if q.tipo == "civil" and not q.muerto and not q.hostil and q.estado not in ("huye", "ataca") and q.dist(x, y) <= AJ("comenta_metros")]
        if not cerca:
            self.t = 3.0
            return
        self.t = AJ.entre("comenta_min", "comenta_max")
        q = min(cerca, key=lambda c: c.dist(x, y))
        p.son("murmullo", xy=(q.x, q.y), vol=0.6)
        if random.random() * 100 < AJ("se_aparta_pct"):
            q.estado, q.t_estado = "huye", 4.0
            p.decir(quien_es(AJ.frase("frases_aparta")), prioridad="secundario")
            return
        p.decir(quien_es(AJ.frase("frases_comenta_frio" if self._hace_frio() and random.random() < 0.5 else "frases_comenta")), prioridad="secundario")

    # ------------------------------------------------------------------ un agente te pide la cara
    def en_tregua(self):
        """Un agente acaba de hablar contigo: no te lo piden otra vez a los dos pasos."""
        return self.p.t - self.tregua < AJ("tregua_segundos")

    def agente_pide(self):
        """mascaras: un agente lleva un rato mirándote. True si te lo pide por las buenas; False, si te busca sin más, como antes."""
        if self.p.cfg["mascaras_agente"] != "pide":
            return False
        self._menu(quien_es(AJ.frase("frases_agente_pide")), self._descubrirte, self._ni_caso)
        return True

    def _menu(self, titulo, descubrirte, negarte, excusa=True):
        p, app = self.p, self.p.app

        def hacer(f):
            return lambda: (app.cerrar(m), f())

        def ops():
            lista = [Opcion(tr("Descubrirte la cara"), hacer(descubrirte), callado=True, ayuda=tr("Te quitas lo que te tapa y te deja seguir."))]
            if excusa:
                lista.append(Opcion(tr("Poner una excusa"), hacer(self._excusa), ayuda=tr("El frío, la garganta... En invierno cuela casi siempre; el resto del año, pocas veces.")))
            lista.append(Opcion(tr("No hacerle caso"), hacer(negarte), ayuda=tr("No te descubres, y la policía irá a por ti.")))
            return lista
        m = Menu(app, titulo, ops, escapable=False)
        p.son("emisora", cat="interfaz", vol=0.5)
        app.abrir(m)

    def _descubrirte(self):
        p = self.p
        self.tregua = p.t
        p.sis.mascaras.quitar()
        if random.random() * 100 < AJ("se_queda_pct"):
            p.cambiar_ciudadania(-AJ("se_queda_prestigio"))
            p.decir(quien_es(AJ.frase("frases_se_queda")))
        else:
            p.decir(quien_es(AJ.frase("frases_descubierto")))

    def _excusa(self):
        if random.random() * 100 < AJ("excusa_frio_pct" if self._hace_frio() else "excusa_pct"):
            self.tregua = self.p.t
            self.p.decir(quien_es(AJ.frase("frases_excusa_cuela")), True)
            return
        self._menu(quien_es(AJ.frase("frases_excusa_no")), self._descubrirte, self._ni_caso, excusa=False)

    def _ni_caso(self):
        self.p.decir(quien_es(AJ.frase("frases_ni_caso")), True)
        self.p.sis.mascaras.te_busca()

    # ------------------------------------------------------------------ un control
    def en_control(self, seguir):
        """Un control de la policía: con la cara tapada, primero te la piden. True si se encarga este menú, que llama a seguir
        cuando te has descubierto; False si no llevas nada y el control sigue como siempre."""
        p = self.p
        if p.sis.mascaras.puesta() is None or p.cfg["sin_policia"] or p.cfg["mascaras_agente"] != "pide":
            return False

        def bien():
            self.tregua = p.t
            p.sis.mascaras.quitar()
            p.decir(quien_es(AJ.frase("frases_control_bien")))
            seguir()

        def mal():
            p.decir(quien_es(AJ.frase("frases_control_mal")), True)
            p.poner_busqueda(AJ.entero("control_busqueda"))
        self._menu(quien_es(AJ.frase("frases_control")), bien, mal, excusa=False)
        return True


def opciones(si_no, lista_p, D):
    con = D("mascaras", cuando=lambda c: c["mascaras"] != "no")
    return [
        lista_p("mascaras_gente", tr("Con la cara tapada, la gente"),
                {"normal": tr("no te reconoce y lo comenta"), "callada": tr("no te reconoce, sin comentarios"), "no": tr("te saluda igual, como antes")},
                tr("Con «no te reconoce y lo comenta», que es lo de serie, mientras lleves un pasamontañas o una máscara nadie te saluda por quien eres, ni te da las gracias, ni te pide una foto, ni te viene "
                   "con un rencor; tus conocidos te piden que te descubras para hablar, y de vez en cuando alguien comenta tu pinta o se cambia de acera. Con «sin comentarios», lo mismo sin lo que dicen "
                   "por la calle. Con «te saluda igual», como antes. Cámbialo con las flechas izquierda y derecha."), depende=con),
        lista_p("mascaras_agente", tr("Con la cara tapada, los agentes"),
                {"pide": tr("te piden que te descubras"), "busca": tr("te buscan sin preguntar, como antes")},
                tr("Con «te piden que te descubras», que es lo de serie, un agente que lleva unos segundos a tu lado te corta el paso y eliges: descubrirte y seguir tu camino, poner una excusa, que cuela más en "
                   "invierno, o no hacerle caso, y entonces te buscan. En los controles de la policía también te lo piden antes de nada. Con «te buscan sin preguntar», si no te alejas a tiempo van a por ti, "
                   "como antes. Cámbialo con las flechas izquierda y derecha."), depende=con),
    ]
