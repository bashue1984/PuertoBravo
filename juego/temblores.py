"""Los temblores de tierra (opción «temblores»: no, leves, normales o fuertes; de serie, no).

Uno más de los golpes que se lleva la ciudad, junto al temporal, la riada y el incendio del monte (mundo_vida.py): tras uno
fuerte vienen el rescate y la reconstrucción de siempre, con su trabajo y su prestigio.

- El aviso: unos segundos antes ladran los perros y zumba el suelo, y el juego dice qué hacer.
- La sacudida: dura unos segundos. A pie, lo que cae viene de las fachadas: en medio de la calle o lejos de una pared no te
  da nada, y agacharte quita casi todo el golpe. Quien corre puede caerse. En un vehículo, lo mejor es parar.
- Nunca te mata: la salud no baja de un suelo. Tampoco sale en una misión, en el mar, volando ni con la policía encima; si en
  ese rato no puede salir, o pasas las horas dentro de un sitio, lo cuenta y ya está.
- Las réplicas: más flojas, en las horas siguientes, con menos aviso. El juego dice hasta cuándo puede haberlas.
- Los daños: alguna de tus casas o negocios se queda con grietas, como cualquier avería (desgaste.py). Se arregla en el sitio,
  gratis con el seguro de hogar, o sola a los pocos días, cuando pasan las cuadrillas: la ciudad no se queda rota. Con la
  opción «temblores_danos» en no, no hay daños.
- Lo que arrastra: la gente huye, saltan las alarmas de los coches y con uno fuerte puede prenderse algo (fuego_vecino.py); lo
  cuentan el periódico, tu diario y tu pareja, que te escribe.

Lo que se guarda, en j.temblores (estado_temblores.py). Los números y las frases, en calle_cielo.json, sección temblores. En un
servidor en línea no hay.
"""
import math
import random

from .ajustes import Ajustes, quien_es
from .i18n import tr
from .iglesias import hora_dicha
from .mente import diario_activo
from .subsistemas import Subsistema, registrar

GRADOS = ("no", "leves", "normales", "fuertes")
AJ = Ajustes("temblores", {
    "dias_min": 8, "pct_leves": 6, "pct_normales": 6, "pct_fuertes": 8,
    "hora_desde": 8, "hora_hasta": 23, "plazo_minutos": 180,
    "aviso_segundos": 9, "aviso_replica": 5,
    "dura_1": 6, "dura_2": 9, "dura_3": 13, "golpe_cada": 2.5,
    "dano_1": 3, "dano_2": 7, "dano_3": 12, "pared_metros": 3, "agachado_pct": 25, "caida_pct": 35, "caida_dano": 3,
    "salud_suelo": 20, "vehiculo_dano": 6, "vehiculo_vel": 5, "vehiculo_suelo_pct": 40,
    "replicas_1": 0, "replicas_2": 1, "replicas_3": 3, "replica_min": 20, "replica_max": 240,
    "danos_1": 0, "danos_2": 20, "danos_3": 45, "danos_max": 3, "arreglo_min": 3, "arreglo_max": 7, "arreglo_seguro": 1,
    "fuego_pct": 40, "dentro_pct": 30, "animo_bien": 2,
}, {
    "frases_aviso": [tr("Los perros ladran todos a la vez y el suelo zumba. Viene un temblor."), tr("Los pájaros callan de golpe y vibran los cristales. Viene un temblor.")],
    "frases_aviso_replica": [tr("El suelo vuelve a zumbar: una réplica.")],
    "frases_que_hacer": [tr("Tienes {s} segundos: aléjate de las fachadas y agáchate con la X.")],
    "frases_que_hacer_coche": [tr("Tienes {s} segundos: para el vehículo lejos de las fachadas y quédate dentro.")],
    "frases_empieza_1": [tr("El suelo tiembla un poco, como cuando pasa un tren.")],
    "frases_empieza_2": [tr("¡Un temblor! El suelo se mueve y las farolas se balancean.")],
    "frases_empieza_3": [tr("¡Un terremoto! El suelo da sacudidas y cuesta tenerse en pie.")],
    "frases_cascote": [tr("Te cae un trozo de cornisa: estás junto a una fachada. ¡Apártate!"), tr("Caen tejas de la fachada que tienes al lado y una te da. ¡Apártate!")],
    "frases_cascote_agachado": [tr("Caen cascotes de la fachada, pero te pillan agachad[o|a] y con la cabeza cubierta.")],
    "frases_caida": [tr("Una sacudida te tira al suelo mientras corres. Mejor quiet[o|a].")],
    "frases_coche": [tr("El volante se te va de las manos y das un golpe. Para.")],
    "frases_acaba_bien": [tr("Ya ha parado. Has hecho lo que había que hacer y no te ha pasado nada.")],
    "frases_acaba": [tr("Ya ha parado. Sacúdete el polvo y mira cómo estás.")],
    "frases_replicas": [tr("Puede haber réplicas hasta las {hora}: no te pegues a las fachadas.")],
    "frases_dentro": [tr("Mientras estabas dentro ha habido un temblor. Te metiste debajo de una mesa hasta que paró.")],
    "frases_dentro_golpe": [tr("Mientras estabas dentro ha habido un temblor y te cayó encima una estantería. Nada grave.")],
    "frases_dano": [tr("{lugar} tiene grietas por el temblor. Si no lo arreglas tú, las cuadrillas lo tendrán listo en {dias} días.")],
    "frases_dano_seguro": [tr("{lugar} tiene grietas por el temblor. Tu seguro de hogar manda a alguien y mañana estará como nuevo.")],
    "frases_arreglado": [tr("Ya han arreglado las grietas de {lugar}.")],
    "frases_pareja": [tr("{n} te escribe: «¿Lo has notado? Dime que estás bien».")],
    "frases_diario": [tr("Hoy ha temblado la tierra. Todavía me tiemblan las piernas."), tr("Un temblor de tierra. La calle entera fuera, hablando unos con otros como hacía tiempo.")],
    "frases_idea": [tr("Puede haber réplicas del temblor hasta las {hora}: lejos de las fachadas.")],
    "averia": [tr("las grietas del temblor")],
    "catastrofe": [tr("el temblor")],
}, cero=("pct_leves", "pct_normales", "pct_fuertes", "dano_1", "dano_2", "dano_3", "agachado_pct", "caida_pct", "caida_dano", "vehiculo_dano", "replicas_1", "replicas_2",
         "replicas_3", "danos_1", "danos_2", "danos_3", "danos_max", "fuego_pct", "dentro_pct", "animo_bien"))

# lo que pesa cada fuerza (1 leve, 2 media, 3 fuerte) con cada grado
FUERZAS = {"leves": (1,), "normales": (1, 1, 2, 2, 3), "fuertes": (2, 2, 3, 3)}


def opciones(si_no, lista_p, D):
    return [
        lista_p("temblores", tr("Temblores de tierra"),
                {"no": tr("no"), "leves": tr("leves"), "normales": tr("normales"), "fuertes": tr("fuertes")},
                tr("Con no, que es lo de serie, nunca tiembla la tierra. Con las demás, muy de tarde en tarde hay un temblor: unos segundos antes ladran los perros y zumba el suelo, y el juego "
                   "dice qué hacer. Lejos de las fachadas no te cae nada, y agachándote con la X casi no te hace daño; en un vehículo, para. Nunca te mata, ni sale en una misión. Con leves, "
                   "solo se nota y asusta; con normales, los hay de todo; con fuertes, sacuden más y traen más réplicas. Tras uno fuerte hay rescate y reconstrucción, como con las demás "
                   "catástrofes. Lo que se rompe se arregla solo en unos días, o antes con el seguro de hogar. En un servidor en línea no hay.")),
        si_no("temblores_danos", tr("Los temblores dañan tus casas y negocios"),
              tr("Con sí, que es lo de serie, un temblor puede dejar grietas en alguna de tus casas o negocios de esa localidad: mientras tanto en casa descansas peor y el negocio da algo menos. "
                 "Se arregla yendo allí, gratis con el seguro de hogar, o solo a los pocos días. Con no, tus propiedades aguantan siempre."),
              depende=D("temblores", cuando=lambda c: c["temblores"] != "no")),
    ]


@registrar
class Temblores(Subsistema):
    nombre = "temblores"

    def __init__(self, p):
        super().__init__(p)
        self.fase = ""                           # "" | aviso | sacudida
        self.t = 0.0                             # segundos que le quedan a la fase
        self.t_golpe = 0.0
        self.fuerza = 0
        self.replica = False
        self.golpes = 0                          # las veces que te ha dado algo en este temblor
        self.canal = None

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)
        eventos.escuchar("pasar_horas", self._al_pasar_horas)
        eventos.escuchar("tiempo", self._al_tiempo)

    # ------------------------------------------------------------------ cuándo
    def grado(self):
        g = self.p.cfg["temblores"]
        return g if g in GRADOS and not self.p.en_servidor else "no"

    def _ahora(self):
        return self.p.dia * 1440 + self.p.reloj

    def _tierra(self):
        return getattr(self.p.mundo, "tipo", "") not in ("mar", "recinto")

    def _se_puede(self):
        """¿Puede salir ahora, jugando? En la calle, sin misión, sin policía encima y sin volar ni nadar."""
        p = self.p
        return bool(p.app.pila and p.app.pila[-1] is p and self._tierra() and not p.mision and not p.transicion and not p.interior and not p.j.estrellas
                    and not p.volando() and not p.nadando and not p.caida)

    def _al_dia(self, dia, azar=random):
        st, g = self.j.temblores, self.grado()
        self._arreglos(dia)
        if g == "no":
            st.previsto, st.replicas = {}, []
            return
        if st.previsto or st.replicas or not self._tierra() or dia - int(st.ultimo) < AJ.entero("dias_min") or azar.random() * 100 >= AJ("pct_" + g):
            return
        desde, hasta = sorted((AJ.entero("hora_desde"), AJ.entero("hora_hasta")))
        st.previsto = {"cuando": dia * 1440 + azar.randint(desde * 60, max(desde * 60, hasta * 60 - 1)), "fuerza": azar.choice(FUERZAS[g]), "mapa": self.p.mundo.id}

    def _pendiente(self):
        """El temblor que toca ya, o None: (dónde se guarda, el temblor)."""
        st = self.j.temblores
        for x in ([st.previsto] if st.previsto else []) + list(st.replicas):
            if self._ahora() >= x["cuando"]:
                return x
        return None

    def _quitar(self, x):
        st = self.j.temblores
        if x is st.previsto:
            st.previsto = {}
        else:
            st.replicas = [r for r in st.replicas if r is not x]

    def _al_pasar_horas(self, horas=0, dormir=False, **_):
        """Los que tocaban mientras pasabas las horas dentro: se cuentan, sin nada que hacer."""
        x = self._pendiente() if self.grado() != "no" and not self.fase else None
        vistos = 0
        while x is not None and vistos < 10:
            vistos += 1
            self._quitar(x)
            if x["mapa"] == self.p.mundo.id:
                self._dentro(x, contar=vistos == 1)
            x = self._pendiente()

    def _al_tiempo(self, minutos=0, dt=0.0, **_):
        if self.fase:
            return self._paso(dt)
        st = self.j.temblores
        if not st.previsto and not st.replicas:
            return
        x = self._pendiente()
        if x is None:
            return
        if self.grado() == "no" or x["mapa"] != self.p.mundo.id:
            return self._quitar(x)
        if self._se_puede():
            self._quitar(x)
            self.empezar(x["fuerza"], replica=bool(x.get("replica")))
        elif self._ahora() - x["cuando"] > AJ("plazo_minutos"):  # no ha habido manera: pasa de largo sin dejar nada
            self._quitar(x)

    # ------------------------------------------------------------------ el temblor, jugando
    def empezar(self, fuerza, replica=False):
        """El aviso de un temblor de esa fuerza (1 a 3), aquí y ahora."""
        p = self.p
        self.fase, self.fuerza, self.replica, self.golpes = "aviso", max(1, min(3, int(fuerza))), replica, 0
        self.t = AJ("aviso_replica" if replica else "aviso_segundos")
        x, y = p.pos()
        p.son("ladrido", xy=(x + 15, y + 10), ref=10, maxd=90)
        p.son("temblor_aviso", cat="ambiente", vol=0.8)
        que = AJ.frase("frases_que_hacer_coche" if p.j.veh else "frases_que_hacer", s=int(self.t))
        p.decir(AJ.frase("frases_aviso_replica" if replica else "frases_aviso") + " " + que, True, prioridad="urgente")

    def _paso(self, dt):
        p = self.p
        if p.transicion or not self._tierra():                   # has caído, o has cambiado de sitio: para ti se acaba ahí
            return self._parar()
        self.t -= dt
        if self.fase == "aviso":
            if self.t <= 0:
                self._sacudir()
            return
        self.t_golpe -= dt
        if self.t_golpe <= 0:
            self.t_golpe = AJ("golpe_cada")
            self._golpe()
        if self.t <= 0:
            self._acabar()

    def _sacudir(self):
        p = self.p
        self.fase, self.t, self.t_golpe = "sacudida", AJ("dura_%d" % self.fuerza), AJ("golpe_cada") / 2
        self.canal = p.son("temblor", bucle=True, cat="ambiente", vol=0.35 + 0.2 * self.fuerza)
        p.app.vibrar(0.3 * self.fuerza, 0.3 * self.fuerza, int(self.t * 1000))
        p.decir(AJ.frase("frases_empieza_%d" % self.fuerza), True, prioridad="urgente")
        x, y = p.pos()
        for q in p.personas:
            if q.tipo == "civil" and not q.muerto and q.dist(x, y) < 60:
                p.asustar(q, 6 * self.fuerza, callar=True)
        if self.fuerza >= 2:
            cerca = sorted((v.dist(x, y), k) for k, v in enumerate(p.vehiculos) if v is not p.j.veh and not v.muerto and not v.ocupado)
            for _, k in cerca[:self.fuerza]:                     # a los coches aparcados les salta la alarma
                p.son("alarma", xy=(p.vehiculos[k].x, p.vehiculos[k].y), ref=10, maxd=120)

    def _pared(self):
        """¿Hay una fachada tan cerca que te puede caer algo encima?"""
        p, r = self.p, AJ("pared_metros")
        x, y = p.pos()
        return any(p.mundo.superficie(x + math.sin(a) * r * k, y + math.cos(a) * r * k) == "pared" for a in (i * math.pi / 4 for i in range(8)) for k in (0.5, 1.0))

    def _quitar_salud(self, dano):
        """El daño de un temblor nunca mata: la salud no baja del suelo."""
        p, j = self.p, self.p.j
        if p.cfg["invulnerable"] or p.truco("invencible") or dano <= 0 or j.salud <= AJ("salud_suelo"):
            return
        j.salud = max(AJ("salud_suelo"), j.salud - dano * p.dificultad())
        p.son("dolor", vol=0.7)

    def _golpe(self, azar=random):
        """Una sacudida: según dónde estés y qué hagas, te da algo o no."""
        p, j = self.p, self.p.j
        x, y = p.pos()
        if self.fuerza >= 2:
            p.son(azar.choice(("cristal", "derrumbe")), xy=(x + azar.uniform(-25, 25), y + azar.uniform(-25, 25)), ref=10, maxd=90, vol=0.7)
        if j.veh:
            if self.fuerza >= 2 and abs(j.veh.vel) > AJ("vehiculo_vel"):
                self.golpes += 1
                j.veh.vel *= 0.5
                suelo = j.veh.salud_max * AJ("vehiculo_suelo_pct") / 100.0
                j.veh.salud = max(min(suelo, j.veh.salud), j.veh.salud - AJ("vehiculo_dano") * self.fuerza)
                p.son("golpe_chapa")
                p.decir(quien_es(AJ.frase("frases_coche")))
            return
        if self._pared() and AJ("dano_%d" % self.fuerza):
            p.son("derrumbe", xy=(x, y + 1), ref=6, maxd=60)
            if j.agachado:
                self._quitar_salud(AJ("dano_%d" % self.fuerza) * AJ("agachado_pct") / 100.0)
                p.decir(quien_es(AJ.frase("frases_cascote_agachado")))
            else:
                self.golpes += 1
                self._quitar_salud(AJ("dano_%d" % self.fuerza))
                p.decir(quien_es(AJ.frase("frases_cascote")), True, prioridad="urgente")
        elif self.fuerza >= 2 and p.corriendo_ahora() and azar.random() * 100 < AJ("caida_pct"):
            self.golpes += 1
            self._quitar_salud(AJ("caida_dano"))
            p.decir(quien_es(AJ.frase("frases_caida")))

    def _parar(self):
        self.fase = ""
        if self.canal is not None:
            self.canal.parar()
            self.canal = None

    def _acabar(self, azar=random):
        p = self.p
        self._parar()
        bien = not self.golpes
        partes = [quien_es(AJ.frase("frases_acaba_bien" if bien else "frases_acaba"))]
        if bien:
            p.cambiar_animo(AJ.entero("animo_bien"))
        if self.fuerza >= 3 and azar.random() * 100 < AJ("fuego_pct"):
            sitio = p._punto_cercano(25, 60)
            if sitio is not None:
                p.sis.fuego_vecino.prender(sitio[0], sitio[1], tr("una fuga de gas"))
        partes += self._consecuencias(self.fuerza, self.replica, azar)
        p.decir(" ".join(partes))

    # ------------------------------------------------------------------ lo que deja
    def _dentro(self, x, contar=True, azar=random):
        """Te pilla dentro de un sitio, pasando las horas: lo cuenta al salir."""
        golpe = x["fuerza"] >= 2 and azar.random() * 100 < AJ("dentro_pct")
        if golpe:
            self._quitar_salud(AJ("dano_%d" % x["fuerza"]) / 2.0)
        partes = self._consecuencias(x["fuerza"], bool(x.get("replica")), azar)
        if contar:
            self.p.son("temblor_aviso", cat="ambiente", vol=0.6)
            partes.insert(0, AJ.frase("frases_dentro_golpe" if golpe else "frases_dentro"))
        if partes:
            self.p.decir(" ".join(partes))

    def _consecuencias(self, fuerza, replica, azar=random):
        """Los daños, las réplicas y lo que se cuenta. Devuelve lo que hay que decir."""
        p, st = self.p, self.j.temblores
        st.ultimo = p.dia
        p.j.stats["temblores"] = p.j.stats.get("temblores", 0) + 1
        partes = self._danos(fuerza, azar)
        if replica:
            return partes
        n = AJ.entero("replicas_%d" % fuerza)
        if n > 0:
            n = azar.randint(1, n)
            ahora, desde, hasta = self._ahora(), *sorted((AJ("replica_min"), AJ("replica_max")))
            st.replicas = sorted(({"cuando": ahora + azar.uniform(desde, hasta), "fuerza": max(1, fuerza - azar.randint(1, 2)), "mapa": p.mundo.id, "replica": True} for _ in range(n)),
                                 key=lambda r: r["cuando"])
            partes.append(AJ.frase("frases_replicas", hora=self._hasta_txt()))
        if fuerza >= 2:
            p.pe_apuntar("temblor")
            if diario_activo(p):
                p.mv_apuntar_diario(quien_es(AJ.frase("frases_diario", rng=azar)))
            pid = getattr(p.j, "pareja", "")
            pers = p.persona_social(pid) if pid else None
            if pers is not None:
                texto = AJ.frase("frases_pareja", rng=azar, n=pers["nombre"])
                p.sis.movil.notificar(texto)
                partes.append(texto)
        if fuerza >= 3:
            p.sis.mundo_vida.tras_el_golpe(AJ.frase("catastrofe", rng=azar))
        return partes

    def _danos(self, fuerza, azar=random):
        p, st = self.p, self.j.temblores
        if not p.cfg["temblores_danos"]:
            return []
        partes, seguro = [], p.sis.vida_mas.seguro("hogar")
        for lid in list(p.j.propiedades):
            l = p.mundo.lugares.get(lid)
            if l is None or l.tipo not in ("casa", "negocio") or p.sis.desgaste.averia_de(lid) or len(partes) >= AJ.entero("danos_max"):
                continue
            if azar.random() * 100 >= AJ("danos_%d" % fuerza):
                continue
            dias = AJ.entero("arreglo_seguro") if seguro else azar.randint(*sorted((AJ.entero("arreglo_min"), AJ.entero("arreglo_max"))))
            p.j.desgaste.locales[lid] = AJ.frase("averia")
            st.danos[lid] = p.dia + dias
            partes.append(AJ.frase("frases_dano_seguro" if seguro else "frases_dano", lugar=p.nombre_lugar(l), dias=dias))
        return partes

    def _arreglos(self, dia):
        """Cada medianoche: lo que las cuadrillas o el seguro han acabado de arreglar. Lo que ya has arreglado tú no se dice."""
        p, st = self.p, self.j.temblores
        averias = AJ.lista("averia")
        for lid in [k for k, d in st.danos.items() if dia >= int(d) or k not in p.j.propiedades]:
            st.danos.pop(lid)
            if p.sis.desgaste.averia_de(lid) in averias:
                p.j.desgaste.locales.pop(lid, None)
                if p.lugares.get(lid) is not None and lid in p.j.propiedades:
                    p.decir(AJ.frase("frases_arreglado", lugar=p.nombre_lugar(p.lugares[lid])))

    # ------------------------------------------------------------------ lo que se consulta
    def _hasta_txt(self):
        """La hora a la que ya no puede haber réplicas, en horas en punto: no dice cuándo viene la última."""
        ultima = max(r["cuando"] for r in self.j.temblores.replicas)
        return hora_dicha((int(ultima // 60) + 1) * 60)

    def idea(self):
        """Para «Qué puedo hacer ahora» (avisos_juego.py)."""
        st = self.j.temblores
        aqui = [r for r in st.replicas if r["mapa"] == self.p.mundo.id]
        return AJ.frase("frases_idea", hora=self._hasta_txt()) if aqui and self.grado() != "no" else ""
