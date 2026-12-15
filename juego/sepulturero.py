"""El oficio de sepulturero o sepulturera (issue 168): un turno de día o de noche en el cementerio.

- De día, con el cementerio abierto: si hay entierro (casi siempre), cavar la fosa antes de que llegue, bajar el ataúd
  con cuerdas entre todos, cubrirlo y dejar las flores; entre entierro y entierro, lo de cada día (limpiar lápidas,
  cortar la hierba, cambiar flores, abrir un nicho...); y al acabar, cerrar la verja. El día de Todos los Santos (la
  fiesta de los datos, fiestas_mas) hay más trabajo, con su propio ajetreo, y se paga más.
- De noche, con el cementerio cerrado: la ronda, con el silencio, el viento y la lechuza. Con la opción «El turno de noche
  en el cementerio» en «con sus sucesos» puede haber ladrones de tumbas, chavales haciendo ruido o alguien llorando ante
  una tumba a medianoche; en «tranquilo», solo la ronda; en «no», no hay turno de noche.

Cada tarea suena y se cuenta, y en cada una eliges cómo la haces, como en los oficios que se juegan
(oficios_jugados.py): sale bien, regular o mal, y lo que traiga (prestigio, ánimo, fama...). Se juega como una escena
(ciudad_viva.Escena): Intro adelanta, N repite, Tabulador dice el momento, F1 las teclas y Escape se va antes, cobrando
lo hecho. Un turno de día y uno de noche al día.

Las tareas están en evolucion.json, sección tareas_cementerio; los números y las frases, en la sección sepulturero; las
dos en el editor. Opción «Trabajar de sepulturero o sepulturera». Subsistema p.sis.sepulturero; lo tuyo, en
j.funeraria.sepulturero (estado_funeraria.py).
"""
import random

from . import contenido, cruces
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Opcion
from .formato import euros
from .ciudad_viva import Escena
from .oficios_jugados import aplicar_efectos
from . import museos, funeraria_comun as FC

AJ = Ajustes("sepulturero", {
    "paga_bien": 35, "regular_pct": 40, "santos_pct": 50, "noche_pct": 30, "entierro_pct": 75, "tareas_dia": 3, "tareas_santos": 2,
    "tareas_noche": 3, "horas_dia": 6, "horas_noche": 6, "noche_desde": 22, "noche_hasta": 6, "seg_paso": 5, "prestigio_bien": 0.3,
}, {
    "frases_dia": [tr("Te pones el mono, coges la pala del cobertizo y el capataz te da el parte del día. Grava, cipreses y mucho silencio.")],
    "frases_entierro": [tr("Hoy hay entierro a mediodía: hay que tenerlo todo listo antes de que llegue el coche fúnebre.")],
    "frases_sin_entierro": [tr("Hoy no hay ningún entierro: toca lo de cada día.")],
    "frases_santos": [tr("Es Todos los Santos: el cementerio se llena de gente con flores desde primera hora. Hoy no se para.")],
    "frases_noche": [tr("Cierras la verja por dentro y enciendes la linterna. De noche el cementerio es otro: el viento entre los cipreses, la grava, "
                        "y una lechuza que no se calla.")],
    "frases_fin": [tr("Se acaba tu turno de sepulturer[o|a]: {bien} bien, {regular} regular y {mal} mal. Cobras {euros}.")],
    "frases_fin_corto": [tr("Te vas antes de acabar el turno. Te pagan lo hecho: {euros}.")],
    "frases_hoy": [tr("Hoy ya has hecho tu {turno} en el cementerio. Vuelve mañana.")],
    "frases_fuera_hora": [tr("El turno de noche es de {a} a {b}.")],
    "frases_sin_tareas": [tr("Hoy no hay nada que hacer en el cementerio.")],
    "frases_dejar": [tr("Lo dejas para luego. Alguien tendrá que hacerlo.")],
    "bucles_dia": ["cementerio"], "bucles_noche": ["cementerio"], "sonidos_noche": ["buho", "viento_playa", "grava_pasos"],
})

_AZAR = random.Random()                                         # sus tiradas no tocan el azar del resto del juego
_DATOS = {"tareas": []}
TURNOS = ("entierro", "dia", "santos", "cierre", "noche")


def configurar(d):
    _DATOS["tareas"] = [t for t in d.get("tareas_cementerio", []) if isinstance(t, dict) and t.get("id") and t.get("turno") in TURNOS
                        and isinstance(t.get("opciones"), list) and t["opciones"]]


def tareas(turno):
    return [t for t in _DATOS["tareas"] if t.get("turno") == turno]


def _orden(t):
    try:
        return int(t.get("orden", 0) or 0)
    except (TypeError, ValueError):
        return 0


@registrar
class Sepulturero(Subsistema):
    nombre = "sepulturero"

    def activo(self):
        return bool(FC.cfg(self.p, "sepulturero", True)) and contenido.permite(self.p, "oficios_jugados")

    def noche_activa(self):
        return self.activo() and FC.cfg(self.p, "sepulturero_noche", "normal") != "no"

    def st(self):
        d = self.j.funeraria.sepulturero
        for k, v in (("dia", -1), ("noche", -1), ("turnos", 0), ("bien", 0), ("santos", 0)):
            d.setdefault(k, v)
        return d

    def nombre_oficio(self):
        return tr("sepulturera") if self.j.genero == "m" else tr("sepulturero")

    def es_noche(self, hora=None):
        h = int(self.p.reloj // 60) % 24 if hora is None else hora
        a, b = AJ.entero("noche_desde"), AJ.entero("noche_hasta")
        return a <= h < b if a <= b else (h >= a or h < b)

    # ------------------------------------------------------------------ en el menú del cementerio
    def opciones_cementerio(self, l, abierto=True):
        """Lo que sale en el menú del cementerio (menus_museo.menu_cementerio): el turno de día con el cementerio abierto y
        el de noche con él cerrado."""
        if not self.activo() or museos.cementerio(l) is None:
            return []
        ops = []
        if abierto:
            ops.append(Opcion(tr("Trabajar de {oficio}: un turno de día").format(oficio=self.nombre_oficio()), lambda: self.turno(l, noche=False), callado=True,
                              ayuda=tr("Si hay entierro, cavas la fosa, bajáis el ataúd con cuerdas, lo cubres y dejas las flores; entre entierro y entierro, "
                                       "lo de cada día; y al acabar, cierras la verja. En cada tarea eliges cómo la haces. Todos los Santos se paga más. "
                                       "Un turno de día al día.")))
        elif self.noche_activa() and self.es_noche():
            ops.append(Opcion(tr("Trabajar de {oficio}: el turno de noche").format(oficio=self.nombre_oficio()), lambda: self.turno(l, noche=True), callado=True,
                              ayuda=tr("La ronda con la linterna, con el cementerio cerrado: el silencio, el viento y la lechuza, y lo que pueda pasar. "
                                       "Se paga algo más. Un turno de noche al día.")))
        return ops

    # ------------------------------------------------------------------ el turno
    def lista_del_turno(self, noche, azar=_AZAR):
        """Las tareas de este turno, en orden: el entierro, lo de cada día (y lo de Todos los Santos) y cerrar la verja; o
        la ronda de noche."""
        if noche:
            cand = tareas("noche")
            if FC.cfg(self.p, "sepulturero_noche", "normal") == "tranquila":
                cand = [t for t in cand if not t.get("suceso")]
            azar.shuffle(cand)
            return cand[:max(1, AJ.entero("tareas_noche"))], False
        lista = []
        santos = FC.es_todos_santos(self.p)
        entierro = santos or azar.random() * 100 < AJ("entierro_pct")
        if entierro:
            lista += sorted(tareas("entierro"), key=_orden)
        dia = tareas("dia")
        azar.shuffle(dia)
        lista += dia[:max(0, AJ.entero("tareas_dia"))]
        if santos:
            extra = tareas("santos")
            azar.shuffle(extra)
            lista += extra[:max(0, AJ.entero("tareas_santos"))]
        lista += sorted(tareas("cierre"), key=_orden)
        return lista, entierro

    def turno(self, l, noche=False, azar=_AZAR):
        p = self.p
        st = self.st()
        clave = "noche" if noche else "dia"
        if noche and not self.es_noche():
            p.app.son("error")
            return p.app.decir(AJ.frase("frases_fuera_hora", a=AJ.entero("noche_desde"), b=AJ.entero("noche_hasta")), True)
        if st[clave] == p.dia:
            return p.app.decir(AJ.frase("frases_hoy", turno=tr("turno de noche") if noche else tr("turno de día")), True)
        lista, entierro = self.lista_del_turno(noche, azar)
        if not lista:
            return p.app.decir(AJ.frase("frases_sin_tareas"), True)
        st[clave] = p.dia
        santos = not noche and FC.es_todos_santos(p)
        cuenta = {"bien": 0, "regular": 0, "mal": 0, "noche": noche, "santos": santos, "hechas": 0, "total": len(lista)}
        titulo = tr("Turno de noche en {lugar}").format(lugar=l.nombre) if noche else tr("Turno de {oficio} en {lugar}").format(oficio=self.nombre_oficio(), lugar=l.nombre)
        e = Escena(p, titulo, al_acabar=lambda: self._fin(e, cuenta, False))
        e.al_salir = lambda: self._fin(e, cuenta, True)
        e.cuenta = cuenta

        def empezar():
            for b in AJ.lista("bucles_noche" if noche else "bucles_dia"):
                e.bucle(b, vol=0.3)
            partes = [AJ.frase("frases_noche" if noche else "frases_dia")]
            if santos:
                partes.append(AJ.frase("frases_santos"))
            elif not noche:
                partes.append(AJ.frase("frases_entierro" if entierro else "frases_sin_entierro"))
            e.decir(" ".join(x for x in partes if x))
        e.paso(0.5, tr("la llegada"), empezar)
        for k, t in enumerate(lista):
            if noche and k:
                e.paso(AJ("seg_paso") / 2.0, tr("la ronda"), lambda: e.son(azar.choice(AJ.lista("sonidos_noche")), vol=0.5) if AJ.lista("sonidos_noche") else None)
            e.paso(AJ("seg_paso"), str(t.get("nombre", "")), (lambda t=t: self._tarea(e, t, cuenta, azar)))
        p.app.abrir(e)
        return e

    def _tarea(self, e, t, cuenta, azar):
        p = self.p
        if t.get("sonido"):
            e.son(t["sonido"], vol=0.7)
        opciones = list(t.get("opciones") or [])
        azar.shuffle(opciones)

        def elegir(x):
            def f():
                nota = x.get("nota") if x.get("nota") in ("bien", "regular", "mal") else "regular"
                cuenta[nota] += 1
                cuenta["hechas"] += 1
                e.son({"bien": "nivel", "regular": "menu_mover", "mal": "error"}[nota], vol=0.5)
                if x.get("sonido"):
                    e.son(x["sonido"], vol=0.7)
                e.decir(str(x.get("r", "")))
                aplicar_efectos(p, x.get("efectos"))             # lo que trae: prestigio, ánimo, fama... (oficios_jugados.py)
            return f

        def dejar():
            cuenta["mal"] += 1
            cuenta["hechas"] += 1
            e.decir(AJ.frase("frases_dejar"))
        e.elegir(str(t.get("texto", "")), [(str(x.get("t", "")), tr("Lo que haces."), elegir(x)) for x in opciones]
                 + [(tr("Dejarlo para luego"), tr("No lo haces. Cuenta como mal hecho. También con Escape."), dejar)])

    def paga(self, cuenta):
        base = AJ("paga_bien")
        n = cuenta["bien"] * base + cuenta["regular"] * base * AJ("regular_pct") / 100.0
        if cuenta.get("santos"):
            n *= 1 + AJ("santos_pct") / 100.0
        if cuenta.get("noche"):
            n *= 1 + AJ("noche_pct") / 100.0
        return int(round(n * cruces.factor_paga(self.p)))      # con una herida o malo, rindes menos (cruces.py)

    def _fin(self, e, cuenta, antes):
        p = self.p
        st = self.st()
        n = self.paga(cuenta)
        total = max(1, cuenta["total"])
        p.pasar_horas(AJ("horas_noche" if cuenta["noche"] else "horas_dia") * (cuenta["hechas"] / float(total) if antes else 1.0))
        if n:
            contenido.ingreso(p, "oficios", n)                   # en un servidor que lo tiene en privado, se justifica (contenido.py)
            p.dar_dinero(n)
        st["turnos"] += 1
        if cuenta["santos"]:
            st["santos"] += 1
        if not antes and cuenta["bien"] > cuenta["mal"]:
            st["bien"] += 1
            p.cambiar_ciudadania(AJ("prestigio_bien"))
        p.j.stats["turnos_sepulturero"] = p.j.stats.get("turnos_sepulturero", 0) + 1
        e.final = (AJ.frase("frases_fin_corto", euros=euros(n)) if antes else
                   AJ.frase("frases_fin", bien=cuenta["bien"], regular=cuenta["regular"], mal=cuenta["mal"], euros=euros(n)))
