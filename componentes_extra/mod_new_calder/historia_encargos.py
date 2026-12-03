"""New Calder, 1929: los encargos y la vida de la ciudad (capítulo 77, misiones sueltas nca1 a nca6).

Seis trabajos que no dependen del bando: la carrera de contrabandistas de la Cala, el reparto de leche con ron, la
partitura robada de Ottavio, una boda en San Rocco, el combate amañado del gimnasio Il Martello (decisión nc_combate:
perder o ganar) y los recados del Centro Español.
"""
from comun import D, _dec, si, ir, SCARANO


def misiones():
    return [
        # ------------------------------------------------------------------------------------ la carrera de la Cala
        {"id": "nca1", "titulo": "La carrera de la Cala", "capitulo": 77, "contacto": "Maeve", "lugar": "nc_cala", "requiere": ["nc07"],
         "resumen": "Los contrabandistas de los Patios se juegan quién es el más rápido de New Calder, y Maeve Kinnane ha apostado por ti.",
         "pasos": [
             D(("Maeve", "Cada luna nueva, los conductores del contrabando corren desde la Cala hasta Gull Point y vuelta. El que gana, carga el primero toda la temporada."),
               ("Maeve", "He apostado por ti contra mi propio hermano. Si pierdes, Fergus no me deja en paz hasta Navidad. Así que no pierdas."),
               ("Dani", "En Puerto Bravo corríamos con las motos del puerto por el espigón. Esto no puede ser muy distinto, salvo por los tiros."),
               ("Maeve", "Aquí no hay tiros en la carrera, es una cuestión de honor. Los tiros vienen después, si alguien hace trampa.")),
             {"tipo": "carrera", "lugar": "nc_cala", "puntos": ["nc_vagon", "nc_cocheras", "nc_destileria_gull", "nc_paseo", "nc_cala"], "rivales": 3, "velocidad": 12,
              "texto": "Gana la carrera: pasa por el vagón abandonado, las cocheras de los tranvías, la Destilería del Faro y el Paseo de Gull Point, y vuelve el primero a la Cala del Contrabando."},
             D(("Maeve", "¡Primero! Fergus me debe una semana de fregar la barra. Esta noche cantas conmigo en El Trébol, aunque desafines."),
               ("Narrador", "Los otros conductores te dan la mano uno a uno. En la Cala, eso vale más que un contrato firmado ante notario."))],
         "recompensa": {"dinero": 700}},
        # ------------------------------------------------------------------------------------ leche con ron
        {"id": "nca2", "titulo": "Leche de la mañana", "capitulo": 77, "contacto": "Nunzia", "lugar": "nc_cerveceria", "requiere": ["nc07"], "vehiculo_libre": True,
         "resumen": "Nunzia reparte su whisky en botellas de leche. Hoy su lechero tiene la gripe, y los clientes no perdonan.",
         "pasos": [
             D(("Nunzia", "Mi lechero tiene la gripe, y mis clientes no pueden esperar. Cada mañana reciben sus botellas de leche, y la mitad no lleva leche."),
               ("Nunzia", "Las de tapón azul son leche de verdad, para los niños. Las de tapón rojo, para sus padres. No las confundas, que una vez pasó y aún me lo recuerdan."),
               ("Tano", "El reparto lo hacía yo de pequeño. Primero la farmacia, luego la sastrería y al final el hotel del muelle. El boticario es el que más pide."),
               ("Nunzia", "La camioneta está en la puerta. Y si te para la policía, eres el lechero, y la leche está muy buena. Nada más.")),
             {"tipo": "robar", "lugar": "nc_cerveceria", "modelo": "nc_reparto", "nombre": "la camioneta de la leche de Saltmarsh", "abierto": True,
              "texto": "Sube a la camioneta de reparto de leche, aparcada en la puerta de la Cervecería Hoffstadt."},
             {"tipo": "ruta", "puntos": ["nc_farmacia", "nc_sastreria", "nc_pension", "nc_cerveceria"], "limite": 420,
              "texto": "Reparte las botellas en la Farmacia Benedetti, la Sastrería Ferrante y el Hotel Marlowe, y vuelve a la Cervecería Hoffstadt en siete minutos."},
             D(("Nunzia", "Todas repartidas y ni una queja. El boticario dice que esta leche le cura el reúma. Es la primera vez que le creo."),
               ("Tano", "Mañana repito yo. Pero si te sobra una de tapón rojo, sabes dónde encontrarme."))],
         "recompensa": {"dinero": 400}},
        # ------------------------------------------------------------------------------------ la partitura de Ottavio
        {"id": "nca3", "titulo": "La partitura de Ottavio", "capitulo": 77, "contacto": "Ottavio", "lugar": "nc_limones", "requiere": ["nc07"],
         "resumen": "Alguien le ha robado a Ottavio la partitura de una canción que aún no ha estrenado. Él sabe quién, por los pasos.",
         "pasos": [
             D(("Ottavio", "Me han robado una canción. La escribí al dictado para el muchacho que me pasa las partituras a limpio. Ahora ha desaparecido de mi atril."),
               ("Ottavio", "Fue el trompetista nuevo. Arrastra el pie izquierdo y huele a brillantina barata. Está en la barra, haciendo como que no sabe nada."),
               ("Dani", "¿Y para qué quiere un trompetista una canción de piano que no puede tocar?"),
               ("Ottavio", "Para venderla como suya. En Gull Point hay una tienda de discos que paga bien por canciones nuevas. Síguele y verás adónde va.")),
             {"tipo": "seguir", "lugar": "nc_limones", "destino": "nc_gramofono", "persona": "el trompetista",
              "texto": "Sigue al trompetista desde El Jardín de Limones sin que te descubra. Guíate por sus pasos."},
             {"tipo": "recoger", "lugar": "nc_gramofono", "objeto": "la partitura de Ottavio",
              "texto": "El trompetista ha entrado en Discos El Gramófono de Oro. Recupera la partitura antes de que la venda."},
             ir("nc_limones", "Vuelve a El Jardín de Limones y devuélvele la partitura a Ottavio."),
             D(("Narrador", "El trompetista sale corriendo por la puerta trasera de la tienda, sin sombrero y sin canción. El dependiente te mira como si nada hubiera pasado."),
               ("Ottavio", "La reconozco por el papel: está doblado por donde yo lo doblo. Gracias. Esta canción no la iba a firmar nadie más que yo."),
               ("Ottavio", "Te la tocaré esta noche. Se llama Limones en otoño. La escribí pensando en la gente que llega en barco y no sabe si va a volver."))],
         "recompensa": {"dinero": 500}},
        # ------------------------------------------------------------------------------------ la boda en San Rocco
        {"id": "nca4", "titulo": "Una boda en San Rocco", "capitulo": 77, "contacto": "Aurelio", "lugar": "nc_panaderia", "requiere": ["nc07"],
         "resumen": "La hija del panadero Sorrentino se casa en San Rocco, y don Aurelio es el padrino. Un pretendiente despechado ha jurado impedirlo.",
         "pasos": [
             D(("Aurelio", "La hija de Sorrentino, el panadero, se casa hoy. Yo soy el padrino, y en Piccola Irpinia un padrino responde de la boda con su vida."),
               ("Aurelio", "Hay un muchacho irlandés de los muelles que estaba enamorado de ella. Ella eligió a un italiano que hace pan. Él no lo ha aceptado."),
               ("Aurelio", "Dicen que viene a la iglesia con sus amigos. No quiero muertos en una boda, que trae mala suerte. Acompaña a la novia y que nadie le toque el velo.")),
             {"tipo": "escoltar", "lugar": "nc_panaderia", "destino": "nc_san_rocco", "persona": "la novia",
              "texto": "Acompaña a la novia desde la Panadería Sorrentino hasta la Iglesia de San Rocco."},
             {"tipo": "eliminar", "lugar": "nc_san_rocco", "ya": True, "texto": "El pretendiente y sus amigos esperan en la escalinata de San Rocco. Dales un escarmiento sin matar al pretendiente.",
              "enemigos": [{"n": 3, "clase": "nc_kinnane", "tipo": "Amigo del pretendiente", "arma": "punos"},
                           {"n": 1, "clase": "nc_kinnane", "tipo": "Pretendiente despechado", "arma": "punos", "intimidar": True, "salud": 80}]},
             D(("Narrador", "El pretendiente se sienta en un escalón con el labio partido y llora como un niño. La novia entra en la iglesia sin una mancha en el vestido."),
               ("Aurelio", "Bien hecho. Nadie ha muerto y la novia está guapa. En mi tierra eso se llama un milagro, y aquí, una buena tarde de trabajo."),
               ("Aurelio", "Quédate al banquete. Hay pasta al horno, vino que no existe y una tarta de tres pisos. Al chico irlandés también le guardaremos un trozo."))],
         "recompensa": {"dinero": 650}},
        # ------------------------------------------------------------------------------------ el combate amañado
        {"id": "nca5", "titulo": "El combate amañado", "capitulo": 77, "contacto": "Tano", "lugar": "nc_gimnasio", "requiere": ["nc07"],
         "resumen": "Tano Scarano ha apostado fuerte a que pierdes un combate en el gimnasio Il Martello. Tú decides si te dejas caer.",
         "pasos": [
             D(("Tano", "Esta noche hay combate en Il Martello, y el boxeador de los muelles se ha roto la mano. Les he dicho que tú le sustituyes."),
               ("Tano", "Tu rival es el campeón del barrio, un panadero con brazos de remo. Todo Saltmarsh ha apostado por él, y yo también. Por mucho."),
               ("Tano", "Así que en el tercer asalto te caes. Bien caído, que parezca de verdad. Te llevas tu parte y todos contentos."),
               ("Dani", "¿Y si no me apetece caerme? En Puerto Bravo decimos que el que se tumba en la barca no pesca nada.")),
             _dec("nc_combate", "Tano quiere que pierdas el combate en el tercer asalto. ¿Qué haces?",
                  ("Dejarte caer", "Cobras la parte de Tano y los Scarano quedan contentos, pero en el gimnasio sabrán que te vendiste.",
                   "En el tercer asalto bajas la guardia. El panadero no se lo cree ni él. Caes a la lona con mucho arte.",
                   {"dinero": 500, "banda": SCARANO, "banda_puntos": 10}),
                  ("Ganar el combate", "Peleas en serio. Si ganas, el barrio te respeta, pero Tano pierde su apuesta y no lo olvidará.",
                   "Subes al cuadrilátero con los puños en alto. Tano, desde la primera fila, se pasa el dedo por el cuello.",
                   {"fama": 4, "banda": SCARANO, "banda_puntos": -15})),
             si(D(("Narrador", "El árbitro cuenta hasta diez. Tú miras el techo del gimnasio y oyes a Tano reír y cobrar en la primera fila."),
                  ("Tano", "Qué caída, qué arte. Ni en el cine. Toma tu parte, y la próxima vez te dejo ganar, que también se apuesta a eso.")), "nc_combate", 1),
             si(ir("nc_loteria", "Lleva los boletos de Tano a la Banca de apuestas El Trébol de Cuatro Hojas, en el Centro, y cobra su apuesta."), "nc_combate", 1),
             si(D(("Narrador", "El encargado de la banca cuenta los billetes dos veces y mira tu ceja partida. No pregunta nada: en New Calder nadie pregunta nada."),
                  ("Narrador", "Con el sobre de Tano bajo el abrigo vuelves a la calle. Saltmarsh entero ha perdido su apuesta, y tú lo sabías desde el principio.")), "nc_combate", 1),
             si({"tipo": "eliminar", "lugar": "nc_gimnasio", "ya": True, "texto": "Gana el combate: tumba al campeón del barrio a puñetazos, sin armas.",
                 "enemigos": [{"n": 1, "clase": "nc_scarano", "tipo": "Campeón del barrio", "arma": "punos", "intimidar": True, "salud": 140}]}, "nc_combate", 2),
             si(D(("Narrador", "El campeón levanta la mano y se rinde en el quinto asalto. El gimnasio entero se pone en pie, menos Tano, que rompe sus boletos."),
                  ("Tano", "Me has costado una fortuna. Pero tienes un gancho que ya quisiera mi padre. La próxima vez, avísame y apuesto por ti.")), "nc_combate", 2)],
         "recompensa": {"dinero": 600}},
        # ------------------------------------------------------------------------------------ recados del Centro Español
        {"id": "nca6", "titulo": "Recados para el Centro Español", "capitulo": 77, "contacto": "Chema", "lugar": "nc_centro_espanol", "requiere": ["nc01"],
         "resumen": "El Centro Español prepara la fiesta de la Virgen del Puerto, y a Chema le han encargado los recados. Como siempre, se los pasa a otro.",
         "pasos": [
             D(("Chema", "En el Centro Español preparan la fiesta de la Virgen del Puerto, como en casa. Me han encargado los recados, y yo te los encargo a ti."),
               ("Chema", "Hay que pasar por la Casa de Comidas La Coruñesa a por las empanadas, por la Escuela nocturna a por los farolillos y por Socorros Mutuos a por la bandera."),
               ("Dani", "¿Y tú qué vas a hacer mientras tanto, Chema? Porque lo de mirar ya lo haces muy bien."),
               ("Chema", "Yo ensayo la jota. Alguien tiene que bailarla, y tú bailas como un ancla. Corre, que a las ocho empieza la fiesta y sin empanadas no viene nadie.")),
             {"tipo": "ruta", "puntos": ["nc_casa_comidas", "nc_academia", "nc_ong", "nc_centro_espanol"], "limite": 360,
              "texto": "Recoge las empanadas en la Casa de Comidas La Coruñesa, los farolillos en la Escuela nocturna para emigrantes y la bandera en Socorros Mutuos, y vuelve al Centro Español en seis minutos."},
             D(("Narrador", "En el Centro Español suena una gaita desafinada y huele a empanada de bonito. Hay gente de Puerto Bravo, de Galicia, de Asturias y de Cádiz."),
               ("Chema", "Mira esto. Estamos al otro lado del mar y parece la plaza del puerto en agosto. Si mi madre lo viera, lloraría de alegría y de pena a la vez."),
               ("Narrador", "Esa noche, en el diario, tu bisabuel[o|a] escribe una sola frase: hoy no he echado de menos Puerto Bravo, porque Puerto Bravo ha venido a verme."))],
         "recompensa": {"dinero": 300}},
    ]
