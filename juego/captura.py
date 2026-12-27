"""Una banda que te odia va a por ti: te sale al paso, te desarma y te encierra en uno de sus escondites.

Solo con bandas con las que te llevas muy mal, a pie, sin misión, sin policía detrás y con días de calma entre una vez y
otra. Al salirte al paso puedes plantar cara, correr o ir con ellos. Si te cogen, te quitan las armas y el dinero que llevas,
y cada decisión en el escondite cuesta una hora: aflojar las cuerdas, escuchar, callar, ofrecerles dinero y, ya sin cuerdas,
escapar, buscar lo tuyo o quitarle el arma a quien te vigila. Entre tanto te amenazan o te pegan, según la opción del trato. Si
tienes banda, los tuyos te buscan: cuanto más leales, antes llegan. Lo que te quitaron se queda allí unos días y se puede
ir a buscar desde el móvil, en La calle y la policía.

Es distinto del secuestro de tus familiares (familia_peligro.py), del que se toman los escondites y los enemigos.

Opciones «captura_bandas» (no, rara, normal o a_menudo) y «captura_trato» (suave, solo amenazas; normal, también golpes, sin
matarte; duro, si te tienen demasiado tiempo acaban contigo). Solo sin conexión. Los números y las frases, en
calle_cielo.json, sección captura_bandas. Se guarda en j.captura: si cierras la partida allí dentro, al volver sigues allí."""
import random

from .ajustes import Ajustes, quien_es
from .entidades import Persona
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar
from . import gente as G

GRADOS = ("no", "rara", "normal", "a_menudo")
TRATOS = ("suave", "normal", "duro")

AJ = Ajustes("captura_bandas", {
    "odio": -60, "dias_rara": 30, "dias_normal": 14, "dias_a_menudo": 6, "hora_pct": 6, "son": 3, "correr_pct": 45,
    "dinero_pct": 60, "dinero_tope": 3000, "cosas_dias": 10,
    "cuerda_min": 20, "cuerda_max": 45, "cuerda_pillan_pct": 20, "escuchar": 15, "pista_tope": 45,
    "escapar_pct": 50, "cosas_pct": 40, "arma_pct": 35, "golpe": 9, "aguantar_pct": 50, "salud_minima": 15,
    "pago_minimo": 1500, "pago_por_odio": 60, "pago_calma": 15,
    "rescate_desde": 3, "rescate_pct": 25, "suelta_horas": 18, "mata_horas": 12, "mata_pct": 25, "guardias": 2, "rescate_rep": 5,
}, {
    "tipos_escondite": ["escondite", "desguace", "proveedor", "contrabando", "exportacion", "muelle"],
    "frases_paso": [tr("Una furgoneta te corta el paso y bajan {n}. Son de {banda}: «Tú te vienes con nosotros»."),
                    tr("Te rodean {n} de {banda} antes de que te des cuenta. «Sube, y calladit[o|a]».")],
    "frases_corres": [tr("Echas a correr entre los coches y les dejas atrás, jurando en la acera.")],
    "frases_cogido": [tr("Te alcanzan, te tiran al suelo y te meten en la furgoneta con una bolsa en la cabeza."), tr("No llegas a la esquina. Una mano te agarra del cuello y todo se vuelve oscuro.")],
    "frases_vas": [tr("Levantas las manos y subes. Al menos, no te pegan.")],
    "frases_encierro": [tr("Cuando te quitan la bolsa estás atad[o|a] a una silla, en un cuarto sin ventanas que huele a humedad. Es de {banda}. Te han quitado las armas y {euros}.")],
    "frases_amenaza": [tr("Uno se agacha a tu altura: «Nos has costado mucho. A ver qué hacemos contigo»."), tr("«¿Dónde guardas el dinero?», pregunta alguien desde la puerta. No contestas."),
                       tr("Oyes cómo afilan algo en el cuarto de al lado. Lo hacen para que lo oigas.")],
    "frases_golpe": [tr("Te cae un puñetazo sin aviso. «Eso, por lo del otro día»."), tr("Te vuelcan la silla de una patada y te dejan un rato en el suelo.")],
    "frases_cuerda": [tr("Frotas la muñeca contra el borde de la silla. La cuerda cede un poco.")],
    "frases_cuerda_pillan": [tr("Entra uno, ve la cuerda floja y la aprieta otra vez.")],
    "frases_libre": [tr("La cuerda cae al suelo. Tienes las manos libres, y ellos no lo saben.")],
    "frases_escuchar": [tr("Pegas el oído: cuentas los pasos, las voces y cuándo cambian la guardia. Eso ayuda."), tr("Oyes por dónde entran y salen. Hay una puerta detrás que chirría.")],
    "frases_escapas": [tr("Sales por la puerta de atrás sin respirar, saltas una valla y corres hasta que dejas de oírles.")],
    "frases_fallas": [tr("Una tabla cruje. Se te echan encima y vuelves a la silla, con las cuerdas más prietas.")],
    "frases_cosas": [tr("Encuentras lo tuyo en una caja, junto a la puerta. Está todo.")],
    "frases_arma": [tr("Esperas a que se agache, le quitas el arma y le dejas en el suelo. Coges lo tuyo. Fuera quedan {n}: ya te han oído.")],
    "frases_pagas": [tr("Hacen una llamada, comprueban el dinero y te sueltan en una cuneta. «Esta vez has tenido suerte».")],
    "frases_no_pagas": [tr("No tienes tanto en el banco, y se ríen de ti.")],
    "frases_rescate": [tr("Se oyen tiros y gritos, y la puerta cae. ¡Son los tuyos! {n} te desata: «No íbamos a dejarte aquí». Recuperas tus cosas.")],
    "frases_sueltan": [tr("Te suben a la furgoneta y te tiran en marcha cerca de donde te tenían. «Que te sirva de aviso»."), tr("Se cansan de ti. Te dejan en la calle, sin nada en los bolsillos.")],
    "frases_mueres": [tr("Se abre la puerta. Esta vez no viene a hablar.")],
    "frases_quedan": [tr("Tus cosas siguen allí. Puedes ir a por ellas desde el móvil, en La calle y la policía, durante {d} días.")],
    "frases_perdidas": [tr("Los de {banda} ya se han repartido lo que te quitaron.")],
    "frases_recuperas": [tr("Recuperas lo que te quitaron, hasta el último euro.")],
}, cero=("cuerda_pillan_pct", "golpe", "dinero_pct", "pago_calma", "mata_pct", "rescate_pct", "rescate_rep", "cosas_dias"))


@registrar
class Captura(Subsistema):
    nombre = "captura"

    def __init__(self, p):
        super().__init__(p)
        self.minutos = 0.0
        self.menu = None

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)
        eventos.escuchar("dia_nuevo", self._al_dia)

    # ------------------------------------------------------------------ cuándo
    def grado(self):
        g = self.p.cfg["captura_bandas"]
        return "no" if self.p.en_servidor else g if g in GRADOS else "normal"

    def trato(self):
        t = self.p.cfg["captura_trato"]
        return t if t in TRATOS else "normal"

    def bandas(self):
        """Las que te odian tanto como para esto. La que te respeta, está en tregua o desmantelada, no."""
        p = self.p
        ok = p._fp_bandas_ok()
        return [n for n, v in p.j.rep_bandas.items() if v <= AJ("odio") and n not in ok and G.banda(n)]

    def puede(self):
        p, j = self.p, self.j
        return self.grado() != "no" and not self.j.captura.preso and p.dia - j.captura.ultimo >= AJ("dias_" + self.grado()) and j.veh is None \
            and p.mundo.tipo != "mar" and p.fp_aqui() and not p.evento and not p.trabajo and not p.transicion and j.estrellas <= 0 and not p.nadando \
            and not p.de_servicio() and p.app.pila[-1] is p and bool(self.bandas())

    def _al_tiempo(self, minutos=0, dt=0.0):
        p = self.p
        if self.j.captura.preso:                                 # al cargar una partida guardada allí dentro
            if p.app.pila[-1] is p and not p.transicion:
                self.abrir()
            return
        self.minutos += minutos
        if self.minutos < 60:
            return
        self.minutos = 0.0
        if self.puede() and random.random() * 100 < AJ("hora_pct"):
            self.al_paso(random.choice(self.bandas()))

    def _al_dia(self, dia=0):
        c = self.j.captura.cosas
        if c and self.p.dia > int(c.get("hasta", 0)):
            self.j.captura.cosas = {}
            self.p.decir(quien_es(AJ.frase("frases_perdidas", banda=c.get("banda", ""))))

    # ------------------------------------------------------------------ te salen al paso
    def al_paso(self, banda):
        p, app = self.p, self.p.app
        self.j.captura.ultimo = p.dia
        n = max(1, AJ.entero("son"))
        p.son("fp_coche_sigue", cat="interfaz")

        def resistir():
            app.cerrar(m)
            self._enemigos(banda, n)
            p.decir(tr("Les plantas cara. ¡A por ellos!"), True)

        def correr():
            app.cerrar(m)
            if random.random() * 100 < AJ("correr_pct"):
                p.decir(quien_es(AJ.frase("frases_corres")), True)
            else:
                self.encerrar(banda, "frases_cogido")

        def ir():
            app.cerrar(m)
            self.encerrar(banda, "frases_vas")
        m = Menu(app, quien_es(AJ.frase("frases_paso", n=n, banda=banda)), [
            Opcion(tr("Plantarles cara"), resistir, ayuda=tr("Te atacan, y tienes que poder con todos. Defenderte no es delito.")),
            Opcion(tr("Echar a correr"), correr, ayuda=tr("A veces les dejas atrás. Si te cogen, te llevan.")),
            Opcion(tr("Ir con ellos"), ir, ayuda=tr("Te encierran en un escondite suyo y te quitan lo que llevas. De allí se sale de varias maneras, y todo se puede recuperar."))], escapable=False)
        app.abrir(m)

    def _enemigos(self, banda, n):
        p = self.p
        x, y = p.pos()
        tipos, _ = G.tipos_de_banda(banda)
        for _ in range(n):
            f = G.enemigo(G.grupo(random.choice(tipos) if tipos else "pandillero", tipo=tr("Uno de {banda}").format(banda=banda), arma="pistola", salud=60))
            e = G.vestir(Persona("enemigo", *p.mundo.punto_libre(x + random.uniform(-9, 9), y + random.uniform(-9, 9)), f["nombre"]), f)
            e.hostil, e.estado, e.agresor = True, "ataca", True
            p.personas.append(e)

    # ------------------------------------------------------------------ el encierro
    def encerrar(self, banda, como):
        p, j = self.p, self.j
        l = p._fp_lugar(AJ.lista("tipos_escondite"), p.mundo.id)
        if l is None or l.mapa != p.mundo.id:
            return self._enemigos(banda, AJ.entero("son"))       # sin un sitio donde llevarte, se arregla en la calle
        dinero = int(min(AJ("dinero_tope"), max(0, j.dinero) * AJ("dinero_pct") / 100.0))
        j.dinero -= dinero
        armas = {a: dict(v) for a, v in j.armas.items() if a != "punos"}
        for a in armas:
            del j.armas[a]
        j.arma = "punos"
        j.captura.preso = {"banda": banda, "lugar": l.id, "horas": 0, "cuerdas": 0, "pista": 0, "cosas": False}
        j.captura.cosas = {"banda": banda, "lugar": l.id, "hasta": p.dia + AJ.entero("cosas_dias"), "armas": armas, "dinero": dinero}
        p.teletransportar(l.x, l.y)
        p.despejar_escena()
        p.son("fp_secuestro", cat="interfaz")
        p.pasar_horas(1)
        p.decir(quien_es(AJ.frase(como) + " " + AJ.frase("frases_encierro", banda=banda, euros=euros(dinero))), True)
        self.abrir(True)

    def abrir(self, callar=False):
        s, app = self.j.captura.preso, self.p.app
        self.menu = Menu(app, lambda: tr("En manos de {banda}. Llevas {h} horas").format(banda=s.get("banda", ""), h=s.get("horas", 0)), self._opciones, escapable=False)
        app.abrir(self.menu)

    def _opciones(self):
        s = self.j.captura.preso
        if not s:
            return [Opcion(tr("Seguir"), self._salir_menu)]
        libre = s["cuerdas"] >= 100
        ops = []
        if not libre:
            ops.append(Opcion(tr("Aflojar las cuerdas: {n} por ciento").format(n=int(s["cuerdas"])), self._ronda(self.aflojar), callado=True,
                              ayuda=tr("Un poco más cada hora. Si te pillan, las aprietan otra vez.")))
        else:
            ops += [Opcion(tr("Escapar por detrás, sin tus cosas: {n} por ciento").format(n=self.prob("escapar_pct")), self._ronda(self.escapar), callado=True,
                           ayuda=tr("Si sale mal, vuelves a la silla. Si no llevas tus cosas, podrás volver a por ellas otro día.")) if not s["cosas"] else
                    Opcion(tr("Escapar por detrás con tus cosas: {n} por ciento").format(n=self.prob("escapar_pct")), self._ronda(self.escapar), callado=True, ayuda=tr("Si sale mal, vuelves a la silla.")),
                    Opcion(tr("Quitarle el arma a quien te vigila: {n} por ciento").format(n=self.prob("arma_pct")), self._ronda(self.quitar_arma), callado=True,
                           ayuda=tr("Recuperas tus armas y tu dinero, y sales peleando con los que quedan fuera."))]
            if not s["cosas"]:
                ops.append(Opcion(tr("Buscar tus cosas sin hacer ruido: {n} por ciento").format(n=self.prob("cosas_pct")), self._ronda(self.buscar_cosas), callado=True,
                                  ayuda=tr("Tus armas y tu dinero están por aquí. Si lo consigues, te falta salir.")))
        ops.append(Opcion(tr("Escuchar lo que hacen"), self._ronda(self.escuchar), callado=True, ayuda=tr("Cuanto más sepas de sus idas y venidas, más fácil es que te salga bien lo demás.")))
        ops.append(Opcion(tr("Callar y aguantar"), self._ronda(self.aguantar), callado=True, ayuda=tr("Los golpes duelen menos. Si tienes banda, dales tiempo: los tuyos te están buscando.")))
        ops.append(Opcion(tr("Ofrecerles {e} de tu banco para que te suelten").format(e=euros(self.precio())), self._ronda(self.pagar), callado=True,
                          ayuda=tr("Te sueltan sin tus cosas, y se calman un poco contigo. Tienes {e} en el banco.").format(e=euros(int(self.j.banco)))))
        return ops

    def prob(self, clave):
        return int(max(5, min(95, AJ(clave) + self.j.captura.preso.get("pista", 0))))

    def precio(self):
        return int(AJ("pago_minimo") + abs(min(0, self.p.rep_banda(self.j.captura.preso.get("banda", "")))) * AJ("pago_por_odio"))

    def _salir_menu(self):
        if self.menu is not None and self.menu in self.p.app.pila:
            self.p.app.cerrar(self.menu)
        self.menu = None

    def _ronda(self, accion):
        """Una hora: lo que haces tú, lo que hacen ellos y si llegan los tuyos. Si con eso sales, se cierra el menú."""
        def f():
            s = self.j.captura.preso
            if not s:
                return self._salir_menu()
            texto, aguanta = accion(), accion == self.aguantar
            if self.j.captura.preso:
                s["horas"] += 1
                self.p.pasar_horas(1)
                texto = (texto + " " + self._ellos(aguanta)).strip()
            if self.j.captura.preso:
                self.menu.refrescar(False)
            else:
                self._salir_menu()
            self.p.decir(quien_es(texto), True)
        return f

    def _ellos(self, aguanta):
        """Lo que pasa en esa hora: los tuyos, el final, una amenaza o un golpe."""
        p, j, s = self.p, self.j, self.j.captura.preso
        quien = self._llegan()
        if quien:
            self._devolver()
            self._fuera(quedan=False)
            p.cambiar_rep_banda(s["banda"], -AJ("rescate_rep"), hablar=False)
            return AJ.frase("frases_rescate", n=quien)
        trato = self.trato()
        if trato == "duro" and s["horas"] >= AJ("mata_horas") and random.random() * 100 < AJ("mata_pct") and not (p.cfg["invulnerable"] or p.truco("invencible")):
            self._fuera()
            self._salir_menu()
            p.morir()
            return AJ.frase("frases_mueres")
        if trato != "duro" and s["horas"] >= AJ("suelta_horas"):
            return AJ.frase("frases_sueltan") + self._fuera()
        if trato == "suave" or random.random() < 0.5 or p.cfg["invulnerable"] or p.truco("invencible"):
            return AJ.frase("frases_amenaza")
        golpe = AJ("golpe") * (AJ("aguantar_pct") / 100.0 if aguanta else 1.0)
        j.salud = max(min(j.salud, AJ("salud_minima")), j.salud - golpe)
        p.son("golpe", cat="interfaz", vol=0.7)
        return AJ.frase("frases_golpe") + " " + tr("Salud: {n}.").format(n=int(j.salud))

    def _llegan(self):
        """¿Dan contigo los de tu banda en esta hora? Depende de lo leales que sean. Devuelve el nombre de quien entra primero."""
        s, gente = self.j.captura.preso, self.p.banda_fichas()
        if not gente or s["horas"] < AJ("rescate_desde"):
            return ""
        mejor = max(gente, key=lambda f: f["lealtad"])
        media = sum(f["lealtad"] for f in gente) / len(gente)
        return mejor["n"] if random.random() * 100 < AJ("rescate_pct") * media / 50.0 else ""

    def _devolver(self):
        """Vuelve a tus manos lo que te quitaron."""
        c, j = self.j.captura.cosas, self.j
        for a, v in (c.get("armas") or {}).items():
            if a in j.armas:
                j.armas[a]["reserva"] = j.armas[a].get("reserva", 0) + v.get("reserva", 0) + v.get("cargador", 0)
            elif a in self.p.armas_d:
                j.armas[a] = dict(v)
        j.dinero += int(c.get("dinero", 0))
        j.captura.cosas = {}

    def _fuera(self, quedan=True):
        """Sales de allí. Devuelve, si procede, la frase de que tus cosas se quedan."""
        c = self.j.captura
        c.preso, c.ultimo = {}, self.p.dia
        if not (c.cosas.get("armas") or c.cosas.get("dinero")):
            c.cosas = {}
        return " " + AJ.frase("frases_quedan", d=max(0, int(c.cosas["hasta"]) - self.p.dia)) if quedan and c.cosas else ""

    def al_caer(self):
        """Desde combate.morir: si caes allí dentro, ya no te tienen."""
        if self.j.captura.preso:
            self._fuera()
            self._salir_menu()

    # ------------------------------------------------------------------ lo que haces
    def aflojar(self):
        s = self.j.captura.preso
        if random.random() * 100 < AJ("cuerda_pillan_pct"):
            s["cuerdas"] = max(0, s["cuerdas"] - AJ.entero("cuerda_min"))
            return AJ.frase("frases_cuerda_pillan")
        s["cuerdas"] = min(100, s["cuerdas"] + random.randint(*sorted((AJ.entero("cuerda_min"), AJ.entero("cuerda_max")))))
        return AJ.frase("frases_libre" if s["cuerdas"] >= 100 else "frases_cuerda")

    def escuchar(self):
        s = self.j.captura.preso
        s["pista"] = min(AJ.entero("pista_tope"), s["pista"] + AJ.entero("escuchar"))
        return AJ.frase("frases_escuchar")

    def aguantar(self):
        return tr("Aprietas los dientes y dejas pasar la hora.")

    def _falla(self):
        s = self.j.captura.preso
        s["cuerdas"], s["cosas"] = 0, False
        return AJ.frase("frases_fallas")

    def escapar(self):
        s = self.j.captura.preso
        if random.random() * 100 >= self.prob("escapar_pct"):
            return self._falla()
        if s["cosas"]:
            self._devolver()
        self.j.stats["fugas_banda"] = self.j.stats.get("fugas_banda", 0) + 1
        return AJ.frase("frases_escapas") + self._fuera()

    def buscar_cosas(self):
        if random.random() * 100 >= self.prob("cosas_pct"):
            return self._falla()
        self.j.captura.preso["cosas"] = True
        return AJ.frase("frases_cosas")

    def quitar_arma(self):
        s, n = self.j.captura.preso, max(1, AJ.entero("guardias"))
        if random.random() * 100 >= self.prob("arma_pct"):
            return self._falla()
        self._devolver()
        self._fuera(quedan=False)
        if "pistola" in self.p.armas_d:
            self.p.dar_arma("pistola", 24)
        self._enemigos(s["banda"], n)
        self.j.stats["fugas_banda"] = self.j.stats.get("fugas_banda", 0) + 1
        return AJ.frase("frases_arma", n=n)

    def pagar(self):
        precio, s = self.precio(), self.j.captura.preso
        if self.j.banco < precio:
            return AJ.frase("frases_no_pagas")
        self.j.banco -= precio
        self.p.cambiar_rep_banda(s["banda"], AJ("pago_calma"), hablar=False)
        return AJ.frase("frases_pagas") + self._fuera()

    # ------------------------------------------------------------------ ir a por lo tuyo
    def opcion_movil(self):
        """En La calle y la policía (menus_crimen.menu), mientras tus cosas sigan allí."""
        c = self.j.captura.cosas
        l = self.p.lug(c.get("lugar")) if c and not self.j.captura.preso else None
        if l is None or self.p.en_servidor:
            return []
        return [Opcion(tr("Recuperar lo que te quitó {banda}: está en {lugar}").format(banda=c["banda"], lugar=l.nombre), self.recuperar,
                       ayuda=tr("Una misión: entrar allí, acabar con quien lo guarda y llevarte tus armas y tu dinero. Hay {d} días para hacerlo.").format(d=max(0, int(c["hasta"]) - self.p.dia)))]

    def recuperar(self):
        p, c = self.p, self.j.captura.cosas
        l = p.lug(c["lugar"])
        if p.mision or p.trabajo or p.evento or l.mapa != p.mundo.id:
            p.app.son("error")
            p.decir(tr("Ahora no puedes: termina lo que tienes entre manos.") if l.mapa == p.mundo.id else tr("Está en otra localidad: ve allí primero."), True)
            return False

        def hecho():
            self._devolver()
            p.decir(quien_es(AJ.frase("frases_recuperas")))
        p._empezar_repetible({
            "id": "recuperar_cosas", "titulo": tr("Recuperar lo tuyo"), "lugar": l.id, "contador": "cosas_recuperadas", "banda": c["banda"], "recompensa": {}, "al_completar": hecho,
            "pasos": [{"tipo": "eliminar", "lugar": l.id, "texto": tr("Tus cosas están en {lugar}, y las guardan los de {banda}. Acaba con ellos.").format(lugar=l.nombre, banda=c["banda"]),
                       "enemigos": p._fp_enemigos(c["banda"], AJ.entero("guardias") + 1)},
                      {"tipo": "recoger", "lugar": l.id, "objeto": tr("La caja con tus cosas"), "texto": tr("Ya no queda nadie. Coge la caja con tus cosas.")}]})
        return True


def opciones(si_no, lista_p, D):
    con = D("captura_bandas", cuando=lambda c: c["captura_bandas"] != "no")
    return [lista_p("captura_bandas", tr("Que una banda te secuestre a ti"), {"no": tr("no"), "rara": tr("rara vez"), "normal": tr("normal"), "a_menudo": tr("a menudo")},
                    tr("Si una banda te odia de verdad, puede salirte al paso cuando vas a pie: les plantas cara, corres o vas con ellos. Si te cogen, te quitan las armas y parte del dinero y te encierran en un "
                       "escondite, y hora a hora decides cómo salir: soltarte y escapar, quitarle el arma a uno, pagar o aguantar hasta que los de tu banda den contigo, antes cuanto más leales sean. Lo que te quitan "
                       "se puede recuperar. Con normal, que es lo de serie, no vuelve a pasar en {n} días; con rara vez, en {r}; con a menudo, en {m}. Con no, no pasa nunca. Es aparte de los secuestros de tu "
                       "familia. Solo sin conexión.").format(n=AJ.entero("dias_normal"), r=AJ.entero("dias_rara"), m=AJ.entero("dias_a_menudo"))),
            lista_p("captura_trato", tr("Cómo te tratan si te secuestran"), {"suave": tr("suave, solo amenazas"), "normal": tr("normal, también golpes"), "duro": tr("duro, pueden matarte")},
                    tr("Con suave, te amenazan, pero nadie te toca. Con normal, que es lo de serie, a veces te pegan, sin llegar nunca a matarte. En los dos, si pasa mucho tiempo, se cansan y te sueltan. Con duro, no "
                       "te sueltan, y si tardas demasiado en salir, acaban contigo."), depende=con)]
