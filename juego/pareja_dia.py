"""Lo que has vivido hoy con tu pareja: sus mensajes de medianoche y las charlas de lo vuestro desde el menú de la banda.

Cada día se apunta cuánto tiempo ha ido contigo (de paseo, en el coche, en una cita, en una misión o con tu banda) y qué
ha pasado mientras: misiones, tiroteos, persecuciones, heridas, celos porque te acercaste a alguien delante, un barrio
ganado, un viaje, una fiesta, una tarde en casa... A medianoche, tu pareja te dice algo de lo vivido, según cómo es ante
la ley (caracter_de), lo que os queréis, si vivís juntos y si tenéis hijos. Si está contigo te lo dice; si no, te escribe.
Lo que dice mueve un poco lo vuestro. A veces te pide algo más tranquilo para mañana: si le haces caso, lo agradece; si la
vuelves a meter en un lío, le sienta mal.

Quien ha ido contigo todo el día no ha podido limpiar la casa ni echarte de menos: casa_limpia.py y convivencia.py lo
preguntan aquí (estuvo_fuera, juntos_ayer).

En el menú de tu banda, si tu pareja está en ella, «Hablar de lo vuestro» abre una conversación de pareja: sueños, miedos,
planes, recuerdos de lo que habéis vivido de verdad, los hijos, la banda y, con el contenido para adultos, cosas íntimas.
Con la opción completa eliges qué contestas, y no a todos les gusta la misma respuesta.

Opciones «Los mensajes de tu pareja al acabar el día» y «Hablar de lo vuestro con tu pareja en la banda». Subsistema
p.sis.pareja_dia; lo suyo, en j.pareja_dia. Los números, los mensajes, los temas, las charlas y las respuestas, en
data/datos/pareja_dia.json. Solo sin conexión.
"""
import random

from . import encuentros, relaciones_comun as RC
from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion
from .pareja_complice import caracter_de
from .subsistemas import Subsistema, registrar

AJ = Ajustes("ajuste_pareja_dia", {
    "pct_normal": 65, "pct_pocos": 30, "pct_muchos": 100, "minutos_contigo": 30, "minutos_casa": 180, "minutos_paseo": 90,
    "minutos_fuera": 240, "abatidos_tiroteo": 2, "estrellas_persecucion": 2, "sin_verte_dias": 2, "recuerdos": 30, "no_repetir": 40,
    "pide_bien": 3, "pide_mal": 4, "charlas_dia": 3, "charla_afinidad": 1, "respuesta_bien": 2, "respuesta_mal": 2,
}, {
    "frases_contigo": [tr("{n}, antes de acabar el día: «{dice}»")],
    "frases_movil": [tr("Mensaje de {n}: «{dice}»")],
    "frases_pide_bien": [tr("Hoy ha sido un día tranquilo, como te pedí. Gracias por hacerme caso.")],
    "frases_pide_mal": [tr("Te pedí un día tranquilo, y mira cómo hemos acabado. Parece que te da igual.")],
    "frases_charla_hoy": [tr("Ya habéis hablado mucho hoy. {n} te da un beso y vuelve a lo suyo.")],
    "frases_charla_nada": [tr("{n} se encoge de hombros: de eso, hoy no tiene nada que contarte.")],
}, cero=("pct_normal", "pct_pocos", "pct_muchos", "pide_bien", "pide_mal", "charla_afinidad", "respuesta_bien", "respuesta_mal"))

MENSAJES = ("normal", "pocos", "muchos", "no")
CHARLAS = ("completa", "sencilla", "no")
# Lo que puede pasar en un día, con lo que cuenta como peligro
HECHOS = ("mision_bien", "mision_mal", "tiroteo", "persecucion", "herido", "hospital", "detenido", "barrio", "dinero", "celos", "cita", "viaje",
          "fiesta", "lluvia", "hijos", "paseo", "casa", "sin_verte")
PELIGRO = {"mision_mal", "tiroteo", "persecucion", "herido", "hospital", "detenido"}
SEGUNDOS_MEMORIA = 5.0
TEMAS_SERIE = [{"id": "suenos", "nombre": tr("Preguntarle con qué sueña")}]


def _n(v, defecto=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return defecto


@registrar
class ParejaDia(Subsistema):
    nombre = "pareja_dia"

    def conectar(self, eventos):
        self.azar = random.Random()
        self._con = ""                                           # quién va contigo desde la última mirada
        self._ultima = ("", -99.0)                               # quién iba contigo hace un momento: lo que pasa al caer o al detenerte os separa antes de contarlo
        self._t = 0.0
        self._otros = {}                                         # la relación de los demás, para ver si te acercas a alguien delante de tu pareja
        self._signo = 0.0                                        # si lo último que dice acerca o aleja, para el sonido
        self._base = None                                        # las misiones hechas al empezar la de ahora
        eventos.escuchar("tiempo", self._al_tiempo)
        eventos.escuchar("pasar_horas", self._al_pasar_horas)
        eventos.escuchar("dia_nuevo", self._al_dia)
        eventos.escuchar("mision_empieza", self._empieza)
        eventos.escuchar("mision_acaba", self._acaba)
        eventos.escuchar("abates", lambda **_: self._pasa("tiroteo"))
        eventos.escuchar("sube_busqueda", lambda estrellas=0, **_: estrellas >= AJ("estrellas_persecucion") and self._pasa("persecucion"))
        for evento, hecho in (("salud_baja", "herido"), ("caes", "hospital"), ("detenido", "detenido"), ("gran_ingreso", "dinero"), ("llueve", "lluvia"),
                              ("empieza_fiesta", "fiesta"), ("ganas_barrio", "barrio")):
            eventos.escuchar(evento, lambda h=hecho, **_: self._pasa(h))
        eventos.escuchar("cambia_localidad", lambda **_: self._pasa("viaje", self.p.mundo.nombre))

    @property
    def st(self):
        return self.j.pareja_dia

    def activo(self):
        return not self.p.en_servidor and self.p.vida_sentimental()

    def pareja(self):
        """La ficha de tu pareja de ahora, o None."""
        j = self.j
        r = j.relaciones.get(j.pareja) if j.pareja else None
        return self.p.persona_social(j.pareja) if isinstance(r, dict) and r.get("estado") == "pareja" else None

    # ------------------------------------------------------------------ lo que se apunta
    def dia(self, n=None):
        """Lo apuntado de un día (el de hoy, sin decir cuál)."""
        k = str(int(self.p.dia if n is None else n))
        d = self.st.dias.get(k)
        if not isinstance(d, dict) or n is None and d.get("pid") != self.j.pareja:
            d = {"pid": self.j.pareja, "min": 0.0, "casa": 0.0, "hechos": {}}
            if n is None:
                self.st.dias[k] = d
        return d

    def _pasa(self, hecho, dato=""):
        """Ha pasado algo con tu pareja a tu lado."""
        pid, t = self._ultima
        if not pid or pid != self.j.pareja or not self._con and self.p.t - t > SEGUNDOS_MEMORIA:
            return
        self.apuntar(hecho, dato)

    def apuntar(self, hecho, dato=""):
        """Lo que habéis hecho juntos, aunque no fuera contigo por la calle: una cita o una salida con los hijos lo dicen al acabar."""
        h = self.dia()["hechos"].setdefault(hecho, {"n": 0, "dato": ""})
        h["n"] += 1
        h["dato"] = str(dato or h["dato"])

    def cita(self, pid, horas, hecho="cita", dato=""):
        """Un plan, una cita o una salida con los hijos: si es con tu pareja, cuenta como tiempo juntos. Se llama antes de que pasen esas horas."""
        if pid and pid == self.j.pareja and self.activo():
            self.apuntar(hecho, dato)
            if not self._con:                                    # yendo contigo, las horas ya las suma _al_pasar_horas
                self.dia()["min"] += float(horas or 0) * 60.0

    def _al_tiempo(self, minutos=0, dt=0.0, **_):
        self._t -= dt or 0.0
        if self._con and minutos:
            d = self.dia()
            casa = self.p.casa_comun() if self.j.convive == self._con else None
            aqui = self.p.lugar_cercano(16) if casa is not None else None
            d["casa" if aqui is not None and aqui.id == casa.id else "min"] += minutos
        if dt and self._t > 0:
            return
        self._t = 1.0
        pers = self.pareja() if self.activo() else None
        antes, self._con = self._con, pers["id"] if pers is not None and encuentros.juntos(self.p, pers) else ""
        if self._con:
            self._ultima = (self._con, self.p.t)
        self._mira_celos(pers, antes)

    def _al_pasar_horas(self, horas=0, dormir=False, **_):
        """Una cena o una película juntos también es tiempo contigo; dormir, no."""
        if self._con and not dormir:
            self._al_tiempo(minutos=float(horas) * 60.0, dt=0.0)

    def _mira_celos(self, pers, antes):
        """Si delante de tu pareja te acercas a otra persona con la que podría haber algo, se da cuenta."""
        j = self.j
        if not self._con or self.p.cfg["celos_pareja"] == "nunca":
            self._otros = {}
            return
        ahora = {k: _n(r.get("afinidad")) for k, r in j.relaciones.items() if isinstance(r, dict) and k != self._con}
        if antes == self._con and self._otros:
            for k, af in ahora.items():
                if af > self._otros.get(k, af) and not self.p.sis.amistades.es_amistad(k):
                    self._pasa("celos", self.p.nombre_social(k))
        self._otros = ahora

    def _empieza(self, **_):
        self._base = int(self.j.stats.get("misiones", 0))

    def _acaba(self, mision=None, **_):
        bien = self._base is not None and int(self.j.stats.get("misiones", 0)) > self._base
        self._base = None
        m = next((x for x in self.p.datos.get("misiones", []) if x.get("id") == mision), {})
        self._pasa("mision_bien" if bien else "mision_mal", m.get("titulo", ""))

    # ------------------------------------------------------------------ lo que preguntan los demás
    def juntos_ayer(self, pid):
        """¿Os visteis en el día que acaba de terminar?"""
        d = self.dia(self.p.dia - 1)
        return d["pid"] == pid and d["min"] + d["casa"] >= 1

    def estuvo_fuera(self, pid):
        """¿Pasó contigo, lejos de casa, buena parte del día que acaba de terminar, o sigue contigo ahora? Entonces no ha podido limpiar."""
        pers = self.p.persona_social(pid)
        d = self.dia(self.p.dia - 1)
        return (d["pid"] == pid and d["min"] >= AJ("minutos_fuera")) or (pers is not None and encuentros.donde_esta(self.p, pers)[0] in ("contigo", "coche", "banda"))

    # ------------------------------------------------------------------ elegir qué dice
    def _sabe(self, pers):
        """Cómo es y cómo estáis: lo que miran las condiciones de los datos."""
        p, r = self.p, self.p.relacion(pers["id"])
        hijos = [h for h in p.fam_hijos(pers["id"]) if not p.fam_es_adulto(h)] if p.fam_activa() else []
        return {"caracter": (caracter_de(p, pers) or {}).get("id", ""), "afinidad": _n(r.get("afinidad"), 50), "hijos": hijos,
                "convive": self.j.convive == pers["id"], "casados": r.get("compromiso") == "casados", "banda": p.sis.pareja_banda.en_banda(pers["id"])}

    def _vale(self, x, s):
        """¿Cuadra esta entrada de los datos con cómo es y cómo estáis?"""
        if x.get("caracteres") and s["caracter"] not in x["caracteres"]:
            return False
        if not _n(x.get("afinidad_min"), 0) <= s["afinidad"] <= _n(x.get("afinidad_max"), 100):
            return False
        for k in ("hijos", "convive", "casados", "banda"):
            if x.get(k) in ("si", "no") and (x[k] == "si") != bool(s[k]):
                return False
        return not x.get("adultos") or self.p.modo_adulto()

    def _frase(self, pid, entradas):
        """(entrada, texto): una frase de esas entradas que no te haya dicho hace poco. Las escritas para su carácter pesan el doble."""
        usadas = self.st.dichas.setdefault(pid, [])
        todas = [(x, t, f"{x['id']}:{i}") for x in entradas for i, t in enumerate(x.get("frases") or [])]
        if not todas:
            return None, ""
        nuevas = [c for c in todas if c[2] not in usadas] or sorted(todas, key=lambda c: usadas.index(c[2]))[:max(1, len(todas) // 3)]
        x, t, k = self.azar.choices(nuevas, [(2.0 if c[0].get("caracteres") else 1.0) * max(0.1, _n(c[0].get("peso"), 1)) for c in nuevas])[0]
        if k in usadas:
            usadas.remove(k)
        usadas.append(k)
        del usadas[:-max(1, AJ.entero("no_repetir"))]
        return x, t

    def _empujar(self, pid, n):
        if n:
            self.p.sis.pareja_altibajos.empujar(pid, n)

    # ------------------------------------------------------------------ a medianoche
    def _hechos(self, d, pers):
        """Lo del día que da para hablar: {hecho: dato}."""
        h = {k: x.get("dato", "") for k, x in d["hechos"].items() if k != "tiroteo" or x.get("n", 0) >= AJ("abatidos_tiroteo")}
        if d["min"] >= AJ("minutos_paseo") and not PELIGRO & set(h):
            h["paseo"] = ""
        if d["casa"] >= AJ("minutos_casa") and not h:
            h["casa"] = ""
        if not h and d["min"] + d["casa"] < 1 and self.p.dia - int(_n(self.p.relacion(pers["id"]).get("ultimo"), self.p.dia)) >= AJ("sin_verte_dias"):
            h["sin_verte"] = ""
        return h

    def _al_dia(self, dia=None, **_):
        p = self.p
        self._otros = {}                                         # lo que cambia solo a medianoche en la relación de los demás no da celos
        for k in [k for k in self.st.dias if int(k) < p.dia - 1]:
            del self.st.dias[k]
        pers = self.pareja() if self.activo() else None
        if pers is None or encuentros.retenida(p, pers):
            self.st.pide = {}
            return
        pid, d = pers["id"], self.dia(p.dia - 1)
        if d["pid"] != pid:
            d = {"pid": pid, "min": 0.0, "casa": 0.0, "hechos": {}}
        hechos = self._hechos(d, pers)
        self._recordar(pid, hechos)
        modo = p.cfg["pareja_dia"]
        if modo == "no":
            return
        texto = self._lo_que_pidio(pid, d, hechos)
        if not texto and hechos and self.azar.random() * 100 < AJ("pct_" + (modo if modo in MENSAJES else "normal")):
            texto = self._mensaje(pid, pers, hechos)
        if texto:
            self._decir(pers, texto)

    def _mensaje(self, pid, pers, hechos):
        s = self._sabe(pers)
        valen = [x for x in RC.datos(self.p, "mensajes_pareja_dia") if x.get("hecho") in hechos and self._vale(x, s)]
        x, t = self._frase(pid, valen)
        if x is None:
            return ""
        self._empujar(pid, _n(x.get("chispa")))
        if x.get("pide"):
            self.st.pide = {"pid": pid, "dia": self.p.dia}
        self._signo = _n(x.get("chispa"))
        return self._huecos(t, pers, hechos.get(x["hecho"], ""), s)

    def _huecos(self, texto, pers, dato, s, **kw):
        hijo = self.azar.choice(s["hijos"]) if s["hijos"] else None
        return RC.frase([texto], pers, rng=self.azar, dato=dato or tr("aquello"), nino=(hijo or {}).get("nombre") or tr("el bebé"), **kw)

    def _lo_que_pidio(self, pid, d, hechos):
        """Ayer te pidió un día tranquilo: si fuisteis juntos, hoy te dice si se lo has dado."""
        pide, self.st.pide = self.st.pide, {}
        if pide.get("pid") != pid or d["min"] + d["casa"] < AJ("minutos_contigo"):
            return ""
        mal = bool(PELIGRO & set(hechos))
        self._signo = -1 if mal else 1
        self._empujar(pid, -AJ("pide_mal") if mal else AJ("pide_bien"))
        return RC.frase(AJ.lista("frases_pide_mal" if mal else "frases_pide_bien"), self.p.persona_social(pid), rng=self.azar)

    def _decir(self, pers, texto):
        p = self.p
        a_tu_lado = encuentros.juntos(p, pers)
        p.son("movil" if not a_tu_lado else "afinidad_sube" if self._signo >= 0 else "afinidad_baja", cat="interfaz", vol=0.5)
        p.decir(RC.frase(AJ.lista("frases_contigo" if a_tu_lado else "frases_movil"), pers, rng=self.azar, dice=texto))

    def _recordar(self, pid, hechos):
        """Guarda lo que da para un recuerdo: sale en las charlas, días después."""
        for k, dato in hechos.items():
            if k not in ("sin_verte", "casa", "dinero"):
                self.st.recuerdos.append({"pid": pid, "hecho": k, "dato": dato, "dia": self.p.dia - 1})
        del self.st.recuerdos[:-max(1, AJ.entero("recuerdos"))]

    # ------------------------------------------------------------------ hablar de lo vuestro
    def es_pareja(self, f):
        """La ficha de la banda es la de tu pareja, y se puede hablar de lo vuestro."""
        return bool(f.get("pareja_pid")) and f["pareja_pid"] == self.j.pareja and self.activo() and self.p.cfg["pareja_charla"] != "no" and self.pareja() is not None

    def _recuerdo(self, pid, hecho):
        lista = [x for x in self.st.recuerdos if x.get("pid") == pid and x.get("hecho") == hecho and x.get("dia", 0) < self.p.dia]
        return self.azar.choice(lista) if lista else None

    def _charlas(self, tema, pid, s):
        return [x for x in RC.datos(self.p, "charlas_pareja") if x.get("tema") == tema and self._vale(x, s) and (not x.get("recuerdo") or self._recuerdo(pid, x["recuerdo"]))]

    def charla(self, pers, tema):
        """Le sacas un tema. Devuelve (texto, si admite respuesta)."""
        pid, s = pers["id"], self._sabe(pers)
        hoy = self.st.charla if self.st.charla.get("dia") == self.p.dia else {"dia": self.p.dia, "temas": []}
        self.st.charla = hoy
        nuevo = tema not in hoy["temas"]
        if nuevo and len(hoy["temas"]) >= AJ("charlas_dia"):
            return RC.frase(AJ.lista("frases_charla_hoy"), pers, rng=self.azar), False
        x, t = self._frase(pid, self._charlas(tema, pid, s))
        if x is None:
            return RC.frase(AJ.lista("frases_charla_nada"), pers, rng=self.azar), False
        rec = self._recuerdo(pid, x["recuerdo"]) if x.get("recuerdo") else {}
        hace = self.p.dia - int(rec.get("dia", self.p.dia))
        texto = self._huecos(t, pers, rec.get("dato", ""), s, hace=tr("ayer") if hace <= 1 else tr("hace {d} días").format(d=hace))
        if nuevo:
            hoy["temas"].append(tema)
            if AJ.entero("charla_afinidad"):
                self.p.sumar_afinidad(pid, AJ.entero("charla_afinidad"))
        return texto, nuevo

    def respuestas(self, tema):
        return [x for x in RC.datos(self.p, "respuestas_charla_pareja") if not x.get("temas") or tema in x["temas"]]

    def responder(self, pers, x):
        """Contestas. Le gusta o no según cómo es: la misma respuesta acerca a uno y aleja a otro."""
        bien = not x.get("caracteres") or self._sabe(pers)["caracter"] in x["caracteres"]
        n = AJ.entero("respuesta_bien") if bien else -AJ.entero("respuesta_mal")
        if n:
            self.p.sumar_afinidad(pers["id"], n)
        return RC.frase(x.get("frases_bien" if bien else "frases_mal"), pers, rng=self.azar)

    def opciones_banda(self, f, hablar):
        """En el menú de alguien de tu banda, si es tu pareja."""
        if not self.es_pareja(f):
            return []
        pers = self.pareja()

        def abrir():
            if encuentros.cara_a_cara(self.p, pers):
                self.menu(pers, hablar)
            else:
                hablar(tr("De lo vuestro se habla en persona.") + " " + encuentros.donde_txt(self.p, pers))
        return [Opcion(tr("Hablar con {n} de lo vuestro").format(n=pers["nombre"]), abrir,
                       ayuda=tr("Una conversación de pareja, en persona: sueños, miedos, planes, recuerdos, los hijos... Cada tema os acerca una vez al día, tres temas como mucho."))]

    def menu(self, pers, al_hablar):
        app, s = self.p.app, self._sabe(pers)

        def sacar(tema):
            def f():
                texto, responde = self.charla(pers, tema)
                lista = self.respuestas(tema) if responde and self.p.cfg["pareja_charla"] == "completa" else []
                if lista:
                    self._menu_respuesta(pers, texto, lista, al_hablar)
                else:
                    al_hablar(texto)
            return f
        temas = [x for x in RC.datos(self.p, "temas_charla_pareja") or TEMAS_SERIE if self._vale(x, s) and self._charlas(x["id"], pers["id"], s)]
        ops = [Opcion(x["nombre"], sacar(x["id"]), callado=True, ayuda=x.get("ayuda") or "") for x in temas]
        m = Menu(app, tr("Hablar con {n} de lo vuestro").format(n=pers["nombre"]), ops + [Opcion(tr("Volver"), lambda: app.cerrar(m))])
        app.abrir(m)

    def _menu_respuesta(self, pers, texto, lista, al_hablar):
        app = self.p.app

        def contestar(x):
            def f():
                app.cerrar(m)
                al_hablar(self.responder(pers, x))
            return f
        ops = [Opcion(x["nombre"], contestar(x), callado=True, ayuda=x.get("ayuda") or "") for x in lista]
        m = Menu(app, tr("Qué le contestas"), ops + [Opcion(tr("No decir nada"), lambda: app.cerrar(m), ayuda=tr("Te quedas escuchando. Ni acerca ni aleja."))], intro=texto)
        app.abrir(m)


def opciones(si_no, lista_p, D):
    pareja = D("adultos", "pareja_familiar", cuando=lambda c: c["adultos"] or c["pareja_familiar"], cadena=False)
    return [lista_p("pareja_dia", tr("Los mensajes de tu pareja al acabar el día"),
                    {"normal": tr("normales"), "pocos": tr("pocos"), "muchos": tr("todos los días que pase algo"), "no": tr("no")},
                    tr("A medianoche, tu pareja te dice algo de lo que habéis vivido ese día: las misiones a las que ha ido contigo, los sustos, los celos, una cita, un viaje o un "
                       "rato en casa. Depende de cómo es y de lo que os queréis, y os acerca o os aleja un poco. Si te pide algo más tranquilo para mañana, hacerle caso le "
                       "gusta, y meterla en otro lío, no. Con normales, que es lo de serie, no habla todos los días. Con pocos, de vez en cuando. Con no, nunca. En un servidor "
                       "en línea no está."), depende=pareja),
            lista_p("pareja_charla", tr("Hablar de lo vuestro con tu pareja en la banda"),
                    {"completa": tr("sí, y eliges qué contestas"), "sencilla": tr("sí, solo escuchar"), "no": tr("no")},
                    tr("Si tu pareja está en tu banda, en su menú de la banda sale Hablar de lo vuestro: sueños, miedos, planes, recuerdos de lo que habéis vivido, los hijos y, con "
                       "el contenido para adultos, cosas íntimas. Con sí, y eliges qué contestas, que es lo de serie, a cada uno le gusta una respuesta distinta, según cómo es. Con "
                       "solo escuchar, te cuenta y ya está. Con no, solo hablas de lo de toda la banda. En un servidor en línea no está."), depende=pareja)]
