"""Huir a nado: si te tiras al agua con la policía detrás, la persecución sigue en el mar.

- Desde el nivel de los datos, unos segundos después acude una lancha de la policía, y lo cantan por la radio; cuanto más
  te busquen, antes llegan y más son. Con mucha búsqueda vienen disparando, y además llega el helicóptero.
- Si una lancha se queda a tu lado mientras nadas por arriba, te sacan del agua y te detienen.
- Bajo el agua (la X) no te ven: las lanchas y el helicóptero buscan donde te vieron por última vez, y a la policía se la
  despista antes, sobre todo con el propulsor. Al darte por perdido, lo dicen por la radio.
- Si llegas a un muelle con ellos detrás, la policía de tierra toma el relevo.

Las lanchas son las de persecucion.py y el helicóptero, el de calle.py: aquí se decide cuándo, cuántas y si te ven.
Opción «persecucion_agua»: no, suave (tardan más, no disparan y no hay helicóptero) o normal. En un servidor, la policía
la lleva el servidor y esto no se usa. Los números y las frases, en calle_cielo.json, sección persecucion_agua."""
from . import traje_sigilo_estado as TS
from .ajustes import Ajustes
from .i18n import tr
from .subsistemas import Subsistema, registrar
from . import policia_mapa as PM

GRADOS = ("no", "suave", "normal")

AJ = Ajustes("persecucion_agua", {
    "nivel": 2, "llega_2": 22, "llega_3": 16, "llega_4": 11, "llega_5": 7, "suave_llega": 1.8,
    "lanchas_2": 1, "lanchas_3": 1, "lanchas_4": 2, "lanchas_5": 3, "disparan_nivel": 4, "heli_nivel": 4,
    "oculto_segundos": 2, "buceo_ritmo": 2, "propulsor_ritmo": 4, "coger_metros": 7, "coger_segundos": 4,
}, {
    "radio_agua": [tr("Atención a todas las unidades: se ha tirado al agua y huye a nado. Que salga una lancha."), tr("El sospechoso está en el agua. Avisen a la patrullera.")],
    "radio_perdido": [tr("Hemos perdido de vista al sospechoso. Se ha tirado al mar. Existe la posibilidad de que se haya ahogado."),
                      tr("Aquí la patrullera: no sale a respirar. O se ha ahogado, o ya no está aquí. Lo dejamos.")],
    "frases_sigue": [tr("Desde la orilla no te pierden de vista: vendrán a por ti por el agua. Con la X te sumerges, y ahí abajo no te ven.")],
    "frases_oculto": [tr("Bajo el agua no te ven. Aléjate de aquí antes de salir a respirar.")],
    "frases_perdido": [tr("Arriba, los motores se alejan: te dan por ahogad[o|a].")],
    "frases_coger": [tr("La lancha está encima de ti y alargan un bichero: sumérgete o te sacan del agua.")],
    "frases_cogido": [tr("Dos agentes te agarran de la ropa y te suben a la lancha, chorreando.")],
}, cero=("oculto_segundos",))


@registrar
class HuidaAgua(Subsistema):
    nombre = "huida_agua"

    def __init__(self, p):
        super().__init__(p)
        self.en_curso = False                    # te persiguen por el agua porque te tiraste a nado
        self.bajo = 0.0                          # segundos que llevas sumergido
        self.visto = None                        # dónde te vieron por última vez
        self.cerca = 0.0                         # segundos con una lancha a tu lado
        self.dicho = set()

    def grado(self):
        g = self.p.cfg["persecucion_agua"]
        return "no" if self.p.sv_policia_comun() else g if g in GRADOS else "normal"

    # ------------------------------------------------------------------ lo que preguntan los demás
    def nivel(self, serie):
        """Desde qué nivel de búsqueda salen las lanchas: a nado, el de aquí; en barco, el de siempre («serie»)."""
        return AJ("nivel") if self.grado() != "no" and (self.en_curso or self.p.j.veh is None) else serie

    def lanchas(self, serie):
        """Cuántas lanchas te persiguen a la vez."""
        return AJ.entero("lanchas_%d" % max(2, min(5, int(self.p.j.estrellas)))) if self.en_curso else serie

    def disparan(self):
        return not self.en_curso or (not self.oculto() and self.grado() == "normal" and self.p.j.estrellas >= AJ("disparan_nivel"))

    def oculto(self):
        return self.en_curso and self.bajo >= AJ("oculto_segundos")

    def contacto(self):
        """True: te ven aunque aún no haya llegado nadie. False: no te ven aunque estén encima. None: lo que digan las lanchas."""
        if TS.activo(self.p) or self.oculto():
            return False
        return True if self.en_curso and self.p.nadando and not self.p.pol_lanchas and not self.dicho & {"lancha"} else None

    def heli(self):
        return self.en_curso and self.grado() == "normal" and self.p.j.estrellas >= AJ("heli_nivel")

    def ritmo(self):
        """Lo deprisa que se les despista: más bajo el agua, y más todavía con el propulsor."""
        if not self.oculto():
            return 1.0
        return AJ("propulsor_ritmo") if self.p.con_propulsor() else AJ("buceo_ritmo")

    def donde(self):
        """Adónde van las lanchas: a por ti, o adonde te vieron por última vez."""
        return self.visto if self.oculto() and self.visto else self.p.pos()

    # ------------------------------------------------------------------ cada fotograma, con búsqueda
    def paso(self, dt):
        """Desde persecucion.actualizar_persecucion, antes de mover las lanchas."""
        p = self.p
        if p.mundo.tipo != "mar" or p.j.estrellas <= 0 or self.grado() == "no" or TS.activo(p):
            return self.fin()
        if not self.en_curso:
            if not p.nadando or p.j.estrellas < AJ("nivel"):
                return None
            self._empezar()
        if p.pol_lanchas:
            self.dicho.add("lancha")
        self.bajo = self.bajo + dt if p.nadando and p.buceando else 0.0
        if not self.oculto():
            self.visto = p.pos()
        elif "oculto" not in self.dicho:
            self.dicho.add("oculto")
            p.decir(AJ.frase("frases_oculto"))
        return self._coger(dt)

    def _empezar(self):
        p = self.p
        self.en_curso, self.dicho, self.cerca, self.bajo = True, set(), 0.0, 0.0
        n = max(2, min(5, int(p.j.estrellas)))
        p.pol_t["lancha"] = p.t + AJ("llega_%d" % n) * (AJ("suave_llega") if self.grado() == "suave" else 1.0)
        if not self._radio("radio_agua"):
            p.decir(AJ.frase("frases_sigue"))

    def fin(self):
        self.en_curso, self.bajo, self.visto, self.cerca = False, 0.0, None, 0.0

    def _radio(self, clave):
        p = self.p
        if not p.pol_radio_oye():
            return False
        p.pol_t_radio = p.t
        p.son("emisora", cat="interfaz", vol=0.75)
        p.decir(tr("Radio: ") + AJ.frase(clave), canal="policia")
        return True

    def _coger(self, dt):
        """Con una lancha a tu lado y nadando por arriba, te sacan del agua."""
        p = self.p
        x, y = p.pos()
        if not p.nadando or self.oculto() or not any(not v.muerto and v.dist(x, y) <= AJ("coger_metros") for v in p.pol_lanchas):
            self.cerca = 0.0
            return
        if self.cerca == 0.0:
            p.decir(AJ.frase("frases_coger"), prioridad="urgente")
        self.cerca += dt
        if self.cerca >= AJ("coger_segundos") and not p.transicion:
            self.cerca = 0.0
            p.decir(AJ.frase("frases_cogido"), True)
            p._fin_agua()
            p.detener(rendicion=True)

    def al_perderte(self):
        """La policía te da por perdido (combate.actualizar_policia): si fue en el agua, lo dice la radio."""
        if self.en_curso and self.p.nadando and not self._radio("radio_perdido"):
            self.p.decir(AJ.frase("frases_perdido"))
        self.fin()

    def a_tierra(self, destino):
        """Llegas a tierra con las lanchas detrás: ¿sigue la policía de esa localidad?"""
        return self.en_curso and self.p.mundo.tipo == "mar" and PM.actua_en(destino)


def opciones(si_no, lista_p, D):
    return [lista_p("persecucion_agua", tr("Que te persigan por el agua"), {"no": tr("no"), "suave": tr("suave"), "normal": tr("normal")},
                    tr("Si te tiras al agua con la policía detrás. Con normal, que es lo de serie, no la despistas por mojarte: desde el nivel de búsqueda {n} acude una lancha a los pocos segundos, "
                       "antes y con más compañía cuanto más te busquen; desde el {d} vienen disparando y con helicóptero, y si se te ponen al lado te sacan del agua. Con la X te sumerges y ahí abajo no te "
                       "ven: aléjate y te darán por ahogado, mucho antes si llevas el propulsor. Si tienes la radio de la policía, oyes lo que dicen. Con suave, tardan más, no disparan y no hay "
                       "helicóptero. Con no, al tirarte al agua les pierdes. En un servidor con policía común no se usa.").format(n=AJ.entero("nivel"), d=AJ.entero("disparan_nivel")),
                    depende=D("sin_policia", cuando=lambda c: not c["sin_policia"]))]
