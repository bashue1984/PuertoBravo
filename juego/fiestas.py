"""Las fiestas con fecha (1.8.3). Opciones, El tiempo, las noticias y las fiestas: «Fiestas del calendario».

Cada localidad tiene sus fiestas en el calendario del año del juego, el mismo de las estaciones (ocio.estacion): San Juan
con hogueras en la playa, la Virgen del Carmen con la procesión de barcos, el Carnaval, la Nochevieja con las campanadas,
los Reyes, la feria y la fiesta mayor de cada pueblo. Una fiesta va en un día de una estación, o en los días de la fiesta
de una iglesia (iglesias.py): así la fiesta del patrón sale también a la calle. Se anuncian unos días antes, por la radio
si la llevas puesta o con una carta del ayuntamiento, y están en la agenda del móvil. Durante sus horas, en su
localidad: su ambiente sintetizado alrededor de su sitio, más gente, más controles de policía, carteristas entre el
gentío y, en las que tienen puestos, la ocasión de montar uno y vender (desde el móvil, en Fiestas, estando allí).
En un servidor en línea no hay fiestas del calendario.

Las fiestas están en data/datos/mundo_cuenta.json (sección fiestas_calendario), con todos sus números y frases.
"""
from . import contenido
from .i18n import tr
import math
import random
from . import nochevieja
from . import iglesias
from . import ocio

# Cada fiesta: {"id", "nombre", "mapa" (su localidad), "lugar" (su sitio: allí suena y se montan los puestos), "estacion" y
# "dia" (el día dentro de la estación), o "iglesia" (los días de la fiesta de esa iglesia), "hora_desde" y "hora_hasta"
# (si la de acabar es menor, acaba de madrugada), "anuncio_dias", "frases_anuncio" ({nombre}, {dias}, {lugar}),
# "frases_empieza", "frases_ambiente", "frases_medianoche", "sonido", "sonido_medianoche", "peatones", "patrullas",
# "carteristas" (por ciento), "puesto" (si se puede montar uno), "puesto_precio", "puesto_min", "puesto_max", "puesto_horas"}
FIESTAS_SERIE = [
    {"id": "san_juan", "nombre": tr("la noche de San Juan"), "mapa": "puerto_bravo", "lugar": "chiringuito", "estacion": "verano", "dia": 1,
     "hora_desde": 21, "hora_hasta": 3, "anuncio_dias": 2, "sonido": "fiesta_hogueras", "peatones": 1.6, "patrullas": 1, "carteristas": 12,
     "frases_anuncio": [tr("Dentro de {dias} días es {nombre}: hogueras en la Playa Dorada desde las nueve de la noche.")],
     "frases_empieza": [tr("Empieza {nombre}: arden las hogueras en la playa y la gente salta sobre las brasas.")],
     "frases_ambiente": [tr("Alguien echa a la hoguera un papel con sus deseos escritos."), tr("Huele a sardinas asadas y a madera quemada.")],
     "frases_medianoche": [tr("Medianoche de San Juan: la gente se mete en el mar para el primer baño del verano.")]},
    {"id": "virgen_carmen", "nombre": tr("la Virgen del Carmen"), "mapa": "puerto_bravo", "lugar": "emb_puerto", "estacion": "verano", "dia": 4,
     "hora_desde": 19, "hora_hasta": 22, "anuncio_dias": 2, "sonido": "fiesta_barcos", "peatones": 1.4, "patrullas": 1, "carteristas": 6,
     "frases_anuncio": [tr("Dentro de {dias} días es {nombre}: procesión de barcos desde el Embarcadero del puerto a las siete de la tarde.")],
     "frases_empieza": [tr("Sale la procesión de {nombre}: la imagen va en la barca de los pescadores y todos los barcos del puerto la siguen haciendo sonar las sirenas.")],
     "frases_ambiente": [tr("Las sirenas de los pesqueros saludan a la Virgen desde el agua."), tr("Desde el muelle, la gente aplaude al paso de las barcas engalanadas.")]},
    {"id": "carnaval", "nombre": tr("el Carnaval"), "mapa": "puerto_bravo", "lugar": "plaza_mayor", "estacion": "invierno", "dia": 6,
     "hora_desde": 18, "hora_hasta": 2, "anuncio_dias": 2, "sonido": "fiesta_carnaval", "peatones": 1.6, "patrullas": 1, "carteristas": 10,
     "frases_anuncio": [tr("Dentro de {dias} días es {nombre}: comparsas y charangas en la Fuente de los Delfines desde las seis.")],
     "frases_empieza": [tr("Empieza {nombre}: la charanga arranca en la plaza y todo el mundo va disfrazado.")],
     "frases_ambiente": [tr("Pasa una comparsa cantando coplas contra el alcalde."), tr("Alguien disfrazado de pulpo te saluda con los ocho brazos.")]},
    {"id": "nochevieja", "nombre": tr("la Nochevieja"), "mapa": "puerto_bravo", "lugar": "ayuntamiento", "estacion": "invierno", "dia": 3,
     "hora_desde": 22, "hora_hasta": 2, "anuncio_dias": 2, "sonido": "fiesta_verbena", "sonido_medianoche": "fiesta_nochevieja", "peatones": 1.5, "patrullas": 1, "carteristas": 10,
     "frases_anuncio": [tr("Dentro de {dias} días es {nombre}: campanadas en la plaza del Ayuntamiento.")],
     "frases_empieza": [tr("Es {nombre}: la plaza del Ayuntamiento se llena de gente con su cinta de los doce nudos, esperando las campanadas.")],
     "frases_ambiente": [tr("Alguien reparte cintas de colores a quien no ha traído la suya."), tr("Suenan matasuegras y risas por toda la plaza.")],
     "frases_medianoche": [tr("¡Las campanadas! Doce nudos, doce deseos, y un abrazo a quien tengas al lado. ¡Feliz año!")]},
    {"id": "reyes", "nombre": tr("la cabalgata de Reyes"), "mapa": "puerto_bravo", "lugar": "plaza_mayor", "estacion": "invierno", "dia": 4,
     "hora_desde": 17, "hora_hasta": 21, "anuncio_dias": 2, "sonido": "fiesta_carnaval", "peatones": 1.5, "patrullas": 1, "carteristas": 8,
     "frases_anuncio": [tr("Dentro de {dias} días es {nombre}: sale de la Fuente de los Delfines a las cinco de la tarde.")],
     "frases_empieza": [tr("Sale {nombre}: carrozas, música y caramelos que llueven sobre los niños.")],
     "frases_ambiente": [tr("Un caramelo te rebota en el hombro: los Reyes no tienen puntería."), tr("Los niños gritan los nombres de los Reyes al paso de las carrozas.")]},
    {"id": "feria", "nombre": tr("la Feria de Puerto Bravo"), "mapa": "puerto_bravo", "lugar": "noria", "estacion": "otoño", "dia": 2,
     "hora_desde": 17, "hora_hasta": 2, "anuncio_dias": 3, "sonido": "fiesta_feria", "peatones": 1.5, "patrullas": 1, "carteristas": 10,
     "puesto": True, "puesto_precio": 40, "puesto_min": 60, "puesto_max": 260, "puesto_horas": 3,
     "frases_anuncio": [tr("Dentro de {dias} días empieza {nombre} en la Feria de la Noria. Quien quiera montar un puesto, que vaya pensando qué vende.")],
     "frases_empieza": [tr("Abre {nombre}: casetas, tómbolas, churros y la noria iluminada.")],
     "frases_ambiente": [tr("En la tómbola gritan que hoy toca seguro."), tr("Huele a churros y a algodón de azúcar.")]},
    {"id": "fiesta_san_telmo", "nombre": tr("las fiestas de San Telmo"), "mapa": "puerto_bravo", "lugar": "iglesia", "iglesia": "san_telmo",
     "hora_desde": 20, "hora_hasta": 1, "anuncio_dias": 2, "sonido": "fiesta_verbena", "peatones": 1.3, "patrullas": 1, "carteristas": 6, "puesto": True,
     "puesto_precio": 25, "puesto_min": 40, "puesto_max": 160, "puesto_horas": 2,
     "frases_anuncio": [tr("Dentro de {dias} días son {nombre}: verbena junto a la iglesia después de la procesión.")],
     "frases_empieza": [tr("Empieza la verbena de {nombre}: orquesta, farolillos y baile en la calle.")],
     "frases_ambiente": [tr("La orquesta toca un pasodoble y las parejas salen a bailar.")]},
    {"id": "fiesta_villaseca", "nombre": tr("las fiestas de San Isidro"), "mapa": "villaseca", "lugar": "vs_iglesia", "iglesia": "san_isidro",
     "hora_desde": 19, "hora_hasta": 1, "anuncio_dias": 2, "sonido": "fiesta_verbena", "peatones": 1.5, "patrullas": 0, "carteristas": 3, "puesto": True,
     "puesto_precio": 20, "puesto_min": 30, "puesto_max": 140, "puesto_horas": 2,
     "frases_anuncio": [tr("Dentro de {dias} días son {nombre} en Villaseca: romería, concurso de tractores y verbena.")],
     "frases_empieza": [tr("Villaseca está de fiesta: {nombre}, con la orquesta en la plaza.")],
     "frases_ambiente": [tr("Un tractor engalanado pasa tocando la bocina."), tr("Los del pueblo se saludan a voces de un lado a otro de la plaza.")]},
    {"id": "fiesta_fuentefria", "nombre": tr("la romería de la Virgen de la Cumbre"), "mapa": "fuentefria", "lugar": "ff_ermita", "iglesia": "cumbre",
     "hora_desde": 11, "hora_hasta": 20, "anuncio_dias": 2, "sonido": "fiesta_verbena", "peatones": 1.4, "patrullas": 0, "carteristas": 2,
     "frases_anuncio": [tr("Dentro de {dias} días es {nombre} en Fuentefría: se sube andando a la ermita.")],
     "frases_empieza": [tr("Empieza {nombre}: la gente sube cantando hacia la ermita.")],
     "frases_ambiente": [tr("Una familia comparte su merienda con quien pasa.")]},
    {"id": "fiesta_san_lucero", "nombre": tr("las fiestas de San Lucero"), "mapa": "san_lucero", "lugar": "sl_catedral", "iglesia": "catedral",
     "hora_desde": 20, "hora_hasta": 2, "anuncio_dias": 2, "sonido": "fiesta_verbena", "peatones": 1.5, "patrullas": 1, "carteristas": 8, "puesto": True,
     "puesto_precio": 35, "puesto_min": 50, "puesto_max": 200, "puesto_horas": 3,
     "frases_anuncio": [tr("Dentro de {dias} días son {nombre}: conciertos de las peñas de estudiantes y verbena ante la catedral.")],
     "frases_empieza": [tr("San Lucero está en fiestas: {nombre}, con las tunas por las calles.")],
     "frases_ambiente": [tr("Una tuna te canta una copla al pasar, y espera la propina."), tr("Las peñas de estudiantes compiten a ver quién canta más alto.")]},
    {"id": "santa_barbara", "nombre": tr("Santa Bárbara, la fiesta de los mineros"), "mapa": "monteferro", "lugar": "mf_mirador", "estacion": "invierno", "dia": 1,
     "hora_desde": 12, "hora_hasta": 22, "anuncio_dias": 2, "sonido": "fiesta_verbena", "peatones": 1.3, "patrullas": 0, "carteristas": 2,
     "frases_anuncio": [tr("Dentro de {dias} días es {nombre} en Monteferro: los mineros no bajan al pozo y hay comida en la calle.")],
     "frases_empieza": [tr("Monteferro celebra {nombre}: suenan las sirenas de la mina y luego, música.")],
     "frases_ambiente": [tr("Los mineros brindan por los compañeros que ya no están.")]},
    {"id": "fiesta_faro", "nombre": tr("la fiesta del Faro"), "mapa": "cala_brava", "lugar": "cb_faro", "estacion": "verano", "dia": 6,
     "hora_desde": 20, "hora_hasta": 2, "anuncio_dias": 2, "sonido": "fiesta_hogueras", "peatones": 1.4, "patrullas": 0, "carteristas": 4,
     "frases_anuncio": [tr("Dentro de {dias} días es {nombre} en Cala Brava: sardinada y baile junto al faro.")],
     "frases_empieza": [tr("Cala Brava celebra {nombre}: sardinas a la brasa y baile a la luz del faro.")],
     "frases_ambiente": [tr("El faro barre la cala mientras la gente baila.")]},
]
FIESTAS = [dict(f) for f in FIESTAS_SERIE]
_TEXTOS = ("frases_anuncio", "frases_empieza", "frases_ambiente", "frases_medianoche")
_NUMEROS = {"dia": 1, "hora_desde": 20, "hora_hasta": 2, "anuncio_dias": 2, "peatones": 1.3, "patrullas": 0, "carteristas": 0,
            "puesto_precio": 30, "puesto_min": 40, "puesto_max": 150, "puesto_horas": 2}


def _num(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return serie


def _fiesta(f):
    d = {"id": str(f["id"]), "nombre": str(f.get("nombre") or f["id"]), "mapa": str(f.get("mapa") or ""), "lugar": str(f.get("lugar") or ""),
         "estacion": str(f.get("estacion") or ""), "iglesia": str(f.get("iglesia") or ""), "sonido": str(f.get("sonido") or ""),
         "sonido_medianoche": str(f.get("sonido_medianoche") or ""), "puesto": bool(f.get("puesto"))}
    for k, serie in _NUMEROS.items():
        d[k] = max(0.0, _num(f.get(k), serie))
    for k in _TEXTOS:
        v = f.get(k)
        d[k] = [str(x) for x in v if str(x).strip()] if isinstance(v, list) else []
    return d


def configurar(datos):
    lista = [f for f in (datos.get("fiestas_calendario") or []) if isinstance(f, dict) and f.get("id") and (f.get("estacion") or f.get("iglesia"))]
    FIESTAS[:] = [_fiesta(f) for f in (lista or FIESTAS_SERIE)]
    nochevieja.configurar(datos)                                 # la Nochevieja vivida en la plaza: sus números, frases y guiones (1.8.4, foro)


def _may(t):
    t = str(t)
    return t[:1].upper() + t[1:]


class Fiestas:
    """Mixin de Partida."""

    def fi_activo(self):
        return bool(self.cfg["fiestas_calendario"]) and contenido.permite(self, "fiestas")

    def fi_es_dia(self, f, dia):
        """Si la fiesta empieza ese día."""
        if f.get("iglesia"):
            ig = next((x for x in iglesias.IGLESIAS if x.get("id") == f["iglesia"]), None)
            return ig is not None and self.igl_fiesta(ig, dia)
        ests = ocio.AJ.lista("estaciones") or ["otoño"]
        if f["estacion"] not in ests:
            return False
        _, _, n = ocio.estacion(self, dia)
        ano = n * len(ests)
        objetivo = ests.index(f["estacion"]) * n + min(n, max(1, int(f["dia"]))) - 1
        return (int(dia) - 1) % ano == objetivo

    def fi_proximo(self, f, horizonte=40):
        """El primer día, desde hoy, en que empieza la fiesta (o None si no cae en los próximos días)."""
        for k in range(0, horizonte + 1):
            if self.fi_es_dia(f, self.dia + k):
                return self.dia + k
        return None

    def fi_ahora(self, solo_aqui=True):
        """Las fiestas que se están celebrando ahora (las de esta localidad, si solo_aqui)."""
        if not self.fi_activo():
            return []
        h = self.reloj / 60.0
        out = []
        for f in FIESTAS:
            if solo_aqui and f["mapa"] and f["mapa"] != self.mundo.id:
                continue
            a, b = f["hora_desde"], f["hora_hasta"]
            if b > a:                                            # la hora, lo primero: esto se mira en cada fotograma, y el calendario cuesta más
                if a <= h < b and self.fi_es_dia(f, self.dia):
                    out.append(f)
            elif (h >= a and self.fi_es_dia(f, self.dia)) or (h < b and self.fi_es_dia(f, self.dia - 1)):
                out.append(f)
        return out

    def fi_hoy_txt(self):
        """Para la T: la fiesta que se celebra hoy aquí."""
        if not self.fi_activo():
            return ""
        hoy = [f for f in FIESTAS if (not f["mapa"] or f["mapa"] == self.mundo.id) and self.fi_es_dia(f, self.dia)]
        if not hoy:
            return ""
        return tr("Hoy es {nombre}.").format(nombre=hoy[0]["nombre"])

    def fi_lugar(self, f):
        return self.lugares.get(f["lugar"]) if f.get("lugar") else None

    def fi_factor(self, que):
        f = 1.0
        for x in self.fi_ahora():
            if que == "peatones":
                f *= x["peatones"] or 1.0
        return f

    def fi_patrullas(self):
        return int(max([x["patrullas"] for x in self.fi_ahora()] or [0]))

    def fi_carteristas(self):
        return max([x["carteristas"] for x in self.fi_ahora()] or [0])

    # ------------------------------------------------------------------ los anuncios
    def fi_anuncios(self):
        """Por la mañana: las fiestas que se acercan, por la radio o por carta, y las de hoy."""
        if not self.fi_activo():
            return
        d = self.mc().setdefault("fiestas_dichas", {})
        for f in FIESTAS:
            prox = self.fi_proximo(f, int(f["anuncio_dias"]))
            if prox is None or prox == self.dia or d.get(f["id"]) == self.dia:
                continue
            d[f["id"]] = self.dia
            l = self.fi_lugar(f)
            texto = random.choice(f["frases_anuncio"]) if f["frases_anuncio"] else tr("Dentro de {dias} días es {nombre}.")
            if prox - self.dia == 1:
                texto = texto.replace("Dentro de {dias} días", "Mañana").replace("dentro de {dias} días", "mañana")
            texto = _may(texto.replace("{nombre}", f["nombre"]).replace("{dias}", str(prox - self.dia)).replace("{lugar}", l.nombre if l else ""))
            radio = self.j.veh is not None and self.app.radio.id_actual() not in ("apagada", "usuario")
            self.son("radio_cambio" if radio else "movil", cat="interfaz", vol=0.5)
            self.decir((tr("En la radio: ") if radio else tr("Te llega una carta del ayuntamiento: ")) + texto)

    # ------------------------------------------------------------------ cada fotograma
    def fi_paso(self, dt):
        ahora = self.fi_ahora() if not self.transicion and self.mundo.tipo not in ("recinto",) else []
        d = self.mc()
        h = int(self.reloj // 60)
        antes, d["fiestas_hora"] = d.get("fiestas_hora"), h
        if h == 9 and antes is not None and antes != 9 and d.get("fiestas_manana") != self.dia:      # al dar las nueve, no al empezar a jugar
            d["fiestas_manana"] = self.dia
            self.fi_anuncios()
        empezadas = d.setdefault("fiestas_empezadas", {})
        for f in ahora:
            clave = f"{f['id']}:{self.dia if self.reloj / 60.0 >= f['hora_desde'] else self.dia - 1}"
            if empezadas.get(f["id"]) != clave:
                empezadas[f["id"]] = clave
                self.son("fiesta_cohetes", cat="ambiente", vol=0.7)
                if f["frases_empieza"]:
                    self.decir(_may(random.choice(f["frases_empieza"]).replace("{nombre}", f["nombre"])))
                if hasattr(self, "pe_apuntar"):
                    self.pe_apuntar("fiesta", que=f["id"])
                if hasattr(self, "cr_apuntar"):
                    self.cr_apuntar("fiesta", nombre=f["nombre"])
        self._fi_fondo(ahora)
        for f in ahora:
            if f["frases_medianoche"] or f["sonido_medianoche"]:
                if int(self.reloj) == 0 and d.get("medianoche") != f"{f['id']}:{self.dia}":
                    d["medianoche"] = f"{f['id']}:{self.dia}"
                    if f["sonido_medianoche"]:
                        self.son(f["sonido_medianoche"], cat="ambiente", vol=0.8)
                    if f["frases_medianoche"]:
                        self.decir(random.choice(f["frases_medianoche"]))
        if ahora:
            self._fi_t = getattr(self, "_fi_t", 40.0) - dt
            if self._fi_t <= 0:
                self._fi_t = random.uniform(50, 90)
                f = ahora[0]
                l = self.fi_lugar(f)
                if f["frases_ambiente"] and (l is None or math.hypot(l.x - self.pos()[0], l.y - self.pos()[1]) < 120):
                    self.decir(random.choice(f["frases_ambiente"]))
        if self.j.mundo_cuenta.get("nochevieja") if isinstance(getattr(self.j, "mundo_cuenta", None), dict) else None:
            nochevieja.paso(self)                                # invitaste a los tuyos a la Nochevieja y no fuiste (1.8.4, foro)
        prob = max(self.fi_carteristas(), (self.cl_estacion() or {}).get("carteristas", 0))
        if prob > 0 and hasattr(self, "cl_carteristas") and self.azar_activo():
            self.cl_carteristas(dt, prob)

    def _fi_fondo(self, ahora):
        """El ambiente de la fiesta suena alrededor de su sitio."""
        canal = getattr(self, "_fi_canal", None)
        f = next((x for x in ahora if x["sonido"]), None)
        l = self.fi_lugar(f) if f else None
        clave = f["id"] if f else ""
        if canal is not None and (getattr(canal, "_fi_id", "") != clave or getattr(canal, "fin", False)):
            canal.parar()
            canal = self._fi_canal = None
        if f is not None and canal is None:
            if l is not None and l.mapa == self.mundo.id:
                canal = self.son(f["sonido"], xy=(l.x, l.y), bucle=True, ref=25, maxd=260, cat="ambiente", vol=0.8)
            else:
                canal = self.son(f["sonido"], bucle=True, cat="ambiente", vol=0.25)
            canal._fi_id = clave
            self._fi_canal = canal

    # ------------------------------------------------------------------ el puesto
    def fi_puesto_motivo(self, f):
        if not f["puesto"]:
            return tr("En esta fiesta no se montan puestos.")
        l = self.fi_lugar(f)
        if l is None or l.mapa != self.mundo.id or math.hypot(l.x - self.pos()[0], l.y - self.pos()[1]) > 60:
            return tr("Para montar un puesto tienes que estar allí, en {lugar}.").format(lugar=l.nombre if l else f["nombre"])
        if self.j.veh:
            return tr("Bájate del vehículo para montar el puesto.")
        if self.mcj().get("puesto") == f"{f['id']}:{self.dia}":
            return tr("Hoy ya has montado tu puesto en esta fiesta.")
        return ""

    def fi_montar_puesto(self, f):
        """Montas un puesto en la fiesta: pagas el sitio, pasan unas horas y vendes lo que puedas."""
        mot = self.fi_puesto_motivo(f)
        if mot:
            return mot
        if not self.pagar(int(f["puesto_precio"])):
            return ""
        self.mcj()["puesto"] = f"{f['id']}:{self.dia}"
        a, b = sorted((int(f["puesto_min"]), int(f["puesto_max"])))
        ganas = random.randint(a, b)
        if self.cl_tiempo() is not None and self.cl_tiempo().get("lluvia"):
            ganas //= 2
        self.son("pasan_horas", cat="interfaz")
        self.pasar_horas(max(0.5, f["puesto_horas"]))
        self.dar_dinero(ganas)
        self.j.stats["puestos_fiesta"] = self.j.stats.get("puestos_fiesta", 0) + 1
        return tr("Montas tu puesto en {nombre}. Pasan las horas entre la gente y vendes por {euros} euros.").format(nombre=f["nombre"], euros=ganas)
