"""El turno de cerrajero: alguien pide que le abran una puerta. Primero se decide si fiarse: se puede pedir una prueba, abrir
sin preguntar o negarse, y abrir a quien no vive allí trae problemas. Luego se abre de oído: cada pin sube y el sonido se
agudiza; en su sitio hace clic. En difícil hay además un clic falso, más sordo. Girar la llave con un pin mal castiga la
cerradura, y a la tercera se rompe."""
from . import oido_datos as D
from .faenas import ABA, ARR, DER, INTRO, IZQ
from .i18n import tr
from .oido_base import AJ, TurnoOido


class TurnoCerrajero(TurnoOido):
    reloj_clave = "reloj_cerrajero"
    solo_cerradura = False                                   # en tu casa no hay nadie a quien preguntar

    def nuevo(self):
        n = D.segun(self.p, "pines", self.dif)
        alto = max(3, AJ.entero("alturas"))
        self.buenos = [self.rng.randint(2, alto) for _ in range(n)]
        self.falsos = [self.rng.choice([h for h in range(1, alto + 1) if h != b]) if self.dif == "dificil" else 0 for b in self.buenos]
        self.pines = [0] * n
        self.i = 0
        self.fallos = 0
        self.caso = None
        if self.solo_cerradura:
            return
        casos = D.tabla("casos_cerrajero")
        usados = getattr(self, "_usados", set())
        libres = [c for c in casos if c["id"] not in usados] or casos
        self.caso = self.rng.choice(libres)
        self._usados = usados | {self.caso["id"]}
        self.decir(str(self.caso.get("dice", "")))
        self.preguntar()

    # ------------------------------------------------------------------ ¿te fías?
    def preguntar(self, pedida=False):
        c = self.caso
        ops = [(tr("Abrirle la puerta"), self.a_la_puerta, tr("Te pones con la cerradura.")),
               (tr("Negarte y avisar a la policía"), self.negarse, tr("Si no vive ahí, haces bien. Si vive, se queda en la calle."))]
        if not pedida:
            ops.insert(0, (tr("Pedir que demuestre que vive aquí"), self.prueba, tr("Escuchas lo que te enseña o te cuenta, y decides.")))
        self.elegir(str(c.get("prueba", "")) if pedida else tr("¿Qué haces?"), ops, escapable=False)

    def prueba(self):
        self.preguntar(True)

    def a_la_puerta(self):
        self.decir(tr("Cerradura de {n} pines. Estás en el primero.").format(n=len(self.pines)), True)

    def negarse(self):
        if self.caso.get("vive"):
            return self.cerrar_trabajo(AJ.frase("frases_niegas_dueno", rng=self.rng), AJ("nota_tarde"))
        self.cerrar_trabajo(AJ.frase("frases_niegas_ladron", rng=self.rng))

    # ------------------------------------------------------------------ la cerradura
    def _pan(self):
        n = len(self.pines)
        return 0.0 if n < 2 else -0.6 + 1.2 * self.i / (n - 1)

    def _tono(self):
        return 0.7 + 0.09 * self.pines[self.i]

    def tecla_oficio(self, k):
        if k in (IZQ, DER):
            nuevo = self.i + (1 if k == DER else -1)
            if not 0 <= nuevo < len(self.pines):
                return self.son("menu_borde")
            self.i = nuevo
            return self.decir(self.pin_txt(), True)
        if k in (ARR, ABA):
            return self.mover(1 if k == ARR else -1)
        if k in INTRO:
            return self.girar()

    def mover(self, n):
        h = self.pines[self.i] + n
        if not 0 <= h <= max(3, AJ.entero("alturas")):
            return self.son("menu_borde")
        self.pines[self.i] = h
        if h == self.buenos[self.i]:
            self.son("cerradura_pin", vol=0.9, pan=self._pan())
        elif h and h == self.falsos[self.i]:
            self.son("cerradura_pin", vol=0.5, pan=self._pan(), tono=0.65)
        else:
            self.son("ganzua", vol=0.35, pan=self._pan(), tono=self._tono())
        self.decir(tr("{h}.").format(h=h) + (" " + self.palabras() if D.siempre_palabras(self.p) else ""), True)

    def palabras(self):
        h, b = self.pines[self.i], self.buenos[self.i]
        return tr("Ha hecho clic: está en su sitio.") if h == b else tr("Aún está bajo.") if h < b else tr("Te has pasado: está alto.")

    def pin_txt(self):
        t = tr("Pin {n} de {total}, altura {h}.").format(n=self.i + 1, total=len(self.pines), h=self.pines[self.i])
        return t + (" " + self.palabras() if D.siempre_palabras(self.p) else "")

    def girar(self):
        if self.pines == self.buenos:
            self.son("cerradura_abre", vol=0.8)
            return self.abierta(AJ.frase("frases_abre", rng=self.rng))
        self.fallos += 1
        self.quita("nota_error")
        if self.fallos < AJ.entero("intentos"):
            self.son("error", vol=0.5)
            return self.decir(AJ.frase("frases_no_gira", rng=self.rng) + " " + tr("Intentos que quedan: {n}.").format(n=AJ.entero("intentos") - self.fallos), True)
        self.son("cerradura_rota", vol=0.8)
        self.gastos += AJ.entero("multa_rota")
        self.nota = min(self.nota, AJ("nota_rota"))
        self.abierta(AJ.frase("frases_rota", rng=self.rng))

    def abierta(self, texto):
        """La puerta está abierta: si quien la pidió no vivía allí, ahora se sabe."""
        c = self.caso
        if c is None:
            return self.cerrar_trabajo(texto)
        if c.get("vive"):
            return self.cerrar_trabajo(texto + " " + AJ.frase("frases_abres_dueno", rng=self.rng))
        self.graves += 1
        texto += " " + AJ.frase("frases_abres_ladron", rng=self.rng)
        if self.rng.random() * 100 < AJ("ladron_antecedente_pct") * D.consecuencias(self.p):
            self.p.hon_antecedente(1, tr("Abrir una casa a quien no era su dueño"))
            texto += " " + AJ.frase("frases_ladron_antecedente", rng=self.rng)
        self.cerrar_trabajo(texto, 0)

    def estado_txt(self):
        return self.resto_txt() + " " + self.pin_txt() + " " + tr("Alturas: {lista}.").format(lista=", ".join(str(h) for h in self.pines))

    def ayuda_txt(self):
        return tr("Izquierda y derecha, cambiar de pin. Arriba lo sube y abajo lo baja; en su sitio hace clic. Intro gira la llave cuando están todos.") + " " + super().ayuda_txt()
