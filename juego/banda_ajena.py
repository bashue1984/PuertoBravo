"""Entrar en una banda que ya existe, subir en ella y, si quieres, quedártela.

- Entrar: una banda te invita por tu fama y por lo que haces bien (robar, disparar, escapar), por el móvil o en persona, o
  te presentas tú en su cuartel. Se acepta, se rechaza o se deja para luego. Antes de entrar hay una prueba, que se juega.
- Dentro: rangos, encargos que se juegan con las misiones de siempre (banda_ajena_encargos.py), una parte de lo que ganas
  para la banda, una paga, y compañeros con nombre, carácter y lealtad hacia ti.
- La calle: en su barrio la patrulla tarda más y nadie te toca; sus enemigas te buscan, y se avisa antes. Tumbar a uno de
  los suyos se perdona una vez, avisando.
- Salir: pagando, por las bravas o con el golpe al jefe (banda_ajena_golpe.py). Nada te echa sin haberte avisado antes.

En un servidor en línea y jugando con amigos no se entra en bandas: se dice, y lo que tengas queda en pausa.

Los números, los rangos, los encargos y las frases están en banda_ajena_datos.py y en los datos; los menús, en
banda_ajena_menus.py. Subsistema p.sis.banda_ajena; lo que se guarda, en j.banda_ajena (estado_banda_ajena.py)."""
import json
import random

from . import banda_ajena_encargos as encargos, banda_ajena_golpe as golpe, banda_ajena_menus as menus, gente as G
from .banda_ajena_datos import AJ, APUROS, CARACTERES, PERFILES, RANGOS, de, num, y_lista
from .formato import euros
from .i18n import tr
from .peticion import Peticion
from .subsistemas import Subsistema, registrar

_AZAR = random.Random()
VALORES = ("robo", "disparo", "escape")
MALOS = ("salida", "muelle", "embarcadero", "comisaria", "carrera")      # en la salida de una carrera no hay menú a pie: no se podría preguntar por la banda


@registrar
class BandaAjena(Subsistema):
    nombre = "banda_ajena"

    def __init__(self, p):
        super().__init__(p)
        self._mia = None                                         # la misión en marcha que es un encargo de la banda
        self._con = []                                           # [(id del compañero, persona)]: los que van contigo
        self._hasta = None                                       # hasta qué minuto se quedan los refuerzos
        self._pico = 0                                           # las estrellas más altas de esta persecución
        self._escape = -1                                        # el minuto del último esquinazo, por si acaba en detención
        self._retrasada = False
        self._historia = {}

    def conectar(self, eventos):
        G.FUERA.clear()
        eventos.escuchar("tiempo", self._al_tiempo)
        eventos.escuchar("dia_nuevo", self._al_dia)
        eventos.escuchar("entra_lugar", self._al_entrar)
        eventos.escuchar("sube_busqueda", self._al_subir_busqueda)
        eventos.escuchar("pierde_busqueda", self._al_perder_busqueda)
        eventos.escuchar("detenido", self._no_escapaste)
        eventos.escuchar("caes", self._no_escapaste)

    # ------------------------------------------------------------------ lo que preguntan los demás
    @property
    def st(self):
        return self.j.banda_ajena

    def modo(self):
        try:
            m = self.p.cfg["banda_ajena"]
        except (KeyError, TypeError, AttributeError):
            m = "no"
        return m if m in ("no", "presentarte", "invitaciones") else "no"

    def en_red(self):
        return bool(getattr(self.p, "en_servidor", False)) or bool(self.p.online_activo())

    def activo(self):
        return self.modo() != "no" and not self.en_red()

    def dentro(self):
        return self.activo() and bool(self.st.banda)

    def ritmo(self):
        """(lo que se gana, lo que se pierde), en veces, según la opción de la dureza."""
        try:
            r = self.p.cfg["banda_ajena_ritmo"]
        except (KeyError, TypeError, AttributeError):
            r = "normal"
        return (AJ(r + "_gana"), AJ(r + "_pierde")) if r in ("suave", "exigente") else (1.0, 1.0)

    def plazo(self, clave):
        """Días de un plazo: en suave son más y en exigente, menos."""
        return max(1, int(round(AJ(clave) / self.ritmo()[1])))

    def motivo_barrio(self, b):
        """foro_183c.motivo_barrio: el barrio de tu banda no se conquista desde dentro."""
        if not self.dentro() or b["id"] in self.j.territorios or self.p.banda_de_barrio(b) != self.st.banda:
            return ""
        return AJ.frase("frases_barrio_mio", rng=_AZAR, barrio=b["nombre"], banda=self.st.banda)

    def es_mia(self, banda):
        return self.dentro() and banda == self.st.banda

    # ------------------------------------------------------------------ cómo es cada banda
    def jefe(self, banda):
        return self.p.pb_banda(banda)["jefe"]

    def perfil(self, banda):
        """Lo que valora y con quién se lleva mal. La que no está en los datos tiene lo suyo, siempre lo mismo en cada partida."""
        d = de(PERFILES, (G.banda(banda) or {}).get("id")) or {}
        rng = random.Random("{}-ajena-{}".format(self.j.semilla, banda))
        valora = [v for v in d.get("valora") or [] if v in VALORES] or [rng.choice(VALORES)]
        otras = [n for n in self.vecinas(banda) if n != banda]
        ids = {str(x) for x in d.get("enemigas") or []}
        enemigas = [n for n in otras if n in ids or (G.banda(n) or {}).get("id") in ids]
        if not enemigas and otras:
            enemigas = [rng.choice(otras)]
        return {"valora": valora, "enemigas": enemigas, "lema": str(d.get("lema") or "")}

    def vecinas(self, banda):
        """Las bandas de su época y de sus localidades (ella también)."""
        mapas = G.mapas_banda(banda)
        return G.nombres_bandas(G.epoca_banda(banda), next(iter(sorted(mapas)), None))

    def mapas(self, banda):
        """Las localidades donde puede tener su sitio: las suyas o, si opera en todas, las ciudades de su época."""
        suyos = G.mapas_banda(banda)
        epoca = G.epoca_banda(banda)
        return [m for m in self.p.mapas.values() if (m.id in suyos if suyos else m.tipo == "ciudad" and (getattr(m, "epoca", None) or None) == epoca)]

    def cuartel(self, banda):
        """El sitio donde se la encuentra: siempre el mismo mientras exista y no lo compres."""
        p, st = self.p, self.st
        l = p.lug(st.cuarteles.get(banda, ""))
        if l is not None and l.id not in self.j.propiedades:
            return l
        rng = random.Random("{}-cuartel-{}".format(self.j.semilla, banda))
        usados = set(st.cuarteles.values()) | set(self.j.propiedades)
        tipos = set(AJ.lista("tipos_cuartel"))
        barrios = [(m, b["id"]) for m, b in p.pb_barrios(banda)]
        libres = [(m, l) for m in self.mapas(banda) for l in m.lugares.values() if "xy" not in l.d and l.tipo not in MALOS and l.id not in usados]
        suyos = [l for m, l in libres if any(x is m and m.barrio(l.x, l.y)["id"] == bid for x, bid in barrios)]
        cands = [l for l in suyos if l.tipo in tipos] or suyos or [l for _m, l in libres if l.tipo in tipos] or [l for _m, l in libres]
        l = rng.choice(sorted(cands, key=lambda x: x.id)) if cands else p.pb_lugar(banda, rng)
        if l is not None:
            st.cuarteles[banda] = l.id
        return l

    def barrio_nombre(self, banda):
        return y_lista(b["nombre"] for _m, b in self.p.pb_barrios(banda))

    def otra_vida(self, banda):
        """El otro protagonista de esta partida que lleva esa banda, o None."""
        for o in getattr(self.p, "vp_otros", None) or []:
            jd = o.get("jugador") or {}
            sigue = jd.get("banda_nombre") or jd.get("territorios")      # la que se quedó y luego disolvió ya no es suya
            if jd.get("banda_nombre") == banda or sigue and banda in (jd.get("bj_tomadas") or []):
                return o
        return None

    def tomadas(self):
        """Las bandas que ya no andan por ahí como rivales: las que te has quedado, y las que se ha quedado otra vida tuya que siga con su banda."""
        out = set(self.st.tomadas)
        for o in getattr(self.p, "vp_otros", None) or []:
            jd = o.get("jugador") or {}
            if jd.get("banda_nombre") or jd.get("territorios"):
                out.update(jd.get("bj_tomadas") or [])
        return out

    def historia_pendiente(self, banda):
        """El título de una misión de una historia ya empezada en la que sale esa banda y que aún no has hecho, o vacío."""
        p = self.p
        if not AJ("historias") or banda in AJ.lista("admiten_siempre"):
            return ""
        if banda not in self._historia:
            self._historia[banda] = [m for m in p.datos["misiones"] if not m.get("repetible") and banda in json.dumps(m, ensure_ascii=False, default=str)]
        hechas = set(p.completadas)
        pend = [m for m in self._historia[banda] if m["id"] not in hechas]
        if not pend:
            return ""
        empezadas = {m.get("historia") for m in p.datos["misiones"] if m["id"] in hechas and not m.get("tutorial")}
        disponibles = {m["id"] for m in p.misiones_disponibles()}
        for m in pend:
            rama = m.get("si_clave") or m.get("si_cruce") or m.get("requiere_alguna") or (m.get("adultos") and not p.cfg["adultos"])
            if m.get("historia") in empezadas and (not rama or m["id"] in disponibles):
                return str(m.get("titulo") or m["id"])
        return ""

    # ------------------------------------------------------------------ quién puede entrar
    def meritos(self):
        """Lo que se sabe de ti: cuánto has robado, disparado y escapado."""
        s = self.j.stats
        robo = sum(int(s.get(k, 0) or 0) for k in ("vehiculos_robados", "atracos", "atracos_locales", "robos_casa", "hurtos"))
        return {"robo": robo, "disparo": int(s.get("enemigos", 0) or 0), "escape": int(self.st.escapes)}

    def destaca(self, banda, pct=100.0):
        """Lo primero de lo que valora la banda en lo que llegas a lo que pide, o vacío."""
        m = self.meritos()
        return next((v for v in self.perfil(banda)["valora"] if m[v] >= AJ("pide_" + v) * pct / 100.0), "")

    def motivo(self, banda):
        """Por qué esa banda no te admite, tengas la fama que tengas, o vacío."""
        p, j, st = self.p, self.j, self.st
        if self.en_red():
            return self.motivo_red()
        if self.modo() == "no":
            return tr("Entrar en una banda está apagado en Opciones.")
        if st.banda:
            return tr("Ya eres de {banda}.").format(banda=st.banda)
        if p.es_agente():
            return tr("Eres agente de policía: ninguna banda te abriría la puerta.")
        if banda == j.banda_nombre or banda in st.tomadas:
            return tr("Esa banda ya es tuya.")
        o = self.otra_vida(banda)
        if o is not None:
            return tr("{banda} es de {n}, tu otra vida.").format(banda=banda, n=p.vp_nombre_otro(o))
        if banda in AJ.lista("admiten_nunca"):
            return tr("{banda} no admite a nadie de fuera.").format(banda=banda)
        if int(st.vetos.get(banda, -1)) >= p.dia:
            return tr("{banda} no quiere saber nada de ti hasta el {dia}.").format(banda=banda, dia=p.fecha_txt(int(st.vetos[banda])))
        if p.rep_banda(banda) <= AJ("rep_minima"):
            return tr("{banda} te la tiene jurada: antes tendrías que hacer las paces.").format(banda=banda)
        if p.pb_desarticulada(banda):
            return tr("{banda} está desarticulada por la policía: ahora no hay nadie.").format(banda=banda)
        titulo = self.historia_pendiente(banda)
        if titulo:
            return tr("Tienes una historia a medias en la que sale {banda}. Cuando acabes la misión «{titulo}» y lo que falte, podrás entrar.").format(banda=banda, titulo=titulo)
        return ""

    def motivo_red(self):
        if getattr(self.p, "en_servidor", False):
            return tr("En un servidor en línea no se entra en las bandas de la ciudad: allí las bandas son las de los jugadores.")
        return tr("Jugando con amigos no se entra en las bandas de la ciudad. Lo que tengas en la tuya queda en pausa hasta que juegues a solas.")

    def motivo_presentarte(self, banda):
        """Lo mismo, y además lo que piden a quien llega sin que le llamen."""
        motivo = self.motivo(banda)
        if motivo:
            return motivo
        if self.st.prueba and self.st.prueba["banda"] != banda:
            return tr("Tienes a medias la prueba de {banda}.").format(banda=self.st.prueba["banda"])
        if self.st.prueba:
            return ""
        if float(self.j.reputacion or 0) < AJ("fama_presentarte"):
            return tr("No te conoce nadie: hace falta algo de fama en la calle.")
        if not self.destaca(banda, AJ("presentarte_pct")):
            return tr("Piden más: {que}.").format(que=self.pide_txt(banda))
        return ""

    def pide_txt(self, banda):
        m = self.meritos()
        pct = AJ("presentarte_pct") / 100.0
        nombres = {"robo": tr("robos"), "disparo": tr("enemigos tumbados"), "escape": tr("persecuciones de la policía de las que has escapado")}
        return tr(", o ").join(tr("{n} {que}, y llevas {k}").format(n=max(1, int(round(AJ("pide_" + v) * pct))), que=nombres[v], k=m[v]) for v in self.perfil(banda)["valora"])

    def valora_txt(self, banda):
        nombres = {"robo": tr("saber robar"), "disparo": tr("saber pelear"), "escape": tr("saber escapar")}
        return y_lista(nombres[v] for v in self.perfil(banda)["valora"])

    def bandas(self):
        """Las bandas de donde estás en las que se puede pensar en entrar."""
        return [b for b in G.nombres_bandas() if b and b != self.j.banda_nombre and b not in self.st.tomadas]

    # ------------------------------------------------------------------ la invitación
    def motivo_txt(self, banda):
        v = self.destaca(banda)
        return AJ.frase("frases_motivo_" + (v or "fama"), rng=_AZAR)

    def _quiza_invitan(self, dia, azar=_AZAR):
        st = self.st
        if self.modo() != "invitaciones" or st.banda or st.invitacion or st.prueba or dia < int(st.proxima) or float(self.j.reputacion or 0) < AJ("fama_invitacion"):
            return
        cands = [b for b in self.bandas() if int(st.rechazadas.get(b, -1)) < dia and self.destaca(b) and not self.motivo(b)]
        if not cands or azar.random() * 100 >= AJ("invita_pct"):
            return
        banda = azar.choice(cands)
        como = "persona" if azar.random() * 100 < AJ("en_persona_pct") else "movil"
        st.invitacion = {"banda": banda, "hasta": dia + AJ.entero("invita_dias"), "como": como, "dicha": como == "movil"}
        if como == "movil":
            self._avisar(self._rellenar("frases_invita_movil", banda), "movil_vibra")

    def _rellenar(self, clave, banda, **kw):
        motivo = self.motivo_txt(banda)
        return AJ.frase(clave, rng=_AZAR, banda=banda, jefe=self.jefe(banda), motivo=motivo, motivo_m=motivo[:1].upper() + motivo[1:], **kw)

    def _al_entrar(self, lugar=None, tipo=None):
        """Con una invitación en persona pendiente, te abordan al llegar a un bar, a pie y con la calle tranquila."""
        p, inv = self.p, self.st.invitacion
        if not self.activo() or not inv or inv.get("dicha") or tipo not in AJ.lista("tipos_invita"):
            return
        if p.mision or p.trabajo or p.j.veh or p.j.estrellas or getattr(p, "guerra", None) or p.app.pila[-1] is not p:
            return
        inv["dicha"] = True
        l = p.lug(lugar) if lugar else None
        p.son("susurro", cat="interfaz", vol=0.8)
        menus.menu_invitacion(self, self._rellenar("frases_invita_persona", inv["banda"], lugar=l.nombre if l is not None else tr("la barra")))

    def aceptar(self):
        st, inv = self.st, self.st.invitacion
        if not inv:
            return tr("Ya no hay ninguna invitación.")
        banda = inv["banda"]
        motivo = self.motivo(banda)
        if motivo:
            return motivo
        st.invitacion = None
        self._abrir_prueba(banda)
        l = self.cuartel(banda)
        self.gps(l)
        return AJ.frase("frases_aceptas", rng=_AZAR, banda=banda, jefe=self.jefe(banda), lugar=l.nombre if l is not None else banda)

    def rechazar(self):
        st, inv = self.st, self.st.invitacion
        if not inv:
            return tr("Ya no hay ninguna invitación.")
        st.invitacion = None
        st.rechazadas[inv["banda"]] = self.p.dia + AJ.entero("rechazo_dias")
        st.proxima = self.p.dia + AJ.entero("invita_cada")
        return AJ.frase("frases_rechazas", rng=_AZAR, banda=inv["banda"])

    def luego(self):
        inv = self.st.invitacion
        return AJ.frase("frases_luego", rng=_AZAR, dia=self.p.fecha_txt(int(inv["hasta"]))) if inv else ""

    def por_contestar(self):
        """Lo que sale en el móvil, en Por contestar: la invitación de una banda."""
        inv = self.st.invitacion
        if not self.activo() or not inv or not inv.get("dicha"):
            return []
        return [Peticion("banda_ajena:{}:{}".format(inv["banda"], inv["hasta"]), tr("{banda} te ofrece entrar. Esperan tu respuesta hasta el {dia}").format(
            banda=inv["banda"], dia=self.p.fecha_txt(int(inv["hasta"]))),
            ayuda=tr("Valoran {que}. Si aceptas, hay una prueba antes de entrar.").format(que=self.valora_txt(inv["banda"])),
            aceptar=(tr("Aceptar"), self.aceptar, tr("Vas a su cuartel, el GPS te lleva, y allí te dicen la prueba. Aún puedes echarte atrás.")),
            rechazar=(tr("Rechazar"), self.rechazar, tr("No hay rencor: durante un tiempo no volverán a llamarte, y puedes presentarte tú.")))]

    # ------------------------------------------------------------------ la prueba y la entrada
    def _abrir_prueba(self, banda):
        self.st.prueba = {"banda": banda, "encargo": encargos.elegir_prueba(self, banda, _AZAR), "desde": -1}

    def presentarte(self, banda):
        """En su cuartel: te ponen la prueba. Devuelve la frase."""
        motivo = self.motivo_presentarte(banda)
        if motivo:
            self.p.app.son("error")
            return motivo
        if not self.st.prueba:
            self._abrir_prueba(banda)
        if self.st.invitacion and self.st.invitacion["banda"] == banda:
            self.st.invitacion = None
        l = self.cuartel(banda)
        return AJ.frase("frases_presentas", rng=_AZAR, banda=banda, jefe=self.jefe(banda), lugar=l.nombre if l is not None else banda)

    def dejar_prueba(self):
        st, b = self.st, self.st.prueba["banda"]
        st.prueba = None
        return tr("Te echas atrás. {banda} no te lo tiene en cuenta: puedes volver cuando quieras.").format(banda=b)

    def entrar(self, banda):
        """Ya eres de los suyos. Devuelve lo que se dice."""
        p, j, st = self.p, self.j, self.st
        st.prueba = st.invitacion = st.golpe = None
        st.banda, st.desde, st.ultimo, st.rango = banda, p.dia, p.dia, RANGOS[0]["id"]
        st.puntos, st.respeto, st.deuda, st.deuda_dia, st.aviso = 0.0, float(AJ("respeto_inicial")), 0, -1, -1
        st.cumplidos = st.fallados = st.traiciones = 0
        st.negro, st.hechos, st.rivales, st.ronda, st.refuerzos = self._negro(), {}, {}, -1, -1
        st.gente = self._companeros()
        partes = [AJ.frase("frases_dentro", rng=_AZAR, banda=banda, jefe=self.jefe(banda), rango=self.rango_txt())]
        if p.rep_banda(banda) < AJ("rep_entrar"):
            p.cambiar_rep_banda(banda, AJ("rep_entrar") - p.rep_banda(banda), hablar=False)
        if not p.pb_barrios(banda):
            b = self._barrio_libre(banda)
            if b is not None:
                j.barrios_banda[b["id"]] = banda
                partes.append(AJ.frase("frases_barrio_nuevo", rng=_AZAR, banda=banda, barrio=b["nombre"]))
        enemigas = self.perfil(banda)["enemigas"]
        for e in enemigas:
            p.cambiar_rep_banda(e, AJ("rep_enemigas"), hablar=False)
        if enemigas:
            partes.append(AJ.frase("frases_enemigas", rng=_AZAR, bandas=y_lista(enemigas)))
        if j.banda_nombre and j.territorios:
            partes.append(AJ.frase("frases_dentro_con_banda", rng=_AZAR, mia=j.banda_nombre))
        if isinstance(j.tributos, dict):
            j.tributos.pop(banda, None)                          # entre los tuyos no se cobra tributo
        self._paz()
        j.stats["bandas_ajenas"] = j.stats.get("bandas_ajenas", 0) + 1
        p.son("banda_ascenso", cat="interfaz")
        return " ".join(partes)

    def _barrio_libre(self, banda):
        """Un barrio sin dueño para la banda que no tiene ninguno: el de su cuartel si se puede."""
        p = self.p
        libres = [(m, b) for m in self.mapas(banda) for b in m.barrios if b["id"] not in self.j.territorios and not p.banda_de_barrio(b)]
        if not libres:
            return None
        l = self.cuartel(banda)
        suyo = next((b for m, b in libres if l is not None and m.id == l.mapa and m.barrio(l.x, l.y)["id"] == b["id"]), None)
        return suyo or random.Random("{}-barrio-{}".format(self.j.semilla, banda)).choice(libres)[1]

    def _companeros(self):
        out, usados = [], []
        for k in range(max(1, AJ.entero("companeros"))):
            g = _AZAR.choice(("h", "m"))
            libres = [n for n in G.nombres(g) if n not in usados] or [tr("Paco")]
            n = _AZAR.choice(libres)
            usados.append(n)
            out.append({"id": k + 1, "n": G.con_apellido(n), "g": g, "c": _AZAR.choice(CARACTERES)["id"],
                        "lealtad": round(AJ.entre("lealtad_min", "lealtad_max", _AZAR)), "charla": -1, "apuro": ""})
        return out

    def _paz(self):
        """Los de tu banda no van a por tus barrios: se retira lo que tuvieran preparado."""
        p, j, banda = self.p, self.j, self.st.banda
        if p.rec_activa():
            rb = p.rec_banda(banda)
            rb["tregua"] = max(int(rb.get("tregua", 0) or 0), p.dia + 1)
        if isinstance(j.amenaza, dict) and j.amenaza.get("banda") == banda:
            j.amenaza = None
            p.decir(AJ.frase("frases_retira", rng=_AZAR, banda=banda))

    # ------------------------------------------------------------------ el rango y el respeto
    def rango(self):
        return de(RANGOS, self.st.rango) or RANGOS[0]

    def nivel(self):
        return RANGOS.index(self.rango())

    def nombre_rango(self, r):
        return str((r.get("nombre_f") if self.j.genero == "m" else "") or r.get("nombre") or r["id"])

    def rango_txt(self):
        return self.nombre_rango(self.rango())

    def nivel_de(self, ident):
        return next((k for k, r in enumerate(RANGOS) if r["id"] == ident), 0)

    def sumar(self, puntos=0.0, respeto=0.0):
        """Suma o resta lo que ganas dentro, con el ritmo de la opción. Dice el ascenso, si lo hay."""
        st = self.st
        gana, pierde = self.ritmo()
        st.puntos = max(0.0, float(st.puntos) + puntos * (gana if puntos > 0 else pierde))
        st.respeto = max(0.0, min(100.0, float(st.respeto) + respeto * (gana if respeto > 0 else pierde)))
        if st.aviso >= 0 and st.respeto >= AJ("respeto_bajo"):
            st.aviso = -1
            self._avisar(AJ.frase("frases_salvado", rng=_AZAR, banda=st.banda), "fama")
        sube = False
        while self.nivel() + 1 < len(RANGOS):
            r = RANGOS[self.nivel() + 1]
            if st.puntos < num(r, "puntos") or st.respeto < num(r, "respeto"):
                break
            st.rango, sube = r["id"], True
        if sube:
            self.j.stats["bandas_ajenas_ascensos"] = self.j.stats.get("bandas_ajenas_ascensos", 0) + 1
            self._avisar(AJ.frase("frases_ascenso", rng=_AZAR, banda=st.banda, jefe=self.jefe(st.banda), rango=self.rango_txt()) + " " + str(self.rango().get("ayuda") or ""), "banda_ascenso")

    def falta_txt(self):
        """Lo que falta para el rango siguiente."""
        if self.nivel() + 1 >= len(RANGOS):
            return tr("No hay rango más alto: por encima solo está {jefe}.").format(jefe=self.jefe(self.st.banda))
        r = RANGOS[self.nivel() + 1]
        puntos, respeto = max(0, int(num(r, "puntos") - self.st.puntos + 0.999)), max(0, int(num(r, "respeto") - self.st.respeto + 0.999))
        falta = y_lista([tr("{n} puntos de méritos").format(n=puntos) if puntos else "", tr("{n} de respeto").format(n=respeto) if respeto else ""])
        return tr("Para ser {rango} te faltan {que}.").format(rango=self.nombre_rango(r), que=falta or tr("un encargo más"))

    # ------------------------------------------------------------------ los compañeros
    def companero(self, ident):
        return next((c for c in self.st.gente if c["id"] == ident), None)

    def caracter(self, c):
        return de(CARACTERES, c.get("c")) or CARACTERES[0]

    def caracter_txt(self, c):
        k = self.caracter(c)
        return str((k.get("nombre_f") if c.get("g") == "m" else "") or k.get("nombre") or "")

    def leales(self):
        return [c for c in self.st.gente if c["lealtad"] >= AJ("leal")]

    def lealtad(self, c, n, clase="charla"):
        """Cambia la lealtad de un compañero hacia ti; lo que gana depende de su carácter."""
        gana, pierde = self.ritmo()
        if n > 0:
            n *= gana * num(self.caracter(c), clase, 1.0)
        else:
            n *= pierde
        c["lealtad"] = int(round(max(0.0, min(100.0, c["lealtad"] + n))))

    def charlar(self, c):
        if c["charla"] == self.p.dia:
            return tr("Hoy ya has hablado con {n}. Mañana, más.").format(n=c["n"])
        c["charla"] = self.p.dia
        self.lealtad(c, AJ("charla_lealtad"))
        frases = self.caracter(c).get("frases") or [tr("Charlas un rato con {n}.")]
        self.p.son("susurro", cat="interfaz", vol=0.6)
        return _AZAR.choice(frases).replace("{n}", c["n"]).replace("{banda}", self.st.banda).replace("{jefe}", self.jefe(self.st.banda)) + " " + self.lealtad_txt(c)

    def lealtad_txt(self, c):
        x = c["lealtad"]
        return tr("Lealtad hacia ti: {n} de 100, {como}.").format(n=x, como=tr("te seguiría contra el jefe") if x >= AJ("leal") else tr("te tiene aprecio") if x >= AJ("leal") * 0.6 else tr("aún no se fía de ti"))

    def ronda(self):
        p, st = self.p, self.st
        if st.ronda == p.dia:
            return tr("Hoy ya habéis brindado bastante. Mañana, otra.")
        n = AJ.entero("ronda_euros")
        if not p.pagar(n):
            return ""
        st.ronda = p.dia
        for c in st.gente:
            self.lealtad(c, AJ("ronda_lealtad"))
        p.son("tomar_copa", cat="interfaz")
        self.sumar(0, AJ("ronda_respeto"))
        return AJ.frase("frases_ronda", rng=_AZAR, euros=euros(n))

    def apuro(self, c):
        return de(APUROS, c.get("apuro")) if c.get("apuro") else None

    def ayudar(self, c, si=True):
        a = self.apuro(c)
        if a is None:
            return ""
        if not si:
            c["apuro"] = ""
            self.lealtad(c, -AJ("apuro_no"))
            return AJ.frase("frases_apuro_no", rng=_AZAR, n=c["n"])
        n = int(num(a, "euros"))
        if not self.p.pagar(n):
            return ""
        c["apuro"] = ""
        self.lealtad(c, num(a, "lealtad", 5), "reparto")
        return AJ.frase("frases_apuro_si", rng=_AZAR, n=c["n"], euros=euros(n)) + " " + self.lealtad_txt(c)

    def traer(self, companeros, hasta=None):
        """Pone a tu lado a unos cuantos: van contigo hasta que acabe el encargo, o hasta un minuto dado."""
        self._hasta = hasta
        for c in companeros:
            if any(i == c["id"] for i, _a in self._con):
                continue
            a = self.p.crear_aliado()
            a.nombre, a.prestado = c["n"], True                  # prestado: es de la otra banda, no se guarda como guardaespaldas tuyo
            if hasattr(a, "genero"):
                a.genero = c["g"]
            self._con.append((c["id"], a))

    def despedir(self):
        """Los que iban contigo se vuelven a lo suyo. Devuelve los que han caído."""
        caidos = [self.companero(i) for i, a in self._con if a.muerto]
        for _i, a in self._con:
            if a in self.p.personas:
                self.p.personas.remove(a)
        self._con, self._hasta = [], None
        for c in [c for c in caidos if c is not None]:
            self.lealtad(c, -AJ("acompana_cae"))
        return [c for c in caidos if c is not None]

    def refuerzos_motivo(self):
        st, n = self.st, int(num(self.rango(), "apoyo"))
        if n <= 0:
            return tr("Con tu rango todavía no acude nadie si llamas.")
        if st.refuerzos >= 0 and self.p.dia - st.refuerzos < AJ("refuerzos_espera"):
            return tr("Hoy ya les has llamado.")
        if self._con:
            return tr("Ya tienes a gente contigo.")
        if self.p.mundo.tipo in ("mar", "recinto") or G.EPOCA[0] != G.epoca_banda(st.banda):
            return tr("Aquí no pueden llegar.")
        return ""

    def llamar(self):
        motivo = self.refuerzos_motivo()
        if motivo:
            self.p.app.son("error")
            return motivo
        gente = sorted(self.st.gente, key=lambda c: -c["lealtad"])[:int(num(self.rango(), "apoyo"))]
        self.st.refuerzos = self.p.dia
        self.traer(gente, self.p.dia * 1440 + self.p.reloj + 120)
        self.p.son("banda_candidato", cat="interfaz")
        return AJ.frase("frases_refuerzos", rng=_AZAR, banda=self.st.banda, gente=y_lista(c["n"] for c in gente))

    # ------------------------------------------------------------------ el dinero
    def _negro(self):
        return float(self.p.hon().get("negro", 0.0) or 0.0)

    def cobrar(self, n):
        """Dinero que te da la banda: ya va con su parte quitada, y no cuenta otra vez a medianoche."""
        n = int(n)
        if n <= 0:
            return
        self.p.dar_dinero(n)
        antes = self._negro()
        self.p.hon_negro(n)
        if self.st.negro is not None:
            self.st.negro = float(self.st.negro) + self._negro() - antes

    def entregar(self):
        p, st = self.p, self.st
        n = int(st.deuda)
        if n <= 0:
            return tr("No debes nada a {banda}.").format(banda=st.banda)
        if not p.pagar(n):
            return ""
        a_tiempo = p.dia <= int(st.deuda_dia) + self.plazo("parte_plazo")
        st.deuda, st.deuda_dia = 0, -1
        p.son("banda_caja", cat="interfaz")
        texto = AJ.frase("frases_entregas", rng=_AZAR, euros=euros(n), banda=st.banda, jefe=self.jefe(st.banda))
        if a_tiempo:
            self.sumar(0, AJ("parte_respeto"))
        return texto

    def _cuentas(self, dia):
        """A medianoche: la parte de la banda de lo que has ganado por tu cuenta, y el plazo para llevarla."""
        st = self.st
        ahora = self._negro()
        ganado = max(0.0, ahora - float(st.negro if st.negro is not None else ahora))
        st.negro = ahora
        parte = int(ganado * num(self.rango(), "parte_pct") / 100.0 * AJ("parte_fuera_pct") / 100.0)
        plazo = self.plazo("parte_plazo")
        if parte:
            st.deuda = int(st.deuda) + parte
        if st.deuda >= max(1, AJ("parte_minimo")) and st.deuda_dia < 0:
            st.deuda_dia = dia
            l = self.cuartel(st.banda)
            self._avisar(AJ.frase("frases_deuda", rng=_AZAR, euros=euros(int(st.deuda)), banda=st.banda, dia=self.p.fecha_txt(dia + plazo), lugar=l.nombre if l is not None else st.banda))
        elif st.deuda_dia >= 0 and dia > st.deuda_dia + plazo:
            if dia == st.deuda_dia + plazo + 1:
                self._avisar(AJ.frase("frases_deuda_tarde", rng=_AZAR, euros=euros(int(st.deuda)), banda=st.banda), "movil_vibra")
            self.sumar(0, -AJ("parte_tarde_respeto"))
        else:
            paga = int(num(self.rango(), "paga"))
            if paga:
                self.cobrar(paga)
                self.p.decir(AJ.frase("frases_paga", rng=_AZAR, banda=st.banda, rango=self.rango_txt(), euros=euros(paga)))

    # ------------------------------------------------------------------ cada día
    def _al_dia(self, dia=None, azar=_AZAR):
        if not self.activo():
            return
        dia = self.p.dia if dia is None else dia
        st = self.st
        inv = st.invitacion
        if inv and dia > int(inv["hasta"]):
            st.invitacion, st.proxima = None, dia + AJ.entero("invita_cada")
            if inv.get("dicha"):
                self._avisar(AJ.frase("frases_caduca", rng=_AZAR, banda=inv["banda"]))
        if not st.banda:
            return self._quiza_invitan(dia, azar)
        o = self.otra_vida(st.banda)
        if o is not None:                                        # tu otra vida se la ha quedado mientras tanto: sales sin castigo
            banda = st.banda
            self._fuera("otra_vida")
            return self._avisar(AJ.frase("frases_otra_vida", rng=_AZAR, banda=banda, n=self.p.vp_nombre_otro(o)))
        self._paz()
        self._cuentas(dia)
        self._respeto(dia)
        if not st.banda:
            return
        if st.golpe:
            st.golpe["sospecha"] = max(0.0, st.golpe["sospecha"] - AJ("sospecha_dia"))
        sin = [c for c in st.gente if not c.get("apuro")]
        if sin and APUROS and azar.random() * 100 < AJ("apuro_pct"):
            c = azar.choice(sin)
            c["apuro"] = azar.choice(APUROS)["id"]
            self._avisar(str(self.apuro(c)["nombre"]).replace("{n}", c["n"]) + " " + tr("Puedes echarle una mano en el móvil, en tu banda de ahora, Compañeros."))
        enemigas = self.perfil(st.banda)["enemigas"]
        if enemigas and not self.j.represalias and azar.random() * 100 < AJ("enemigas_pct") * self.ritmo()[1]:
            rival = azar.choice(enemigas)
            self._represalia(rival, AJ.entero("enemigas_gente"))
            self._avisar(AJ.frase("frases_enemigas_vienen", rng=_AZAR, banda=st.banda, rival=rival), "amenaza_barrio")

    def _respeto(self, dia):
        """Lo que baja si no apareces y, con muy poco respeto, el aviso y el plazo antes de echarte."""
        st = self.st
        quieto = dia - int(st.ultimo)
        plazo = self.plazo("inactivo_dias")
        if quieto >= plazo:
            if quieto == plazo:
                self._avisar(AJ.frase("frases_inactivo", rng=_AZAR, dias=quieto, banda=st.banda))
            self.sumar(0, -AJ("inactivo_respeto"))
        if st.aviso >= 0 and dia > st.aviso:
            return self.expulsar()
        if st.aviso < 0 and st.respeto < AJ("respeto_bajo"):
            st.aviso = dia + self.plazo("aviso_dias")
            self._avisar(AJ.frase("frases_respeto_bajo", rng=_AZAR, banda=st.banda, dia=self.p.fecha_txt(int(st.aviso))), "movil_vibra")

    def _represalia(self, banda, n):
        if n > 0:
            self.j.represalias.append({"cuando": self.p.dia * 1440.0 + self.p.reloj + AJ("represalia_horas") * 60.0, "lugar": banda, "n": int(n)})

    # ------------------------------------------------------------------ salir
    def _fuera(self, como, rep=0.0, veto=False, gente=0):
        """Dejas la banda, por lo que sea: se apunta, cambia cómo te ven y queda todo limpio para seguir jugando."""
        p, st = self.p, self.st
        banda = st.banda
        st.historial = (st.historial + [{"banda": banda, "desde": st.desde, "hasta": p.dia, "rango": st.rango, "como": como}])[-20:]
        st.banda, st.rango, st.gente, st.golpe, st.deuda, st.deuda_dia, st.aviso, st.negro = "", "", [], None, 0, -1, -1, None
        st.puntos = st.respeto = 0.0
        self.despedir()
        self._mia = None
        if rep:
            p.cambiar_rep_banda(banda, -rep, hablar=False)
        if veto:
            st.vetos[banda] = p.dia + AJ.entero("veto_dias")
        if gente:
            self._represalia(banda, gente)

    def precio_irse(self):
        return AJ.entero("irse_base") + AJ.entero("irse_por_rango") * self.nivel() + int(self.st.deuda)

    def irse(self, pagando=True):
        """Por tu pie. Devuelve la frase, o vacío si no llega el dinero."""
        p, st, banda = self.p, self.st, self.st.banda
        if pagando:
            n = self.precio_irse()
            if n and not p.pagar(n):
                return ""
            self._fuera("paz", AJ("irse_rep"))
            st.vetos[banda] = p.dia + AJ.entero("veto_dias")
            p.son("sede_puerta", cat="interfaz")
            return AJ.frase("frases_irse_paz", rng=_AZAR, euros=euros(n), jefe=self.jefe(banda), banda=banda)
        self._fuera("fuga", AJ("fuga_rep"), True, AJ.entero("fuga_gente"))
        p.son("go_descubierto", cat="interfaz")
        return AJ.frase("frases_irse_fuga", rng=_AZAR, banda=banda)

    def expulsar(self, traicion=False):
        banda = self.st.banda
        self._fuera("traicion" if traicion else "expulsion", AJ("fuga_rep") if traicion else AJ("expulsion_rep"), True, AJ.entero("fuga_gente") if traicion else 0)
        self._avisar(AJ.frase("frases_traicion" if traicion else "frases_expulsado", rng=_AZAR, banda=banda), "banda_disuelta")

    # ------------------------------------------------------------------ la calle
    def al_abatir(self, banda, persona, defensa=False):
        """combate.py: has tumbado a uno de una banda. Los de una misión no cuentan, ni de los tuyos ni de los otros."""
        st = self.st
        if not banda or not self.dentro() or getattr(persona, "tag", None) == "mision":
            return
        if banda == st.banda:
            if defensa:
                return
            st.traiciones = int(st.traiciones) + 1
            if st.traiciones >= max(1, AJ.entero("traicion_max")):
                return self.expulsar(True)
            self._avisar(AJ.frase("frases_traicion_aviso", rng=_AZAR, banda=banda), "go_descubierto")
            return self.sumar(0, -AJ("traicion_respeto"))
        if banda in self.perfil(st.banda)["enemigas"] and AJ("rival_respeto"):
            hoy = st.rivales if st.rivales.get("dia") == self.p.dia else {"dia": self.p.dia, "n": 0}
            if hoy["n"] < AJ("rival_tope"):
                hoy["n"] += 1
                st.rivales = hoy
                if hoy["n"] == 1:
                    self.p.decir(AJ.frase("frases_rival", rng=_AZAR, rival=banda, banda=st.banda))
                self.sumar(0, AJ("rival_respeto"))

    def en_su_barrio(self):
        p = self.p
        return self.dentro() and p.mundo.tipo not in ("mar", "recinto") and p.banda_de_barrio(p.mundo.barrio(*p.pos())) == self.st.banda

    def _al_subir_busqueda(self, estrellas=0):
        self._pico = max(self._pico, int(estrellas or 0))
        espera = num(self.rango(), "retraso") if self.dentro() else 0
        if espera and not self._retrasada and self.en_su_barrio():
            self._retrasada = True
            p = self.p
            p.t_policia = float(getattr(p, "t_policia", 0.0) or 0.0) + espera
            p.son("susurro", cat="interfaz", vol=0.5)
            p.decir(AJ.frase("frases_retraso", rng=_AZAR, banda=self.st.banda))

    def _al_perder_busqueda(self):
        if self._pico >= 2:
            self.st.escapes = int(self.st.escapes) + 1
            self._escape = self.p.dia * 1440 + self.p.reloj
        self._pico, self._retrasada = 0, False

    def _no_escapaste(self):
        """La búsqueda se acabó porque te cogieron o caíste: eso no es dar esquinazo a nadie."""
        if self._escape >= 0 and self.p.dia * 1440 + self.p.reloj - self._escape <= 5:
            self.st.escapes = max(0, int(self.st.escapes) - 1)
        self._escape, self._pico = -1, 0

    # ------------------------------------------------------------------ el paso del tiempo
    def _al_tiempo(self, minutos, dt=0.0):
        p, st = self.p, self.st
        if st.tomadas and not self.j.territorios and not self.j.banda_nombre:
            st.tomadas = []                                      # has disuelto tu banda: las que eran tuyas vuelven a la calle
        tomadas = self.tomadas()
        if G.FUERA != tomadas:
            G.FUERA.clear()
            G.FUERA.update(tomadas)
        if isinstance(self.j.amenaza, dict) and self.es_mia(self.j.amenaza.get("banda")):
            self._paz()
        actual = p.mision["def"] if p.mision else None
        if actual is not None and actual.get("banda_ajena"):
            self._mia = actual                                   # también al volver a intentarla
        elif self._mia is not None and p.app.pila and p.app.pila[-1] is p:      # con el menú de la misión fallida delante, aún se puede reintentar
            m, self._mia = self._mia, None
            marca = m["banda_ajena"]
            if marca["que"] in ("golpe", "rutina") and st.banda == marca["banda"]:
                golpe.al_fallar(self, marca)
            else:
                encargos.al_fallar(self, m)
        if self._con and self._hasta is not None and actual is None and p.dia * 1440 + p.reloj >= self._hasta:
            self.despedir()
            p.decir(tr("Los de {banda} se vuelven a lo suyo.").format(banda=st.banda))

    def hecha(self):
        """La misión de la banda ha acabado bien: ya no hay que vigilarla."""
        self._mia = None

    def seguir(self, m):
        self._mia = m

    # ------------------------------------------------------------------ avisos, menús y sitios
    def _avisar(self, texto, son="notificacion"):
        p = self.p
        p.sis.movil.notificar(texto)
        if son:
            p.son(son, cat="interfaz", vol=0.7)
        p.decir(texto)

    def gps(self, l):
        if l is not None:
            self.p.gps_a_lugar(l)

    def en_cuartel(self, banda, l=None):
        """¿Estás en el cuartel de esa banda?"""
        l = l or self.p.lugar_cercano(12)
        c = self.cuartel(banda)
        return l is not None and c is not None and l.id == c.id

    def estado_txt(self):
        return menus.estado_txt(self)

    def opciones_lugar(self, l):
        return menus.opciones_lugar(self, l)

    def opciones_territorios(self):
        return menus.opciones_territorios(self)

    def golpe_pct(self):
        return golpe.probabilidad(self)
