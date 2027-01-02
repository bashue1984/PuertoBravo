"""Con qué te quedas de quien llevabas: al seguir la historia como otra persona, por la muerte permanente (vida_sigue.py) o al
pasar el testigo (historia_mas.py), se pregunta si sigues con su banda, su fama, sus enemistades y sus contactos.

El testamento reparte los bienes; esto es lo que no se firma ante notario. Cada cosa que dejas tiene su consecuencia:

- La banda: la lleva su segundo. Unas veces os despedís bien y te dan tu parte; otras lo toman por una traición y te buscan.
- La fama: ni la de la calle ni el aprecio de los vecinos. Empiezas de cero con los dos.
- Las enemistades: se hacen las paces con las bandas y se olvidan los rivales. Si te quedas la banda, no todos se lo creen.
- Los contactos: la gente que conocía deja de tratarte. Tu familia y los padres de tus hijos, no.

Opción «herencia_elegir»: preguntar o todo (heredarlo todo, como antes). Subsistema p.sis.herencia. Los números y las frases,
en familia_mas.json y en el editor.
"""
import random

from .ajustes import Ajustes, quien_es
from .entidades import Jugador
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("herencia_eleccion", {
    "banda_bien_pct": 60, "banda_parte": 150, "banda_horas": 30, "banda_gente": 3, "guardan_pct": 40, "guardan_parte": 50, "sin_banda_prestigio": 3,
}, {
    "frases_banda_bien": [tr("{segundo} se queda con la banda. Os dais la mano y te da un sobre: {euros}. «Por los viejos tiempos».")],
    "frases_banda_mal": [tr("{segundo} se queda con la banda, pero no le ha gustado. «De aquí no se sale así», dice. Ten cuidado estos días.")],
    "frases_fama": [tr("Nadie tiene por qué saber de quién eres familia. En la calle y en el barrio empiezas de cero.")],
    "frases_enemigos": [tr("Haces correr la voz: lo de {d} se fue con {d}. Las bandas que le odiaban te dejan en paz.")],
    "frases_enemigos_dudan": [tr("Haces correr la voz: lo de {d} se fue con {d}. Pero sigues con su banda, y no todos se lo creen: {lista}.")],
    "frases_contactos": [tr("Cambias de número. La gente que conocía a {d} deja de llamar.")],
    "frases_nada": [tr("Te quedas con todo, lo bueno y lo malo.")],
}, cero=("banda_bien_pct", "banda_parte", "guardan_pct", "guardan_parte", "sin_banda_prestigio"))

COSAS = ("banda", "fama", "enemigos", "contactos")
NO_SE_VAN = ("progenitor", "cunado", "abuelo")                   # de la familia: no dejan de tratarte


@registrar
class Herencia(Subsistema):
    nombre = "herencia"

    def __init__(self, p):
        super().__init__(p)
        self.azar = random.Random()                              # sus tiradas no tocan el azar del resto del juego

    def pregunta(self):
        return self.p.cfg["herencia_elegir"] != "todo" and not self.p.en_servidor

    def _enemigas(self):
        return [b for b, v in (self.j.rep_bandas or {}).items() if float(v) < 0]

    def _contactos(self):
        """La gente que no es de tu familia: los identificadores de sus relaciones."""
        j = self.j
        familia = {h.get("pareja") for h in self.p.fam_hijos()} | {j.pareja, j.convive}
        return [pid for pid, r in j.relaciones.items() if isinstance(r, dict) and r.get("parentesco") not in NO_SE_VAN and pid not in familia]

    def que_hay(self):
        """Lo que se puede dejar: {cosa: cómo se dice}. Lo que no hay, no se pregunta."""
        p, j = self.p, self.j
        out = {}
        if j.banda:
            out["banda"] = tr("Su banda, de {n}").format(n=int(j.banda))
        if j.reputacion or j.ciudadania:
            out["fama"] = tr("Su fama: {r} en la calle y {c} de prestigio en el barrio").format(r=int(j.reputacion), c=int(j.ciudadania))
        n = len(self._enemigas()) + len(p.rv_lista())
        if n or j.represalias or j.amenaza:
            out["enemigos"] = tr("Sus enemistades: {n}").format(n=max(1, n))
        m = len(self._contactos()) + len(j.conocidos)
        if m:
            out["contactos"] = tr("Sus contactos: {n}").format(n=m)
        return out

    # ------------------------------------------------------------------ dejar cada cosa
    def aplicar(self, dejar, difunto):
        """Deja las cosas de `dejar`. Devuelve las frases de lo que pasa."""
        frases = [getattr(self, "_dejar_" + k)(difunto) for k in COSAS if k in dejar]      # la banda, antes que las enemistades
        for k in dejar:
            self.j.stats["herencia_sin_" + k] = self.j.stats.get("herencia_sin_" + k, 0) + 1
        return [quien_es(t) for t in frases] or [AJ.frase("frases_nada")]

    def _dejar_banda(self, difunto):
        p, j = self.p, self.j
        gente = [f for f in j.banda_gente or [] if isinstance(f, dict) and f.get("n")]
        segundo = gente[0]["n"] if gente else tr("El segundo de la banda")
        n = int(j.banda)
        j.banda, j.banda_gente, j.territorios, j.banda_nombre, j.amenaza = 0, [], [], "", None
        if AJ("sin_banda_prestigio"):
            p.cambiar_ciudadania(AJ("sin_banda_prestigio"))
        if self.azar.random() * 100 < AJ("banda_bien_pct"):
            parte = int(AJ("banda_parte") * n)
            j.dinero += parte
            return AJ.frase("frases_banda_bien", segundo=segundo, euros=euros(parte))
        j.represalias.append({"cuando": p.dia * 1440.0 + p.reloj + AJ("banda_horas") * 60.0, "lugar": segundo, "n": AJ.entero("banda_gente"), "traicion": True})
        return AJ.frase("frases_banda_mal", segundo=segundo)

    def _dejar_fama(self, difunto):
        j, base = self.j, Jugador()
        j.reputacion, j.ciudadania = base.reputacion, base.ciudadania
        j.prestigio.sobre = 0.0
        return AJ.frase("frases_fama")

    def _dejar_enemigos(self, difunto):
        """Con la banda, algunos no se lo creen: su odio se queda en parte."""
        p, j = self.p, self.j
        guardan = []
        for b in self._enemigas():
            if j.banda and self.azar.random() * 100 < AJ("guardan_pct"):
                j.rep_bandas[b] = float(j.rep_bandas[b]) * AJ("guardan_parte") / 100.0
                guardan.append(b)
            else:
                j.rep_bandas[b] = 0.0
        for r in p.rv_lista():
            r["estado"] = "olvidado"
        j.represalias = [r for r in j.represalias if r.get("traicion")]      # las de su banda, si acabas de dejarla, no
        if not guardan:
            j.amenaza = None
        return AJ.frase("frases_enemigos_dudan", d=difunto, lista=", ".join(guardan)) if guardan else AJ.frase("frases_enemigos", d=difunto)

    def _dejar_contactos(self, difunto):
        j = self.j
        for pid in self._contactos():
            del j.relaciones[pid]
        j.conocidos = []
        return AJ.frase("frases_contactos", d=difunto)

    # ------------------------------------------------------------------ el menú
    def preguntar(self, difunto, al_acabar=None):
        """Tras el relevo: con qué te quedas. Si no hay nada que elegir o la opción está en todo, sigue sin preguntar.
        Devuelve el menú, o None."""
        cosas = self.que_hay() if self.pregunta() else {}
        if not cosas:
            if al_acabar:
                al_acabar()
            return None
        app, dejar, hecho = self.p.app, set(), [False]

        def cambiar(k):
            def f(d=1):
                dejar.symmetric_difference_update({k})
                app.decir(texto(k), True)
            return f

        def texto(k):
            return tr("{cosa}. {v}").format(cosa=cosas[k], v=tr("Lo dejas atrás") if k in dejar else tr("Te quedas con ello"))

        def seguir():
            hecho[0] = True
            app.cerrar(m)
            app.decir(" ".join(self.aplicar(dejar, difunto)), True)
            if al_acabar:
                al_acabar()

        def todo():
            if hecho[0]:
                return
            hecho[0] = True
            if al_acabar:
                al_acabar()
        ayudas = {"banda": tr("Si la dejas, la lleva su segundo y pierdes sus barrios. Puede que te despidan bien y te den tu parte, o que lo tomen por una traición."),
                  "fama": tr("Si la dejas, empiezas de cero: ni te temen en la calle ni te aprecian en el barrio."),
                  "enemigos": tr("Si las dejas, las bandas que le odiaban y sus rivales te olvidan. Si te quedas con la banda, no todos se lo creen."),
                  "contactos": tr("Si los dejas, la gente que conocía deja de tratarte. Tu familia sigue.")}
        ops = [Opcion(lambda k=k: texto(k), cambiar(k), ajuste=cambiar(k), ayuda=ayudas[k] + " " + tr("Intro, o las flechas izquierda y derecha, lo cambian.")) for k in COSAS if k in cosas]
        ops.append(Opcion(tr("Seguir así"), seguir, ayuda=tr("Lo que dejas, no se recupera.")))
        m = Menu(app, tr("¿Con qué te quedas de lo que era de {d}?").format(d=difunto), ops, al_cerrar=todo,
                 intro=tr("De serie, te quedas con todo. Escape sigue con todo."))
        app.abrir(m)
        return m


def opciones(si_no, lista_p, D):
    return [lista_p("herencia_elegir", tr("Elegir con qué te quedas al heredar"),
                    {"preguntar": tr("preguntar"), "todo": tr("te lo quedas todo")},
                    tr("Cuando sigues la historia como otra persona, por la muerte permanente o al pasar el testigo, puedes no quedarte con la banda, la fama, las enemistades o los "
                       "contactos de quien llevabas. Cada cosa que dejas tiene su consecuencia. Con preguntar, que es lo de serie, sale un menú; con te lo quedas todo, como antes."))]
