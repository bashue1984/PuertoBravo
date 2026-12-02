"""Opciones del juego: JSON con valores por defecto y escritura atómica."""
import json
import os

from . import rutas

POR_DEFECTO = {
    "vol_maestro": 0.8,
    "vol_efectos": 1.0,
    "vol_ambiente": 0.6,
    "vol_musica": 0.5,
    "vol_interfaz": 0.8,
    "musica_ambiente": True,
    "vol_ambiente_musical": 0.6,
    "pack_sonidos": "",            # subcarpeta de data/sonidos; vacío = los sonidos por defecto
    "igualar_volumen": True,       # lleva los sonidos cambiados al nivel de los originales
    "vol_sonidos": {},             # ajuste del jugador por sonido: nombre -> factor
    "adultos": False,
    "movimiento": "brujula",       # brujula | giro
    "conduccion": "asistida",      # asistida | libre
    "punteria": "completa",        # completa | manual
    "dificultad": "normal",        # facil | normal | dificil
    "direcciones": "cardinal",     # cardinal | reloj | relativa
    "anunciar_cruces": True,
    "anunciar_lugares": True,
    "anunciar_barrios": True,
    "anunciar_superficie": False,
    "piloto_gps": False,
    "piloto_estilo": "normal",     # normal | prisa | mucha_prisa | temerario: cómo conduce el piloto del GPS
    "piloto_trabajos": True,       # en los trabajos (taxi, ambulancia, autobús...), el piloto sigue solo al destino siguiente sin esperar a la Y
    "piloto_carreras_sin_parar": True,   # en las carreras, el piloto no para en los semáforos aunque lo tengas en normal (1.8.3)
    "paseo_esperar": True,         # caminando solo (la U), esperar en la acera a que pasen los vehículos y el tren (1.8.3)
    "semaforos_coche": True,       # al conducir tú, el semáforo del próximo cruce: si está en rojo o en verde
    "frenada_auto": True,
    "motor_al_subir": True,        # al subir a un vehículo, el motor arranca solo; con no, se arranca con Mayúsculas E (issue 61)
    "sucesos": True,
    "limpieza_agua": True,         # el agua limpia (issue 67): la basura que pescas va a una bolsa, el trabajo de limpieza y el agua que mejora o empeora
    "contaminadores": True,
    "mercado_negro": True,         # el mercado negro (1.8.1, tactica.py): encargos de suministro, receptadores de coches y reventa por barrio
    "aspecto_personal": True,      # la vida del protagonista (1.8.2): peluquería, barbería, estética (1.8.3) y tatuajes, el pelo que crece y lo que comenta la gente
    "cuerpo_cambia": False,        # el cuerpo cambia (1.8.2): comer mucho engorda y te hace más lento; entrenar te pone en forma y pega más
    "red_social_movil": True,      # la red social El Muelle y la aplicación de citas Brava Cita en el móvil (1.8.2)
    "varios_protagonistas": True,  # hasta tres protagonistas en la misma partida, cada uno con su dinero, sus casas y su historia (1.8.2)
    "barrios_otras_vidas": "respetar",  # respetar | rivales: el barrio de la banda de tu otra vida se respeta o se pelea como otro (1.8.3)
    "preguntar_cambio_protagonista": True,   # al cambiar de protagonista, preguntar antes si se guarda o no (1.8.3, menus_vida_prot.cambiar_a)
    "permitir_trucos": False,      # los trucos (1.8.2): la sección Trucos del móvil; la partida que los usa no gana logros (trucos.py)
    "trucos_amigos": False,        # dejar usar trucos en la partida que abres a tus amigos (trucos.py)
    "coches_a_la_vista": True,     # coches aparcados con algo de valor a la vista, sin el seguro echado o con algún golpe (tactica.py)        # a veces un barco o un camión tira basura cerca del agua donde estás: denunciarlo o encargarte tú
    "sucesos_apagados": [],        # los sucesos callejeros que no quieres que salgan, por su id (Opciones, La calle)
    "servidores": [],
    "comp_sin_interes": [],        # categorías de componentes que no quieres ver ni que te avisen: idioma, voces, documentacion, sonidos, mod              # servidores en línea guardados: nombre, dirección y huella de su certificado
    "mando_vibracion": True,
    "mando_textos": True,          # con un mando conectado, decir los botones en lugar de las teclas
    "invulnerable": False,
    "sin_policia": False,
    "baliza": True,
    "gps_voz": True,
    "sonar": True,
    "semaforos": True,
    "localizador": True,
    "voz_sapi": False,
    "voz_velocidad": 0,            # con la voz de Windows: de -10 a 10
    "voz_tono": 0,                 # de -10 a 10
    "voz_volumen": 100,            # de 0 a 100
    "detalle_voz": "normal",       # cuánto explica el juego al hablar: mucho, normal o poco
    "opciones_todas": False,       # en Opciones, ver también las opciones que ahora no tienen efecto (1.8.3, opciones_dep.py)
    "opciones_partida": "avisar",  # al cargar una partida, sus opciones de juego: avisar | recuperar (ponerlas) | no (1.8.3, opciones_dep.py)
    "guardado_por_ranura": True,
    "guardado_emergencia_aparte": True,      # el guardado de un cierre inesperado o de antes de actualizar va aparte, sin pisar la ranura (1.8.3, recuperado.py)
    "orden_lugares": "alfabetico", # la lista de lugares del móvil: alfabetico | cercania (de lo más cerca a lo más lejos)
    "dia_semana": "ambos",         # cómo se dicen los días: numero (día 22) | nombre (lunes) | ambos (lunes, día 22)
    "pasos_alternos": True,        # tus pasos, uno a cada lado (izquierda y derecha); con no, todos al centro
    "callar_sin_foco": True,       # con el juego en segundo plano no habla: no interrumpe a tu lector en otra ventana
    "act_instalar_solo": False,    # al arrancar, si hay versión nueva, se descarga e instala sin preguntar
    "comp_instalar_solo": False,   # al arrancar, los componentes nuevos de las categorías que te interesan se instalan solos   # desde la 1.7.4: cada partida en su ranura, con su guardado automático y el rápido dentro
    "historial_menus": False,      # lo que se lee al moverse por los menús también va al historial (antes de la 1.7.3, siempre)
    "historial_al_final": True,    # cada mensaje nuevo lleva el historial (Re Pág y Av Pág) al final; con no, se queda donde lo dejaste
    "vol_senales": 1.0,            # volumen propio de balizas, radar, tonos de puntería y sonidos de los lugares
    "red_upnp": True,              # al abrir tu partida, intentar abrir el puerto del router automáticamente
    "mod_enemigos": False,         # modificador: los enemigos aguantan la mitad más
    "mod_policia": False,          # modificador: los delitos cuentan la mitad más
    "mod_dinero": False,           # modificador: las misiones pagan la mitad
    "noche_por_pasos": True,       # contenido para adultos: la noche con alguien se juega paso a paso
    "escenas_directas": False,     # contenido para adultos: la noche se cuenta con escenas privadas y relatos de cada persona (escenas_privadas.py); solo en solitario
    "minijuego_laboratorio": True,  # contenido para adultos: cada tanda del laboratorio se juega con el minijuego de oído; con no, sale al momento
    "busqueda_laboratorio": "relacionan",  # nunca | relacionan | siempre: si arde un laboratorio tuyo sin ti, cuándo te busca la policía (1.8.3)
    "multas": True,                # con poca búsqueda, al cogerte puedes pagar la multa o intentar un soborno
    "fuego_amigo": True,           # tus balas y tus explosivos hieren también a tu perro, a tus guardaespaldas y a tu banda
    "aliados_policia": "defensa",  # nunca | defensa | siempre: cuándo disparan tus aliados a la policía sin que se lo ordenes (1.8.3)
    "aviso_acierto": True,         # un toque y una vibración cuando das en el blanco
    "acierto_segun_vida": False,   # el toque del acierto, más agudo cuanto menos le queda (1.8.3, ayudas_juego.py)
    "fijado_estado": "normal",     # decir cómo va el enemigo fijado: normal (al fijar y al cambiar) | poco (al fijar) | nada (solo con Inicio)
    "disparo_alterno": False,      # armas automáticas: una pulsación empieza la ráfaga y otra la para (1.8.3)
    "crucero": True,               # al volante, en la asistida: Fin fija la velocidad (1.8.3)
    "agenda_avisos": "normal",     # los avisos de la agenda: normal | pronto | solo_tuyos | nada (1.8.3, agenda.py)
    "agenda_al_cargar": True,      # al cargar la partida, decir lo que queda de hoy en la agenda
    "vista_letra": "normal",       # la ventana para baja visión (1.8.3, baja_vision.py): normal | grande | muy_grande | enorme
    "vista_colores": "clasico",    # clasico | amarillo_negro | blanco_azul | negro_blanco | blanco_negro
    "vista_ventana": "normal",     # normal | grande | completa
    "vista_estado": False,         # una línea de estado fija: salud, dinero, búsqueda, hora y GPS
    "correr_alternar": False,      # correr con una pulsación de Mayúsculas en vez de mantenerla
    "aguante_correr": "normal",    # cansarse al correr (1.8.3): normal, poco, mucho o sin cansancio (aliento.py)
    "respiracion_volumen": "normal",   # la respiración agitada al cansarte: normal, baja, alta o apagada (aliento.py)
    "respiracion_frecuencia": "normal",  # y cada cuánto se oye: normal, lenta o rápida (aliento.py)
    "caidas_moto": "normal",       # caerse de la moto al chocar (1.8.3): normal, leve, realista o sin caída (motos.py)
    "motos_calle": True,           # las motos nuevas de la 1.8.3 también por la calle, en el tráfico y aparcadas (motos.py)
    "puertas_pasajeros": True,     # las puertas de los que suben o bajan contigo, cada una desde su asiento (pasajeros.py)
    "tutorial_visto": False,
    "asistente_visto": False,      # el asistente del primer arranque ya ha salido (1.8.3, asistente.py); vuelve desde Opciones
    "velocidad_juego": 100,        # la velocidad del juego como ayuda (1.8.3, accesibilidad.py): 100 es la normal; solo baja, nunca sube
    "tiempo_extra": 100,           # más tiempo en las pruebas contra el reloj y en los minijuegos de reflejos, por ciento (1.8.3)
    "reflejos_solos": False,       # los minijuegos de reflejos que no son el centro del juego se resuelven solos, con un resultado medio (1.8.3)
    "informe_tras_fallo": True,    # tras un cierre inesperado, al volver a abrir el juego, ofrecer preparar el informe del fallo (1.8.3, informe_fallo.py)
    "fallo_avisado": "",           # la sesión del último cierre inesperado por la que ya se ha preguntado
    "radar_filtro": "todo",
    "emisora": 1,
    "radio_pausa": True,           # al bajarte o cambiar de emisora, la canción se queda en pausa y sigue luego por donde iba;
                                   # con no, la emisora sigue «sonando» sin ti, como una radio de verdad
    "ia_activa": False,            # modo IA al hablar con la gente
    "ia_servicio": "auto",         # auto | local | gemini | otro | openai | anthropic
    "ia_url_otro": "",             # dirección de un servicio compatible con OpenAI; vacío = OpenRouter
    "ia_modelo_otro": "",          # modelo de ese servicio; vacío = lo elige el juego
    "teclas_menus": False,         # las teclas cambiadas valen también en los menús y los diálogos
    "teclas": {},                  # teclas cambiadas: función original -> tecla física
    "viajes_trayecto": True,       # en taxi y autobús se oye el trayecto durante un rato; con no, se llega al momento
    "motor_sonido": "clasico",
    "sonido_marchas": "marchas",   # marchas | sin_golpe | continuo: cómo suena el motor al acelerar (foro, 1.8.1)
    "recoger_al_pasar": True,      # lo que sueltan los enemigos (dinero, armas, munición y objetos de valor) se recoge al pasar por encima; con no, con Intro
    "salida_sonido": "",           # por dónde suena el juego: vacío = la salida de Windows, siguiéndola si cambia; o el nombre de una
    "salida_extra": "",            # una segunda salida con lo mismo, para grabar o retransmitir (solo con el motor clásico)
    "eco_lugares": True,           # con el motor envolvente, cada sitio tiene su eco: calle, nave, interior, campo     # clasico | envolvente (binaural con OpenAL Soft; se aplica al abrir el juego)
    "tinnitus": False,
    "vol_vehiculos": 1.0,
    "vol_combate": 1.0,
    "vol_dialogo": 1.0,
    "sonido_mono": False,          # los dos oídos oyen lo mismo
    "sonido_holgado": False,       # con el motor clásico, un búfer de sonido más grande: quita chasquidos y cortes en equipos justos
    "atenuar_al_hablar": True,     # bajar ambiente y música mientras habla la voz
    "describir_zonas": True,       # la primera vez que entras en un barrio, lo describe
    "menu_posicion": False,        # decir «3 de 9» al moverse por los menús
    "vibracion_fuerza": 1.0,       # intensidad de la vibración del mando, de 0.2 a 1
    "voces_grabadas": True,        # en las escenas, usar las voces grabadas que haya en data/voces
    "voces_propias": True,         # con un personaje propio, generar en este equipo las frases que dicen su nombre
    "voces_idioma": "auto",        # idioma de las voces grabadas (1.8.3): auto (el del juego o, si no hay, inglés) o un código fijo: es, en, pl...
    "atraccion": "todos",          # contenido para adultos: quién te atrae
    "social_solo_atrae": False,    # en Vida social solo sale quien te atrae (Me atraen); con no, quien no te atrae sale como amistad
    "mi_genero": "x",              # contenido para adultos: cómo te ven los demás (x = no dicho)
    "vida_realista": False,        # hambre y sueño
    "combustible": False,          # los vehículos gastan combustible y hay que repostar
    "averias": False,              # pinchazos y revisiones: los vehículos se desgastan con los kilómetros
    "normas_trafico": False,       # multas y carné por puntos por saltarte semáforos o correr delante de la policía
    "defensa_propia": True,        # defenderte de quien te ataca primero no es delito, y los agentes van también a por él
    "frases_reacciones": True,     # el lector dice cuándo alguien huye o se aparta (sin saturar)
    "charla_peatones": "pocas",    # frases que se oyen al pasar junto a dos personas: nada | pocas | algunas | muchas
    "soltar_municion": True,       # los enemigos caídos sueltan munición del arma que llevaban, si tú llevas una igual
    "soltar_armas": False,         # dificultad: a veces sueltan el arma entera
    "patrullas_calle": True,       # coches patrulla que circulan aunque no te busquen
    "ambulancias": True,           # tras un tiroteo o un atropello acude una ambulancia
    "ambulancia_camilla": True,    # en el trabajo de la ambulancia, la X despliega y recoge la camilla para subir y bajar al herido (1.8.3)
    "atropellos_realistas": True,  # el atropello según la masa y la velocidad: un camión o un tren matan, una moto rompe huesos (vehiculos_calle.py)
    "coches_obstaculo": True,      # a pie, los vehículos parados no se atraviesan: se chocan como una pared de chapa, con aviso antes
    "bomberos_acuden": True,       # los restos de un vehículo que revienta arden un rato y acude un camión de bomberos a apagarlos
    "bomberos_manguera": True,     # de bombero, o en un camión de bomberos, el fuego al que acudes sigue hasta que lo apagas tú con la manguera (1.8.3)
    "helicoptero_policia": False,  # con el nivel de búsqueda más alto, un helicóptero te localiza desde el aire
    "controles_pinchos": True,     # con mucha búsqueda, la policía corta la calle por delante con un control y tira bandas de pinchos (persecucion.py)
    "perros_policia": True,        # a pie y con búsqueda alta, la policía suelta un perro que te persigue
    "unidades_especiales": True,   # con el nivel más alto: furgones blindados, lanchas en el mar y controles en las salidas de la localidad
    "radio_policia": True,         # con un escáner o en una patrulla robada, se oye la radio de la policía cuando te buscan
    "guerra_calle": False,         # modo: las bandas se ven por la calle y los barrios se conquistan peleando allí
    "gente_actua": True,           # la gente con la que hablas puede seguirte un rato, pegarte tras una discusión, denunciarte o hacerte un favor
    "ia_acciones": False,          # con el modo IA: el modelo puede proponer una acción de una lista cerrada, y el juego decide si pasa
    "pareja_convive": False,       # contenido para adultos: poder pedirle a tu pareja que se venga a vivir contigo
    "escolta_misiones": "moderado",  # las misiones se ajustan a tu escolta: no | moderado | fuerte
    "ayuda_persecucion": True,     # persecuciones: avisos más seguidos de por dónde va quien huye, cada giro, y afloja antes si te quedas atrás
    "vuelo_real": True,            # helicópteros y avionetas con altura, y travesías de verdad entre localidades; con no, como antes: un salto desde el helipuerto
    "vuelo_asistido": True,        # en una travesía, al acercarte al campo el aparato baja y se encara solo
    "vuelo_combustible": True,     # con el vuelo real, las aeronaves gastan combustible y hay que repostar
    "reconquista": "normal",       # sin conexión, las bandas vencidas intentan recuperar tus barrios: apagado | tranquilo | normal | duro
    "consecuencias": "suave",      # vida, reputación y consecuencias: apagado | suave | normal | exigente
    "impuestos_facturas": True,    # facturas de tus casas e impuestos de tus propiedades y negocios, cada cierto tiempo y con aviso
    "antecedentes": True,          # las detenciones y las multas dejan antecedentes penales, que caducan
    "vida_en_persona": True,       # la vida social se vive en persona: desde el móvil se llama, se escribe y se queda (encuentros.py)
    "idioma": "auto",              # idioma del juego: auto (el del sistema) o un código, es, en... (i18n.py); vale al reiniciar
    "horarios": "apagado",         # horarios: apagado, solo de la gente, o de la gente y de los locales
    "detenidos_banda": True,       # sacar a los tuyos cuando los detienen (1.8.3): fianza, abogado, esperar o asaltar el furgón o la comisaría (detenidos.py)
    "funerales_banda": True,       # despedir a los tuyos que caen (1.8.3): el entierro en el cementerio (funeraria.py)
    "astillero": True,             # el astillero (1.8.3): mejoras para tu barco en las náuticas (astillero.py)
    "espectaculos": True,          # teatro y conciertos (1.8.3): cartelera, funciones vividas y planes de Vida social (espectaculos.py)
    "vida_estadio": True,          # el estadio y el Atlético Bravo (1.8.1): partidos vividos, apuestas y una temporada con ascensos (estadio.py)
    "vida_universidad": True,      # la universidad (1.8.1): carreras, clases, exámenes y títulos que abren mejores trabajos (universidad.py)
    "vida_biblioteca": True,       # la biblioteca (1.8.1): audiolibros, libros para aprender y préstamos (biblioteca.py)
    "vida_museos": True,           # los museos y el cementerio (1.8.1): audioguía, planetario, citas, el oficio de conservador y la tumba del padre con sus recuerdos
    "vida_talleres": True,         # el oficio de mecánico jugado y tu propio taller (1.8.1, issue 72, talleres.py): con no, el trabajo rápido de siempre
    "taller_avisos": True,         # en un servidor, de mecánico, recibir los avisos de avería de otros jugadores (1.8.1, taller_red.py)
    "justicia_carcel": False,      # el juicio y la cárcel (1.8.1): fianza, abogado, juicio vivido, la vida en Monteferro, fugas y contactos; con no, la detención de siempre
    "ceder_negocios": True,        # ceder un negocio tuyo y devolverlo a como estaba, con su recompensa (issue 74, 1.8.2, ceder.py)
    "separacion_divorcio": True,   # al romper un matrimonio, separación y divorcio con su reparto; con no, como antes (1.8.2, divorcio.py)
    "tener_hijos": False,          # los hijos de las parejas (1.8.3, issue 78, familia.py): embarazo o adopción, crianza, custodia
    "familia_ritmo": "normal",     # cuánto duran el embarazo y las etapas de los hijos: normal, rapido o lento (familia.py)
    "familia_cuidados": "normal",  # cuánto te necesitan tus hijos: normal, poco, mucho o nada (familia.py)
    "citas_vuelven": "normal",     # Brava Cita: cuándo vuelven los perfiles que pasaste (normal, pronto, tarde o nunca) (1.8.3, issue 82)
    "mascotas_perdidas": "normal", # las mascotas perdidas de El Muelle: normal, a_menudo, poco o nunca (1.8.3, issue 82, mascotas.py)
    "confesion_misa": "esperar",   # si falta poco para la misa, el sacerdote te pide que vuelvas al terminar (esperar) o te confiesa igual (libre) (1.8.3, issue 82)
    "hijos_noches": "noches",      # con el contenido para adultos: buscar un bebé se decide en cada noche juntos (noches) o llega solo con los días (aparte) (1.8.3)
    "guardias_robo": False,        # los vigilantes de una misión de sigilo te persiguen al coger lo que guardaban (1.8.2, robo_guardias.py)
    "vida_iglesias": True,         # la vida en las iglesias (1.8.1): misa, confesión, fiestas, coro, boda por la iglesia y, por el lado oscuro, el cepillo y la congregación
    "boda_iglesia_casados": True,  # casarse por la iglesia también después de la boda civil, con su ceremonia aparte (1.8.3)
    "trabajos_mundo": True,        # la mina de Monteferro, el campo de Villaseca con su parcela y el ferry a las islas (1.8.1, trabajos_mundo.py)
    "pareja_familiar": True,       # relaciones sentimentales aptas para todos: conocerse, citas, compromiso, convivir y boda
    "citas_interactivas": False,   # al llegar a una cita, elegir cómo pasar el rato y si pagáis a medias; con Escape, irte sin gastar
    "oficio_policia": False,       # modo: poder ingresar en la policía y trabajar de agente
    "policia_guia": True,          # de servicio: avisos de distancia, pitido del rastro y recordatorios al parar a un conductor (1.8.3, agente.py)
    "caza_pistas": True,           # cazarrecompensas: los vecinos dan pistas y la zona del GPS se estrecha con el tiempo (1.8.3, recompensas.py)
    "radio_coches": True,          # en un servidor, oír floja la emisora del juego que lleva el vehículo de otro jugador que está cerca
    "reconectar": True,            # en un servidor: si se corta o se reinicia, esperar y volver a entrar solo, con la partida tal cual
    "reconectar_minutos": 10,      # cuánto se le espera como mucho
    "red_nombre": "",              # cómo te ven tus amigos; vacío = el nombre de tu personaje
    "red_puerto": 47810,
    "red_ultima": "",              # última dirección a la que te uniste
    "comp_auto": True,             # buscar componentes nuevos al arrancar: idiomas, voces, packs... (solo avisa)
    "act_auto": True,              # buscar una versión nueva al arrancar (solo avisa)
    "act_fuente": "servidor",      # servidor | github | ambas | personalizada
    "act_url": "",                 # dirección de version.json para la fuente personalizada
}

OPCIONES = {
    "movimiento": ["brujula", "giro"],
    "conduccion": ["asistida", "libre"],
    "piloto_estilo": ["normal", "prisa", "mucha_prisa", "temerario"],
    "dia_semana": ["ambos", "numero", "nombre"],
    "orden_lugares": ["alfabetico", "cercania"],
    "punteria": ["completa", "manual"],
    "dificultad": ["facil", "normal", "dificil"],
    "direcciones": ["cardinal", "reloj", "relativa"],
    "radar_filtro": ["todo", "lugares", "vehiculos", "personas", "objetos", "marcadores"],
    "fijado_estado": ["normal", "poco", "nada"],
    "agenda_avisos": ["normal", "pronto", "solo_tuyos", "nada"],
    "vista_letra": ["normal", "grande", "muy_grande", "enorme"],
    "vista_colores": ["clasico", "amarillo_negro", "blanco_azul", "negro_blanco", "blanco_negro"],
    "vista_ventana": ["normal", "grande", "completa"],
    "atraccion": ["todos", "mujeres", "hombres"],
    "mi_genero": ["x", "h", "m"],
    "charla_peatones": ["nada", "pocas", "algunas", "muchas"],
    "reconquista": ["apagado", "tranquilo", "normal", "duro"],
    "consecuencias": ["apagado", "suave", "normal", "exigente"],
    "horarios": ["apagado", "gente", "todo"],
    "escolta_misiones": ["no", "moderado", "fuerte"],
    "act_fuente": ["servidor", "github", "ambas", "personalizada"],
    "motor_sonido": ["clasico", "envolvente"],
    "sonido_marchas": ["marchas", "sin_golpe", "continuo"],
    "aguante_correr": ["normal", "poco", "mucho", "sin"],
    "respiracion_volumen": ["normal", "baja", "alta", "apagada"],
    "respiracion_frecuencia": ["normal", "lenta", "rapida"],
    "caidas_moto": ["normal", "leve", "realista", "sin"],
    "opciones_partida": ["avisar", "recuperar", "no"],
    "aliados_policia": ["defensa", "nunca", "siempre"],
    "busqueda_laboratorio": ["relacionan", "nunca", "siempre"],
    "barrios_otras_vidas": ["respetar", "rivales"],
    "familia_ritmo": ["normal", "rapido", "lento"],
    "familia_cuidados": ["normal", "poco", "mucho", "nada"],
    "hijos_noches": ["noches", "aparte"],
    "citas_vuelven": ["normal", "pronto", "tarde", "nunca"],
    "mascotas_perdidas": ["normal", "a_menudo", "poco", "nunca"],
    "confesion_misa": ["esperar", "libre"],
    "ia_servicio": ["auto", "local", "gemini", "otro", "openai", "anthropic"],
}


class Config:
    def __init__(self, archivo=None):
        self.archivo = archivo or rutas.archivo_config("config")
        self.v = {k: (dict(v) if isinstance(v, dict) else v) for k, v in POR_DEFECTO.items()}
        self.cargar()

    def cargar(self):
        try:
            from . import cifrado
            origen = self.archivo
            if not os.path.exists(origen):                # opciones guardadas con la otra forma (antes o después de compilar)
                base = os.path.splitext(origen)[0]
                origen = next((base + e for e in (".json", rutas.EXT_CONFIG) if os.path.exists(base + e)), origen)
            datos = cifrado.leer_json(origen)
            if not isinstance(datos, dict):                   # editado a mano y no es un objeto: como si no hubiera (1.8.3)
                raise ValueError("config no es un objeto")
            for k, val in datos.items():
                if k in POR_DEFECTO and isinstance(val, type(POR_DEFECTO[k])):
                    self.v[k] = val
                elif k in POR_DEFECTO and isinstance(POR_DEFECTO[k], float) and isinstance(val, (int, float)):
                    self.v[k] = float(val)
            for k, ops in OPCIONES.items():
                if self.v[k] not in ops:
                    self.v[k] = POR_DEFECTO[k]
        except (OSError, ValueError):
            pass

    def guardar(self):
        try:
            from . import cifrado
            v = dict(self.v)
            v.update(getattr(self, "temporales", {}))            # lo que se ha cambiado solo para esta sesión no se guarda
            cifrado.escribir_json(self.archivo, v, sangria=2)          # protegido en el juego compilado
        except OSError:
            pass

    # Lo que es tuyo y no una preferencia: no se toca al restablecer las opciones de serie.
    CONSERVAR = ("idioma", "servidores", "red_nombre", "red_ultima", "act_url", "ia_url_otro", "ia_modelo_otro", "ia_servicio", "tutorial_visto",
                "asistente_visto", "fallo_avisado")

    def restablecer(self):
        """Todas las opciones como vienen de serie, menos lo de CONSERVAR."""
        guardado = {k: self.v[k] for k in self.CONSERVAR if k in self.v}
        self.v = {k: (dict(v) if isinstance(v, dict) else list(v) if isinstance(v, list) else v) for k, v in POR_DEFECTO.items()}
        self.v.update(guardado)

    def __getitem__(self, k):
        return self.v[k]

    def __setitem__(self, k, val):
        self.v[k] = val
