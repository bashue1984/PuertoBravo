"""El turno de camarero jugado en la sala (turnos_hosteleria.py). Cada mesa pasa por lo mismo: piden, lo apuntas en la libreta,
llevas la comanda a la cocina, sale, sirves a cada uno lo suyo, comen y cobras. Lo que se hace bien se nota en la propina. Se
puede llevar varias mesas a la vez: mientras una espera a la cocina, atiendes a otra."""
from .carretera import mayus
from .formato import euros
from .i18n import tr
from .menus import Opcion
from .turnos_base import AJ, MenuMesa, Turno, carta, junta, lista_txt


def total(g):
    return sum(int(x.get("precio", 0) or 0) for persona in g["gente"] for x in persona["pide"])


class TurnoSala(Turno):
    sonido_llega = "sonidos_mesa"

    def __init__(self, p, l, rng=None):
        super().__init__(p, l, rng)
        comida, bebida = carta(False), carta(True)
        n = max(2, AJ.entero("carta_" + self.dif))
        beber = min(len(bebida), max(1, n // 3))
        self.carta = self.rng.sample(comida, min(len(comida), n - beber)) + self.rng.sample(bebida, beber)      # la de hoy
        self.propinas = 0
        self.falta = 0                                           # lo cobrado de menos: sale de tu paga
        self.servidos = 0

    # ------------------------------------------------------------------ las mesas
    def _llenar(self, g):
        comida, bebida = [x for x in self.carta if x.get("fuego")], [x for x in self.carta if not x.get("fuego")]
        quienes = AJ.lista("gente_h") + AJ.lista("gente_m")
        n = min(self.rng.randint(1, AJ.entero("personas_" + self.dif)), len(quienes))
        g["gente"] = []
        for quien in self.rng.sample(quienes, n):
            pide = [self.rng.choice(comida)] if comida else []
            if bebida and (not pide or self.dif != "facil" and self.rng.random() < 0.5):
                pide.append(self.rng.choice(bebida))
            g["gente"].append({"quien": quien, "pide": pide, "falta": list(pide)})
        g["paso"] = "pedir"
        g["libreta"] = {}
        g["t"] = 0.0
        g["pase"] = []                                           # los platos que quedan por servir de la bandeja

    def _paciencia(self, g):
        return AJ("paciencia_mesa")

    def _dice_llega(self, g):
        return AJ.frase("frases_mesa", self.rng, mesa=g["mesa"], cliente=g["cliente"]["nombre"])

    def esperan(self, g):
        return g["paso"] not in ("cocina", "comiendo")

    def _pasa_a(self, g, paso, segundos=0.0):
        g["paso"], g["t"] = paso, segundos
        self._espera_de_nuevo(g)
        self._refrescar()

    def _avanza(self, g, dt):
        if g["paso"] not in ("cocina", "comiendo"):
            return
        g["t"] -= dt
        if g["t"] > 0:
            return
        if g["paso"] == "cocina":
            g["pase"] = [x for persona in g["gente"] for x in persona["pide"]]
            self.rng.shuffle(g["pase"])
            self.app.son(AJ.sonido("sonidos_listo", self.rng), vol=0.6)
            self.app.decir(AJ.frase("frases_lista", self.rng, mesa=g["mesa"]))
            self._pasa_a(g, "lista")
        else:
            self.app.decir(AJ.frase("frases_cuenta", self.rng, mesa=g["mesa"]))
            self._pasa_a(g, "cuenta")

    def _opcion(self, g):
        como = {"pedir": tr("quieren pedir"), "cocina": tr("esperando a la cocina"), "lista": tr("sus platos están en el pase"),
                "comiendo": tr("comiendo"), "cuenta": tr("quieren la cuenta")}[g["paso"]]
        ayuda = {"pedir": tr("Intro toma nota."), "cocina": tr("Nada que hacer hasta que salga la comanda. Atiende a otra mesa."), "lista": tr("Intro sirve los platos."),
                 "comiendo": tr("Nada que hacer hasta que pidan la cuenta. Atiende a otra mesa."), "cuenta": tr("Intro les cobra.")}[g["paso"]]
        return Opcion(tr("Mesa {mesa}, {cliente}: {como}").format(mesa=g["mesa"], cliente=g["cliente"]["nombre"], como=como) + self.espera_txt(g),
                      lambda: self.atender(g), ayuda=ayuda)

    def atender(self, g):
        if g["paso"] == "pedir":
            self._nota(g)
        elif g["paso"] == "lista":
            self._servir(g)
        elif g["paso"] == "cuenta":
            self._cuenta(g)
        else:
            self.app.decir(tr("Esa mesa todavía no te necesita."), True)

    # ------------------------------------------------------------------ tomar nota
    def piden_txt(self, g):
        return " ".join(tr("{quien} pide {platos}.").format(quien=mayus(x["quien"]), platos=lista_txt(x["pide"])) for x in g["gente"])

    def _pedido(self, g):
        out = {}
        for persona in g["gente"]:
            for x in persona["pide"]:
                out[x["id"]] = out.get(x["id"], 0) + 1
        return out

    def libreta_txt(self, g):
        platos = [x for x in self.carta for _ in range(g["libreta"].get(x["id"], 0))]
        return lista_txt(platos) if platos else tr("nada")

    def _molesta(self, g):
        """Volver a preguntar gasta algo de su paciencia, menos con la dificultad fácil."""
        if self.con_tiempo and self.dif != "facil":
            g["falta"] = max(1.0, g["falta"] - g["total"] * AJ("preguntar_pct") / 100.0)

    def _nota(self, g):
        pedido = self._pedido(g)

        def apunta(x, d):
            n = max(0, g["libreta"].get(x["id"], 0) + d)
            self.app.son(AJ.sonido("sonidos_nota", self.rng) if n or d > 0 else "menu_borde", vol=0.5)
            g["libreta"][x["id"]] = n
            self.app.decir(tr("{n} de {plato}").format(n=n, plato=x["nombre"]), True)

        def texto(x):
            t = tr("{plato}: {n} en la libreta").format(plato=mayus(x["nombre"]), n=g["libreta"].get(x["id"], 0))
            return t + (tr(", piden {n}").format(n=pedido.get(x["id"], 0)) if self.dif == "facil" else "")

        def leer():
            if {k: n for k, n in g["libreta"].items() if n} == pedido:
                self.app.son("menu_ok")
                self.app.decir(AJ.frase("frases_leer_bien", self.rng), True)
            else:
                self.app.son("error")
                self.app.decir(AJ.frase("frases_leer_mal", self.rng, pide=self.piden_txt(g)), True)

        def otra_vez():
            self._molesta(g)
            self.app.decir(self.piden_txt(g), True)

        def llevar():
            if not any(g["libreta"].values()):
                self.app.son("error")
                self.app.decir(tr("La libreta está en blanco: no has apuntado nada."), True)
                return
            g["mal"] = {k: n for k, n in g["libreta"].items() if n} != pedido
            self._pasa_a(g, "cocina", AJ("tarda_cocina"))
            self.app.cerrar(m)
            self.app.decir(AJ.frase("frases_llevas", self.rng, mesa=g["mesa"]))

        def ops():
            lista = [Opcion(lambda x=x: texto(x), (lambda x=x: apunta(x, 1)), ajuste=(lambda d, x=x: apunta(x, d)), callado=True,
                            ayuda=tr("Flecha derecha o Intro apunta uno; flecha izquierda lo quita.")) for x in self.carta]
            return lista + [
                Opcion(tr("Qué llevas apuntado"), lambda: self.app.decir(tr("En la libreta: {lista}.").format(lista=self.libreta_txt(g)), True), callado=True,
                       ayuda=tr("Te lee lo que has apuntado hasta ahora.")),
                Opcion(tr("Leerles la nota en voz alta"), leer, callado=True, ayuda=tr("Se la lees a la mesa y te dicen si está bien. Si no, te lo repiten.")),
                Opcion(tr("Preguntar otra vez qué quieren"), otra_vez, callado=True, ayuda=tr("Te lo repiten. Con la dificultad normal o difícil, y con reloj, gasta algo de su paciencia.")),
                Opcion(tr("Llevar la comanda a la cocina"), llevar, ayuda=tr("La cocina prepara lo que pone en la libreta. Lo que esté mal apuntado se nota al servir.")),
                Opcion(tr("Volver"), lambda: self.app.cerrar(m), ayuda=tr("Vuelves a la lista de mesas. Lo apuntado se queda en la libreta."))]
        m = MenuMesa(self, g, tr("Mesa {mesa}. {piden} La libreta").format(mesa=g["mesa"], piden=self.piden_txt(g)), ops)
        self.app.abrir(m)

    # ------------------------------------------------------------------ servir
    def _servir(self, g):
        if g.pop("mal", False):                                  # lo apuntado no era lo que pidieron: la cocina lo rehace, ya bien
            g["errores"] += 1
            self.app.son("error")
            self.app.decir(AJ.frase("frases_mal_comanda", self.rng, mesa=g["mesa"]), True)
            self._pasa_a(g, "cocina", AJ("tarda_cocina"))
            return

        def plato():
            return g["pase"][0]

        def dar(persona):
            x = plato()
            if not any(y["id"] == x["id"] for y in persona["falta"]):
                g["errores"] += 1
                self.app.son("error")
                self.app.decir(AJ.frase("frases_no_mio", self.rng, quien=persona["quien"]), True)
                return
            persona["falta"].remove(next(y for y in persona["falta"] if y["id"] == x["id"]))
            g["pase"].pop(0)
            self.servidos += 1
            self.app.son("plato_servido", vol=0.7)
            frase_ = AJ.frase("frases_servido", self.rng)
            if g["pase"]:
                m.refrescar(False)
                self.app.decir(frase_ + " " + m.titulo, True)
                return
            self._pasa_a(g, "comiendo", AJ("tardan_comer"))
            self.app.cerrar(m)
            self.app.decir(frase_ + " " + tr("La mesa {mesa} ya está servida.").format(mesa=g["mesa"]))

        def preguntar():
            self._molesta(g)
            quienes = [x["quien"] for x in g["gente"] if any(y["id"] == plato()["id"] for y in x["falta"])]
            self.app.decir(tr("Levanta la mano {quien}.").format(quien=quienes[0]), True)

        def texto(x):
            t = mayus(x["quien"])
            return t + (tr(", pidió {platos}").format(platos=lista_txt(x["pide"])) if self.dif == "facil" else "")

        def ops():
            return [Opcion(texto(x), lambda x=x: dar(x), callado=True, ayuda=tr("Le pones el plato delante.")) for x in g["gente"]] + [
                Opcion(tr("Preguntar para quién es"), preguntar, callado=True, ayuda=tr("Levanta la mano quien lo ha pedido. Con la dificultad normal o difícil, y con reloj, gasta algo de su paciencia.")),
                Opcion(tr("Volver"), lambda: self.app.cerrar(m), ayuda=tr("Vuelves a la lista de mesas. Lo que falta por servir espera en la bandeja."))]
        m = MenuMesa(self, g, lambda: tr("Mesa {mesa}. ¿Para quién es: {plato}?").format(mesa=g["mesa"], plato=plato()["nombre"]) if g["pase"] else "", ops)
        self.app.abrir(m)

    # ------------------------------------------------------------------ cobrar
    def _cuenta(self, g):
        t = total(g)
        lineas = junta(tr("{plato}, {euros}").format(plato=x["nombre"], euros=euros(int(x.get("precio", 0) or 0))) for persona in g["gente"] for x in persona["pide"])
        cifras = [t] if self.dif == "facil" else sorted({t} | set(self.rng.sample([n for n in range(max(1, t - 6), t + 7) if n != t], 3)))

        def cobra(n):
            if n > t:
                g["errores"] += 1
                self.app.son("error")
                self.app.decir(AJ.frase("frases_cobras_mas", self.rng), True)
                return
            self.app.son(AJ.sonido("sonidos_cobro", self.rng), vol=0.6)
            nota = self.nota_de(g)
            partes = [AJ.frase("frases_cobras", self.rng, euros=euros(n), mesa=g["mesa"], opina=self.opina(g, nota))]
            if n < t:
                self.falta += t - n
                partes.append(AJ.frase("frases_cobras_menos", self.rng, total=euros(t), falta=euros(t - n)))
            propina = self.propina(g, t, nota)
            if propina:
                self.propinas += propina
                partes.append(tr("Dejan {euros} de propina.").format(euros=euros(propina)))
            partes.append(self.acaba(g, nota))
            self.app.cerrar(m)
            self.app.decir(" ".join(x for x in partes if x))

        def ops():
            return [Opcion(tr("Cobrar {euros}").format(euros=euros(n)), lambda n=n: cobra(n), callado=True, ayuda=tr("Les cobras esa cantidad.")) for n in cifras] + [
                Opcion(tr("Repasar la cuenta"), lambda: self.app.decir(lineas + ".", True), callado=True, ayuda=tr("Lo que han tomado, con su precio.")),
                Opcion(tr("Volver"), lambda: self.app.cerrar(m), ayuda=tr("Vuelves a la lista de mesas."))]
        m = MenuMesa(self, g, tr("La cuenta de la mesa {mesa}: {lineas}. ¿Cuánto es?").format(mesa=g["mesa"], lineas=lineas), ops)
        self.app.abrir(m)

    def propina(self, g, t, nota):
        if nota < AJ("propina_desde"):
            return 0
        return int(round(t * AJ("propina_pct") / 100.0 * float(g["cliente"].get("propina_pct", 100) or 0) / 100.0 * nota / 100.0))

    # ------------------------------------------------------------------ el final
    def _cobrar_turno(self):
        """Lo mismo que la jornada de dependiente jugada (dependiente.terminar): cobras, pasan las horas y cuenta como turno."""
        p, j = self.p, self.p.j
        nota, c = self.nota(), self.cuenta()
        parte = len([x for x in self.notas if x > 0]) / max(1, self.n)
        p.pasar_horas(AJ("horas") * (0.5 + 0.5 * parte))
        sueldo = int(p.sis.turnos.paga_sala() * parte)
        paga = max(0, sueldo + self.propinas - self.falta)
        j.stats["jornadas_jugadas"] = j.stats.get("jornadas_jugadas", 0) + 1
        p.son("jornada", cat="interfaz")
        if paga:
            p.dar_dinero(paga)
        p.servicio_hecho("jornada", "trabajador")
        p.cambiar_ciudadania(1.0)
        partes = [AJ.frase("frases_fin_sala", self.rng, bien=c["bien"], total=self.n, hora=p.hora_txt()),
                  tr("Sueldo {sueldo}, propinas {propinas}{descuento}. Cobras {paga}.").format(
                      sueldo=euros(sueldo), propinas=euros(self.propinas), paga=euros(paga),
                      descuento=tr(", menos {euros} de cuentas mal cobradas").format(euros=euros(self.falta)) if self.falta else ""),
                  tr("Tu nota de hoy: {nota} de 100.").format(nota=nota)]
        if nota >= AJ("nota_buena"):
            p.cambiar_animo(3)
            partes.append(AJ.frase("frases_nota_buena", self.rng))
        elif nota < AJ("nota_mala"):
            p.cambiar_animo(-3)
            partes.append(AJ.frase("frases_nota_mala", self.rng))
        ct = j.contrato
        antes = len(ct.get("calidad") or []) if ct else 0
        p.hon_turno("jornada:camarero")                          # si es de tu contrato fijo, cuenta como turno, y su calidad es tu nota
        if ct and len(ct.get("calidad") or []) > antes:
            ct["calidad"][-1] = max(0.0, min(100.0, (ct["calidad"][-1] + 2 * nota) / 3.0))
        p.decir(" ".join(partes), True)
