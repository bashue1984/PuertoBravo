"""Los números, las frases y las listas de las tripulaciones piratas (piratas.py, piratas_golpes.py y piratas_menus.py).

Todo está también en mar_abierto.json, donde se cambia con el editor: piratas (la vida a bordo), piratas_golpes (lo que pasa en el
mar), piratas_tripulaciones, piratas_rangos y piratas_presas. Lo de aquí es lo de serie, por si los datos son antiguos."""
from .ajustes import Ajustes
from .i18n import tr

AJ = Ajustes("piratas", {
    "ronda_precio": 60, "ronda_pct": 45, "ronda_fama_pct": 0.5, "prueba_dias": 8,
    "lealtad_inicio": 35, "lealtad_golpe": 6, "lealtad_fallo": 4, "lealtad_dejar": 5, "lealtad_entrega": 2, "lealtad_ocioso": 2, "dias_ocioso": 6,
    "aviso_lealtad": 12, "aviso_dias": 4, "convidar_precio": 120, "convidar_lealtad": 5, "charla_lealtad": 8, "charla_cada": 1,
    "golpes_dia": 3, "meritos_golpe": 10, "meritos_euros": 250, "caracter_parte": 4,
    "esconder_sospecha": 0.6, "esconder_pillado": 0.5, "pillado_lealtad": 25, "sospecha_baja": 3, "sospecha_codicioso": 1.4,
    "votar_pct": 20, "votar_dias": 5, "votar_compa": 0.8, "votar_pierde": 8,
    "salida_precio": 900, "salida_lealtad": 70, "veto_dias": 30, "venganza_dias": 3, "venganza_pct": 35, "venganza_gente": 3,
    "trato_golpes": 3, "trato_paga": 6000, "trato_prestigio": 6, "trato_fama": 8, "limpio_precio": 800, "limpio_dias": 4,
    "peaje_min_seg": 300, "peaje_max_seg": 900, "peaje_pct": 12, "peaje_min": 60, "peaje_max": 1500, "peaje_dia": 2, "banda_baja": 3,
}, {
    "lugares_contacto": ["taberna_puerto", "cb_taberna"],
    "nombres_h": ["Damián", "Lázaro", "Roque", "Anselmo", "Tobías", "Jacinto"],
    "nombres_m": ["Candela", "Rufina", "Morgana", "Zoraida", "Petra", "Ágata"],
    "frases_rumor": [tr("Un marinero con un aro en la oreja te mira y baja la voz: «Dicen que en Isla Ceniza, en alta mar, hay quien paga bien a la gente que sabe llevar un timón»."),
                     tr("En la mesa del fondo hablan de {tripulacion} y se callan en cuanto te acercas.")],
    "frases_contacto": [tr("Con la tercera copa, uno se inclina hacia ti: «Si buscas trabajo de verdad, pregunta por {capitan} en Isla Ceniza. Diles que vas de parte del Aro. Te dejarán atracar»."),
                        tr("«{tripulacion} busca gente», te dicen al oído. «{capitan} está en Isla Ceniza. Te esperan: dejarán que atraques».")],
    "frases_contacto_mar": [tr("Por la radio, una voz tranquila: «Si tienes lo que hay que tener, ven a Isla Ceniza y pregunta por {capitan}. Te dejaremos atracar».")],
    "frases_alto": [tr("Desde lo alto de las rocas te dan el alto: «¡Aquí no se atraca sin conocer a nadie!». Habrá que preguntar antes en las tabernas del puerto.")],
    "frases_capitan": [tr("{capitan} te mira de arriba abajo. «En {tripulacion} no se entra hablando. Ahí fuera hay fardos flotando: tráeme alguno y ya veremos».")],
    "frases_prueba": [tr("La prueba: sube a tu barco, sal a alta mar y recoge los fardos que flotan antes de que se hundan. Con uno basta. Tienes {dias} días.")],
    "frases_dentro": [tr("{capitan} abre un fardo, asiente y te tiende la mano. «Bienvenid[o|a] a {tripulacion}». Eres {rango}: de cada botín, tu parte es el {parte} por ciento.")],
    "frases_prueba_tarde": [tr("En Isla Ceniza ya no te esperan: la prueba tenía un plazo. Si aún quieres entrar, habla otra vez con {capitan}.")],
    "frases_ascenso": [tr("{capitan} te llama delante de todos: desde hoy eres {rango}. Tu parte sube al {parte} por ciento."),
                       tr("La tripulación da golpes en la mesa: ya eres {rango}, con el {parte} por ciento de cada botín.")],
    "frases_reparto": [tr("Repartís el botín, {valor}. Tu parte: {parte}."), tr("{capitan} cuenta los billetes en voz alta. De {valor}, {parte} son para ti.")],
    "frases_escondes": [tr("Te guardas {escondido} sin decir nada. Nadie parece notarlo.")],
    "frases_pillado": [tr("{capitan} te vacía los bolsillos delante de todos: {escondido} que no habías declarado. Te los quita, y nadie te mira igual.")],
    "frases_ocioso": [tr("En {tripulacion} preguntan por ti: hace {dias} días que no apareces.")],
    "frases_aviso": [tr("Recado de {capitan}: «O demuestras de qué lado estás, o te buscas otro barco. Tienes {dias} días».")],
    "frases_aviso_fin": [tr("{capitan} vuelve a contar contigo.")],
    "frases_fuera": [tr("{capitan} lo deja claro: ya no eres de {tripulacion}. No vuelvas por Isla Ceniza en una temporada.")],
    "frases_salida": [tr("Dejas {euros} sobre la mesa y os dais la mano. Ya no eres de {tripulacion}, y nadie te guarda rencor."),],
    "frases_salida_amigos": [tr("{capitan} no te acepta el dinero: «Te lo has ganado». Os dais un abrazo, y dejas {tripulacion} en paz con todos.")],
    "frases_salida_bravas": [tr("Te vas sin despedirte. {tripulacion} no perdona esas cosas: ve con cuidado unos días.")],
    "frases_charla": [tr("{nombre} te habla de su pueblo y de lo que hará cuando deje el mar. Os reís."), tr("Ayudas a {nombre} a remendar un cabo y habláis un buen rato."),
                      tr("{nombre} te enseña un nudo que no conocías. Se fía más de ti.")],
    "frases_convidas": [tr("Pagas una ronda para todos. Cantan hasta tarde, y tu nombre sale en la canción.")],
    "frases_voto_si": [tr("Uno a uno, levantan la mano. {capitan} te da su gorra: desde hoy mandas tú en {tripulacion}. Tu parte es el {parte} por ciento.")],
    "frases_voto_no": [tr("Solo se levantan {n} manos. {capitan} sonríe: «Otro día». Podrás volver a pedirlo dentro de {dias} días.")],
    "frases_entregas": [tr("Señalas en la carta Isla Ceniza y cuentas quién es quién. Esa misma noche, la guardia costera cae sobre {tripulacion}. Te pagan {euros} y te dan las gracias en voz baja."),],
    "frases_entregas_ojo": [tr("Alguno ha escapado, y sabe quién ha hablado.")],
    "frases_trato_poco": [tr("El sargento cierra la libreta: «Eso ya lo sabíamos. Vuelva cuando haya navegado más con ellos».")],
    "frases_limpio": [tr("El cabo se guarda el sobre. «Estos días las patrulleras tienen mucho que mirar en otra parte». Durante {dias} días no saldrán a por ti.")],
    "frases_venganza": [tr("Recado sin firma: «{tripulacion} no olvida». Alguien te busca por la calle.")],
    "frases_placa": [tr("Han sabido en {tripulacion} que llevas placa. Estás fuera, y mejor que no te vean por Isla Ceniza.")],
    "frases_peaje": [tr("Una lancha rápida sin bandera viene hacia ti. {situar}. Puedes correr, o esperar a ver qué quieren.")],
    "frases_peaje_cogido": [tr("La lancha se te pone al costado. «Estas aguas tienen dueño. Son {euros} por pasar».")],
    "frases_peaje_paga": [tr("Pagas {euros}. Uno se toca la gorra y se van por donde han venido.")],
    "frases_peaje_sin": [tr("No llevas ni para eso. Se llevan lo que encuentran a bordo y te dejan marchar.")],
    "frases_peaje_ganas": [tr("No esperaban que les plantaras cara. Cortan el cabo y se largan. En el puerto se contará.")],
    "frases_peaje_pierdes": [tr("Te reducen entre tres y se llevan {euros}.")],
    "frases_peaje_escapas": [tr("La lancha se queda atrás y da la vuelta.")],
    "frases_vengados": [tr("Te reconocen al instante: son de {tripulacion}. Esta vez no quieren dinero.")],
}, cero=("ronda_fama_pct", "lealtad_golpe", "lealtad_fallo", "lealtad_dejar", "lealtad_entrega", "lealtad_ocioso", "caracter_parte", "esconder_sospecha", "esconder_pillado",
         "trato_prestigio", "trato_fama", "venganza_pct", "peaje_pct", "sospecha_baja", "banda_baja", "votar_pct", "votar_compa", "votar_pierde", "pillado_lealtad"))

AJG = Ajustes("piratas_golpes", {
    "tope_segundos": 900, "suave_pct": 75, "duro_pct": 130, "azar_botin_pct": 20,
    "presa_cerca": 300, "presa_lejos": 420, "presa_ritmo_pct": 55, "presa_vira_min": 10, "presa_vira_max": 18, "costado_metros": 18, "costado_vel": 7, "costado_segundos": 1.5, "presa_pierde": 800,
    "alarma_metros": 150, "alarma_segundos": 45, "alarma_pct": 45, "buenas_pct": 40, "buenas_fama_pct": 0.6, "buenas_rango_pct": 6, "buenas_parte_pct": 70, "fuerza_patrulla_pct": 35,
    "asalto_golpes": 6, "asalto_segundos": 2.6, "asalto_pausa": 1.1, "asalto_dano": 7, "asalto_gana_pct": 50,
    "fardos_cerca": 500, "fardos_lejos": 800, "entrega_cerca": 900, "entrega_lejos": 1400, "carga_metros": 15, "carga_vel": 2.5, "carga_segundos": 4,
    "contrabando_min": 900, "contrabando_max": 2200, "ronda_vel": 7, "oye_base": 90, "oye_vel": 14, "oye_segundos": 3,
    "bultos": 4, "bulto_cerca": 180, "bulto_lejos": 420, "bulto_metros": 10, "bulto_vel": 6, "bulto_primero": 110, "bulto_cada": 55, "bulto_min": 220, "bulto_max": 420, "naufrago_pct": 30,
    "naufrago_prestigio": 3, "naufrago_animo": 6, "persigue_pct": 90, "persigue_suave_pct": 80, "persigue_duro_pct": 97, "persigue_dist": 260, "persigue_escapa": 480, "persigue_tope": 110,
    "persigue_coge": 14, "persigue_segundos": 1.5, "multa": 700, "multa_pct": 20,
}, {
    "frases_presa": [tr("{presa} a la vista. {situar}. Ponte a su costado e iguala la velocidad.")],
    "frases_vira": [tr("{presa} vira: ahora va hacia el {rumbo}.")],
    "frases_deprisa": [tr("Vas más deprisa que {presa}: frena un poco.")],
    "frases_despacio": [tr("{presa} se te va: acelera un poco.")],
    "frases_costado": [tr("Lanzáis los garfios: ya estás al costado de {presa}.")],
    "frases_radio_presa": [tr("{presa} pide ayuda por la radio. La guardia costera viene hacia aquí.")],
    "frases_presa_pierde": [tr("{presa} se pierde en el horizonte.")],
    "frases_buenas_si": [tr("Les hablas sin levantar la voz. El patrón mira a los tuyos, suspira y abre la bodega. Nadie sale herido.")],
    "frases_buenas_no": [tr("«¡Antes me hundo!», grita el patrón. No quieren entregarse.")],
    "frases_dejas": [tr("Cortas los cabos y les dejas ir. El patrón se quita la gorra. Alguno de los tuyos escupe por la borda.")],
    "frases_asalto": [tr("Saltáis a la cubierta. Te van a venir por la izquierda, por la derecha o de frente: responde con la flecha de ese lado. De frente, la de arriba.")],
    "frases_izquierda": [tr("¡Izquierda!")], "frases_derecha": [tr("¡Derecha!")], "frases_frente": [tr("¡De frente!")],
    "frases_paras": [tr("Lo apartas.")], "frases_recibes": [tr("Te da.")],
    "frases_asalto_gana": [tr("La cubierta es vuestra: pasáis la carga a tu barco.")],
    "frases_asalto_pierde": [tr("Son más duros de lo que parecían: os echan al agua y volvéis a tu barco con las manos vacías.")],
    "frases_herido_tuyo": [tr("{nombre}, de tu banda, sale con un corte feo: estará unos días de baja.")],
    "frases_fardos": [tr("Hay que recoger unos fardos y llevarlos a otro barco sin que se entere la patrullera. Primero, los fardos. {situar}.")],
    "frases_para": [tr("Ya estás: para el barco del todo.")],
    "frases_cargas": [tr("Fardos a bordo. Ahora, a entregarlos. {situar}. Cerca de la patrullera, ve despacio: el motor te delata.")],
    "frases_entregado": [tr("Pasáis los fardos de una borda a otra y os dan un sobre. Nadie ha visto nada.")],
    "frases_patrulla": [tr("La patrullera, a {metros}, {donde}. Baja la marcha y no te oirá.")],
    "frases_oye": [tr("¡Te están oyendo! Frena.")],
    "frases_descubierto": [tr("La patrullera enciende el foco: viene a por ti.")],
    "frases_bultos": [tr("Un mercante ha perdido la carga: {n} bultos a la deriva. Cada uno suena. El más cercano: {situar}. Llega despacio, antes de que se hundan.")],
    "frases_enganchas": [tr("Lo enganchas con el bichero y lo subes."), tr("A bordo, chorreando.")],
    "frases_hunde": [tr("Un bulto se va al fondo.")],
    "frases_bulto_rapido": [tr("Demasiado deprisa: pasas de largo. Frena.")],
    "frases_naufrago_ve": [tr("Entre los bultos hay alguien agarrado a una tabla, pidiendo ayuda. {situar}.")],
    "frases_naufrago_sube": [tr("Le das la mano y lo subes a bordo. Tirita y no para de dar las gracias. Lo dejaréis en tierra.")],
    "frases_naufrago_no": [tr("Otro barco recoge al de la tabla. Te han visto pasar de largo.")],
    "frases_bultos_fin": [tr("No queda nada a flote: {n} a bordo.")],
    "frases_bultos_nada": [tr("No queda nada a flote, y te vas de vacío.")],
    "frases_botin": [tr("Llevas a bordo un botín de {valor}. Hay que repartirlo en Isla Ceniza.")],
    "frases_guardia": [tr("Una patrullera de la guardia costera viene a por ti. {situar}. Aléjate a toda máquina, o tira la carga con el móvil, en El mar.")],
    "frases_cerca": [tr("A {metros}, {donde}.")],
    "frases_guardia_coge": [tr("La patrullera te corta el paso. Te requisan el botín y pagas una multa de {euros}.")],
    "frases_guardia_limpia": [tr("La patrullera te registra de proa a popa, no encuentra nada y te deja seguir.")],
    "frases_guardia_pierde": [tr("La patrullera se queda atrás y apaga el foco. La has perdido.")],
    "frases_tiras": [tr("Tiras la carga por la borda. La patrullera se para a recogerla, y te da tiempo a irte.")],
    "frases_tarde": [tr("Se os ha hecho tarde: el golpe queda en nada.")],
    "frases_dejas_golpe": [tr("Das la vuelta. El golpe queda para otro día, y a la tripulación no le gusta.")],
}, cero=("azar_botin_pct", "alarma_pct", "buenas_fama_pct", "buenas_rango_pct", "fuerza_patrulla_pct", "naufrago_pct", "naufrago_prestigio", "naufrago_animo", "multa", "multa_pct", "asalto_dano"))

TRIPULACIONES_SERIE = [
    {"id": "garra", "nombre": tr("Garra Gris"), "capitan": tr("Nerea Salvatierra"), "genero": "m", "caracter": "justo", "desc": tr("Reparten a la vista de todos y no tocan a la gente humilde.")},
    {"id": "ancla", "nombre": tr("Ancla Rota"), "capitan": tr("Baltasar Quiroga"), "genero": "h", "caracter": "codicioso", "desc": tr("Mucho botín y pocas preguntas. El capitán cuenta cada moneda dos veces.")},
    {"id": "marea", "nombre": tr("Marea Negra"), "capitan": tr("Úrsula Belmonte"), "genero": "m", "caracter": "supersticioso", "desc": tr("No zarpan en martes, y con temporal creen que el mar está de su parte.")},
    {"id": "sal", "nombre": tr("Sal y Hierro"), "capitan": tr("Elías Montalbán"), "genero": "h", "caracter": "justo", "desc": tr("Antiguos pescadores que se cansaron de pasar hambre.")},
]
RANGOS_SERIE = [
    {"id": "grumete", "nombre": tr("grumete"), "meritos": 0, "lealtad": 0, "parte": 10},
    {"id": "marinero", "nombre": tr("mariner[o|a]"), "meritos": 40, "lealtad": 30, "parte": 16},
    {"id": "contramaestre", "nombre": tr("contramaestre"), "meritos": 110, "lealtad": 45, "parte": 24},
    {"id": "segundo", "nombre": tr("segund[o|a] de a bordo"), "meritos": 220, "lealtad": 60, "parte": 35},
    {"id": "capitan", "nombre": tr("capit[án|ana]"), "meritos": 320, "lealtad": 70, "parte": 60, "votacion": True},
]
PRESAS_SERIE = [
    {"id": "pesquero", "nombre": tr("El pesquero"), "vel": 8, "botin": [500, 1100], "gente": 2, "dureza": 0, "desde": 0},
    {"id": "velero", "nombre": tr("El velero de recreo"), "vel": 9, "botin": [800, 1800], "gente": 2, "dureza": 0, "desde": 0},
    {"id": "mercante", "nombre": tr("El mercante"), "vel": 9, "botin": [1600, 3600], "gente": 4, "dureza": 1, "desde": 1},
    {"id": "yate", "nombre": tr("El yate"), "vel": 13, "botin": [2400, 5200], "gente": 3, "dureza": 2, "desde": 2},
    {"id": "carguero", "nombre": tr("El carguero"), "vel": 11, "botin": [4500, 9000], "gente": 6, "dureza": 3, "desde": 3},
]
CARACTERES = ("justo", "codicioso", "supersticioso")
TRIPULACIONES, RANGOS, PRESAS = [], [], []


def num(d, k, serie=0.0):
    try:
        n = float(d.get(k, serie))
        return n if n == n else float(serie)
    except (TypeError, ValueError, AttributeError):
        return float(serie)


def _validas(datos, clave, serie):
    lista = [x for x in datos.get(clave, []) or [] if isinstance(x, dict) and x.get("id") and x.get("nombre") and x.get("disponible") is not False]
    return [dict(x) for x in (lista or serie)]


def configurar(datos):
    """Las tripulaciones, los rangos y los barcos que se abordan, de los datos y de los mods. Sin ninguno válido, los de serie."""
    TRIPULACIONES[:] = [dict(x, caracter=x.get("caracter") if x.get("caracter") in CARACTERES else "justo") for x in _validas(datos, "piratas_tripulaciones", TRIPULACIONES_SERIE)]
    RANGOS[:] = sorted(_validas(datos, "piratas_rangos", RANGOS_SERIE), key=lambda x: num(x, "meritos"))
    PRESAS[:] = sorted(_validas(datos, "piratas_presas", PRESAS_SERIE), key=lambda x: num(x, "desde"))


configurar({})
