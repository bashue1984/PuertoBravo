"""Cazarrecompensas (1.8.0, issue 56): un trabajo con el tablón de recompensas de la comisaría.

En cualquier comisaría hay un tablón con la gente que busca la policía: cada uno con su nombre y su mote, el delito, una
descripción para reconocerle, el barrio en el que se le vio y lo que pagan por él, vivo o como sea. Eliges uno y el GPS
te lleva a ese barrio. Allí tienes que encontrarle: cuando estás cerca aparece, y el juego dice que alguien encaja con
la descripción. Unos echan a correr, otros se defienden, y los peligrosos van acompañados.

Vivo se cobra más: dale el alto con la H o redúcele sin matarle hasta que se rinda, y con Intro le esposas. Si cae, se
cobra lo de «como sea», que es menos, los vecinos lo ven peor y, si no te había atacado él, es un delito como cualquier
otro. Si se te escapa o se pasa el plazo, se pierde el encargo.

La gente buscada está en los datos (vida.json, sección buscados) y los números y las frases en la sección
cazarrecompensas, que un mod puede cambiar. Cada día el tablón de cada localidad trae otros, y quien ya has entregado no
vuelve a salir en unos días. No depende de la policía del servidor: también vale conectado.
"""
from .i18n import tr
import math
import random

from . import gente as G, nucleo_estado as NE, recambios_lozano as RL, pacto_recompensa as PR, ciclo_vida as CV
from .ajustes import Ajustes
from .entidades import Persona

AJ = Ajustes("cazarrecompensas", {
    "por_dia": 3, "plazo_dias": 2, "vuelve_dias": 5, "radio_aparece": 70, "radio_reacciona": 28, "escapa_metros": 200,
    "huye_prob": 55, "escoltas_por_peligro": 1, "variacion": 20, "alto_prob": 40, "alto_arma": 25,
    "ciudadania_vivo": 2, "ciudadania_muerto": 3, "reputacion_muerto": 2,
    "zona_inicial": 130, "zona_minima": 35, "zona_reduce": 50, "pista_segundos": 25, "radio_cerca": 140,
}, {
    "frases_acepta": [tr("Arrancas el papel de {alias} del tablón. El GPS te lleva a {barrio}, donde le vieron por última vez. Tienes hasta pasado mañana."),
                      tr("El agente de guardia te da una copia de la ficha de {alias}: «Se le vio por {barrio}. Vivo vale más». El GPS te lleva allí.")],
    "frases_zona": [tr("Estás en {barrio}, donde se vio a {alias}. Busca a alguien así: {desc}"), tr("Esto es {barrio}: por aquí anda {alias}. {desc}")],
    "frases_visto": [tr("¡Ahí está! Alguien que encaja con la descripción de {alias}: {situar}. Pulsa Q para fijarlo."),
                     tr("Lo tienes: {alias}, {situar}. Está tal como dice la ficha. Q para fijarlo.")],
    "frases_huye": [tr("{alias} te ha visto venir y echa a correr."), tr("{alias} sale corriendo en cuanto te ve. ¡Que no se escape!")],
    "frases_pelea": [tr("{alias} no piensa dejarse coger: saca el arma."), tr("{alias} se da la vuelta, te mira y se lleva la mano a la cintura.")],
    "frases_rinde": [tr("{alias} levanta las manos: ¡Vale, vale, me entrego! Acércate y pulsa Intro para esposarle."),
                     tr("{alias} se deja caer de rodillas con las manos en la nuca. Acércate y pulsa Intro para esposarle.")],
    "frases_no_obedece": [tr("{alias} no te hace ni caso."), tr("{alias} se ríe y sigue a lo suyo.")],
    "frases_esposas": [tr("Le pones las esposas a {alias}. Llamas a la comisaría y al rato llega una patrulla a por él. Cobras {euros} euros."),
                       tr("Esposas puestas. Una patrulla se lleva a {alias} y te transfieren la recompensa entera: {euros} euros.")],
    "frases_muerto": [tr("{alias} no se levanta. La comisaría confirma que era quien buscaban: cobras {euros} euros, menos que vivo."),
                      tr("Se acabó {alias}. Te pagan lo de como sea, {euros} euros, y en el barrio se comenta cómo ha sido.")],
    "frases_escapa": [tr("{alias} se te ha escapado. Habrá que esperar a que vuelva a salir en el tablón."), tr("Le has perdido la pista a {alias}: el encargo se acaba.")],
    "frases_caduca": [tr("El encargo de {alias} ha caducado: otro cazarrecompensas se te ha adelantado."), tr("Se acaba el plazo de {alias}. La recompensa ya no es para ti.")],
    "frases_dejar": [tr("Devuelves la ficha de {alias} al tablón."), tr("Dejas el encargo de {alias}. Otro se encargará.")],
    "frases_buscado": [tr("El agente de guardia te mira la cara y luego mira un cartel: «Con lo que tienes encima, ¿vienes a cobrar recompensas?». Primero que dejen de buscarte."),
                       tr("Con la policía buscándote, aquí no te dan trabajo. Vuelve cuando te hayan perdido.")],
    # 1.8.3: encontrarle. El GPS marca una zona que se estrecha con las pistas de los vecinos, y cerca suena su rastro.
    "frases_pista": [tr("Una vecina se te acerca: «¿Es por {alias}? Le he visto hace un rato {donde}». La zona se estrecha: unos {radio} metros a la redonda. El GPS te lleva."),
                     tr("Un chaval te tira de la manga: «A ese le he visto {donde}». Te lo apuntas: ahora la zona es de unos {radio} metros. El GPS te lleva."),
                     tr("El del quiosco baja la voz: «{alias} anda {donde}, no se lo digas a nadie». La zona se queda en unos {radio} metros. El GPS te lleva.")],
    "frases_pregunta_si": [tr("«¿{alias}? Sí, hace nada estaba {donde}». La zona se estrecha: unos {radio} metros a la redonda. El GPS te lleva."),
                           tr("Mira a los lados antes de contestar: «Le he visto {donde}». Ahora la zona es de unos {radio} metros. El GPS te lleva.")],
    "frases_pregunta_lejos": [tr("«¿{alias}? Por aquí no. Dicen que anda por {barrio}»."), tr("«Ni idea. Pero esa gente se mueve por {barrio}».")],
    "frases_pregunta_ya": [tr("«Ya te he dicho lo que sé»."), tr("«No sé nada más, de verdad».")],
    "frases_cerca": [tr("Estás muy cerca de donde se esconde {alias}: a menos de {metros} metros. Escucha su rastro y busca a alguien que encaje con la ficha."),
                     tr("{alias} tiene que estar por aquí, a menos de {metros} metros. Sigue el pitido del rastro.")],
})
PELIGRO = {1: tr("poco peligroso"), 2: tr("peligroso"), 3: tr("muy peligroso: va armado y acompañado")}
BUSCADOS = [
    {"id": "el_tuerto", "nombre": tr("Rufino Calvo"), "alias": tr("el Tuerto"), "genero": "h", "delito": tr("atracos a gasolineras"), "peligro": 2, "arma": "pistola", "salud": 80, "vivo": 1800, "muerto": 900,
     "desc": tr("Un hombre de unos cincuenta años, calvo, con un parche en el ojo izquierdo y una cazadora de cuero gastada.")},
    {"id": "la_gata", "nombre": tr("Celia Montes"), "alias": tr("la Gata"), "genero": "m", "delito": tr("robos en casas de lujo"), "peligro": 1, "arma": "navaja", "salud": 60, "vivo": 1200, "muerto": 500,
     "desc": tr("Una mujer delgada de treinta y pocos, pelo negro recogido y ropa oscura y ajustada. Se mueve sin hacer ruido.")},
]


def buscados(datos):
    """La gente buscada de los datos, o la de serie si no hay."""
    lista = [b for b in datos.get("buscados", []) if isinstance(b, dict) and b.get("id") and b.get("alias")]
    return lista or BUSCADOS


def _motivo(p, b, *, al_caer=False):
    if not NE.local(p):
        return None
    m = PR.miembro(p, b)
    if m:
        if NE.espiritual(p, m.get("vida")) or any(m.get("vida", {}).get(k) for k in ("muerto", "desaparecido", "pendiente")):
            return tr("Esa persona no está disponible.")
        return None
    if b.get("id") != RL.BUSCADO:
        return None
    if NE.historica(p, RL.VIDA):
        return tr("Esa persona no está disponible.")
    r = RL.consultar(p)
    if r and not al_caer and any(x.get(k) for x in (r, r["cuerpo"]) for k in ("muerto", "desaparecido", "pendiente")):
        return tr("Esa persona no está disponible.")


def _redondo(n):
    return int(round(n / 10.0)) * 10


class Recompensas:
    """Mixin de Partida."""

    def caza_iniciar(self):
        self.caza_obj = None             # la persona que buscas, cuando ya ha aparecido en la calle
        self.caza_escolta = []
        self.caza_en_zona = False

    # ------------------------------------------------------------------ el tablón
    def caza_tablon(self, mapa=None):
        """Los buscados de hoy en el tablón de esta localidad: cada día otros, y siempre los mismos para el mismo día."""
        m = self.mapas.get(mapa) if mapa else self.mundo
        j = self.j
        hechos = dict(getattr(j, "caza_hechos", None) or {})
        lista = [b for b in buscados(self.datos) if (not b.get("mapas") or m.id in b.get("mapas"))
                 and self.dia - int(hechos.get(b["id"], -999)) >= AJ("vuelve_dias") and not _motivo(self, b)]
        rng = random.Random(f"{j.semilla}:{self.dia}:{m.id}:tablon")
        rng.shuffle(lista)
        barrios = [b for b in m.barrios if b.get("i") and b.get("j")]
        out = []
        for b in lista[:max(0, AJ.entero("por_dia"))]:
            barrio = rng.choice(barrios) if barrios else None
            var = AJ("variacion") / 100.0
            f = 1.0 + rng.uniform(-var, var)
            out.append(dict(b, mapa=m.id, barrio=barrio["id"] if barrio else "", barrio_nombre=barrio.get("nombre", "") if barrio else m.nombre,
                            vivo=_redondo(float(b.get("vivo", 1000)) * f), muerto=_redondo(float(b.get("muerto", 500)) * f),
                            peligro=max(1, min(3, int(b.get("peligro", 1) or 1)))))
        return out

    def caza_ficha_txt(self, b):
        return tr('{alias}, {nombre}: {delito}. Se le vio por {barrio}. Vivo, {vivo} euros; como sea, {muerto}').format(
            alias=b["alias"], nombre=b.get("nombre", ""), delito=b.get("delito", ""), barrio=b["barrio_nombre"], vivo=b["vivo"], muerto=b["muerto"])

    def caza_aceptar(self, b):
        j = self.j
        if j.estrellas:
            self.app.son("error")
            self.decir(AJ.frase("frases_buscado"), True)
            return False
        if getattr(j, "caza", None):
            self.app.son("error")
            self.decir(tr('Ya vas detrás de {alias}. Termina con eso, o deja el encargo en el tablón.').format(alias=j.caza["alias"]), True)
            return False
        motivo = _motivo(self, b)
        if motivo:
            self.app.son("error")
            self.decir(motivo, True)
            return False
        m = self.mapas.get(b["mapa"]) or self.mundo
        barrio = next((x for x in m.barrios if x["id"] == b["barrio"]), None) or m.barrios[0]
        rng = random.Random(f"{j.semilla}:{self.dia}:{b['id']}:escondite")
        x, y = self._caza_escondite(m, barrio, rng)
        cx, cy = self._caza_centro(m, barrio)
        j.caza = {"id": b["id"], "alias": b["alias"], "nombre": b.get("nombre", ""), "desc": b.get("desc", ""), "delito": b.get("delito", ""), "genero": b.get("genero", "h"),
                  "peligro": b["peligro"], "clase": b.get("clase") or "", "arma": b.get("arma") or "", "salud": float(b.get("salud", 70) or 70),
                  "vivo": int(b["vivo"]), "muerto": int(b["muerto"]), "mapa": m.id, "barrio": barrio["id"], "barrio_nombre": barrio.get("nombre", m.nombre),
                  "x": x, "y": y, "cx": cx, "cy": cy, "dia_fin": self.dia + AJ.entero("plazo_dias")}
        self._caza_zona(j.caza, m, AJ("zona_inicial"), rng)
        self.caza_obj = None
        self.caza_en_zona = False
        self.son("notificacion", cat="interfaz")
        self.decir(AJ.frase("frases_acepta", alias=b["alias"], barrio=j.caza["barrio_nombre"]) + " " + self._caza_como_txt(j.caza), True)
        if m is self.mundo:
            self.caza_gps(callar=True)
        return True

    # ------------------------------------------------------------------ encontrarle (1.8.3)
    # Antes el GPS llevaba al centro del barrio y quien buscabas solo aparecía a setenta metros de su escondite, que
    # podía estar a más de doscientos: tres de cada cuatro veces llegabas y no había nadie, sin una pista más. Ahora el
    # GPS marca una zona alrededor del escondite, que se estrecha con las pistas de los vecinos (con el tiempo, o
    # preguntando a la gente con la J), y cerca de él suena su rastro.
    def _caza_zona(self, c, m, radio, rng=random):
        """Una zona de búsqueda de este radio que contiene el escondite: su centro, a un sitio transitable."""
        radio = max(float(AJ("zona_minima")), float(radio))
        ang = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.25, 0.7) * radio
        zx, zy = m.punto_libre(c["x"] + math.sin(ang) * r, c["y"] + math.cos(ang) * r)
        if math.hypot(zx - c["x"], zy - c["y"]) > radio:       # el sitio libre más cercano quedaba lejos: el propio escondite
            zx, zy = c["x"], c["y"]
        c["zx"], c["zy"], c["zr"] = float(zx), float(zy), int(round(radio))
        c["t_pista"] = float(AJ("pista_segundos"))

    def _caza_al_dia(self, c):
        """Un encargo de una partida de antes de la 1.8.3 no traía zona: se le pone la de serie."""
        if "zr" not in c:
            m = self.mapas.get(c["mapa"]) or self.mundo
            self._caza_zona(c, m, AJ("zona_inicial"), random.Random(f"{c['id']}:{c['x']:.0f}:zona"))
        c.setdefault("preguntados", 0)

    def _caza_como_txt(self, c):
        if self.cfg["caza_pistas"]:
            return tr('El GPS marca la zona: unos {radio} metros a la redonda. Recórrela; los vecinos te darán pistas, y si preguntas a la gente con la J, antes. Cerca de su escondite oirás su rastro. La O te recuerda el encargo.').format(radio=c["zr"])
        return tr('El GPS marca la zona: unos {radio} metros a la redonda. Recórrela, o pregunta a la gente con la J. La O te recuerda el encargo.').format(radio=c["zr"])

    def caza_gps(self, callar=False):
        """Marca en el GPS la zona donde buscar, o a quien buscas si ya ha aparecido. True si había algo que marcar."""
        c = getattr(self.j, "caza", None)
        if not c or c["mapa"] != self.mundo.id:
            return False
        self._caza_al_dia(c)
        o = self.caza_obj
        if o is not None and not o.muerto:
            self.fijar_gps(o.x, o.y, c["alias"], callar=callar, radio=6, cosa=o)
        else:
            self.fijar_gps(c["zx"], c["zy"], self._caza_nombre_zona(c), callar=callar, radio=max(16, min(40, c["zr"] // 3)))
        return True

    def _caza_nombre_zona(self, c):
        return tr('Zona de búsqueda: {alias}').format(alias=c["alias"])

    def _caza_pista(self, c, frases="frases_pista"):
        """Una pista: la zona se estrecha alrededor del escondite y el GPS va a la nueva."""
        m = self.mundo
        nuevo = c["zr"] * AJ("zona_reduce") / 100.0
        self._caza_zona(c, m, nuevo)
        self.son("caza_pista", cat="interfaz", vol=0.7)
        self.decir(AJ.frase(frases, alias=c["alias"], donde=tr('por {lugar}').format(lugar=m.describir(c["zx"], c["zy"])), radio=c["zr"]))
        self.caza_gps(callar=True)

    def caza_preguntar(self, q):
        """Preguntas a alguien por quien buscas (la J, en la conversación). En su zona, o cerca, te da una pista; lejos,
        te dice el barrio. Cada persona, una vez."""
        c = getattr(self.j, "caza", None)
        if not c or c["mapa"] != self.mundo.id:
            return
        self._caza_al_dia(c)
        if getattr(q, "caza_preguntado", None) == c["id"]:
            self.decir(AJ.frase("frases_pregunta_ya"), True)
            return
        q.caza_preguntado = c["id"]
        x, y = self.pos()
        if self.caza_obj is not None and not self.caza_obj.muerto:
            self.decir(tr('«¿{alias}? Lo tienes ahí mismo»: {situar}.').format(alias=c["alias"], situar=self.situar(self.caza_obj.x, self.caza_obj.y, c["alias"])), True)
            return
        if self.mundo.barrio(x, y).get("id") != c["barrio"] and math.hypot(c["zx"] - x, c["zy"] - y) > c["zr"] + 200:
            self.decir(AJ.frase("frases_pregunta_lejos", alias=c["alias"], barrio=c["barrio_nombre"]), True)
            self.caza_gps(callar=True)
            return
        c["preguntados"] = int(c.get("preguntados", 0)) + 1
        self._caza_pista(c, "frases_pregunta_si")

    def _caza_buscar(self, c, x, y, dt):
        """Mientras buscas y aún no ha aparecido: pistas con el tiempo, y su rastro cuando estás cerca."""
        self._caza_al_dia(c)
        if not self.cfg["caza_pistas"]:
            return
        dz = math.hypot(c["zx"] - x, c["zy"] - y)
        de = math.hypot(c["x"] - x, c["y"] - y)
        if de < AJ("radio_cerca"):
            if not c.get("dicho_cerca"):
                c["dicho_cerca"] = True
                self.decir(AJ.frase("frases_cerca", alias=c["alias"], metros=AJ.entero("radio_cerca")))
            self.rastro_en(c["x"], c["y"], dt, AJ("radio_cerca"))
        if dz > c["zr"] + 250 and self.mundo.barrio(x, y).get("id") != c["barrio"]:
            return                                               # lejos de la zona: no hay vecinos que te cuenten nada
        if dz < 25:                                              # has llegado al centro de la zona y no está: la pista llega enseguida
            c["t_pista"] = min(c["t_pista"], 4.0)
        c["t_pista"] -= dt
        if c["t_pista"] <= 0 and c["zr"] > AJ("zona_minima"):
            self._caza_pista(c)
        elif c["t_pista"] <= 0:
            c["t_pista"] = float(AJ("pista_segundos"))

    def _caza_centro(self, m, barrio):
        from . import mundo as M
        i0, i1 = barrio["i"]
        j0, j1 = barrio["j"]
        return m.punto_libre((i0 + i1 + 1) / 2.0 * M.B, (j0 + j1 + 1) / 2.0 * M.B)

    def _caza_escondite(self, m, barrio, rng):
        """Un punto de la acera de alguna calle del barrio: ahí espera hasta que llegas."""
        from . import mundo as M
        i0, i1 = barrio["i"]
        j0, j1 = barrio["j"]
        for _ in range(12):
            bi, bj = rng.randint(i0, i1), rng.randint(j0, j1)
            if rng.random() < 0.5:
                x, y = bi * M.B + rng.choice((-1, 1)) * (M.CALZADA + 1.5), bj * M.B + rng.uniform(15, M.B - 15)
            else:
                x, y = bi * M.B + rng.uniform(15, M.B - 15), bj * M.B + rng.choice((-1, 1)) * (M.CALZADA + 1.5)
            if m.transitable(x, y):
                return float(x), float(y)
        return m.punto_libre(*self._caza_centro(m, barrio))

    def caza_dejar(self):
        j = self.j
        c = getattr(j, "caza", None)
        if not c:
            return
        self._caza_quitar()
        j.caza = None
        self.decir(AJ.frase("frases_dejar", alias=c["alias"]), True)

    def _caza_quitar(self):
        for p in [self.caza_obj] + list(self.caza_escolta):
            if PR.aliado(self, p):
                PR.restaurar(self, p, self.j.caza)
            elif p is not None and p in self.personas and not p.muerto:
                self.personas.remove(p)
        if self.objetivo in [self.caza_obj] + list(self.caza_escolta):
            self.objetivo = None
        self.caza_obj = None
        self.caza_escolta = []

    def caza_txt(self):
        c = getattr(self.j, "caza", None)
        if not c:
            return tr("No vas detrás de nadie.")
        m = self.mapas.get(c["mapa"])
        donde = c["barrio_nombre"] + ("" if m is self.mundo or m is None else tr(', en {localidad}').format(localidad=m.nombre))
        t = tr('Buscas a {alias}, {nombre}, por {delito}. Se le vio por {donde}. {desc} Vivo, {vivo} euros; como sea, {muerto}. Tienes hasta el día {dia}.').format(
            alias=c["alias"], nombre=c["nombre"], delito=c["delito"], donde=donde, desc=c["desc"], vivo=c["vivo"], muerto=c["muerto"], dia=c["dia_fin"])
        self._caza_al_dia(c)
        o = self.caza_obj
        if m is self.mundo and o is not None and not o.muerto:
            return self.situar(o.x, o.y, c["alias"]) + ". " + t
        if m is self.mundo:                                      # dónde buscar, lo primero (1.8.3)
            t = tr('Zona de búsqueda: {situar}, unos {radio} metros a la redonda. La G la marca en el GPS.').format(
                situar=self.situar(c["zx"], c["zy"], self.mundo.describir(c["zx"], c["zy"])), radio=c["zr"]) + " " + t
        return t

    # ------------------------------------------------------------------ en la calle
    def _caza_incompatible(self, c, *, al_caer=False):
        """Un encargo antiguo no permite entregar a un aliado ni recrear al difunto."""
        motivo = _motivo(self, c, al_caer=al_caer)
        if not motivo:
            return False
        o = self.caza_obj
        if o is not None and not o.muerto:
            o.caza = o.sospechoso = o.hostil = o.agresor = o.rendido = False
            o.tipo, o.estado, o.tag = "civil", "quieto", None
            self.caza_obj = None
        if self.gps and ((o is not None and self.gps.get("cosa") is o) or self.gps.get("nombre") == self._caza_nombre_zona(c)):
            self.cancelar_gps()
        self._caza_quitar()
        self.j.caza = None
        self.decir(motivo, True)
        return True

    def actualizar_caza(self, dt):
        j = self.j
        c = getattr(j, "caza", None)
        if not c or self._caza_incompatible(c):
            return
        if self.dia > c["dia_fin"] and (self.caza_obj is None or self.caza_obj.muerto):
            self._caza_quitar()
            j.caza = None
            self.decir(AJ.frase("frases_caduca", alias=c["alias"]))
            return
        if c["mapa"] != self.mundo.id:
            if PR.aliado(self, self.caza_obj):
                PR.restaurar(self, self.caza_obj, c)
            self.caza_obj = None
            self.caza_escolta = []
            self.caza_en_zona = False
            return
        x, y = self.pos()
        o = self.caza_obj
        if o is not None and o not in self.personas:             # se ha quedado atrás y la calle lo ha quitado: vuelve a su sitio
            self.caza_obj = o = None
            self.caza_escolta = []
        if o is None:
            en_zona = self.mundo.barrio(x, y).get("id") == c["barrio"]
            if en_zona and not self.caza_en_zona:
                self.decir(AJ.frase("frases_zona", alias=c["alias"], barrio=c["barrio_nombre"], desc=c["desc"]))
            self.caza_en_zona = en_zona
            if math.hypot(c["x"] - x, c["y"] - y) < AJ("radio_aparece"):
                self._caza_aparece(c)
            else:
                self._caza_buscar(c, x, y, dt)
            return
        if PR.aliado(self, o):
            if not getattr(o, "_papel_caza", None):
                PR.preparar(self, o)
                PR.avisar(self)
            return
        if o.muerto or getattr(o, "rendido", False):
            return
        d = o.dist(x, y)
        if not getattr(o, "reaccionado", False) and d < AJ("radio_reacciona"):
            o.reaccionado = True
            if c["peligro"] >= 2 or random.random() * 100 >= AJ("huye_prob"):
                o.hostil, o.estado, o.agresor = True, "ataca", True    # se defiende: lo tuyo ya es defensa propia
                self.decir(AJ.frase("frases_pelea", alias=c["alias"]))
                for e in self.caza_escolta:
                    if not e.muerto:
                        e.hostil, e.estado, e.agresor = True, "ataca", True
            else:
                o.estado, o.t_estado = "huye", 1e9
                o.bloque = None
                self.decir(AJ.frase("frases_huye", alias=c["alias"]))
        if d > AJ("escapa_metros"):
            self._caza_quitar()
            j.caza = None
            self.decir(AJ.frase("frases_escapa", alias=c["alias"]))

    def _caza_aparece(self, c):
        """Llegas cerca de donde está: aparece en la calle, y con él su gente si es peligroso."""
        cuerpo = None
        aliado = PR.miembro(self, c)
        if NE.local(self):
            if self.j.caza is not c or self._caza_incompatible(c):
                return
            if aliado:
                cuerpo = aliado["vida"]
            elif c["id"] == RL.BUSCADO:
                cuerpo = RL.registro(self)["cuerpo"]
            else:
                cuerpo = CV.nuevo_cuerpo(self, 30, PR.clave(c))
            previo = next((q for q in self.personas if not q.muerto and NE.identidad(self, q) == cuerpo["id"]), None)
            if previo:
                previo.ciclo_vida = cuerpo
                previo.caza_alias = c["alias"]
                self.caza_obj = previo
                if aliado:
                    PR.preparar(self, previo)
                    self.caza_gps(callar=True)
                    PR.avisar(self)
                else:
                    previo.caza = previo.sospechoso = True
                return
        x, y = c["x"], c["y"]
        f = G.enemigo({"clase": c["clase"]} if G.tipo_enemigo(c["clase"]) else {"tipo": c["alias"], "arma": c["arma"] or "navaja", "salud": c["salud"]})
        if c["arma"]:
            f["arma"] = c["arma"]
        f["salud"] = c["salud"]
        p = G.vestir(Persona("enemigo", *self.mundo.punto_libre(x, y), tr('{nombre}, {alias}').format(nombre=c["nombre"], alias=c["alias"]) if c["nombre"] else c["alias"]), f)
        if cuerpo is not None:
            p.ciclo_vida = cuerpo
        if c["genero"] == "m" and p.tono < 1.1:                  # la voz, de mujer si es una mujer
            p.tono = random.uniform(1.22, 1.42)
        elif c["genero"] != "m" and p.tono > 1.1:
            p.tono = random.uniform(0.80, 0.98)
        p.salud_entera = p.salud
        p.sospechoso = True                                      # se rinde en vez de caer, como los sospechosos de la policía (agente.py)
        p.caza = True
        p.caza_alias = c["alias"]
        p.tag = "recompensa"
        p.activo = True
        p.hostil, p.estado = False, "quieto"
        p.t_disparo = random.uniform(1.0, 2.0)
        self.personas.append(p)
        self.caza_obj = p
        self.caza_escolta = []
        if aliado:
            PR.preparar(self, p)
            self.caza_gps(callar=True)
            PR.avisar(self)
            return
        for k in range(max(0, int(c["peligro"]) - 1) * AJ.entero("escoltas_por_peligro")):
            e = G.vestir(Persona("enemigo", *self.mundo.punto_libre(x + random.uniform(-4, 4), y + random.uniform(-4, 4)), tr('Compinche de {alias}').format(alias=c["alias"])),
                         G.enemigo(G.grupo("maton", tipo=tr("Compinche"), arma="pistola", salud=70)))
            e.nombre = tr('Compinche de {alias}').format(alias=c["alias"])
            e.tag = "recompensa_escolta"
            e.hostil, e.estado, e.activo = False, "quieto", True
            self.personas.append(e)
            self.caza_escolta.append(e)
        self.son("notificacion", cat="interfaz")
        self.decir(AJ.frase("frases_visto", alias=c["alias"], situar=self.situar(p.x, p.y, tr("Está"))))
        if self.gps is None or self.gps.get("nombre") == self._caza_nombre_zona(c):
            self.caza_gps(callar=True)                         # el GPS pasa de la zona a él: el piloto para a su lado, no encima

    def caza_rendido(self, p):
        """¿Es quien buscas y se ha rendido? Para que el aviso de rendirse sea el suyo."""
        return p is self.caza_obj and getattr(p, "caza", False)

    def caza_alto(self):
        """La H junto a quien buscas: le das el alto. A veces basta."""
        o = self.caza_obj
        c = getattr(self.j, "caza", None)
        if o is None or not c or self._caza_incompatible(c) or o.muerto or getattr(o, "rendido", False) or self.j.veh:
            return False
        x, y = self.pos()
        if o.dist(x, y) > 18:
            return False
        if PR.aliado(self, o):
            PR.rendir(self, o)
            return True
        if self.t - getattr(self, "t_caza_alto", -99.0) < 4.0:
            return True
        self.t_caza_alto = self.t
        armado = self.arma()["tipo"] == "fuego"
        o.alto_dado = getattr(o, "alto_dado", 0) + 1
        prob = AJ("alto_prob") + (AJ("alto_arma") if armado else 0) - 25 * (o.alto_dado - 1) - 15 * (c["peligro"] - 1)
        if random.random() * 100 < prob:
            self.rendir_persona(o, frase=False)
            self.decir(AJ.frase("frases_rinde", alias=c["alias"]))
        else:
            self.decir(AJ.frase("frases_no_obedece", alias=c["alias"]))
            if not getattr(o, "reaccionado", False):
                o.reaccionado = True
                o.estado, o.t_estado, o.bloque = "huye", 1e9, None
        return True

    def caza_intro(self):
        """Intro junto a quien buscas, rendido: le esposas y cobras la recompensa entera."""
        o = self.caza_obj
        c = getattr(self.j, "caza", None)
        aliado = PR.aliado(self, o)
        if (o is None or not c or self._caza_incompatible(c) or o.muerto or self.j.veh
                or not (getattr(o, "rendido", False) or aliado and getattr(o, "_entrega_pactada", False))):
            return False
        if o.dist(*self.pos()) > 6.0:
            return False
        j = self.j
        if aliado:
            if o not in self.personas:
                return False
            PR.restaurar(self, o, c, cumplido=True)
        elif o in self.personas:
            self.personas.remove(o)
        self.caza_obj = None
        for e in self.caza_escolta:                              # su gente se dispersa
            if not e.muerto and e in self.personas and not e.hostil:
                self.personas.remove(e)
        self.caza_escolta = []
        j.caza = None
        self._caza_hecho(c["id"])
        j.stats["recompensas_vivos"] = j.stats.get("recompensas_vivos", 0) + 1
        self.son("esposas", cat="interfaz")
        self.decir(AJ.frase("frases_esposas", alias=c["alias"], euros=c["vivo"]), True)
        self.dar_dinero(int(c["vivo"]))
        self.cambiar_ciudadania(AJ("ciudadania_vivo"))
        if aliado:
            self.decir(tr("Todo devuelto. Puedes pedir disculpas en el menú del núcleo."))
        return True

    def caza_muerto(self, p):
        """Ha caído quien buscabas: se cobra lo de como sea, que es menos, y los vecinos lo ven peor."""
        c = getattr(self.j, "caza", None)
        if p is not self.caza_obj or not c or self._caza_incompatible(c, al_caer=True):
            return
        if PR.aliado(self, p):
            p.muerto, p.salud = False, max(1, getattr(p, "salud_entera", 100))
            PR.rendir(self, p)
            return
        j = self.j
        self.caza_obj = None
        j.caza = None
        self._caza_hecho(c["id"])
        j.stats["recompensas_muertos"] = j.stats.get("recompensas_muertos", 0) + 1
        self.decir(AJ.frase("frases_muerto", alias=c["alias"], euros=c["muerto"]))
        self.dar_dinero(int(c["muerto"]))
        self.cambiar_ciudadania(-AJ("ciudadania_muerto"))
        self.cambiar_reputacion(AJ("reputacion_muerto"))

    def _caza_hecho(self, ident):
        j = self.j
        hechos = dict(getattr(j, "caza_hechos", None) or {})
        hechos[ident] = self.dia
        j.caza_hechos = hechos


def opciones_comisaria(p, l, Menu, Opcion, refrescar=None):
    """El tablón de recompensas en el menú de una comisaría."""
    app = p.app

    def tablon():
        lista = p.caza_tablon()
        if not lista:
            app.decir(tr("Hoy no hay nadie en el tablón. Vuelve mañana."), True)
            return

        def elegir(b):
            def f():
                if p.caza_aceptar(b):
                    for x in [x for x in app.pila if x is not p]:
                        app.cerrar(x)
            return f
        ops = [Opcion(p.caza_ficha_txt(b), elegir(b), ayuda=tr('{desc} Es {peligro}.').format(desc=b.get("desc", ""), peligro=PELIGRO.get(b["peligro"], ""))) for b in lista]
        app.abrir(Menu(app, tr("Tablón de recompensas"), ops, intro=tr("La gente que busca la policía. Vivo se cobra más. F1 en cada uno lee cómo es.")))

    def dejar():
        p.caza_dejar()
        if refrescar:
            refrescar()
    ops = [Opcion(lambda: tr('Tablón de recompensas: {n} buscados hoy').format(n=len(p.caza_tablon())), tablon,
                  ayuda=tr("Trabajo de cazarrecompensas: eliges a alguien que busca la policía y el GPS te lleva al barrio donde se le vio. Allí tienes que encontrarle. "
                        "Vivo se cobra más: dale el alto con la H o redúcele sin matarle hasta que se rinda, y con Intro le esposas. Si cae, cobras menos y los vecinos lo ven peor. "
                        "Con la policía buscándote no te dan ningún encargo."))]
    if getattr(p.j, "caza", None):
        ops.append(Opcion(lambda: p.caza_txt(), ayuda=tr("El encargo que llevas. Intro lo vuelve a leer.")))
        ops.append(Opcion(lambda: tr('Dejar el encargo de {alias}').format(alias=(p.j.caza or {}).get("alias", "")), dejar,
                          ayuda=tr("Devuelves la ficha al tablón, sin castigo. Mañana habrá otros.")))
    return ops
