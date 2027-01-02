"""La cabina de pintura de tu taller: se compra como las demás máquinas y se maneja como en un taller de verdad.

Cada pintada va paso a paso: limpiar y desengrasar, lijar, tapar lo que no se pinta, protegerte, poner la temperatura, la
imprimación, el color, el barniz y el secado. En cada uno se elige cómo hacerlo; lo que se hace mal se nota en el acabado.
Los filtros se ensucian y hay que cambiarlos, y las mascarillas se gastan: sin ella, los vapores hacen daño.

- Para manejarla hay que aprender: el título «Pintura en cabina» de la academia (vida.json, titulos).
- Con ella, tu vehículo se pinta con menos pintura y en menos tiempo que a mano, y si queda perfecto la chapa sale
  reforzada. Además se pinta para clientes, unos pocos encargos al día, que pagan según cómo quede.
- Sin cabina, pintar tu vehículo sigue como siempre (menus_taller.pintar_tu_vehiculo).

Opción «La cabina de pintura» (cabina_pintura): completa; sencilla, sin curso, filtros ni mascarilla; o no. Subsistema
p.sis.cabina; lo de cada taller, en j.cabina; los pasos, los encargos y los números, en negocios_ampliar.json
(pasos_cabina, encargos_cabina y ajuste_cabina). Solo sin conexión, como tu taller.
"""
import random

from . import talleres as T
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("ajuste_cabina", {
    "encargos_dia": 2, "encargos_lista": 3, "filtros_gasto": 10, "filtros_sucios": 30, "filtros_resta": 15, "filtros_precio": 90,
    "mascarillas_caja": 10, "mascarillas_precio": 25, "sin_mascarilla_salud": 12, "practica_bien": 4, "practica_mal": 1, "practica_ayuda": 10,
    "nota_buena": 85, "nota_mala": 50, "fama_bien": 3, "fama_mal": 4, "propio_pintura_pct": 70, "propio_minutos": 50, "refuerzo_pct": 10,
}, {
    "frases_perfecto": [tr("Sale de la cabina liso y brillante, sin una mota. Así se pinta.")],
    "frases_normal": [tr("Queda bien. De cerca se ve algún defecto, pero cumple.")],
    "frases_mal": [tr("Ha quedado mal: se ven las marcas y la pintura no está pareja.")],
    "frases_polvo": [tr("Con los filtros tan sucios, han caído motas de polvo en la pintura.")],
    "frases_sin_mascarilla": [tr("Respiras los vapores de la pintura sin mascarilla: te mareas y te escuece la garganta.")],
    "frases_paga": [tr("{cliente} te paga {euros}.")],
}, cero=("filtros_gasto", "filtros_resta", "sin_mascarilla_salud", "practica_ayuda", "refuerzo_pct"))

TITULO = "pintor_cabina"
MASCARILLA = "mascarilla"                        # el paso de protegerte, que depende de las que te quedan


def _num(d, k, serie=0.0):
    try:
        return float(d.get(k, serie))
    except (TypeError, ValueError):
        return float(serie)


@registrar
class Cabina(Subsistema):
    nombre = "cabina"

    # ------------------------------------------------------------------ si se puede
    def modo(self):
        return "no" if self.p.en_servidor or not T.activo(self.p) or not self.pasos_datos() else self.p.cfg["cabina_pintura"]

    def pasos_datos(self):
        return [x for x in self.p.datos.get("pasos_cabina", []) if x.get("id") and (x["id"] == MASCARILLA or x.get("opciones"))]

    def completa(self):
        return self.modo() == "completa"

    def hay(self, l):
        """¿Tienes una cabina en este taller tuyo, y con la opción de manejarla?"""
        return self.modo() != "no" and T.es_mio(self.p, l) and "cabina" in self.p.tal_maquinas(l)

    def sabe(self):
        """¿Sabes manejarla? Con la opción completa hace falta el título; en unos datos sin él, no."""
        return not self.completa() or self.p.hon_titulo(TITULO) is None or TITULO in self.p.hon_titulos()

    def motivo(self, l):
        """Por qué no puedes pintar ahora en ella, o vacío."""
        if not self.hay(l):
            return tr("Aquí no tienes una cabina de pintura.")
        if self.p.tal_precintado(l):
            return tr("Tu taller está precintado.")
        if not self.sabe():
            return tr("No sabes manejar la cabina: se aprende en la academia, con el título de pintura en cabina.")
        if self.completa() and self.estado(l)["filtros"] <= 0:
            return tr("Los filtros están atascados: cámbialos antes de pintar.")
        return ""

    def estado(self, l):
        e = self.j.cabina.talleres.setdefault(l.id, {})
        e.setdefault("filtros", 100)
        e.setdefault("pintados", 0)
        return e

    def pasos(self):
        """Los pasos de una pintada. En la sencilla, sin los de protegerte ni la temperatura."""
        return [x for x in self.pasos_datos() if self.completa() or not (x["id"] == MASCARILLA or x.get("solo_completa"))]

    # ------------------------------------------------------------------ una pintada
    def pintar(self, l, que, minutos, al_acabar, rng=random):
        """Pinta algo en la cabina, paso a paso. Al final, `al_acabar(nota)` con la nota de 0 a 100, y su frase; si se
        deja a medias, al_acabar(None)."""
        motivo = self.motivo(l)
        if motivo:
            self.p.app.son("error")
            return self.p.decir(motivo, True)
        t = {"l": l, "que": que, "minutos": minutos, "i": 0, "resta": 0.0, "pasos": self.pasos(), "fin": al_acabar, "rng": rng}
        return self._paso(t, "")

    def _opciones_paso(self, x):
        """[(texto, resta, lo que se dice, si protege)] de un paso."""
        if x["id"] != MASCARILLA:
            return [(str(o.get("texto", "")), _num(o, "resta"), str(o.get("dice") or ""), True) for o in x["opciones"] if isinstance(o, dict) and o.get("texto")]
        out = [(tr("Pintar sin mascarilla"), 0.0, "", False)]
        if self.j.cabina.mascarillas > 0:
            out.insert(0, (tr("Ponerte una mascarilla nueva. Quedan {n}").format(n=int(self.j.cabina.mascarillas)), 0.0, tr("Te ajustas la mascarilla y los guantes."), True))
        return out

    def _paso(self, t, antes):
        app = self.p.app
        if t["i"] >= len(t["pasos"]):
            return self._acabar(t, antes)
        x = t["pasos"][t["i"]]
        lista = self._opciones_paso(x)
        t["rng"].shuffle(lista)

        def elegir(o):
            def f():
                app.cerrar(m)
                texto, resta, dice, protege = o
                t["resta"] += resta
                if x.get("sonido"):
                    self.p.son(str(x["sonido"]), cat="interfaz", vol=0.7)
                if x["id"] == MASCARILLA:
                    if protege:
                        self.j.cabina.mascarillas = max(0, int(self.j.cabina.mascarillas) - 1)
                    else:
                        self.j.salud = max(1.0, self.j.salud - AJ("sin_mascarilla_salud"))
                        dice = AJ.frase("frases_sin_mascarilla")
                t["i"] += 1
                self._paso(t, dice)
            return f

        def dejar():
            app.cerrar(m)
            t["fin"](None)
        titulo = tr("{que}, paso {n} de {total}: {paso}").format(que=t["que"], n=t["i"] + 1, total=len(t["pasos"]), paso=str(x.get("nombre", "")).lower())
        m = Menu(app, titulo, [Opcion(o[0], elegir(o), callado=True, ayuda=str(x.get("ayuda") or "") or tr("Lo que hagas aquí se nota en el acabado.")) for o in lista]
                 + [Opcion(tr("Dejarlo a medias"), dejar, callado=True, ayuda=tr("Lo que has gastado no vuelve."))], escapable=False, intro=antes or None)
        app.abrir(m)
        return m

    def _acabar(self, t, antes):
        p, st = self.p, self.j.cabina
        e = self.estado(t["l"])
        nota = 100.0 - t["resta"] + AJ("practica_ayuda") * float(st.practica) / 100.0
        partes = [antes]
        if self.completa():
            if e["filtros"] < AJ("filtros_sucios"):
                nota -= AJ("filtros_resta")
                partes.append(AJ.frase("frases_polvo"))
            e["filtros"] = max(0, int(e["filtros"] - AJ("filtros_gasto")))
        nota = max(0.0, min(100.0, nota))
        buena = nota >= AJ("nota_buena")
        st.practica = min(100.0, float(st.practica) + AJ("practica_bien" if buena else "practica_mal"))
        e["pintados"] = int(e["pintados"]) + 1
        p.pasar_horas(max(0.25, t["minutos"] * (1 - float(st.practica) / 300.0) / 60.0))
        p.son("compresor", cat="interfaz", vol=0.5)
        partes.append(AJ.frase("frases_perfecto" if buena else "frases_mal" if nota < AJ("nota_mala") else "frases_normal"))
        partes.append(t["fin"](nota) or "")
        p.decir(" ".join(x for x in partes if x), True)
        return nota

    # ------------------------------------------------------------------ tu vehículo
    def coste_propio(self, coste):
        """Con la pistola y la cabina se tira menos pintura que a mano."""
        return int(coste * AJ("propio_pintura_pct") / 100.0)

    def pintar_vehiculo(self, l, v, coste, hecho):
        """Tu vehículo: `hecho()` le cambia el color y las matrículas. Perfecto, la chapa queda reforzada."""
        motivo = self.motivo(l)
        if motivo:
            self.p.app.son("error")
            return self.p.decir(motivo, True)
        if not self.p.pagar_sin_fiar(coste):
            return None

        def fin(nota):
            if nota is None:
                return self.p.decir(tr("Lo dejas a medias. La pintura ya la habías pagado."), True)
            hecho()
            t = tr("{coche}, pintado en tu cabina y con matrículas nuevas. La policía ya no busca este vehículo.").format(coche=v.nombre)
            if nota >= AJ("nota_buena") and AJ("refuerzo_pct") and v.salud < v.salud_max:
                v.salud = min(v.salud_max, v.salud + v.salud_max * AJ("refuerzo_pct") / 100.0)
                t += " " + tr("De paso, la chapa queda mejor de lo que estaba.")
            return t
        return self.pintar(l, v.nombre, AJ("propio_minutos"), fin)

    # ------------------------------------------------------------------ los clientes
    def encargos_hoy(self, l):
        """Los de hoy, siempre los mismos en el día, menos los que ya has hecho."""
        cand = [x for x in self.p.datos.get("encargos_cabina", []) if x.get("id") and x.get("nombre")]
        rng = random.Random(f"{self.j.semilla}-cabina-{l.id}-{self.p.dia}")
        e = self.estado(l)
        hechos = e.get("hechos") if e.get("dia") == self.p.dia else None
        return [x for x in rng.sample(cand, min(AJ.entero("encargos_lista"), len(cand))) if x["id"] not in (hechos or [])]

    def quedan_hoy(self):
        st = self.j.cabina
        return max(0, AJ.entero("encargos_dia") - (int(st.hoy) if st.dia == self.p.dia else 0))

    def precio(self, l, x):
        pre = {"bajos": -T.AJ("precios_bajos"), "altos": T.AJ("precios_altos")}.get(self.p.tal_mio(l).get("precios"), 0.0)
        return int(_num(x, "precio", 200) * (1 + pre / 100.0) * (0.75 + self.p.tal_fama(l) / 200.0))

    def encargo(self, l, x):
        """Pintar para un cliente: gasta pintura de tu estantería y paga según cómo quede."""
        p, st = self.p, self.j.cabina
        motivo = self.motivo(l) or ("" if self.quedan_hoy() else tr("Hoy ya no da tiempo a pintar más: la pintura tiene que secar. Vuelve mañana."))
        if motivo:
            p.app.son("error")
            return p.decir(motivo, True)
        latas, piezas, pz = max(1, int(_num(x, "pintura", 1))), p.tal_mio(l)["piezas"], T.pieza("pintura")
        hay = int(piezas.get("pintura", 0))
        if pz and hay < latas and not p.pagar_sin_fiar((latas - hay) * pz["coste"]):
            return None
        piezas["pintura"] = max(0, hay - latas)
        if st.dia != p.dia:
            st.dia, st.hoy = p.dia, 0
        st.hoy = int(st.hoy) + 1
        e = self.estado(l)
        e["hechos"] = (e.get("hechos") or [] if e.get("dia") == p.dia else []) + [x["id"]]
        e["dia"] = p.dia
        precio = self.precio(l, x)

        def fin(nota):
            if nota is None:
                p.tal_cambiar_fama(l, -AJ("fama_mal"))
                return p.decir(tr("Lo dejas a medias. El cliente se lo lleva a otro taller, y no está contento."), True)
            n = int(precio * max(0.3, nota / 100.0))
            p.dar_dinero(n)
            p.tal_cambiar_fama(l, AJ("fama_bien") if nota >= AJ("nota_buena") else -AJ("fama_mal") if nota < AJ("nota_mala") else 0)
            return AJ.frase("frases_paga", cliente=str(x.get("cliente") or tr("El cliente")), euros=euros(n))
        return self.pintar(l, str(x["nombre"]), _num(x, "minutos", 120), fin)

    # ------------------------------------------------------------------ el menú de la cabina
    def estado_txt(self, l):
        if not self.completa():
            return tr("La cabina de pintura")
        return tr("La cabina de pintura: filtros al {f} por ciento, {m} mascarillas").format(f=int(self.estado(l)["filtros"]), m=int(self.j.cabina.mascarillas))

    def opciones_negocio(self, l):
        """En «Llevar el negocio» de tu taller."""
        if not self.hay(l):
            return []
        return [Opcion(lambda: self.estado_txt(l), lambda: self.menu(l), ayuda=tr("Pintar para clientes, cambiar los filtros y comprar mascarillas. Tu vehículo se pinta viniendo con él."))]

    def cambiar_filtros(self, l):
        if self.p.sis.pagos.pagar(AJ.entero("filtros_precio")):
            self.estado(l)["filtros"] = 100
            self.p.son("compresor", cat="interfaz", vol=0.6)
            self.p.decir(tr("Filtros nuevos: el aire vuelve a salir limpio."), True)

    def comprar_mascarillas(self):
        if self.p.sis.pagos.pagar(AJ.entero("mascarillas_precio")):
            self.j.cabina.mascarillas = int(self.j.cabina.mascarillas) + AJ.entero("mascarillas_caja")
            self.p.son("carga_cajas", cat="interfaz", vol=0.4)
            self.p.decir(tr("Tienes {n} mascarillas.").format(n=self.j.cabina.mascarillas), True)

    def idea(self):
        """Para «Qué puedo hacer ahora» (avisos_juego.py)."""
        l = next((l for l in T.mios(self.p) if self.hay(l)), None) if self.modo() != "no" else None
        if l is None or self.p.tal_precintado(l):
            return ""
        if not self.sabe():
            return tr("Tienes una cabina de pintura y no sabes manejarla: el título se saca en la academia.")
        return tr("En la cabina de {taller} hay encargos de pintura para hoy.").format(taller=l.nombre) if self.quedan_hoy() and not self.motivo(l) else ""

    def menu(self, l):
        app = self.p.app

        def h(f, *a):
            return lambda: (f(*a), m in app.pila and app.pila[-1] is m and m.refrescar(False))

        def ops():
            out = []
            if not self.sabe():
                out.append(Opcion(tr("Te falta saber manejarla: se aprende en la academia, título de pintura en cabina"), lambda: app.decir(self.motivo(l), True),
                                  ayuda=tr("Los estudios con título están en la academia y en la universidad. Mientras tanto, tu vehículo lo puedes pintar a mano.")))
            else:
                out += [Opcion(tr("Pintar para un cliente: {que}, {euros}").format(que=str(x["nombre"]).lower(), euros=euros(self.precio(l, x))), h(self.encargo, l, x), callado=True,
                               ayuda=(str(x.get("desc") or "") + " " + tr("Gasta pintura de tu estantería, y pagan según cómo quede.")).strip()) for x in self.encargos_hoy(l)]
                out.append(Opcion(lambda: tr("Hoy puedes hacer {n} encargos más").format(n=self.quedan_hoy()), ayuda=tr("La pintura tiene que secar: no caben más en un día.")))
            if self.completa():
                out += [Opcion(lambda: tr("Cambiar los filtros: {euros}. Están al {n} por ciento").format(euros=euros(AJ.entero("filtros_precio")), n=int(self.estado(l)["filtros"])), h(self.cambiar_filtros, l), callado=True,
                               ayuda=tr("Cada pintada los ensucia. Sucios, cae polvo en la pintura; atascados, no se puede pintar.")),
                        Opcion(lambda: tr("Comprar {n} mascarillas: {euros}. Tienes {t}").format(n=AJ.entero("mascarillas_caja"), euros=euros(AJ.entero("mascarillas_precio")), t=int(self.j.cabina.mascarillas)), h(self.comprar_mascarillas), callado=True,
                               ayuda=tr("Se gasta una en cada pintada. Sin ella, los vapores te quitan salud."))]
            out.append(Opcion(tr("Tu mano con la pistola: {n} de 100").format(n=int(self.j.cabina.practica)), ayuda=tr("Sube con cada pintada: el acabado mejora y tardas menos.")))
            return out
        m = Menu(app, tr("La cabina de pintura de {taller}").format(taller=l.nombre), ops)
        app.abrir(m)
        return m


def opciones(si_no, lista_p, D):
    """La opción, en Vida, reputación y consecuencias (opciones_mas.py)."""
    return [lista_p("cabina_pintura", tr("La cabina de pintura"),
                    {"completa": tr("completa, con curso, filtros y mascarilla"), "sencilla": tr("sencilla, solo los pasos de pintar"), "no": tr("no")},
                    tr("Si compras una cabina para tu taller, pintas en ella paso a paso: preparar, lijar, tapar, imprimación, color, barniz y secado, y también para clientes. "
                       "Completa pide antes el título de pintura en cabina, y hay que cuidar los filtros, la temperatura y la mascarilla. Con no, la cabina solo abre los trabajos de chapa, "
                       "como antes. Sin cabina, siempre puedes pintar tu vehículo a mano. Cámbialo con las flechas izquierda y derecha."), depende="vida_talleres")]
