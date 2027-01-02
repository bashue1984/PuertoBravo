"""Pedir a los abuelos que se queden con tus hijos: tu madre o tu padre, los de tu pareja o quien te pasó el testigo.

Vale para cualquier protagonista con hijos y con alguien mayor en la familia (familia_prota.py), y sobre todo para quien sigue
la historia como heredera o heredero: la pareja de quien murió es su madre o su padre, y quien se retiró también.

- Se pide en Tu familia, para unas horas, una noche, un día, un fin de semana o unos días. Dicen que sí, ofrecen menos tiempo
  o dicen que no, según cómo os llevéis y si se lo pides demasiado. Con la policía buscándote, no.
- Unas horas cubren el día (ninera.py); con una noche o más, los niños duermen allí: no hay que cuidarles ni llevarles al
  colegio hasta que vuelven, y tu pareja agradece el respiro.
- Al volver, los niños quieren más a los abuelos y vienen contentos. De vez en cuando se ofrecen ellos.

Opción «abuelos_cuidan»: normal, siempre (dicen siempre que sí) o no. Subsistema p.sis.abuelos; lo suyo, en j.abuelos. Números
y frases, en familia_mas.json y en el editor; el tiempo, el mismo que con los nietos (tiempos_nietos).
"""
import random

from . import familia as F, nietos
from .ajustes import Ajustes
from .encuentros import dia_semana
from .familia_prota import parentesco_txt, rol_de
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("abuelos_cuidan", {
    "carino_min": 30, "base_pct": 70, "seguido_dias": 7, "seguido_pct": 20, "largo_pct": 8, "menos_pct": 60, "cansa_carino": 2, "gusto_carino": 3,
    "hijo_carino": 3, "hijo_cuidado": 20, "pareja_afinidad": 2, "oferta_pct": 18, "oferta_no_carino": 3, "oferta_si_carino": 5,
}, {
    "frases_si": [tr("«¡Pues claro!», dice {quien}. «Tráemelos ya». Vuelven {cuando}."), tr("{quien} ya está sacando las galletas. Los niños vuelven {cuando}.")],
    "frases_menos": [tr("«Tanto no puedo», dice {quien}, «pero {tiempo}, encantad{o}». Vuelven {cuando}.")],
    "frases_no": [tr("«Hoy no puedo», dice {quien}. «Tengo médico»."), tr("{quien} suspira: «Hoy estoy para el sofá. Otro día»."), tr("{quien} tiene partida de cartas y no la perdona por nadie.")],
    "frases_no_seguido": [tr("«Los quiero con locura», dice {quien}, «pero esta semana ya van unas cuantas».")],
    "frases_no_mal": [tr("{quien} te contesta seco: para pedir favores sí llamas.")],
    "frases_policia": [tr("«Arregla antes lo tuyo con la policía», dice {quien}. «A los niños no los metas».")],
    "frases_vuelven": [tr("Vuelven {ninos}, con un táper de croquetas y un jersey que no era suyo."), tr("{quien} te trae a {ninos}. «Han comido de todo», jura.")],
    "frases_pareja": [tr("{pareja} y tú os miráis: la casa en silencio. No os acordabais de cómo sonaba.")],
    "frases_oferta": [tr("{quien} te llama: le apetece quedarse con {ninos} {tiempo}. Contéstale en Tu familia.")],
    "frases_oferta_si": [tr("«¡Qué alegría!», dice {quien}. Los niños vuelven {cuando}.")],
    "frases_oferta_no": [tr("{quien} dice que otra vez será, y cambia de tema.")],
}, cero=("carino_min", "seguido_pct", "largo_pct", "menos_pct", "cansa_carino", "gusto_carino", "hijo_carino", "hijo_cuidado", "pareja_afinidad", "oferta_pct",
         "oferta_no_carino", "oferta_si_carino"))

MODOS = ("normal", "siempre", "no")
ROLES = ("progenitor", "suegro", "abuelo")                       # de la familia, quien puede quedarse con tus hijos


def _n(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float(serie)


@registrar
class Abuelos(Subsistema):
    nombre = "abuelos"

    def __init__(self, p):
        super().__init__(p)
        self.azar = random.Random()                              # sus tiradas no tocan el azar del resto del juego

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)
        eventos.escuchar("tiempo", self._al_tiempo)

    # ------------------------------------------------------------------ quién y con quién
    def st(self):
        return self.j.abuelos

    def modo(self):
        v = self.p.cfg["abuelos_cuidan"]
        return v if v in MODOS else "normal"

    def activos(self):
        return self.modo() != "no" and F.activo(self.p) and not self.p.en_servidor

    def gente(self):
        """Quien puede quedarse con tus hijos: [{"clave", "nombre", "genero", "que", "carino"}]. Tu familia y, si heredaste, tu
        madre o tu padre, que era la pareja de quien llevabas."""
        p = self.p
        fp = p.sis.familia_prota
        out = [{"clave": "f:" + str(x["id"]), "nombre": x["nombre"], "genero": x.get("genero", "h"), "que": x.get("parentesco") or "", "carino": _n(fp.reg(x).get("carino"), 60)}
               for x in fp.miembros() if rol_de(x) in ROLES]
        for pid, r in p.j.relaciones.items():
            pers = p.persona_social(pid) if isinstance(r, dict) and r.get("parentesco") == "progenitor" else None
            if pers:
                out.append({"clave": "s:" + pid, "nombre": pers["nombre"], "genero": pers.get("genero", "h"), "que": parentesco_txt("progenitor", pers.get("genero")),
                            "carino": _n(r.get("afinidad"), 50)})
        return out

    def quien(self, clave):
        return next((x for x in self.gente() if x["clave"] == clave), None)

    def _carino(self, x, n):
        """Cambia lo bien que os lleváis."""
        if x["clave"].startswith("f:"):
            fp = self.p.sis.familia_prota
            m = fp.miembro(x["clave"][2:])
            if m:
                r = fp.reg(m)
                r["carino"] = int(max(0, min(100, int(r["carino"]) + n)))
                r["ultimo"] = self.p.dia
        else:
            r = self.j.relaciones.get(x["clave"][2:])
            if isinstance(r, dict):
                r["afinidad"] = int(max(0, min(100, int(_n(r.get("afinidad"), 0)) + n)))

    def ninos(self):
        """Tus hijos menores que están hoy contigo."""
        p = self.p
        return [h for h in p.fam_hijos() if not p.fam_es_adulto(h) and p.fam_contigo(h)]

    def ficha(self, h):
        f = self.st().con.get(str(h.get("id")))
        return f if isinstance(f, dict) and not self.p.en_servidor else None

    def fuera(self, h):
        """¿Duerme hoy con los abuelos? (familia.fam_contigo)"""
        f = self.ficha(h)
        return bool(f) and f.get("tipo") != "horas"

    def donde(self, h):
        """«está con tu madre hasta mañana a las 10:00», o vacío."""
        f = self.ficha(h)
        x = self.quien(f["quien"]) if f else None
        return tr("está con {que} hasta {cuando}").format(que=x["que"] or x["nombre"], cuando=self._cuando(f["hasta"])) if x else ""

    def _cuando(self, fin):
        return self.p.sis.nietos.cuando(fin)

    def _ahora(self):
        return self.p.dia * 1440 + self.p.reloj

    def _frase(self, clave, x, **kw):
        return F.huecos(AJ.frase(clave, quien=x["nombre"], **kw), x)

    # ------------------------------------------------------------------ pedírselo
    def _veces(self, clave):
        """Los días de esta semana en que ya se lo has pedido."""
        st = self.st()
        st.veces[clave] = [d for d in st.veces.get(clave) or [] if self.p.dia - int(d) < AJ("seguido_dias")]
        return st.veces[clave]

    def pedir(self, x, t):
        """Le pides que se quede con tus hijos ese tiempo. Devuelve (se quedan, frase)."""
        p, ninos = self.p, self.ninos()
        if not ninos:
            return False, tr("Ahora no hay niños contigo.")
        if p.j.estrellas:
            return False, self._frase("frases_policia", x)
        veces = self._veces(x["clave"])
        siempre = self.modo() == "siempre"
        if not siempre:
            if x["carino"] < AJ("carino_min"):
                return False, self._frase("frases_no_mal", x)
            k = nietos.TIEMPOS.index(t)
            prob = AJ("base_pct") + (x["carino"] - 50) * 0.6 - AJ("seguido_pct") * len(veces) - AJ("largo_pct") * k
            if self.azar.random() * 100 >= prob:
                if k and self.azar.random() * 100 < AJ("menos_pct") - AJ("seguido_pct") * len(veces):
                    menos = nietos.TIEMPOS[self.azar.randrange(k)]      # tanto no, pero menos tiempo sí
                    fin = self.dejar(x, menos)
                    return True, self._frase("frases_menos", x, tiempo=menos["nombre"], cuando=self._cuando(fin))
                veces.append(p.dia)
                return False, self._frase("frases_no_seguido" if len(veces) > 2 else "frases_no", x)
        fin = self.dejar(x, t)
        return True, self._frase("frases_si", x, cuando=self._cuando(fin))

    def dejar(self, x, t):
        """Se quedan con ellos desde ahora. Devuelve hasta cuándo."""
        p, ninos = self.p, self.ninos()
        veces = self._veces(x["clave"])
        self._carino(x, AJ.entero("gusto_carino") if not veces else -AJ.entero("cansa_carino") * (len(veces) - 1))
        veces.append(p.dia)
        fin = self._ahora() + t["horas"] * 60
        for h in ninos:
            self.st().con[str(h["id"])] = {"quien": x["clave"], "hasta": fin, "tipo": "horas" if t["horas"] < 12 else t["id"]}
            if t["horas"] < 12:                                  # el día queda cubierto, como con la niñera
                h["cuida"] = {"dia": p.dia, "tipo": "abuelos"}
                if p.fam_etapa(h)["id"] == "nino" and (h.get("hoy") or {}).get("colegio") == p.dia:
                    h["hoy"]["recoger"] = p.dia
        p.son("nino_risa", cat="interfaz", vol=0.5)
        pers = p.conviviente()
        if pers and t["horas"] >= 12 and AJ("pareja_afinidad"):
            p.sumar_afinidad(pers["id"], AJ.entero("pareja_afinidad"))
            p.decir(self._frase("frases_pareja", x, pareja=pers["nombre"]))
        return fin

    # ------------------------------------------------------------------ el tiempo
    def _al_tiempo(self, minutos, dt=0.0):
        if self.st().con:
            self._vuelven()

    def _vuelven(self):
        """A su hora, vuelven a casa."""
        p, st = self.p, self.st()
        ahora = self._ahora()
        vuelta = {}
        for hid in [k for k, f in st.con.items() if ahora >= _n(f.get("hasta"))]:
            f = st.con.pop(hid)
            h = next((h for h in p.fam_hijos() if str(h.get("id")) == hid), None)
            if h is None:
                continue
            h["carino"] = min(100.0, _n(h.get("carino"), 50) + AJ("hijo_carino"))
            h["cuidado"] = min(100.0, _n(h.get("cuidado"), 50) + AJ("hijo_cuidado"))
            h["ultimo"] = p.dia
            vuelta.setdefault(f["quien"], []).append(h)
        for clave, hijos in vuelta.items():
            x = self.quien(clave) or {"nombre": tr("tu familia"), "genero": "h"}
            p.sis.avisos.sonar_y_decir("timbre", self._frase("frases_vuelven", x, ninos=nietos.lista_nombres(hijos)))

    def _al_dia(self, dia=None):
        if not self.activos():
            return
        p, st = self.p, self.st()
        if st.oferta and p.dia > int(st.oferta["dia"]):
            p.sis.movil.resuelta(self.nombre, st.oferta["uid"], tr("Ya no espera respuesta."))
            st.oferta = {}
        if st.oferta or st.con or p.j.estrellas or dia_semana(p) not in (4, 5) or not self.ninos() or self.azar.random() * 100 >= AJ("oferta_pct"):
            return                                               # se ofrecen los viernes y los sábados
        gente = [x for x in self.gente() if x["carino"] >= 50]
        if gente:
            self.ofrecer(self.azar.choice(gente))

    def ofrecer(self, x):
        """Se ofrece a quedarse con ellos una noche o el fin de semana."""
        p = self.p
        t = nietos.tiempo(self.azar.choice(["noche", "finde"]))
        self.st().oferta = {"uid": f"{p.dia}.{x['clave']}", "quien": x["clave"], "tipo": t["id"], "dia": p.dia}
        texto = self._frase("frases_oferta", x, ninos=nietos.lista_nombres(self.ninos()), tiempo=t["nombre"])
        p.sis.avisador.avisar(texto, "contestar", vol=0.5)
        p.sis.movil.peticion(texto, self.nombre, self.st().oferta["uid"])
        return texto

    def contestar(self, si):
        """Le dices que sí o que no a lo que ofrece. Devuelve la frase."""
        st, o = self.st(), self.st().oferta
        x = self.quien(o.get("quien")) if o else None
        if x is None or si and not self.ninos():
            st.oferta = {}
            return tr("Ya no espera respuesta.")
        if si:
            fin = self.dejar(x, nietos.tiempo(o["tipo"]))
            self._carino(x, AJ.entero("oferta_si_carino"))
            texto = self._frase("frases_oferta_si", x, cuando=self._cuando(fin))
        else:
            self._carino(x, -AJ.entero("oferta_no_carino"))
            texto = self._frase("frases_oferta_no", x)
        self.p.sis.movil.resuelta(self.nombre, o["uid"], texto)
        st.oferta = {}
        return texto

    def abrir_peticion(self, ref, al_resolver=None):
        """Desde la notificación del móvil. False si ya no espera respuesta."""
        o = self.st().oferta
        if not o or str(o.get("uid")) != str(ref) or self.quien(o.get("quien")) is None:
            return False
        self.menu_oferta(al_resolver)
        return True

    # ------------------------------------------------------------------ los menús
    def opciones_familia(self, refrescar):
        """En Tu familia (menus_familia.menu_familia)."""
        if not self.activos():
            return []
        ops, o = [], self.st().oferta
        x = self.quien(o.get("quien")) if o else None
        if x is not None:
            ops.append(Opcion(tr("{n} se ofrece a quedarse con los niños {tiempo}").format(n=x["nombre"], tiempo=nietos.tiempo(o["tipo"])["nombre"]), lambda: self.menu_oferta(refrescar),
                              ayuda=tr("Le hace ilusión. Puedes decirle que sí o que otro día.")))
        if self.ninos() and self.gente():
            ops.append(Opcion(tr("Pedir a los abuelos que se queden con los niños"), lambda: self.menu(refrescar),
                              ayuda=tr("A tu madre, a tu padre o a los de tu pareja, para unas horas, una noche o unos días. Mientras duermen allí, no hay que cuidarles ni llevarles al colegio.")))
        return ops

    def menu(self, refrescar=None):
        app = self.p.app

        def elegir(x):
            def f():
                def pedir(t):
                    def g():
                        app.cerrar(mt)
                        app.cerrar(m)
                        app.decir(self.pedir(x, t)[1], True)
                        if refrescar:
                            refrescar()
                    return g
                mt = Menu(app, tr("¿Cuánto tiempo?"), [Opcion(t["nombre"].capitalize(), pedir(t), callado=True, ayuda=tr("El tiempo que estarán cuidando de los pequeños.")) for t in nietos.TIEMPOS] + [Opcion(tr("Volver"), lambda: app.cerrar(mt))])
                app.abrir(mt)
            return f

        def como(x):
            return tr("muy unidos") if x["carino"] >= 75 else tr("bien") if x["carino"] >= 45 else tr("algo distanciados")
        m = Menu(app, tr("¿A quién se lo pides?"), [Opcion(tr("{n}, {que}. Estáis {c}").format(n=x["nombre"], que=x["que"], c=como(x)), elegir(x),
                                                          ayuda=tr("Esta semana se lo has pedido {v} veces. Si se lo pides mucho, se cansa.").format(v=len(self._veces(x["clave"])))) for x in self.gente()]
                 + [Opcion(tr("Volver"), lambda: app.cerrar(m))])
        app.abrir(m)

    def menu_oferta(self, refrescar=None):
        app, o = self.p.app, self.st().oferta
        x = self.quien(o["quien"])

        def decir(si):
            def f():
                app.cerrar(m)
                app.decir(self.contestar(si), True)
                if refrescar:
                    refrescar()
            return f
        m = Menu(app, tr("{n} quiere quedarse con los niños {tiempo}").format(n=x["nombre"], tiempo=nietos.tiempo(o["tipo"])["nombre"]), [
            Opcion(tr("Decirle que sí"), decir(True), callado=True, ayuda=tr("Se los llevas ahora.")), Opcion(tr("Decirle que otro día"), decir(False), ayuda=tr("Le da un poco de pena.")),
            Opcion(tr("Pensarlo"), lambda: app.cerrar(m), ayuda=tr("Tienes hasta medianoche."))])
        app.abrir(m)


def opciones(si_no, lista_p, D):
    return [lista_p("abuelos_cuidan", tr("Que los abuelos se queden con tus hijos"),
                    {"normal": tr("normal"), "siempre": tr("dicen siempre que sí"), "no": tr("no")},
                    tr("En Tu familia puedes pedir a tu madre, a tu padre o a los de tu pareja que se queden con tus hijos unas horas, una noche o unos días. También si sigues la historia "
                       "como heredera o heredero. Con normal, que es lo de serie, depende de cómo os llevéis y de si se lo pides mucho, y a veces se ofrecen; con dicen siempre que sí, solo "
                       "se niegan si te busca la policía; con no, no se les pide."), depende=D("tener_hijos"))]
