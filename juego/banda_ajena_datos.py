"""Los datos de entrar en una banda que ya existe (data/datos/banda_ajena.json): los números y las frases, los rangos, los
encargos, los caracteres de tus compañeros, sus apuros, los preparativos del golpe al jefe y cómo es cada banda.

Sin el archivo, o sin una de sus secciones, vale lo de serie, que está aquí. La lógica está en banda_ajena.py."""
from .ajustes import Ajustes
from .i18n import tr

SECCIONES = ("banda_ajena", "banda_ajena_rangos", "banda_ajena_encargos", "banda_ajena_caracteres", "banda_ajena_apuros",
             "banda_ajena_preparativos", "banda_ajena_perfiles")

AJ = Ajustes("banda_ajena", {
    # la invitación y presentarte
    "fama_invitacion": 15, "fama_presentarte": 5, "pide_robo": 12, "pide_disparo": 25, "pide_escape": 5, "presentarte_pct": 40,
    "invita_pct": 25, "invita_dias": 6, "invita_cada": 5, "rechazo_dias": 20, "en_persona_pct": 35, "rep_minima": -30, "veto_dias": 15,
    "prueba_repite_dias": 1,
    # al entrar
    "respeto_inicial": 40, "rep_entrar": 40, "rep_enemigas": -15, "companeros": 6, "lealtad_min": 20, "lealtad_max": 45,
    # los encargos
    "ofertas_dia": 3, "encargos_dia": 2, "fallo_respeto": 6, "fallo_puntos": 2, "acompana_lealtad": 5, "acompana_reparto_pct": 20,
    "acompana_cae": 6, "prueba_pct": 50,
    # la parte de la banda
    "parte_plazo": 4, "parte_fuera_pct": 50, "parte_minimo": 50, "parte_respeto": 2, "parte_tarde_respeto": 4,
    # el respeto, la calle y las consecuencias
    "respeto_bajo": 15, "aviso_dias": 4, "inactivo_dias": 8, "inactivo_respeto": 2, "rival_respeto": 1, "rival_tope": 4,
    "traicion_respeto": 25, "traicion_max": 2, "enemigas_pct": 6, "enemigas_gente": 2,
    # los compañeros
    "charla_lealtad": 3, "ronda_euros": 60, "ronda_lealtad": 3, "ronda_respeto": 1, "apuro_pct": 20, "apuro_no": 2, "leal": 60,
    "refuerzos_espera": 1,
    # irse
    "irse_base": 500, "irse_por_rango": 700, "irse_rep": 10, "fuga_rep": 45, "fuga_gente": 3, "expulsion_rep": 30, "represalia_horas": 20,
    # el golpe al jefe
    "golpe_rango": 3, "golpe_leales": 2, "golpe_base": 15, "golpe_por_leal": 9, "golpe_por_respeto": 0.2, "golpe_min": 5, "golpe_max": 95,
    "sospecha_aviso": 50, "sospecha_dia": 4, "guardias_min": 2, "guardias_max": 8,
    "barrios_max": 3, "caja_tomada": 2500, "fama_golpe": 10,
    # el ritmo
    "suave_gana": 1.5, "suave_pierde": 0.5, "exigente_gana": 0.7, "exigente_pierde": 1.5,
    # las historias
    "historias": 1,
}, {
    "admiten_siempre": [], "admiten_nunca": [],
    "tipos_cuartel": ["bar", "taberna", "taller", "discoteca"],
    "tipos_invita": ["bar", "taberna", "discoteca", "casino"],
    "frases_invita_movil": [tr("Un mensaje de un número que no conoces. «Somos {banda}. Nos han hablado de ti: {motivo}. Hay sitio para gente así. Piénsatelo»."),
                            tr("Te llama {jefe}, de {banda}: «Sé quién eres, y sé que {motivo}. Si quieres trabajar con gente seria, dilo»."),
                            tr("{banda} te manda recado: {motivo}, y eso no pasa sin que se sepa. Te ofrecen entrar.")],
    "frases_invita_persona": [tr("Alguien se sienta a tu lado en {lugar} sin pedir permiso. «Vengo de parte de {jefe}, de {banda}. {motivo_m}. Te queremos dentro»."),
                              tr("En {lugar}, una voz a tu espalda: «Tranquil[o|a]. {motivo_m}, y a {banda} eso le gusta. ¿Te interesa?».")],
    "frases_motivo_robo": [tr("lo que tiene ruedas no se te resiste"), tr("robas sin que nadie se entere hasta el día siguiente")],
    "frases_motivo_disparo": [tr("donde pones el ojo pones la bala"), tr("no te tiembla la mano cuando hay tiros")],
    "frases_motivo_escape": [tr("la policía todavía te está buscando"), tr("no hay patrulla que te siga el paso")],
    "frases_motivo_fama": [tr("tu nombre se oye en la calle")],
    "frases_aceptas": [tr("Dices que sí. {banda} no se fía de nadie de palabra: antes hay una prueba. Ve a {lugar} y pregunta por {jefe}."),
                       tr("«Bien», dicen. «Pasa por {lugar} y te contaremos la prueba. Si la haces, eres de {banda}».")],
    "frases_rechazas": [tr("Dices que no. {banda} no insiste: «Tú sabrás». No te guardan rencor."), tr("Rechazas la invitación de {banda}. Durante un tiempo no volverán a llamarte.")],
    "frases_luego": [tr("Les dices que lo piensas. Esperan respuesta hasta el {dia}; la tienes en el móvil, en Por contestar.")],
    "frases_caduca": [tr("{banda} ha dejado de esperar tu respuesta. No pasa nada: puedes presentarte tú cuando quieras.")],
    "frases_presentas": [tr("Entras en {lugar} y preguntas por {jefe}. Te miran de arriba abajo. «Así que quieres entrar en {banda}. Demuéstralo»."),
                         tr("{jefe} te escucha sin dejar de barajar. «Todos dicen lo mismo. Haz esto y hablamos».")],
    "frases_dentro": [tr("{jefe} te da la mano delante de todos. Ya eres de {banda}: {rango}. Su barrio es ahora tu casa, y sus enemigos, los tuyos."),
                      tr("«Bienvenid[o|a]», dice {jefe}. «Eres de {banda}: {rango}. Aquí se cumple, se reparte y no se habla».")],
    "frases_dentro_con_banda": [tr("Entras tú, no los tuyos: tu banda, {mia}, sigue siendo tuya y aparte.")],
    "frases_barrio_nuevo": [tr("{banda} no tenía barrio propio: desde hoy se queda con {barrio}.")],
    "frases_enemigas": [tr("Ojo con {bandas}: ahora vas contra ellos.")],
    "frases_prueba_mal": [tr("La prueba no ha salido. «Vuelve cuando estés list[o|a]», te dicen. Puedes repetirla desde el {dia}.")],
    "frases_ascenso": [tr("{jefe} te aparta un momento: «Te lo has ganado». Ahora eres {rango} de {banda}."), tr("Subes en {banda}: {rango}. Los que ayer te mandaban hoy te saludan primero.")],
    "frases_cumplido": [tr("Encargo hecho. {banda} se queda {parte} y a ti te tocan {euros}."), tr("«Buen trabajo». Tu parte son {euros}; {parte} van a la caja de {banda}.")],
    "frases_fallado": [tr("El encargo no ha salido y en {banda} se comenta. Pierdes algo de respeto."), tr("«Otra vez será», dicen en {banda}, pero lo dicen muy serios.")],
    "frases_con": [tr("{n} va contigo."), tr("{n} se viene: «Vamos allá».")],
    "frases_reparto": [tr("Repartes con {n}: {euros}. No se le olvida.")],
    "frases_cae": [tr("{n} ha caído por acompañarte. Se recuperará, pero ya no te mira igual.")],
    "frases_deuda": [tr("De lo que has ganado estos días, {euros} son de {banda}. Tienes hasta el {dia} para llevarlos a {lugar} o mandarlos desde el móvil.")],
    "frases_deuda_tarde": [tr("{banda} sigue esperando sus {euros}. Cada día que pasa te respetan menos.")],
    "frases_entregas": [tr("Entregas {euros}. {jefe} los cuenta delante de ti y asiente."), tr("Dejas {euros} en la caja de {banda}. Con las cuentas claras se vive mejor.")],
    "frases_paga": [tr("{banda} te da tu paga de {rango}: {euros}.")],
    "frases_respeto_bajo": [tr("En {banda} hablan de ti, y no bien. Si antes del {dia} no recuperas respeto, te echarán. Un encargo bien hecho o una ronda ayudan.")],
    "frases_salvado": [tr("En {banda} vuelven a contar contigo. Ya nadie habla de echarte.")],
    "frases_inactivo": [tr("Llevas {dias} días sin hacer nada por {banda}. Tu respeto baja poco a poco hasta que hagas un encargo.")],
    "frases_expulsado": [tr("{banda} te echa: «Recoge tus cosas y no vuelvas». Durante un tiempo, mejor no pasar por su barrio.")],
    "frases_traicion_aviso": [tr("Era de {banda}, de los tuyos. Te lo pasan por esta vez, pero has perdido mucho respeto. A la próxima, estás fuera y van a por ti.")],
    "frases_traicion": [tr("Has vuelto a tumbar a uno de los tuyos. {banda} te da por traidor[|a]: estás fuera y vendrán a buscarte.")],
    "frases_rival": [tr("Uno menos de {rival}. En {banda} lo celebran.")],
    "frases_enemigas_vienen": [tr("Te avisan los de {banda}: {rival} sabe que eres de los suyos y os busca. En unas horas pueden venir a por ti.")],
    "frases_barrio_mio": [tr("{barrio} es de {banda}, la banda en la que estás. No puedes ir a por ellos desde dentro: o te vas, o preparas el golpe al jefe.")],
    "frases_retira": [tr("{banda} se retira de tu barrio en cuanto sabe que es tuyo: entre los suyos no se toca.")],
    "frases_retraso": [tr("Es el barrio de {banda}: alguien ha entretenido a la patrulla."), tr("Un silbido de esquina a esquina. En el barrio de {banda}, la policía tarda más.")],
    "frases_refuerzos": [tr("Llamas a {banda}. Acuden: {gente}."), tr("«Voy». Al momento tienes al lado a {gente}.")],
    "frases_ronda": [tr("Invitas a una ronda: {euros}. Se brinda por ti."), tr("Pagas la ronda, {euros}, y durante un rato nadie habla de trabajo.")],
    "frases_apuro_si": [tr("Le das {euros} a {n}. «No sabes el favor que me haces».")],
    "frases_apuro_no": [tr("Le dices a {n} que ahora no puede ser. Lo entiende, o eso dice.")],
    "frases_irse_paz": [tr("Pagas {euros} y {jefe} te da la mano: «Sin rencores». Ya no eres de {banda}.")],
    "frases_irse_fuga": [tr("Te vas de {banda} sin pagar. Saben dónde vives: en menos de un día vendrán a decírtelo.")],
    "frases_otra_vida": [tr("{banda} ha pasado a ser de {n}, tu otra vida. Sales de ella sin cuentas pendientes.")],
    "frases_sospecha": [tr("{jefe} pregunta demasiado por ti. Alguien se huele algo: si sigues preparándolo, puede descubrirte. Dejar pasar unos días lo enfría.")],
    "frases_descubierto": [tr("{jefe} lo sabe. No te da tiempo a más: estás fuera de {banda} y vendrán a por ti.")],
    "frases_preparativo": [tr("Hecho: {que}. Ahora tienes {pct} por ciento de posibilidades.")],
    "frases_golpe_empieza": [tr("Esta noche se decide quién manda en {banda}. Contigo: {gente}. Dentro, {jefe} y {cuantos} más.")],
    "frases_voto_bien": [tr("Se cierran las puertas y se cuentan las manos. {jefe} mira alrededor, deja las llaves en la mesa y se va sin decir nada.")],
    "frases_voto_mal": [tr("Se cuentan las manos y no llegan. {jefe} sonríe: «¿Eso era todo?». Estás fuera de {banda}, y no van a olvidarlo.")],
    "frases_golpe_mal": [tr("No ha salido. {jefe} sigue al mando y tú estás fuera de {banda}. Van a buscarte unos días, y luego la vida sigue.")],
    "frases_golpe_bien": [tr("{banda} es tuya. {jefe} ya no manda aquí.")],
    "frases_tomada_sola": [tr("Como no tenías banda, {banda} pasa a ser la tuya, con su nombre: {barrios}. Se quedan contigo {gente}.")],
    "frases_tomada_unida": [tr("Como ya tienes banda, {banda} se une a {mia}, que conserva su nombre, su sede y su caja: {barrios}. Entran {gente}.")],
    "frases_no_caben": [tr("No caben todos: {n} se van por su cuenta. Con más barrios o una sede mayor cabría más gente.")],
    "frases_resto_barrios": [tr("Los otros barrios de {banda} se los reparten las demás bandas.")],
}, cero=("fama_invitacion", "fama_presentarte", "pide_robo", "pide_disparo", "pide_escape", "presentarte_pct", "invita_pct", "invita_cada",
         "rechazo_dias", "en_persona_pct", "veto_dias", "prueba_repite_dias", "prueba_pct", "fallo_respeto", "fallo_puntos", "acompana_lealtad",
         "acompana_reparto_pct", "acompana_cae", "parte_minimo", "parte_respeto", "parte_tarde_respeto", "respeto_bajo", "inactivo_respeto",
         "rival_respeto", "rival_tope", "traicion_respeto", "enemigas_pct", "charla_lealtad", "ronda_euros", "ronda_lealtad",
         "ronda_respeto", "apuro_pct", "apuro_no", "refuerzos_espera", "irse_base", "irse_por_rango", "irse_rep", "fuga_rep", "fuga_gente",
         "expulsion_rep", "golpe_rango", "golpe_leales", "golpe_base", "golpe_por_leal", "golpe_por_respeto", "golpe_min", "sospecha_dia", "guardias_min",
         "caja_tomada", "fama_golpe", "historias"), negativos=("rep_minima", "rep_enemigas"))

# los rangos, de abajo arriba
_RANGOS = [
    {"id": "recadero", "nombre": tr("recadero"), "nombre_f": tr("recadera"), "puntos": 0, "respeto": 0, "paga": 0, "parte_pct": 40, "apoyo": 0, "retraso": 0,
     "ayuda": tr("Encargos pequeños y su barrio te respeta.")},
    {"id": "miembro", "nombre": tr("miembro"), "nombre_f": tr("miembro"), "puntos": 20, "respeto": 45, "paga": 60, "parte_pct": 30, "apoyo": 1, "retraso": 4,
     "ayuda": tr("Paga diaria, un compañero que acude si le llamas y la patrulla tarda más en su barrio.")},
    {"id": "veterano", "nombre": tr("veterano"), "nombre_f": tr("veterana"), "puntos": 55, "respeto": 55, "paga": 140, "parte_pct": 25, "apoyo": 2, "retraso": 8,
     "ayuda": tr("Encargos grandes, más paga y dos compañeros que acuden.")},
    {"id": "encargado", "nombre": tr("encargado de barrio"), "nombre_f": tr("encargada de barrio"), "puntos": 110, "respeto": 65, "paga": 260, "parte_pct": 18, "apoyo": 3, "retraso": 12,
     "ayuda": tr("Mandas en la calle: tres compañeros acuden, la banda se queda menos y puedes empezar a pensar en el golpe al jefe.")},
    {"id": "mano_derecha", "nombre": tr("mano derecha del jefe"), "nombre_f": tr("mano derecha del jefe"), "puntos": 190, "respeto": 75, "paga": 420, "parte_pct": 10, "apoyo": 4, "retraso": 18,
     "ayuda": tr("Lo más alto sin ser quien manda: la mejor paga y casi todo lo que ganas es para ti.")},
]

# los encargos: el tipo dice cómo se juega (banda_ajena_encargos.py)
_ENCARGOS = [
    {"id": "coche", "nombre": tr("Un coche para la banda"), "tipo": "robo", "rango": "recadero", "euros": 450, "puntos": 6, "respeto": 4, "valora": "robo", "busqueda": 1, "prueba": True,
     "textos": [tr("{jefe} quiere un {coche}. Hay uno junto a {lugar}: róbalo.")], "vuelta": tr("Llévalo a {base} sin destrozarlo.")},
    {"id": "almacen", "nombre": tr("Entrar sin hacer ruido"), "tipo": "sigilo", "rango": "miembro", "euros": 700, "puntos": 8, "respeto": 5, "valora": "robo", "gente": 3, "prueba": True,
     "objeto": tr("la caja de documentos"), "textos": [tr("En {lugar} guardan algo que es nuestro, con {n} vigilantes. Entra agachad[o|a], sin que te oigan, y sal con ello.")],
     "vuelta": tr("Lo tienes. Llévalo a {base}.")},
    {"id": "cobro", "nombre": tr("Cobrar una deuda"), "tipo": "cobro", "rango": "recadero", "euros": 380, "puntos": 6, "respeto": 4, "valora": "disparo", "gente": 1, "prueba": True,
     "textos": [tr("Un moroso nos debe dinero y se esconde en {lugar}. A él no le mates: dale hasta que se rinda y pague.")], "vuelta": tr("Ha pagado. Lleva el dinero a {base}.")},
    {"id": "reparto", "nombre": tr("Un reparto por la ciudad"), "tipo": "reparto", "rango": "recadero", "euros": 320, "puntos": 5, "respeto": 3, "valora": "escape", "paradas": 3, "limite": 600, "prueba": True,
     "textos": [tr("Tres paquetes, tres puertas y ninguna pregunta. El GPS te lleva de una a otra; no te entretengas.")], "vuelta": tr("Todo entregado. Vuelve a {base}.")},
    {"id": "despiste", "nombre": tr("Llevarte a la policía detrás"), "tipo": "despiste", "rango": "miembro", "euros": 650, "puntos": 8, "respeto": 6, "valora": "escape", "busqueda": 2, "segundos": 40, "prueba": True,
     "textos": [tr("{n} está atrapado en {lugar} con la policía en la puerta. Ve, llévatelos detrás lejos de allí y aguanta hasta que salga.")], "vuelta": tr("Ya ha salido. Despista a la policía y vuelve a {base}.")},
    {"id": "escolta", "nombre": tr("Acompañar a alguien de la banda"), "tipo": "escolta", "rango": "miembro", "euros": 600, "puntos": 8, "respeto": 5, "valora": "disparo",
     "textos": [tr("{n} espera en {lugar} y tiene que llegar a {destino} de una pieza. Va contigo a pie y sube a tu vehículo.")], "vuelta": tr("Ha llegado bien. Vuelve a {base}.")},
    {"id": "vigilancia", "nombre": tr("Vigilar a la competencia"), "tipo": "vigilancia", "rango": "recadero", "euros": 300, "puntos": 5, "respeto": 3, "valora": "escape", "segundos": 45,
     "textos": [tr("Quédate cerca de {lugar} sin llamar la atención y cuéntanos quién entra y quién sale.")], "vuelta": tr("Ya sabes bastante. Cuéntalo en {base}.")},
    {"id": "defensa", "nombre": tr("Defender el barrio"), "tipo": "defensa", "rango": "miembro", "euros": 800, "puntos": 10, "respeto": 8, "valora": "disparo", "gente": 4,
     "textos": [tr("{rival} se ha metido en nuestro barrio, por {lugar}. Ve corriendo.")], "vuelta": tr("Ahí están. ¡Que no pasen!")},
    {"id": "ajuste", "nombre": tr("Un aviso a los rivales"), "tipo": "ajuste", "rango": "veterano", "euros": 1300, "puntos": 13, "respeto": 8, "valora": "disparo", "gente": 5,
     "textos": [tr("{rival} se reúne en {lugar}. Son {n}. Que se enteren de quién manda.")], "vuelta": tr("No queda nadie. Vuelve a {base}.")},
    {"id": "camion", "nombre": tr("El cargamento de otros"), "tipo": "robo", "rango": "veterano", "euros": 1600, "puntos": 13, "respeto": 7, "valora": "robo", "busqueda": 3,
     "textos": [tr("Junto a {lugar} hay un {coche} con algo que vale mucho más que él. En cuanto lo toques saltará la alarma.")], "vuelta": tr("Quítate a la policía de encima y llévalo a {base}.")},
]

# el carácter de cada compañero: lo que gana con lo que haces y lo que aporta en el golpe
_CARACTERES = [
    {"id": "fiel", "nombre": tr("de palabra"), "nombre_f": tr("de palabra"), "charla": 1.0, "reparto": 1.0, "encargo": 1.6, "golpe": 1.2,
     "frases": [tr("{n}: «Si das tu palabra, yo la doy también»."), tr("{n} te cuenta por qué entró en {banda}. Hacía tiempo que no hablaba de eso.")]},
    {"id": "interesado", "nombre": tr("interesado"), "nombre_f": tr("interesada"), "charla": 0.4, "reparto": 2.0, "encargo": 0.8, "golpe": 0.8,
     "frases": [tr("{n}: «Bonita charla. ¿Y de dinero, cómo andamos?».")]},
    {"id": "bromista", "nombre": tr("bromista"), "nombre_f": tr("bromista"), "charla": 1.7, "reparto": 0.8, "encargo": 1.0, "golpe": 0.9,
     "frases": [tr("{n} imita a {jefe} con la voz ronca y todo. Os reís los dos y luego mira a la puerta, por si acaso.")]},
    {"id": "callado", "nombre": tr("de pocas palabras"), "nombre_f": tr("de pocas palabras"), "charla": 0.6, "reparto": 1.0, "encargo": 1.8, "golpe": 1.2,
     "frases": [tr("{n} no dice mucho. Se queda, que ya es bastante.")]},
    {"id": "ambicioso", "nombre": tr("ambicioso"), "nombre_f": tr("ambiciosa"), "charla": 1.0, "reparto": 1.2, "encargo": 1.0, "golpe": 1.4,
     "frases": [tr("{n}: «Con otra cabeza al mando, {banda} llegaría mucho más lejos». Y lo deja ahí.")]},
    {"id": "prudente", "nombre": tr("prudente"), "nombre_f": tr("prudente"), "charla": 1.2, "reparto": 1.0, "encargo": 0.8, "golpe": 0.6,
     "frases": [tr("{n} te pregunta por tu gente y te dice que te cuides.")]},
]

_APUROS = [
    {"id": "alquiler", "nombre": tr("{n} no llega al alquiler de este mes."), "euros": 250, "lealtad": 9},
    {"id": "madre", "nombre": tr("{n} tiene a su madre en el hospital y necesita dinero."), "euros": 400, "lealtad": 14},
    {"id": "apuesta", "nombre": tr("{n} perdió una apuesta con quien no debía."), "euros": 300, "lealtad": 8},
    {"id": "moto", "nombre": tr("A {n} se le ha roto la moto, y sin moto no trabaja."), "euros": 180, "lealtad": 7},
]

# lo que se prepara antes del golpe al jefe
_PREPARATIVOS = [
    {"id": "rutina", "nombre": tr("Vigilar la rutina del jefe"), "tipo": "vigilar", "segundos": 45, "euros": 0, "horas": 0, "suma": 14, "sospecha": 8,
     "ayuda": tr("Se juega: vigilas de lejos, sin que te vean, hasta saber a qué horas está solo.")},
    {"id": "guardias", "nombre": tr("Comprar a uno de sus guardaespaldas"), "euros": 1500, "horas": 1, "suma": 15, "sospecha": 14, "ayuda": tr("Esa noche habrá uno menos a su lado. Nunca se sabe si se irá de la lengua.")},
    {"id": "armas", "nombre": tr("Esconder armas cerca"), "euros": 900, "horas": 2, "suma": 11, "sospecha": 10, "ayuda": tr("Los tuyos no llegarán con las manos vacías.")},
    {"id": "promesas", "nombre": tr("Prometer un reparto mejor"), "euros": 0, "horas": 2, "suma": 9, "sospecha": 16, "ayuda": tr("No cuesta dinero, pero lo oye mucha gente.")},
    {"id": "salida", "nombre": tr("Tener lista una salida"), "euros": 400, "horas": 1, "suma": 6, "sospecha": 3, "ayuda": tr("Suma poco y casi no levanta sospechas.")},
]

# cómo es cada banda: lo que valora (robo, disparo, escape) y con quién se lleva mal. La que no esté tiene lo suyo, fijo en cada partida
_PERFILES = [
    {"id": "calaveras", "valora": ["disparo"], "enemigas": ["lagartos"], "lema": tr("En el puerto mandan los que no se arrugan.")},
    {"id": "lagartos", "valora": ["escape", "robo"], "enemigas": ["calaveras"], "lema": tr("Rápidos, callados y siempre con una salida.")},
    {"id": "barrenos", "valora": ["disparo"], "enemigas": ["tiburones"], "lema": tr("Gente de mina: hacen ruido y lo saben.")},
    {"id": "tiburones", "valora": ["robo"], "enemigas": ["barrenos"], "lema": tr("Donde huelen dinero, muerden.")},
    {"id": "cuervos", "valora": ["escape"], "enemigas": ["tiburones"], "lema": tr("De noche, en moto y sin dejar rastro.")},
]

RANGOS, ENCARGOS, CARACTERES, APUROS, PREPARATIVOS, PERFILES = [], [], [], [], [], []
_LISTAS = (("banda_ajena_rangos", RANGOS, _RANGOS), ("banda_ajena_encargos", ENCARGOS, _ENCARGOS), ("banda_ajena_caracteres", CARACTERES, _CARACTERES),
           ("banda_ajena_apuros", APUROS, _APUROS), ("banda_ajena_preparativos", PREPARATIVOS, _PREPARATIVOS), ("banda_ajena_perfiles", PERFILES, _PERFILES))


def configurar(datos):
    """Pone al día las listas con lo de los datos y los mods. Una sección vacía o que falta vale lo de serie."""
    for seccion, lista, serie in _LISTAS:
        v = [x for x in datos.get(seccion) or [] if isinstance(x, dict) and x.get("id")]
        lista[:] = v or [dict(x) for x in serie]
    RANGOS.sort(key=lambda r: num(r, "puntos"))


def num(d, k, serie=0.0):
    """Un número de una entrada de los datos, o el de serie si falta o está mal."""
    try:
        return float(d.get(k, serie))
    except (TypeError, ValueError):
        return float(serie)


def de(lista, ident):
    return next((x for x in lista if x.get("id") == ident), None)


def y_lista(cosas):
    """«a, b y c»."""
    cosas = [str(x) for x in cosas if x]
    return cosas[0] if len(cosas) == 1 else tr("{a} y {b}").format(a=", ".join(cosas[:-1]), b=cosas[-1]) if cosas else ""


configurar({})
