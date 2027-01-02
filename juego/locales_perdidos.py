"""Recuperar un negocio que te han quitado (1.8.11, lo pide el foro).

Lo que has comprado no te lo quita ninguna banda. Lo que se puede perder es lo que has tomado sin comprarlo (locales.py): a la
fuerza, con un chantaje, por conquistar el barrio o pagando las deudas de su dueño. Lo devuelve una banda a la que llama el dueño
de antes, un juez, o perder el barrio. Aquí se apunta cada uno al perderlo, se dice cómo recuperarlo y se puede:

- Pagar: le compras lo suyo al dueño de antes, y vuelve sin rencor.
- Pactar: con la banda que te lo quitó, o la que manda ahora en el barrio: se lleva una parte de lo que dé unas noches.
- Asaltar: una misión: vas y echas a los suyos. Van contigo los de tu banda o tu grupo, si tienes; y si no, también se puede.
- Denunciar: que lo devuelva un juez. Con los papeles de la deuda, casi siempre; si lo tomaste a la fuerza, puede salirte mal.

Y si lo perdiste con el barrio, al recuperar el barrio vuelve solo. Opciones, Tu banda, tu armero y tu taller de armas:
«Recuperar un negocio que te han quitado» y «Que una banda te quite un negocio». Se hace en la puerta del local y en el móvil,
en Propiedades. Los números y las frases, en grupo_golpes.json, locales_perdidos. Subsistema p.sis.locales_perdidos; lo que
guarda, en j.locales_perdidos. En un servidor no se toman locales: tampoco esto."""
import random

from . import locales, sistemas
from .ajustes import Ajustes
from .banda_ajena_datos import y_lista
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("locales_perdidos", {
    "pagar_pct": 45, "pagar_pct_deuda": 25, "facil": 0.7, "dificil": 1.4,
    "pacto_pct": 30, "pacto_dias": 10, "pacto_rencor": 15,
    "asalto_gente": 3, "asalto_mas": 1, "asalto_max": 7, "asalto_rencor": 50, "asalto_reputacion": 8,
    "denuncia_coste": 250, "denuncia_deuda": 85, "denuncia_fuerza": 15, "denuncia_multa_pct": 6, "denuncia_espera": 4, "denuncia_rencor": 10,
    "plazo_dias": 4,
}, {
    "frases_como": [tr("Puedes recuperar {local}: {formas}. En su puerta, o en el móvil, en Propiedades.")],
    "frases_pagado": [tr("{dueno} cuenta los billetes dos veces y te da las llaves: {local} vuelve a ser tuyo, y en paz.")],
    "frases_pactado": [tr("Trato hecho: {local} vuelve a ser tuyo, y {banda} se lleva el {pct} por ciento de lo que dé durante {dias} noches.")],
    "frases_asaltado": [tr("{banda} sale por pies. {local} vuelve a ser tuyo.")],
    "frases_denuncia_si": [tr("El juez mira los papeles y te da la razón: {local} vuelve a ser tuyo.")],
    "frases_denuncia_no": [tr("El juez no te da la razón con {local}. Dentro de {dias} días puedes volver a intentarlo.")],
    "frases_denuncia_mal": [tr("El juez pregunta cómo te hiciste con {local}, y no le gusta la respuesta: {euros} de multa. Dentro de {dias} días puedes volver a intentarlo.")],
    "frases_barrio": [tr("El barrio vuelve a ser tuyo, y {local} también.")],
    "frases_parte": [tr("{banda} se lleva esta noche {euros} de {local}, por el trato. Quedan {dias} noches.")],
    "frases_parte_fin": [tr("{banda} se lleva {euros} de {local}. Era la última noche: el trato está cumplido.")],
    "frases_asalto_ir": [tr("Ve a {local}: {banda} tiene gente dentro.")],
    "frases_asalto": [tr("Son {n} de {banda}. Échalos de {local}.")],
    "frases_plazo": [tr("{banda} viene a por {local}. Tienes {dias} días para defenderlo.")],
}, cero=("pagar_pct", "pagar_pct_deuda", "pacto_pct", "pacto_rencor", "asalto_mas", "asalto_rencor", "asalto_reputacion", "denuncia_coste", "denuncia_deuda", "denuncia_fuerza",
         "denuncia_multa_pct", "denuncia_espera", "denuncia_rencor"))
GRADOS = ("normal", "facil", "dificil", "no")
QUITAR = ("como_ahora", "plazo", "no")
_AZAR = random.Random()                                         # sus tiradas no tocan el azar del resto del juego
_NO_VUELVE = ("amenaza", "oferta", "dano", "tapadera", "alijo", "pacto")


@registrar
class LocalesPerdidos(Subsistema):
    nombre = "locales_perdidos"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    # ------------------------------------------------------------------ las opciones
    def grado(self):
        v = self.p.cfg["recuperar_locales"]
        return v if v in GRADOS else "normal"

    def activo(self):
        return self.grado() != "no" and not self.p.en_servidor

    def bandas(self):
        v = self.p.cfg["locales_bandas"]
        return v if v in QUITAR else "como_ahora"

    def plazo(self, serie):
        """Los días que tienes para defenderlo cuando una banda viene a por él (locales._represalia)."""
        return max(int(serie), AJ.entero("plazo_dias")) if self.bandas() == "plazo" else int(serie)

    def plazo_txt(self, l, banda, dias):
        return AJ.frase("frases_plazo", rng=_AZAR, banda=banda, local=l.nombre, dias=dias)

    def _factor(self):
        return {"facil": AJ("facil"), "dificil": AJ("dificil")}.get(self.grado(), 1.0)

    # ------------------------------------------------------------------ lo que has perdido
    def apuntar(self, l, e, clave, banda=""):
        """Acabas de perder este local (locales.perder). Devuelve cómo recuperarlo, para decirlo detrás; vacío si no se puede."""
        if not self.activo():
            return ""
        motivo = {"frases_banda_pierdes": "banda", "frases_barrio_perdido": "barrio"}.get(clave, "juez")
        if motivo == "barrio":
            banda = self.j.barrios_banda.get(e.get("barrio")) or ""
        st = self.j.locales_perdidos
        st.lista = [x for x in st.lista if x["lugar"] != l.id]
        x = {"lugar": l.id, "motivo": motivo, "banda": banda or "", "barrio": e.get("barrio"), "dueno": e.get("dueno") or "", "dia": self.p.dia, "espera": 0, "intentos": 0,
             "estado": {k: v for k, v in e.items() if k not in _NO_VUELVE}}
        st.lista.append(x)
        t = AJ.frase("frases_como", rng=_AZAR, local=l.nombre, formas=self.formas_txt(l, x))
        self.p.sis.movil.notificar(t)
        return t

    def perdidos(self):
        """[(lugar, ficha)] de lo que has perdido y todavía no es tuyo otra vez: si lo retomas o lo compras, se olvida."""
        st, p = self.j.locales_perdidos, self.p
        if not st.lista:
            return []
        vale = []
        for x in st.lista:
            l = p.lug(x.get("lugar")) if isinstance(x, dict) else None
            if l is not None and l.id not in self.j.propiedades and not locales.es_tomado(p, l) and not locales.regalado_a(p, l):
                vale.append((l, x))
        if len(vale) != len(st.lista):
            st.lista = [x for _, x in vale]
        return vale

    def ficha(self, l):
        return next((x for k, x in self.perdidos() if k.id == l.id), None) if l is not None else None

    def por_que_txt(self, x):
        b = x["banda"] or tr("una banda")
        if x["motivo"] == "banda":
            return tr("te lo quitó {banda}").format(banda=b)
        if x["motivo"] == "barrio":
            return tr("lo perdiste con el barrio")
        return tr("te lo quitó un juez")

    # ------------------------------------------------------------------ las formas
    def se_puede(self, x, que):
        """¿Vale esta forma para este local?"""
        if que == "pagar":
            return True
        if que == "denunciar":
            return x["motivo"] != "juez"
        return bool(x["banda"])                                   # pactar y asaltar: con la banda que lo tiene

    def formas_txt(self, l, x):
        textos = [tr("pagando {euros}").format(euros=euros(self.precio(l, x)))]
        if self.se_puede(x, "pactar"):
            textos.append(tr("pactando con {banda}").format(banda=x["banda"]))
            textos.append(tr("echándolos a la fuerza"))
        if self.se_puede(x, "denunciar"):
            textos.append(tr("denunciándolo"))
        if x["motivo"] == "barrio":
            textos.append(tr("recuperando el barrio"))
        return y_lista(textos)

    def precio(self, l, x):
        pct = AJ("pagar_pct_deuda" if x["estado"].get("como") == "deuda" else "pagar_pct")
        return max(10, int(round(locales.valor(self.p, l) * pct / 100.0 * self._factor() / 10.0)) * 10)

    def pacto_pct(self):
        return max(1, min(95, int(round(AJ("pacto_pct") * self._factor()))))

    def prob_denuncia(self, x):
        base = AJ("denuncia_deuda" if x["estado"].get("como") in ("deuda", "sin_dueno") else "denuncia_fuerza")
        return max(0, min(95, int(round(base / self._factor()))))

    def _vuelve(self, l, x, rencor, **mas):
        """Vuelve a ser tuyo como lo tenías: su gente, su nivel y sus precios."""
        e = locales._estado_nuevo(self.p, l, x["estado"].get("como") if x["estado"].get("como") in locales.COMOS else "deuda")
        e.update(x["estado"])
        e.update(rencor=float(rencor), visto=self.p.dia, dano=0, tapadera=False, alijo={}, barrio_tuyo=bool(e.get("barrio") and e["barrio"] in self.j.territorios), **mas)
        if e.get("modo") not in locales.MODOS:
            e["modo"] = "tributo"
        self.j.locales[l.id] = e
        st = self.j.locales_perdidos
        st.lista = [y for y in st.lista if y["lugar"] != l.id]
        self.j.stats["locales_recuperados"] = self.j.stats.get("locales_recuperados", 0) + 1
        self.p.son("llaves_local", cat="interfaz")

    def pagar(self, l):
        """Devuelve (hecho, frase); la frase, vacía si ya se ha dicho que no te llega."""
        x = self.ficha(l)
        if x is None:
            return False, tr("Ese local ya no está entre lo que has perdido.")
        if not self.p.pagar_sin_fiar(self.precio(l, x)):
            return False, ""
        self._vuelve(l, x, 0)
        return True, AJ.frase("frases_pagado", rng=_AZAR, dueno=x["dueno"] or tr("El dueño"), local=l.nombre)

    def pactar(self, l):
        x = self.ficha(l)
        if x is None or not self.se_puede(x, "pactar"):
            return False, tr("No hay banda con la que hablarlo.")
        pct, dias = self.pacto_pct(), max(1, AJ.entero("pacto_dias"))
        self._vuelve(l, x, AJ("pacto_rencor"), pacto={"banda": x["banda"], "pct": pct, "noches": dias})
        return True, AJ.frase("frases_pactado", rng=_AZAR, local=l.nombre, banda=x["banda"], pct=pct, dias=dias)

    def denunciar(self, l, azar=_AZAR):
        p, x = self.p, self.ficha(l)
        if x is None or not self.se_puede(x, "denunciar"):
            return False, tr("Por ahí no hay nada que hacer.")
        if p.dia < int(x.get("espera", 0)):
            return False, tr("El juzgado no te vuelve a atender hasta dentro de {n} días.").format(n=int(x["espera"]) - p.dia)
        if self.j.estrellas:
            return False, tr("Te busca la policía: no es momento de ir al juzgado.")
        if not p.pagar_sin_fiar(AJ.entero("denuncia_coste")):
            return False, ""
        if azar.random() * 100 < self.prob_denuncia(x):
            self._vuelve(l, x, AJ("denuncia_rencor"))
            return True, AJ.frase("frases_denuncia_si", rng=_AZAR, local=l.nombre)
        dias = max(1, AJ.entero("denuncia_espera"))
        x["espera"] = p.dia + dias
        if x["estado"].get("como") not in locales.A_LA_FUERZA:
            return False, AJ.frase("frases_denuncia_no", rng=_AZAR, local=l.nombre, dias=dias)
        multa = min(self.j.dinero, int(locales.valor(p, l) * AJ("denuncia_multa_pct") / 100.0))
        self.j.dinero -= multa
        p.hon_antecedente(1, tr("coacciones a un comerciante"))
        return False, AJ.frase("frases_denuncia_mal", rng=_AZAR, local=l.nombre, euros=euros(multa), dias=dias)

    def cuantos(self, x):
        n = (AJ("asalto_gente") + AJ("asalto_mas") * int(x.get("intentos", 0))) * self._factor()
        return max(1, min(AJ.entero("asalto_max"), int(round(n))))

    def motivo_asalto(self, l):
        p = self.p
        if p.mision or p.trabajo or p.guerra or getattr(p, "golpe", None):
            return tr("Termina antes lo que tienes entre manos.")
        if p.de_servicio():
            return tr("Estás de servicio: esto no se hace con la placa puesta.")
        if l.mapa != p.mundo.id:
            return tr("Está en otra localidad: ve allí primero.")
        return ""

    def asaltar(self, l):
        """Empieza la misión de echarlos. Devuelve la misión, o None (y lo dice)."""
        p, x = self.p, self.ficha(l)
        motivo = self.motivo_asalto(l) if x is not None and self.se_puede(x, "asaltar") else tr("Ahí no hay nadie a quien echar.")
        if motivo:
            p.app.son("error")
            p.app.decir(motivo, True)
            return None
        n, kw = self.cuantos(x), {"banda": x["banda"], "local": l.nombre}
        x["intentos"] = int(x.get("intentos", 0)) + 1              # si se queda a medias, la próxima vez estarán más preparados
        m = {"id": "recuperar_local", "titulo": tr("Recuperar {local}").format(local=l.nombre), "lugar": l.id, "contador": "locales_asaltados", "recompensa": {}, "pasos": [
            {"tipo": "ir", "lugar": l.id, "texto": AJ.frase("frases_asalto_ir", rng=_AZAR, **kw)},
            {"tipo": "eliminar", "lugar": l.id, "ya": True, "texto": AJ.frase("frases_asalto", rng=_AZAR, n=n, **kw), "enemigos": p._pb_enemigos(x["banda"], n, rng=_AZAR)}]}

        def listo():
            y = self.ficha(l)
            if y is None:
                return
            self._vuelve(l, y, AJ("asalto_rencor"))
            p.cambiar_rep_banda(y["banda"], -AJ.entero("asalto_reputacion"), hablar=False)
            p.decir(AJ.frase("frases_asaltado", rng=_AZAR, **kw))
        m["al_completar"] = listo
        llegan, frase = sistemas.llamar(p) if self.j.banda else (0, "")
        p._empezar_repetible(m)
        if llegan:
            p.decir(frase)
        return m

    # ------------------------------------------------------------------ cada noche
    def _al_dia(self, dia):
        p, j = self.p, self.j
        if p.en_servidor:
            return
        for l, x in self.perdidos():
            if x["motivo"] == "barrio" and x.get("barrio") in j.territorios and self.activo():
                self._vuelve(l, x, x["estado"].get("rencor", 0))
                p.decir(AJ.frase("frases_barrio", rng=_AZAR, local=l.nombre))
        for l, e in locales.tomados(p):
            c = e.get("pacto")
            if not isinstance(c, dict):
                continue
            parte = min(max(0, j.dinero), int(locales.ingreso(p, l, e) * c["pct"] / 100.0))
            j.dinero -= parte
            c["noches"] = int(c["noches"]) - 1
            if c["noches"] <= 0:
                e.pop("pacto")
            p.decir(AJ.frase("frases_parte" if c["noches"] > 0 else "frases_parte_fin", rng=_AZAR, banda=c["banda"], euros=euros(parte), local=l.nombre, dias=c["noches"]))

    # ------------------------------------------------------------------ los menús
    def opciones_local(self, l):
        """En la puerta del local."""
        x = self.ficha(l) if self.activo() else None
        if x is None:
            return []
        return [Opcion(tr("Recuperar este local: {por}").format(por=self.por_que_txt(x)), lambda: self.menu(l), ayuda=self._ayuda(l, x))]

    def opciones_movil(self):
        """En el móvil, en Propiedades: un renglón por cada uno."""
        if not self.activo():
            return []
        return [Opcion(tr("Lo has perdido: {local}. {por}. Intro para recuperarlo").format(local=self.p.nombre_lugar(l), por=(lambda t: t[:1].upper() + t[1:])(self.por_que_txt(x))),
                       lambda l=l: self.menu(l), ayuda=self._ayuda(l, x)) for l, x in self.perdidos()]

    def _ayuda(self, l, x):
        return tr("Se puede recuperar: {formas}.").format(formas=self.formas_txt(l, x))

    def menu(self, l):
        p, app = self.p, self.p.app

        def a_la_calle():
            while app.pila and app.pila[-1] is not p and p in app.pila:
                app.cerrar(app.pila[-1])

        def hacer(f):
            def h():
                ok, t = f()
                if ok:
                    a_la_calle()
                elif t:
                    app.son("error")
                if t:
                    app.decir(t, True)
                if not ok:
                    m.refrescar(False)
            return h

        def asaltar():
            motivo = self.motivo_asalto(l)
            if motivo:
                app.son("error")
                return app.decir(motivo, True)
            a_la_calle()
            self.asaltar(l)

        def gps():
            a_la_calle()
            p.gps_a_lugar(l)

        def ops():
            x = self.ficha(l)
            out = []
            if x is not None:
                out.append(Opcion(tr("Pagar a {dueno}: {euros}").format(dueno=x["dueno"] or tr("su dueño"), euros=euros(self.precio(l, x))), hacer(lambda: self.pagar(l)), callado=True,
                                  ayuda=tr("Lo más tranquilo: vuelve a ser tuyo al momento y su dueño se queda en paz contigo. Si lo tenías por una deuda, cuesta menos.")))
                if self.se_puede(x, "pactar"):
                    out += [Opcion(tr("Pactar con {banda}: el {pct} por ciento durante {dias} noches").format(banda=x["banda"], pct=self.pacto_pct(), dias=max(1, AJ.entero("pacto_dias"))),
                                   hacer(lambda: self.pactar(l)), callado=True,
                                   ayuda=tr("No pagas nada ahora. Vuelve a ser tuyo, y cada medianoche se llevan esa parte de lo que dé, hasta que se cumpla el trato.")),
                            Opcion(tr("Echarlos a la fuerza: son {n}").format(n=self.cuantos(x)), asaltar, callado=True,
                                   ayuda=tr("Una misión: vas al local y acabas con los suyos. Si tienes banda o grupo, van contigo. {banda} te lo tendrá en cuenta, y si lo dejas a medias, la próxima "
                                            "vez serán más.").format(banda=x["banda"]))]
                if self.se_puede(x, "denunciar"):
                    out.append(Opcion(tr("Denunciarlo: {euros} de papeles, y sale bien {n} de cada 100 veces").format(euros=euros(AJ.entero("denuncia_coste")), n=self.prob_denuncia(x)),
                                      hacer(lambda: self.denunciar(l)), callado=True,
                                      ayuda=tr("Decide un juez. Con los papeles de una deuda, casi siempre te da la razón. Si lo tomaste a la fuerza, lo normal es que te cueste una multa.")))
                if x["motivo"] == "barrio":
                    out.append(Opcion(tr("Si recuperas el barrio, vuelve solo"), ayuda=tr("A la medianoche siguiente a conquistarlo otra vez, el local vuelve a ser tuyo sin pagar nada.")))
                out.append(Opcion(tr("Marcarlo en el GPS"), gps, ayuda=tr("Cierra el móvil y te lleva hasta la puerta.")))
            return out + [Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve atrás. También sirve Escape."))]
        m = Menu(app, tr("Recuperar {local}").format(local=l.nombre), ops)
        app.abrir(m)
        return m


def opciones(si_no, lista_p, D):
    """Las opciones, en Tu banda, tu armero y tu taller de armas (opciones_mas.py)."""
    return [
        lista_p("locales_bandas", tr("Que una banda te quite un negocio"),
                {"como_ahora": tr("sí, si no lo defiendes antes de la medianoche siguiente"), "plazo": tr("sí, con más días para defenderlo"), "no": tr("no, ninguna banda te los quita")},
                tr("Solo pasa con los locales que has tomado sin comprarlos: a la fuerza, con un chantaje, con el barrio o pagando las deudas de su dueño. Los que has comprado no te los quita "
                   "nadie. El dueño de antes puede llamar a una banda; se te avisa, y si no lo defiendes, lo pierdes. De serie tienes hasta la medianoche siguiente; con más días, cuatro; "
                   "con no, ninguna banda viene. Perder el barrio o una denuncia siguen contando.")),
        lista_p("recuperar_locales", tr("Recuperar un negocio que te han quitado"),
                {"normal": tr("normal"), "facil": tr("fácil"), "dificil": tr("difícil"), "no": tr("no, lo perdido, perdido está")},
                tr("Con normal, que es lo de serie, al perder un local se te dice cómo recuperarlo: pagar a su dueño, pactar con la banda, echarla a la fuerza o denunciarlo. Se hace en su "
                   "puerta o en el móvil, en Propiedades, sin prisa. No hace falta tener banda. Con fácil cuesta menos y son menos; con difícil, al revés. Con no, solo queda volver a "
                   "tomarlo desde el principio, como antes.")),
    ]
