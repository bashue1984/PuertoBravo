"""El turno de operador en la centralita de emergencias: las llamadas entran por varias líneas a la vez y de fondo se oye lo que
pasa. Izquierda y derecha cambian de línea; arriba y abajo recorren lo que se puede hacer (preguntar dónde, preguntar qué
pasa, tranquilizar, mandar una unidad o colgar una broma) e Intro lo hace. Las unidades son pocas y tardan en volver, y el
sitio se dice una vez: al mandarlas hay que elegirlo de memoria. Los sitios son los de la localidad."""
from . import oido_datos as D
from .faenas import ABA, ARR, DER, INTRO, IZQ
from .i18n import tr
from .oido_base import AJ, TurnoOido

UNIDADES = (("ambulancia", 2), ("policia", 2), ("bomberos", 1), ("rescate", 1))
SIRENA = {"ambulancia": "sirena_ambulancia", "policia": "sirena", "bomberos": "sirena_bomberos", "rescate": "emisora"}


def unidad_txt(u):
    return {"ambulancia": tr("la ambulancia"), "policia": tr("la policía"), "bomberos": tr("los bomberos"), "rescate": tr("el equipo de rescate")}.get(u, u)


class TurnoCentralita(TurnoOido):
    def cuantos(self):
        return D.segun(self.p, "llamadas", self.dif)

    def empezar(self):
        self.lineas = []
        self.i = self.k = 0
        self.entradas = 0
        self.t_llamada = 0.0
        self.ocupadas = {u: [] for u, _ in UNIDADES}
        self.sitios = sorted({l.nombre for l in self.p.mundo.lugares.values() if l.nombre and l.tipo not in ("tranvia", "casa")}) or [tr("la plaza")]
        self.por_salir = self.rng.sample(D.tabla("llamadas_emergencia"), min(self.total, len(D.tabla("llamadas_emergencia"))))
        self.total = len(self.por_salir)
        self.decir(AJ.frase("frases_centralita", rng=self.rng) + " " + tr("F1 dice las teclas."))
        self.entra()

    # ------------------------------------------------------------------ las llamadas
    def entra(self):
        if not self.por_salir:
            return
        c = self.por_salir.pop()
        self.entradas += 1
        otros = self.rng.sample([s for s in self.sitios], min(3, len(self.sitios)))
        x = {"n": self.entradas, "c": c, "lugar": otros[0], "otros": otros, "sabe_lugar": False, "sabe_que": False, "nervios": bool(c.get("nervios")), "nota": 100.0,
             "espera": None if D.sin_prisa(self.p) else AJ("linea_espera") * D.factor_reloj(self.p, self.dif) * self.mas_tiempo(), "avisado": False, "saludo": False}
        self.lineas.append(x)
        self.t_llamada = AJ("llamada_cada") * D.factor_reloj(self.p, self.dif)
        self.son("telefono_taller", vol=0.6)
        self.decir(AJ.frase("frases_suena", rng=self.rng, n=x["n"]))
        if len(self.lineas) == 1:
            self.i = self.k = 0
            self.coger()

    def actual(self):
        return self.lineas[self.i] if 0 <= self.i < len(self.lineas) else None

    def coger(self):
        """Te pones con la línea en la que estás: su fondo y, la primera vez, lo que dice al descolgar."""
        self.parar("fondo")
        x = self.actual()
        if x is None:
            return
        if x["c"].get("fondo"):
            self.bucle("fondo", str(x["c"]["fondo"]), vol=0.3)
        t = tr("Línea {n}.").format(n=x["n"])
        if not x["saludo"]:
            x["saludo"] = True
            t += " " + str(x["c"].get("dice", ""))
            if D.siempre_palabras(self.p) and x["c"].get("fondo_dice"):
                t += " " + str(x["c"]["fondo_dice"])
        self.decir(t)

    def paso(self, dt):
        for u in self.ocupadas:
            self.ocupadas[u] = [s - dt for s in self.ocupadas[u] if s > dt]
        for x in list(self.lineas):
            if x["espera"] is None:
                continue
            x["espera"] -= dt
            if x["espera"] <= 0:
                self._grave(x)
                self.cerrar_linea(x, AJ.frase("frases_cuelga", rng=self.rng, n=x["n"]), 0)
            elif x["espera"] <= AJ("aviso_reloj") and not x["avisado"]:
                x["avisado"] = True
                self.decir(tr("Línea {n}: no aguanta mucho más.").format(n=x["n"]))
        if self.hecho or not self.por_salir:
            return
        self.t_llamada -= dt
        if not self.lineas or (self.t_llamada <= 0 and not D.sin_prisa(self.p) and len(self.lineas) < 3):
            self.entra()

    # ------------------------------------------------------------------ lo que se puede hacer
    def acciones(self):
        x = self.actual()
        if x is None:
            return []
        lista = [(tr("Preguntar dónde es"), self.donde), (tr("Preguntar qué pasa"), self.que)]
        if x["nervios"]:
            lista.append((tr("Tranquilizar a quien llama"), self.calmar))
        for u, total in UNIDADES:
            libres = total - len(self.ocupadas[u])
            lista.append((tr("Mandar a {unidad}: {n}").format(unidad=unidad_txt(u), n=tr("libre") if libres > 0 else tr("fuera")), lambda u=u: self.mandar(u)))
        lista.append((tr("Colgar: es una broma"), self.broma))
        return lista

    def tecla_oficio(self, k):
        if not self.lineas:
            return self.son("menu_borde")
        if k in (IZQ, DER):
            nuevo = self.i + (1 if k == DER else -1)
            if not 0 <= nuevo < len(self.lineas):
                return self.son("menu_borde")
            self.i, self.k = nuevo, 0
            return self.coger()
        acc = self.acciones()
        if k in (ARR, ABA):
            self.k = (self.k + (1 if k == ABA else -1)) % len(acc)
            self.son("menu_mover", vol=0.4)
            return self.app.decir(acc[self.k][0], True)
        if k in INTRO:
            self.k = min(self.k, len(acc) - 1)
            x = self.actual()
            if x["espera"] is not None:
                x["espera"] = max(0.1, x["espera"] - AJ("accion_segundos"))
            return acc[self.k][1]()

    def _histeria(self, x):
        if x["nervios"]:
            self.decir(AJ.frase("frases_histeria", rng=self.rng), True)
        return x["nervios"]

    def donde(self):
        x = self.actual()
        if self._histeria(x):
            return
        if x["sabe_lugar"]:
            x["nota"] -= AJ("nota_repetir")
        x["sabe_lugar"] = True
        self.decir(str(x["c"].get("donde") or "{lugar}").replace("{lugar}", x["lugar"]), True)

    def que(self):
        x = self.actual()
        if self._histeria(x):
            return
        x["sabe_que"] = True
        self.decir(str(x["c"].get("que", "")), True)

    def calmar(self):
        x = self.actual()
        x["nervios"] = False
        self.k = 0
        self.decir(AJ.frase("frases_tranquila", rng=self.rng), True)

    def palabras(self):
        x = self.actual()
        return tr("No hay nadie en línea.") if x is None else str(x["c"].get("fondo_dice") or tr("De fondo no se oye nada."))

    def quita(self, clave):
        x = self.actual()
        if x is not None:
            x["nota"] -= AJ(clave)

    # ------------------------------------------------------------------ mandar y colgar
    def mandar(self, u):
        x = self.actual()
        if len(self.ocupadas[u]) >= dict(UNIDADES)[u]:
            self.son("error", vol=0.5)
            return self.decir(AJ.frase("frases_ocupada", rng=self.rng, unidad=unidad_txt(u)), True)
        if not x["sabe_lugar"]:
            self.son("error", vol=0.5)
            return self.decir(tr("Aún no sabes dónde es."), True)
        if self.dif == "facil":
            return self.sale(x, u, x["lugar"])
        otros = list(x["otros"])
        self.rng.shuffle(otros)
        self.elegir(tr("¿Adónde va {unidad}?").format(unidad=unidad_txt(u)), [(s, (lambda s=s: self.sale(x, u, s)), None) for s in otros])

    def sale(self, x, u, lugar):
        if x not in self.lineas:
            return
        c = x["c"]
        self.ocupadas[u].append(AJ("unidad_ocupada") * D.factor_reloj(self.p, self.dif))
        self.son(SIRENA.get(u, "sirena"), vol=0.35)
        t = AJ.frase("frases_salen", rng=self.rng, unidad=unidad_txt(u), lugar=lugar) + " "
        if c.get("broma"):
            return self.cerrar_linea(x, t + AJ.frase("frases_broma_unidad", rng=self.rng), min(x["nota"], 40))
        if u != c.get("unidad"):
            self._grave(x)
            return self.cerrar_linea(x, t + AJ.frase("frases_unidad_mal", rng=self.rng), 20)
        if lugar != x["lugar"]:
            self._grave(x)
            return self.cerrar_linea(x, t + AJ.frase("frases_lugar_mal", rng=self.rng), 10)
        self.cerrar_linea(x, t + AJ.frase("frases_llegan_bien", rng=self.rng), x["nota"])

    def broma(self):
        x = self.actual()
        if x["c"].get("broma"):
            return self.cerrar_linea(x, AJ.frase("frases_broma_bien", rng=self.rng), x["nota"])
        self._grave(x)
        self.cerrar_linea(x, AJ.frase("frases_broma_mal", rng=self.rng), 0)

    def _grave(self, x):
        """Un error con una llamada grave cuesta una vida."""
        if x["c"].get("grave") and not x["c"].get("broma") and self.dif != "facil":
            self.graves += 1
            x["muere"] = True

    def cerrar_linea(self, x, texto, nota):
        if x not in self.lineas:
            return
        era = self.actual() is x
        k = self.lineas.index(x)
        self.lineas.remove(x)
        if k < self.i:
            self.i -= 1
        self.i = max(0, min(self.i, len(self.lineas) - 1))
        self.notas.append(max(0.0, min(100.0, nota)))
        self.son("menu_ok" if nota >= AJ("bien_desde") else "error", vol=0.5)
        self.decir(texto + (" " + AJ.frase("frases_muerte", rng=self.rng) if x.get("muere") else ""))
        if len(self.notas) >= self.total:
            return self.terminar("fin")
        if era:
            self.k = 0
            self.parar("fondo")
            if self.lineas:
                self.coger()

    def estado_txt(self):
        x = self.actual()
        t = tr("Llamadas atendidas: {n} de {total}. En espera: {m}.").format(n=len(self.notas), total=self.total, m=len(self.lineas))
        if x is not None:
            t += " " + tr("Estás en la línea {n}.").format(n=x["n"])
            if x["espera"] is not None:
                t += " " + tr("Aguanta unos {s} segundos.").format(s=int(x["espera"]))
        return t

    def ayuda_txt(self):
        return (tr("Izquierda y derecha, cambiar de línea. Arriba y abajo, qué hacer. Intro, hacerlo. Pregunta dónde es antes de mandar a nadie, y quédate con el sitio.") + " " + super().ayuda_txt())
