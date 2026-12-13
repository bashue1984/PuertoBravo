"""La vida en las iglesias (versión 1.8.1): la misa, la confesión, la comunión, las fiestas y la procesión, el coro, los
bautizos y los funerales de los vecinos, las velas, los donativos, la boda por la iglesia y, para quien va por el lado
oscuro, el cepillo y una «congregación» de puerta abierta que sirve de tapadera para blanquear.

- Cada iglesia (iglesias, en iglesias.json) es un lugar que ya está en el mapa: su sacerdote con nombre y carácter, sus
  horas de misa (más los domingos), su patrón con su fiesta cada tantos días y su procesión por las calles, y su coro.
  Dentro suena la nave de piedra, con su eco.
- La misa se vive por partes, con su sonido: campanas, órgano, el canto, la entrada, las lecturas, la homilía (sermones,
  en los datos), la colecta (das lo que quieras), la paz, la comunión y la bendición. En cada momento participas o no.
- La confesión cuenta lo que de verdad has hecho en la partida (pecados: cada uno sale de una estadística). Puedes
  contarlo, callarlo o mentir; el sacerdote responde, pone una penitencia (rezar, una limosna, devolver algo o un
  voluntariado) y guarda el secreto: nunca te denuncia. Alivia el ánimo, una vez al día, y cumplir la penitencia da algo
  de prestigio.
- La boda por la iglesia usa la boda de la vida honrada (honrado.py): se fija la fecha con el sacerdote y la ceremonia
  se vive; al acabar, estáis casados como con la boda sencilla.
- La congregación (congregaciones) blanquea con el sistema de los negocios del crimen (imperio.py, imp_blanquear): su
  tope al día, su comisión y su riesgo, más el suyo propio de inspección. Solo aparece si llevas dinero negro.

Todo se apaga con la opción «La vida en las iglesias»; entonces las iglesias son lo que eran: monumentos con su campana.
En un servidor en línea no hay colecta ni donativos, ni boda, ni cepillo, ni congregación: el dinero lo arbitra él.
Los números, las frases, las iglesias, los sermones, los pecados, las penitencias y la congregación están en los datos
(iglesias.json: vida_iglesia, iglesias, sermones, pecados, penitencias y congregaciones). Las pantallas, en menus_iglesia.py.
"""
from . import contenido
from .i18n import tr
import math
import random

from .ajustes import Ajustes
import re

_CONTRAER = re.compile(r"\b([Dd]e|[Aa]) el (?=[a-záéíóúñü])")
_INICIO = re.compile(r"(^|[.!?…]\s+)([a-záéíóúñü])")
_CURA_INICIO = re.compile(r"(^|[.!?…»]\s+)\{cura\}")


def contraer(t):
    """El sacerdote se nombra con su artículo («el padre Anselmo», issue 82): «de el padre» pasa a «del padre» y «a el»
    a «al», y una frase que empieza por él, con mayúscula. Solo toca un «el» en minúscula seguido de minúscula, así que
    un nombre propio como «de El Muelle» queda como está."""
    if not t:
        return t
    t = _CONTRAER.sub(_contraccion, t)
    return _INICIO.sub(lambda m: m.group(1) + m.group(2).upper(), t)


def _contraccion(m):
    de = m.group(1).lower() == "de"
    return (m.group(1)[0] + "el ") if de else (m.group(1)[0] + "l ")


class _AjustesIglesia(Ajustes):
    def frase(self, k, rng=None, **kw):
        import random as _r
        return contraer(super().frase(k, rng or _r, **kw))


AJ = _AjustesIglesia("vida_iglesia", {
    # la misa
    "misa_antes": 15, "misa_tarde": 15, "misa_horas": 0.75, "esperar_max": 4, "abre": 8, "cierra": 21, "confesion_antes": 30,
    "seg_corto": 4, "seg_medio": 7, "seg_largo": 10,
    "misa_animo": 6, "comunion_animo": 4, "bendicion_animo": 2, "paz_animo": 1,
    # donativos y velas
    "donativo_prestigio_euros": 50, "donativo_prestigio": 0.5, "donativo_prestigio_max": 3, "vela_precio": 1, "vela_animo": 2,
    "rezar_minutos": 15, "rezar_animo": 3,
    # la confesión y la penitencia
    "confesion_animo": 12, "pequenas_animo": 4, "penitencia_dias": 7, "penitencia_prestigio": 2, "penitencia_animo": 5,
    # el cepillo
    "cepillo_inicial": 60, "cepillo_dia": 20, "cepillo_max": 300, "cepillo_puntos": 3, "cepillo_prestigio": 5, "cepillo_visto_pct": 35,
    "cepillo_visto_misa_pct": 90, "cepillo_fama": 5,
    # bautizos y funerales
    "bautizo_pct": 20, "funeral_pct": 12, "bautizo_hora": 13, "funeral_hora": 17, "evento_horas": 2, "bautizo_animo": 4,
    "funeral_prestigio": 1, "ceremonia_horas": 1,
    # fiestas, procesión y coro
    "procesion_minutos": 60, "procesion_oir": 160, "procesion_animo": 6, "procesion_prestigio": 1, "campanas_oir": 150,
    "coro_animo": 6, "coro_prestigio": 0.5, "coro_horas": 1.5,
    # la boda por la iglesia
    "boda_precio": 600, "boda_horas": 4, "boda_dias_max": 14, "boda_hora": 12, "boda_tarde": 2, "boda_prestigio": 3, "boda_falta_afinidad": 15,
}, {
    "frases_entrar": [tr("Empujas la puerta pesada de {iglesia}. Dentro, la piedra fresca, el olor a cera y los pasos que resuenan en la nave.")],
    "frases_cerrada": [tr("{iglesia} está cerrada a estas horas. Abre a las {abre}.")],
    "horas_misa": [tr("Misas: {laborables}. Los domingos, {domingos}.")],
    # la misa
    "frases_misa_campanas": [tr("Las campanas llaman a misa. La gente va entrando y ocupa los bancos.")],
    "frases_misa_entrada": [tr("Suena el órgano y todos se ponen en pie: {cura} entra por el pasillo central y sube al altar.")],
    "frases_misa_canto": [tr("La asamblea canta el canto de entrada. Unas voces van por delante y otras por detrás, y la nave lo junta todo.")],
    "colecta_cantidades": ["1", "2", "5", "10", "20", "50"],
    "frases_misa_saludo": [tr("{cura} abre los brazos: «El Señor esté con vosotros»."), tr("{cura} saluda a la asamblea: «La paz esté con vosotros»."
                            )],
    "frases_misa_respuesta": [tr("«Y con tu espíritu», responde la asamblea a una sola voz.")],
    "frases_misa_perdon": [tr("Un momento de silencio para reconocer lo que cada uno lleva dentro. Se oye toser a alguien al fondo.")],
    "frases_misa_lectura": [tr("Una vecina sube al ambón y lee la primera lectura: la del profeta que anuncia que los que lloran serán consolados."),
                            tr("Un hombre mayor lee la primera lectura: la del pueblo que cruza el desierto y no pierde la esperanza."),
                            tr("Una chica joven lee la carta del apóstol: el amor es paciente, es amable, no lleva cuentas del mal.")],
    "frases_misa_fin_lectura": [tr("«Palabra de Dios». Y la asamblea responde: «Te alabamos, Señor».")],
    "frases_misa_salmo": [tr("El coro canta el salmo y la gente repite el estribillo, bajito al principio y luego con más fuerza.")],
    "frases_misa_evangelio": [tr("Todos se ponen en pie para el evangelio. {cura} lee la parábola del sembrador, que echa la semilla en toda clase de tierra."),
                              tr("Todos se ponen en pie para el evangelio. {cura} lee la del hijo que se fue y el padre que lo esperaba cada tarde."),
                              tr("Todos se ponen en pie para el evangelio. {cura} lee la de los pescadores que no habían pescado nada en toda la noche.")],
    "frases_misa_homilia": [tr("Te sientas. {cura} deja el libro, mira a la gente y empieza la homilía.")],
    "frases_misa_credo": [tr("La asamblea se pone en pie y reza el credo, cada uno a su ritmo, como un murmullo que llena la nave.")],
    "frases_misa_colecta": [tr("Mientras el coro canta, dos voluntarios pasan por los bancos con la cesta de la colecta.")],
    "frases_misa_colecta_das": [tr("Dejas {euros} en la cesta. El voluntario te da las gracias con la cabeza.")],
    "frases_misa_colecta_nada": [tr("La cesta pasa de largo. Nadie mira lo que echa cada uno.")],
    "frases_misa_consagracion": [tr("Silencio. Suena una campanilla y la gente se arrodilla. Solo se oye la voz de {cura} y alguna rodilla que cruje.")],
    "frases_misa_padrenuestro": [tr("Todos rezan el padrenuestro juntos. Alguien te coge la mano sin decir nada.")],
    "frases_misa_paz": [tr("«Daos fraternalmente la paz». La gente se vuelve hacia los de al lado.")],
    "frases_misa_paz_das": [tr("Le das la mano a la señora de al lado: «La paz». Te sonríe: «La paz, hij[o|a]»."),
                            tr("Te vuelves hacia el banco de atrás y le das la mano a un hombre con las manos de pescador: «La paz»."
                               )],
    "frases_misa_comunion_aviso": [tr("Antes de la comunión, {cura} recuerda: «Quien vaya a comulgar, que lo haga habiéndose confesado si lleva algo grave en la conciencia. Quien no, puede acercarse con los brazos cruzados y recibir la bendición»."
                                      )],
    "frases_misa_comunion": [tr("Haces la fila con los demás. {cura} te da la comunión: «El Cuerpo de Cristo». «Amén». Vuelves al banco en silencio.")],
    "frases_misa_bendicion_sola": [tr("Haces la fila con los brazos cruzados sobre el pecho. {cura} te pone la mano en la cabeza y te bendice. Vuelves al banco.")],
    "frases_misa_comunion_no": [tr("Te quedas en el banco mientras los demás comulgan. Nadie te mira por eso.")],
    "frases_misa_bendicion": [tr("{cura} bendice a todos: «Podéis ir en paz». «Demos gracias a Dios», responde la asamblea.")],
    "frases_misa_salida": [tr("Suena el órgano otra vez y la gente sale despacio, charlando en la puerta. Las campanas despiden la misa.")],
    "frases_misa_sales_antes": [tr("Te levantas sin hacer ruido y sales antes de que acabe la misa.")],
    "frases_misa_fiesta": [tr("Hoy es la misa mayor de las fiestas de {patron}: la iglesia está llena, hay flores en el altar y el coro al completo.")],
    "frases_misa_coro": [tr("Cantas con el coro desde el lateral. Tu voz se pierde entre las demás, y eso es lo bonito.")],
    # la confesión
    "frases_confesion_inicio": [tr("Te arrodillas en el confesionario de madera. Al otro lado de la rejilla, la voz de {cura}: «Ave María Purísima»."
                                   )],
    "frases_confesion_misa": [tr("{cura}: «Ahora no puedo, que va a empezar la misa. Quédate a oírla y, al terminar, te confieso con calma»."),
                              tr("{cura} se asoma desde la sacristía, ya revestido: «Después de misa, ¿vale? Ahora no me da tiempo a escucharte como mereces»."),],
    "frases_confesion_respuesta": [tr("«Sin pecado concebida», respondes en voz baja.")],
    "frases_confesion_pregunta": [tr("«Dime, ¿qué te pesa?»"), tr("«Cuéntame lo que quieras. Aquí no hay prisa»."
                                                            )],
    "frases_confesion_nada": [tr("«¿Nada que te pese? Bueno. A veces también hay que venir a dar las gracias»."
                                 )],
    "frases_confesion_pequenas": [tr("Le cuentas las pequeñas cosas de cada día: una mala contestación, una mentira piadosa, la paciencia que se acaba. «Eso nos pasa a todos. Lo importante es darse cuenta»."
                                     )],
    "frases_confesion_mientes": [tr("Dices que no has hecho nada malo. Al otro lado, un silencio largo. «Si algún día quieres hablar de verdad, aquí estaré»."
                                    )],
    "frases_confesion_calla": [tr("«Lo que no estés list[o|a] para contar, ya lo contarás. Nadie te obliga»."
                                  )],
    "frases_confesion_absolucion": [tr("{cura} reza en voz baja y traza una cruz: «Yo te absuelvo de tus pecados. Vete en paz».")],
    "frases_confesion_secreto": [tr("«Lo que se dice aquí no sale de aquí. Ni a la policía, ni a nadie. Eso ya lo sabes»."
                                    )],
    "frases_penitencia_cumplida": [tr("Has cumplido la penitencia que te puso {cura}. Te sientes en paz contigo mism[o|a].")],
    # velas, rezar y donativos
    "frases_vela": [tr("Echas la moneda, enciendes una vela ante el altar de {patron} y te quedas un momento mirando la llama.")],
    "frases_rezar": [tr("Te sientas en un banco del fondo y rezas en silencio. Se oye un murmullo de rezos, los pasos de alguien y nada más. Al rato, sales más tranquil[o|a].")],
    "frases_donativo": [tr("Echas {euros} en el cepillo. Las monedas caen en la caja de madera.")],
    # el cepillo
    "frases_cepillo_robas": [tr("Fuerzas la cerradura del cepillo con la navaja. Dentro hay {euros} euros en monedas y billetes pequeños.")],
    "frases_cepillo_visto": [tr("Una señora que rezaba en primera fila se vuelve y te ve: «¡Al ladrón! ¡Están robando el cepillo!»")],
    "frases_cepillo_vacio": [tr("El cepillo está casi vacío: alguien lo vació hace poco.")],
    # bautizos y funerales
    "frases_bautizo_anuncio": [tr("Hoy, a las {hora}, el bautizo de {nombre}, de la familia {apellido}.")],
    "frases_bautizo": [tr("La familia {apellido} se reúne junto a la pila. Los abuelos, con su mejor traje; un primo pequeño que no para quieto."),
                       tr("{cura} derrama el agua sobre la cabeza de {nombre}: «Yo te bautizo en el nombre del Padre, y del Hijo, y del Espíritu Santo». {nombre} llora con todas sus fuerzas y todos se ríen."),
                       tr("A la salida, los padrinos tiran caramelos y monedas a los niños del barrio, que se pelean por ellos.")],
    "frases_funeral_anuncio": [tr("Hoy, a las {hora}, el funeral de {nombre} {apellido}, de toda la vida del barrio.")],
    "frases_funeral": [tr("La iglesia está llena de gente vestida de oscuro. Las campanas tocan a muerto, despacio."),
                       tr("{cura} habla de {nombre}: de lo que trabajó, de la gente que quiso y de las tardes en la plaza. Alguien llora bajito en la primera fila."),
                       tr("A la salida, la familia recibe el pésame en la puerta.")],
    # fiestas, procesión y coro
    "frases_fiesta_anuncio": [tr("Hoy son las fiestas de {patron} en {lugar}: misa mayor a las {misa} y procesión a las {procesion}.")],
    "frases_procesion_empieza": [tr("Empieza la procesión de {patron}: la banda arranca y la imagen sale a hombros por la puerta de {iglesia}.")],
    "frases_procesion": [tr("Caminas detrás de la imagen, entre la gente, con la banda delante. Los balcones están adornados con colchas."),
                         tr("En la esquina, los costaleros paran a descansar. Una mujer canta desde un balcón y la calle entera se calla para oírla."),
                         tr("La banda vuelve a arrancar y la imagen sigue su camino, despacio, entre aplausos.")],
    "frases_procesion_fin": [tr("La imagen vuelve a entrar en {iglesia} entre vivas y aplausos. Los cohetes estallan en el cielo.")],
    "frases_procesion_calle": [tr("Se oye la banda de la procesión de {patron} por las calles.")],
    "frases_coro_apuntarte": [tr("La directora del coro te prueba la voz con un par de escalas y te apunta: «Ensayamos los {dia} a las {hora}. No faltes»."
                                 )],
    "frases_coro_ensayo": [tr("Ensayo del coro. La directora reparte las partituras y da el tono con el órgano."),
                           tr("Cantáis el himno de {patron} tres veces seguidas. La tercera, por fin, os sale a todos a la vez."),
                           tr("La directora os felicita y os manda a casa: «El domingo, así»."
                              )],
    # la boda
    "frases_boda_fecha": [tr("{cura} apunta la fecha en el libro de la parroquia: el {dia}, a las {hora}, aquí, en {iglesia}. «Os espero un rato antes»."
                             )],
    "frases_boda_campanas": [tr("Las campanas repican a boda. Los invitados esperan en la puerta, con sus mejores galas.")],
    "frases_boda_entrada": [tr("Suena la marcha nupcial en el órgano. {pareja} entra por el pasillo central del brazo de su padrino y se pone a tu lado.")],
    "frases_boda_lectura": [tr("Una amiga de {pareja} lee la carta del apóstol: «El amor es paciente, es servicial; el amor no tiene envidia»."
                               )],
    "frases_boda_homilia": [tr("{cura} os habla a los dos: que el matrimonio es como una barca, que se rema a la vez o no avanza."),
                            tr("{cura} os habla a los dos: que el amor no se tiene, se hace, cada día, en las cosas pequeñas.")],
    "frases_boda_votos": [tr("{cura} os pide que os deis el consentimiento. Te toca a ti.")],
    "votos": [tr("Yo te quiero a ti como espos[a|o], y me entrego a ti, y prometo serte fiel en la prosperidad y en la adversidad, en la salud y en la enfermedad, todos los días de mi vida."),
              tr("Te elijo a ti, hoy y cada mañana. Prometo cuidarte, escucharte y no soltarte la mano ni cuando venga mala mar."),
              tr("No sé decir cosas bonitas, ya lo sabes. Pero prometo estar. Siempre.")],
    "frases_boda_votos_pareja": [tr("{pareja} te mira a los ojos y dice los suyos, con la voz temblando. En la segunda fila alguien se suena la nariz.")],
    "frases_boda_anillos": [tr("El padrino os acerca los anillos. Le pones el suyo a {pareja} y {pareja} te pone el tuyo.")],
    "frases_boda_declara": [tr("{cura} sonríe: «Lo que Dios ha unido, que no lo separe el hombre. Podéis besaros»."
                               )],
    "frases_boda_beso": [tr("Os besáis y la iglesia entera aplaude.")],
    "frases_boda_abrazo": [tr("Os abrazáis fuerte, y la iglesia entera aplaude.")],
    "frases_boda_arroz": [tr("A la salida os espera una lluvia de arroz y pétalos, las campanas repicando y los gritos de «¡vivan los novios!».")],
    "frases_boda_hecha": [tr("Os habéis casado en {iglesia}. {pareja} no suelta tu mano.")],
    "frases_boda_falta": [tr("Faltasteis a vuestra boda en {iglesia}. {pareja} no está contenta. Habla otra vez con {cura} para fijar otra fecha.")],
    # el sacerdote, cuando no dice lo suyo
    "charla_saludo": [tr("{cura}: «Bienvenid[o|a] a esta casa, que es de todos»."
                         )],
    "charla_fe": [tr("{cura}: «La fe no es tener todas las respuestas. Es seguir caminando aunque no las tengas»."
                     )],
    "charla_consejo": [tr("{cura}: «Lo que no puedas arreglar hoy, déjalo dormir. Mañana se ve distinto»."
                          )],
    "charla_vida": [tr("{cura}: «Aquí vienen a verme pescadores, camareros, policías y algún que otro sinvergüenza. A todos les abro la puerta»."
                       )],
    "charla_boda": [tr("{cura}: «¿Os queréis casar? Qué alegría. Fijamos el día cuando queráis»."
                       )],
}, cero=("misa_antes", "misa_tarde", "misa_animo", "comunion_animo", "bendicion_animo", "paz_animo", "donativo_prestigio", "donativo_prestigio_max", "vela_precio",
         "vela_animo", "rezar_animo", "confesion_animo", "pequenas_animo", "penitencia_prestigio", "penitencia_animo", "cepillo_inicial", "cepillo_dia", "cepillo_prestigio",
         "cepillo_visto_pct", "cepillo_visto_misa_pct", "cepillo_fama", "bautizo_pct", "funeral_pct", "bautizo_animo", "funeral_prestigio", "procesion_animo",
         "procesion_prestigio", "coro_animo", "coro_prestigio", "boda_precio", "boda_prestigio", "boda_falta_afinidad", "abre", "bautizo_hora", "funeral_hora", "boda_hora"))

IGLESIAS = []           # las iglesias de los datos: el lugar, el sacerdote, las misas, el patrón y el coro
SERMONES = []
PECADOS = []
PENITENCIAS = []
CONGREGACIONES = []
_POR_LUGAR = {}
_CONG_POR_LUGAR = {}
DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
TIPOS_PENITENCIA = ("rezar", "limosna", "devolver", "voluntariado")
CHARLAS = ("saludo", "iglesia", "fe", "consejo", "vida", "boda")
_AZAR = random.Random()         # lo que suena por la calle, aparte: no mueve el azar del resto del juego


def _num(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return serie


def _textos(v):
    return [str(x) for x in v if str(x).strip()] if isinstance(v, list) else []


def minutos(t):
    """«19:30» o «19» o 19.5, en minutos del día. None si no se entiende."""
    try:
        if isinstance(t, (int, float)):
            return int(round(float(t) * 60)) % 1440
        s = str(t).strip().replace(".", ":").replace("h", "")
        if ":" in s:
            h, m = s.split(":", 1)
            return (int(h) * 60 + int(m or 0)) % 1440
        return int(s) * 60 % 1440
    except (TypeError, ValueError):
        return None


def _horas(v):
    return sorted({m for m in (minutos(x) for x in (v if isinstance(v, list) else [])) if m is not None})


def configurar(datos):
    IGLESIAS.clear()
    _POR_LUGAR.clear()
    for d in datos.get("iglesias") or []:
        if not isinstance(d, dict) or not d.get("id") or not d.get("lugar"):
            continue
        ig = {"id": str(d["id"]), "lugar": str(d["lugar"]),
              "cura": str(d.get("cura") or tr("el párroco")), "cura_genero": "m" if d.get("cura_genero") == "m" else "h",
              "cura_caracter": str(d.get("cura_caracter") or ""), "cura_desc": str(d.get("cura_desc") or ""),
              "abre": int(_num(d.get("abre"), AJ("abre"))) % 24, "cierra": max(1, min(24, int(_num(d.get("cierra"), AJ("cierra"))))),
              "misas": _horas(d.get("misas")), "misas_sabado": _horas(d.get("misas_sabado")), "misas_domingo": _horas(d.get("misas_domingo")),
              "solo_domingos": bool(d.get("solo_domingos")),
              "patron": str(d.get("patron") or ""), "fiesta_cada": max(0, int(_num(d.get("fiesta_cada"), 0))), "fiesta_dia": max(0, int(_num(d.get("fiesta_dia"), 0))),
              "fiesta_misa": minutos(d.get("fiesta_misa") or 12) or 720, "procesion": minutos(d.get("procesion") or 19) or 1140,
              "coro_dia": str(d.get("coro_dia") or "") if str(d.get("coro_dia") or "") in DIAS else "", "coro_hora": minutos(d.get("coro_hora") or 20) or 1200,
              "bodas": not d.get("sin_bodas"), "boda_precio": max(0, int(_num(d.get("boda_precio"), AJ("boda_precio")))),
              "charla": {k: _textos(d.get("charla_" + k)) for k in CHARLAS}}
        IGLESIAS.append(ig)
        _POR_LUGAR[ig["lugar"]] = ig
    SERMONES.clear()
    for s in datos.get("sermones") or []:
        if isinstance(s, dict) and s.get("id") and _textos(s.get("partes")):
            SERMONES.append({"id": str(s["id"]), "titulo": str(s.get("titulo") or s["id"]), "partes": _textos(s.get("partes")),
                             "iglesias": _textos(s.get("iglesias")), "evangelio": str(s.get("evangelio") or "").strip()})
    PECADOS.clear()
    for s in datos.get("pecados") or []:
        if isinstance(s, dict) and s.get("id") and s.get("stat") and s.get("confiesas"):
            PECADOS.append({"id": str(s["id"]), "stat": str(s["stat"]), "minimo": max(1, int(_num(s.get("minimo"), 1))),
                            "gravedad": max(1, min(3, int(_num(s.get("gravedad"), 1)))), "confiesas": str(s["confiesas"]),
                            "respuestas": _textos(s.get("respuestas")), "devolver": bool(s.get("devolver"))})
    PENITENCIAS.clear()
    for s in datos.get("penitencias") or []:
        if isinstance(s, dict) and s.get("id") and s.get("texto"):
            PENITENCIAS.append({"id": str(s["id"]), "tipo": s.get("tipo") if s.get("tipo") in TIPOS_PENITENCIA else "rezar", "texto": str(s["texto"]),
                                "gravedad": max(1, min(3, int(_num(s.get("gravedad"), 1)))), "euros": max(0, int(_num(s.get("euros"), 0)))})
    CONGREGACIONES.clear()
    _CONG_POR_LUGAR.clear()
    for s in datos.get("congregaciones") or []:
        if not isinstance(s, dict) or not s.get("id") or not s.get("lugar"):
            continue
        c = {"id": str(s["id"]), "lugar": str(s["lugar"]), "nombre": str(s.get("nombre") or s["id"]), "fundador": str(s.get("fundador") or ""),
             "desc": str(s.get("desc") or ""), "blanqueo_max": max(1, _num(s.get("blanqueo_max"), 4000)), "blanqueo_comision": max(0.0, _num(s.get("blanqueo_comision"), 14)),
             "blanqueo_riesgo": max(0.0, _num(s.get("blanqueo_riesgo"), 5)), "inspeccion_pct": max(0.0, _num(s.get("inspeccion_pct"), 6)),
             "multa": max(0, int(_num(s.get("multa"), 3000))), "cierre_dias": max(0, int(_num(s.get("cierre_dias"), 5))),
             "prestigio_pillado": max(0.0, _num(s.get("prestigio_pillado"), 5)),
             "frases": {k: _textos(s.get("frases_" + k)) for k in ("puerta", "presenta", "donativo", "inspeccion", "cerrada")}}
        CONGREGACIONES.append(c)
        _CONG_POR_LUGAR[c["lugar"]] = c


class AjusteCongregacion:
    """Lo que pide imp_blanquear (imperio.py) para el tope, la comisión y el riesgo: lo de la congregación."""

    def __init__(self, c):
        self.c = c

    def __call__(self, k):
        return float(self.c[k])

    def entero(self, k):
        return int(round(self.c[k]))


def activo(p):
    return bool(p.cfg["vida_iglesias"])


def templo(lugar):
    """La iglesia de los datos que está en ese lugar, o None."""
    return _POR_LUGAR.get(getattr(lugar, "id", lugar))


def congregacion(lugar):
    return _CONG_POR_LUGAR.get(getattr(lugar, "id", lugar))


def es_templo(p, l):
    return l is not None and activo(p) and templo(l) is not None


def es_suyo(p, l):
    """¿Abre este lugar su menú de iglesia o de congregación?"""
    return l is not None and activo(p) and (templo(l) is not None or congregacion(l) is not None)


def hueco(texto, **kw):
    """Rellena los huecos. El sacerdote, con su artículo, contraído («del padre») y con mayúscula si empieza la frase;
    el resto del texto, tal cual (se usa también para trozos de frase y opciones de las escenas)."""
    from .ajustes import quien_es
    if "cura" in kw and "{cura}" in texto:
        cura = str(kw["cura"])
        texto = _CURA_INICIO.sub(lambda m: m.group(1) + cura[:1].upper() + cura[1:], texto)
        texto = _CONTRAER.sub(_contraccion, texto.replace("{cura}", cura))
    for k, v in kw.items():
        texto = texto.replace("{" + k + "}", str(v))
    return quien_es(texto)


def euros_txt(n):
    """Una cantidad dicha: «1 euro», «5 euros»."""
    return tr("1 euro") if int(n) == 1 else tr("{n} euros").format(n=int(n))


def hora_dicha(m):
    """Una hora del día, dicha: «7 de la tarde», «12 y media del mediodía»."""
    from .partida import _pl
    m = int(m) % 1440
    h, mi = m // 60, m % 60
    if _pl():
        return f"{h}:{mi:02d}"
    franja = tr("de la madrugada") if h < 6 else tr("de la mañana") if h < 13 else tr("de la tarde") if h < 21 else tr("de la noche")
    h12 = h % 12 or 12
    return tr("{h} y {m:02d} {franja}").format(h=h12, m=mi, franja=franja) if mi else tr("{h} {franja}").format(h=h12, franja=franja)


def nombre_iglesia(p, ig):
    l = p.lug(ig["lugar"])
    return l.nombre if l is not None else ig["id"]


class Iglesias:
    """Mixin de Partida."""

    def iglesias_iniciar(self):
        self._procesion = None              # {"iglesia", "canal", "gente"} mientras suena una procesión por las calles
        self._campanas_dadas = set()        # (iglesia, día, minuto) de las misas que ya han llamado

    def es_iglesia_activa(self, l):
        """¿Este lugar abre su menú de iglesia o de congregación? Para el aviso de «Pulsa Intro para entrar»."""
        return es_suyo(self, l)

    def igl(self):
        d = self.j.iglesia
        if not isinstance(d, dict):
            d = self.j.iglesia = {}
        d.setdefault("base", {})            # lo que valía cada estadística en tu última confesión: lo de después, aún por confesar
        d.setdefault("hoy", {})             # {"misa": día, "confesion": día, ...}: lo que alivia el ánimo, una vez al día
        d.setdefault("coro", [])            # las iglesias en cuyo coro cantas
        d.setdefault("cepillo", {})         # {iglesia: euros que hay en su cepillo}
        d.setdefault("donado_hoy", [-1, 0.0])
        d.setdefault("cerradas", {})        # {congregación: día hasta el que está cerrada}
        return d

    def igl_motivo(self):
        """Lo que no se puede en un servidor en línea: cadena vacía si se puede."""
        if self.en_servidor:
            return tr("no se puede en un servidor, donde el dinero lo arbitra él")
        return ""

    def igl_una_vez(self, que):
        """True la primera vez de hoy que pasa algo (para que el ánimo no se pueda inflar repitiendo)."""
        hoy = self.igl()["hoy"]
        if hoy.get(que) == self.dia:
            return False
        hoy[que] = self.dia
        return True

    # ------------------------------------------------------------------ el horario
    def igl_misas_de(self, ig, dia=None):
        from .encuentros import dia_semana
        ds = dia_semana(self, dia)
        if ds == 6:
            horas = list(ig["misas_domingo"] or ig["misas"])
        elif ig["solo_domingos"]:
            horas = []
        elif ds == 5:
            horas = list(ig["misas_sabado"] or ig["misas"])
        else:
            horas = list(ig["misas"])
        if self.igl_fiesta(ig, dia) and ig["fiesta_misa"] not in horas:
            horas.append(ig["fiesta_misa"])
        return sorted(horas)

    def igl_abierta(self, ig):
        if self.en_servidor:
            return True
        h = self.reloj / 60.0
        if ig["solo_domingos"]:
            from .encuentros import dia_semana
            if dia_semana(self) != 6 and not self.igl_fiesta(ig):
                return False
        return ig["abre"] <= h < ig["cierra"]

    def igl_misa_ahora(self, ig):
        """El minuto en que empieza la misa a la que aún llegas, o None. En un servidor, la misa empieza cuando llegas."""
        if self.en_servidor:
            return int(self.reloj)
        for m in self.igl_misas_de(ig):
            if m - AJ("misa_antes") <= self.reloj <= m + AJ("misa_tarde"):
                return m
        return None

    def igl_confesion_espera(self, ig):
        """¿La misa está a punto de empezar o ha empezado? Entonces, con la opción de serie, el sacerdote no confiesa ahora
        (issue 82: te confesabas y al salir ya no llegabas a la misa)."""
        if self.en_servidor or self.cfg["confesion_misa"] == "libre":
            return False
        if self.igl_misa_ahora(ig) is not None:
            return True
        prox = self.igl_proxima_misa(ig)
        return bool(prox and prox[0] == self.dia and 0 <= prox[1] - self.reloj <= AJ("confesion_antes"))

    def igl_proxima_misa(self, ig):
        """(día, minuto) de la próxima misa, o None si no hay en una semana."""
        for k in range(0, 8):
            for m in self.igl_misas_de(ig, self.dia + k):
                if k > 0 or m > self.reloj:
                    return self.dia + k, m
        return None

    def igl_cuando(self, dia, m):
        cuando = tr("hoy") if dia == self.dia else tr("mañana") if dia == self.dia + 1 else tr("el {dia}").format(dia=self.fecha_txt(dia))
        return tr("{cuando} a las {hora}").format(cuando=cuando, hora=hora_dicha(m))

    def igl_horario_txt(self, ig):
        lab = ", ".join(hora_dicha(m) for m in ig["misas"]) or tr("no hay")
        dom = ", ".join(hora_dicha(m) for m in (ig["misas_domingo"] or ig["misas"])) or tr("no hay")
        if ig["solo_domingos"]:
            return tr("Solo abre los domingos y en sus fiestas. Misa a las {domingos}.").format(domingos=dom)
        return AJ.frase("horas_misa", laborables=lab, domingos=dom)

    # ------------------------------------------------------------------ las fiestas, los bautizos y los funerales
    def igl_fiesta(self, ig, dia=None):
        dia = self.dia if dia is None else dia
        return bool(ig["patron"]) and ig["fiesta_cada"] > 0 and dia % ig["fiesta_cada"] == ig["fiesta_dia"] % ig["fiesta_cada"]

    def igl_proxima_fiesta(self, ig):
        if not ig["patron"] or ig["fiesta_cada"] <= 0:
            return None
        for k in range(0, ig["fiesta_cada"] + 1):
            if self.igl_fiesta(ig, self.dia + k):
                return self.dia + k
        return None

    def igl_procesion_ahora(self, ig):
        return self.igl_fiesta(ig) and ig["procesion"] <= self.reloj < ig["procesion"] + AJ("procesion_minutos")

    def igl_eventos(self, ig, dia=None):
        """Los bautizos y funerales de los vecinos ese día: [{"tipo", "hora", "nombre", "apellido", "genero"}]. Se sortean con la
        semilla de la partida, así que son los mismos cada vez que miras; en las fiestas no hay."""
        from . import gente as G
        dia = self.dia if dia is None else dia
        if self.igl_fiesta(ig, dia) or (ig["solo_domingos"]):
            return []
        rng = random.Random(f"igl:{self.j.semilla}:{dia}:{ig['id']}")
        out = []
        for tipo, pct, hora in (("bautizo", AJ("bautizo_pct"), AJ("bautizo_hora")), ("funeral", AJ("funeral_pct"), AJ("funeral_hora"))):
            if rng.random() * 100 < pct:
                g = rng.choice("hm")
                out.append({"tipo": tipo, "hora": int(hora * 60), "nombre": rng.choice(G.nombres(g)), "apellido": rng.choice(G.lista("apellidos")), "genero": g,
                            "id": f"{tipo}:{dia}:{ig['id']}"})
        return out

    def igl_evento_ahora(self, ig):
        for e in self.igl_eventos(ig):
            if e["hora"] - AJ("misa_antes") <= self.reloj <= e["hora"] + AJ("evento_horas") * 60 and e["id"] not in self.igl().get("asistidos", []):
                return e
        return None

    # ------------------------------------------------------------------ el coro
    def igl_en_coro(self, ig):
        return ig["id"] in self.igl()["coro"]

    def igl_ensayo_ahora(self, ig):
        from .encuentros import dia_semana
        return (bool(ig["coro_dia"]) and DIAS[dia_semana(self)] == ig["coro_dia"] and ig["coro_hora"] - 30 <= self.reloj <= ig["coro_hora"] + 60)

    # ------------------------------------------------------------------ los pecados y la confesión
    def igl_pecados(self):
        """Lo que has hecho desde tu última confesión: [(pecado, veces)], de lo más grave a lo más leve."""
        s, base = self.j.stats, self.igl()["base"]
        out = []
        for pe in PECADOS:
            try:
                n = int(_num(s.get(pe["stat"]), 0) - _num(base.get(pe["stat"]), 0))
            except (TypeError, ValueError):
                continue
            if n >= pe["minimo"]:
                out.append((pe, n))
        return sorted(out, key=lambda x: -x[0]["gravedad"])

    def igl_en_gracia(self):
        """¿Se puede comulgar con la conciencia tranquila? Sin nada grave pendiente de confesar."""
        return not any(pe["gravedad"] >= 2 for pe, _ in self.igl_pecados())

    def igl_confesar(self, pecados):
        """Los pecados que cuentas quedan confesados: su estadística de ahora pasa a ser la base."""
        base = self.igl()["base"]
        for pe, _ in pecados:
            base[pe["stat"]] = _num(self.j.stats.get(pe["stat"]), 0)

    def igl_penitencia_para(self, pecados):
        """La penitencia que pone el sacerdote según lo más grave que has contado; si hay algo que devolver, devolver."""
        if not pecados or not PENITENCIAS:
            return None
        grave = max(pe["gravedad"] for pe, _ in pecados)
        devolver = any(pe["devolver"] for pe, _ in pecados)
        opciones = [x for x in PENITENCIAS if x["gravedad"] == grave and (x["tipo"] == "devolver") == devolver] or \
                   [x for x in PENITENCIAS if x["gravedad"] == grave] or [x for x in PENITENCIAS if x["gravedad"] <= grave] or PENITENCIAS
        pen = random.choice(opciones)
        return {"id": pen["id"], "tipo": pen["tipo"], "texto": pen["texto"], "euros": pen["euros"], "dia": self.dia,
                "voluntariado": int(_num(self.j.stats.get("voluntariado"), 0)), "cura": ""}

    def igl_penitencia(self):
        pen = self.igl().get("penitencia")
        if not isinstance(pen, dict):
            return None
        if self.dia - int(pen.get("dia", self.dia)) > AJ("penitencia_dias"):
            self.igl().pop("penitencia", None)                   # se pasa sola: no hay castigo por no cumplirla
            return None
        return pen

    def igl_penitencia_txt(self, pen):
        return hueco(pen["texto"], euros=pen.get("euros", 0))

    def igl_cumplir(self, tipo, euros=0):
        """Cuenta para la penitencia lo que acabas de hacer: rezar, una limosna o devolver dinero, o un voluntariado."""
        pen = self.igl_penitencia()
        if not pen:
            return False
        hecho = False
        if pen["tipo"] == "rezar" and tipo == "rezar":
            hecho = True
        elif pen["tipo"] in ("limosna", "devolver") and tipo == "dinero":
            pen["pagado"] = int(pen.get("pagado", 0)) + int(euros)
            hecho = pen["pagado"] >= int(pen.get("euros", 0))
        elif pen["tipo"] == "voluntariado" and int(_num(self.j.stats.get("voluntariado"), 0)) > int(pen.get("voluntariado", 0)):
            hecho = True
        if not hecho:
            return False
        self.igl().pop("penitencia", None)
        self.j.stats["penitencias"] = self.j.stats.get("penitencias", 0) + 1
        self.son("prestigio", cat="interfaz", vol=0.6)
        self.decir(AJ.frase("frases_penitencia_cumplida", cura=pen.get("cura") or tr("el sacerdote")))
        self.cambiar_animo(AJ("penitencia_animo"))
        self.cambiar_ciudadania(AJ("penitencia_prestigio"))
        return True

    # ------------------------------------------------------------------ el dinero: colecta, donativos y velas
    def igl_dar(self, euros, ig=None, sonido=True):
        """Das dinero a la iglesia (la colecta o el cepillo). Va a su cepillo, cuenta para la penitencia y, poco a poco, para tu
        prestigio, con un tope al día. Devuelve si se ha podido."""
        euros = int(euros)
        if euros <= 0 or self.igl_motivo():
            return False
        if not self.pagar_sin_fiar(euros):
            return False
        d = self.igl()
        if sonido:
            self.son("cepillo_monedas", cat="interfaz", vol=0.8)
        if ig is not None:
            d["cepillo"][ig["id"]] = self.igl_cepillo(ig) + euros
        self.j.stats["donado"] = self.j.stats.get("donado", 0) + euros
        hoy = d["donado_hoy"] if d["donado_hoy"][0] == self.dia else [self.dia, 0.0]
        sube = min(AJ("donativo_prestigio_max") - hoy[1], euros / max(1.0, AJ("donativo_prestigio_euros")) * AJ("donativo_prestigio"))
        if sube > 0:
            hoy[1] += sube
            self.cambiar_ciudadania(sube)
        d["donado_hoy"] = hoy
        self.igl_cumplir("dinero", euros)
        return True

    def igl_cepillo(self, ig):
        return float(self.igl()["cepillo"].get(ig["id"], AJ("cepillo_inicial")))

    # ------------------------------------------------------------------ la boda por la iglesia
    def igl_boda(self):
        b = self.igl().get("boda")
        return b if isinstance(b, dict) else None

    def igl_boda_ahora(self, ig):
        b = self.igl_boda()
        return bool(b) and b.get("iglesia") == ig["id"] and b.get("dia") == self.dia and b["hora"] - 60 <= self.reloj <= b["hora"] + AJ("boda_tarde") * 60

    # ------------------------------------------------------------------ cada día y cada momento
    def dia_iglesias(self):
        """Cada medianoche: los cepillos se llenan un poco y la boda a la que no fuiste se queda sin fecha."""
        if self.en_servidor:
            return
        d = self.igl()
        for ig in IGLESIAS:
            d["cepillo"][ig["id"]] = min(AJ("cepillo_max"), self.igl_cepillo(ig) + AJ("cepillo_dia"))
        b = self.igl_boda()
        if b and int(b.get("dia", 0)) < self.dia:
            d.pop("boda", None)
            pid = b.get("pareja")
            if pid and pid == self.j.pareja and activo(self):
                r = self.relacion(pid)
                r["afinidad"] = max(0, r.get("afinidad", 0) - AJ("boda_falta_afinidad"))
                ig = next((x for x in IGLESIAS if x["id"] == b.get("iglesia")), None)
                pers = self.persona_social(pid) or {}
                self.decir(AJ.frase("frases_boda_falta", iglesia=nombre_iglesia(self, ig) if ig else "", pareja=pers.get("nombre", ""), cura=ig["cura"] if ig else ""))
        if activo(self):
            self.igl_cumplir("voluntariado")

    def actualizar_iglesias(self, dt):
        """Las campanas que llaman a misa y la banda de la procesión que se oye por las calles."""
        if not activo(self) or self.mundo.tipo in ("mar", "recinto"):
            self._parar_procesion()
            return
        self._t_igl = getattr(self, "_t_igl", 0.0) - dt
        if self._t_igl > 0 and self._procesion is None:
            return
        self._t_igl = 1.0
        x, y = self.pos()
        en_la_calle = self.app.pila and self.app.pila[-1] is self
        sonando = None
        for ig in IGLESIAS:
            l = self.lug(ig["lugar"])
            if l is None or l.mapa != self.mundo.id:
                continue
            if self.igl_procesion_ahora(ig) and contenido.permite(self, "iglesias"):
                sonando = (ig, l)
            # las campanas llaman a misa un rato antes, si estás cerca
            for m in self.igl_misas_de(ig):
                clave = (ig["id"], self.dia, m)
                if m - 10 <= self.reloj <= m - 5 and clave not in self._campanas_dadas and en_la_calle and math.hypot(l.x - x, l.y - y) < AJ("campanas_oir"):
                    self._campanas_dadas.add(clave)
                    self.son("campanas_misa", xy=(l.x, l.y), ref=20, maxd=AJ("campanas_oir") * 1.5, vol=0.9)
        if sonando is None:
            self._parar_procesion()
            return
        ig, l = sonando
        pr = self._procesion
        if pr is None or pr["iglesia"] != ig["id"]:
            self._parar_procesion()
            ruta = self._ruta_procesion(l)
            pr = self._procesion = {"iglesia": ig["id"], "ruta": ruta, "dicho": False,
                                    "canal": self.son("procesion_banda", xy=ruta[0], bucle=True, ref=12, maxd=AJ("procesion_oir"), vol=0.85),
                                    "gente": self.son("multitud", xy=ruta[0], bucle=True, ref=8, maxd=AJ("procesion_oir") * 0.6, vol=0.35)}
        f = (self.reloj - ig["procesion"]) / max(1.0, AJ("procesion_minutos"))
        px, py = _por_la_ruta(pr["ruta"], f)
        for c in (pr["canal"], pr["gente"]):
            if c is not None:
                c.mover(px, py)
        if not pr["dicho"] and en_la_calle and math.hypot(px - x, py - y) < AJ("procesion_oir"):
            pr["dicho"] = True
            self.decir(AJ.frase("frases_procesion_calle", patron=ig["patron"]))

    def _ruta_procesion(self, l):
        """La vuelta a la manzana de la iglesia por sus calles: de esquina en esquina, y otra vez a la puerta."""
        from .mundo import B
        m = self.mundo
        try:
            (ax, ay), _ = m.ancla(l.x, l.y)
        except Exception:
            ax, ay = l.x, l.y
        i, j = int(l.x // B), int(l.y // B)
        esquinas = [(i * B, j * B), ((i + 1) * B, j * B), ((i + 1) * B, (j + 1) * B), (i * B, (j + 1) * B)]
        esquinas = [(max(0.0, min(float(m.ancho), ex)), max(0.0, min(float(m.alto), ey))) for ex, ey in esquinas]
        k = min(range(4), key=lambda q: math.hypot(esquinas[q][0] - ax, esquinas[q][1] - ay))
        return [(ax, ay)] + esquinas[k:] + esquinas[:k] + [esquinas[k], (ax, ay)]

    def _parar_procesion(self):
        pr = getattr(self, "_procesion", None)
        if pr:
            for c in (pr.get("canal"), pr.get("gente")):
                if c is not None:
                    c.parar()
        self._procesion = None

    def igl_anuncio_dia(self):
        """Lo que pasa hoy en las iglesias de la localidad donde estás: las fiestas, los bautizos y los funerales. Para el móvil."""
        out = []
        for ig in IGLESIAS:
            l = self.lug(ig["lugar"])
            if l is None or l.mapa != self.mundo.id:
                continue
            if self.igl_fiesta(ig):
                out.append(AJ.frase("frases_fiesta_anuncio", patron=ig["patron"], lugar=self.mundo.nombre, misa=hora_dicha(ig["fiesta_misa"]),
                                    procesion=hora_dicha(ig["procesion"])))
            for e in self.igl_eventos(ig):
                out.append(hueco(AJ.frase("frases_" + e["tipo"] + "_anuncio", hora=hora_dicha(e["hora"]), nombre=e["nombre"], apellido=e["apellido"]))
                           + " " + tr("En {iglesia}.").format(iglesia=l.nombre))
        return out


def _por_la_ruta(ruta, f):
    """El punto de la ruta a esa fracción del recorrido (0 a 1)."""
    if len(ruta) < 2:
        return ruta[0]
    tramos = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(ruta, ruta[1:])]
    total = sum(tramos) or 1.0
    d = max(0.0, min(1.0, f)) * total
    for (a, b), t in zip(zip(ruta, ruta[1:]), tramos):
        if d <= t:
            q = 0.0 if t <= 0 else min(1.0, d / t)
            return (a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q)
        d -= t
    return ruta[-1]
