"""New Calder, 1929: el martes negro, los seis finales y el epílogo en el presente.

- Capítulo 75, «El martes negro»: nc08 a nc11 (el crac de octubre de 1929, Chema en la comisaría de Briggs, el libro de
  cuentas de Pell y la noche en que el Consorcio Halvorsen llega por mar).
- Capítulo 76, «El jefe de la ciudad»: los seis finales, ncf1 a ncf6. Sus condiciones se reparten todas las
  combinaciones posibles de decisiones sin solaparse: en cada partida hay un final, y solo uno.
- Capítulo 78, «Lo que quedó en el baúl»: nce1, de vuelta en la notaría de Puerto Bravo, con un diálogo de herencia
  distinto según el final (los mismos `si_cruce` que el final).

Las condiciones de los finales están en FINALES, para que el epílogo use exactamente las mismas.
"""
from comun import D, _dec, si, cruce, ir

# Los tratos de las tres ramas: solo se juega una, así que solo uno de ellos llega a tomarse
TRAIDOR = ["nc_trato_v:2", "nc_trato_s:2", "nc_trato_k:2"]
LEAL = ["nc_trato_v:1", "nc_trato_s:1", "nc_trato_k:1"]

# Las condiciones de cada final (si_cruce y, si hace falta, si_cruce_min). Cada combinación de decisiones cumple una sola.
FINALES = {
    "ncf1": {"si_cruce": ["nc_libro:1", "nc_chema:2"]},                          # el libro al periódico y Chema apartado
    "ncf2": {"si_cruce": ["nc_libro:3"] + TRAIDOR, "si_cruce_min": 2},           # te quedas el libro y jugaste para ti
    "ncf3": {"si_cruce": ["nc_libro:2", "nc_callery:1"]},                        # el libro a Callery, que se fía de ti
    "ncf4": {"si_cruce": ["nc_libro:2", "nc_callery:2", "nc_callery:3"], "si_cruce_min": 2},  # el libro a Callery, que no se fía
    "ncf5": {"si_cruce": ["nc_libro:1", "nc_chema:1"]},                          # el libro al periódico y la ciudad para Chema
    "ncf6": {"si_cruce": ["nc_libro:3"] + LEAL, "si_cruce_min": 2},              # te quedas el libro, leal a tu familia
}


def _cond(paso, final):
    """El paso (o la misión) con las condiciones de ese final."""
    return dict(paso, **{k: list(v) if isinstance(v, list) else v for k, v in FINALES[final].items()})


def misiones():
    return martes_negro() + finales() + [epilogo()]


# ------------------------------------------------------------------------------------ capítulo 75: el martes negro
def martes_negro():
    c = {"capitulo": 75}
    return [
        dict(c, id="nc08", titulo="El martes negro", contacto="Isaac", lugar="nc_sentinel", requiere=["nc07"],
             requiere_alguna=[["nv3", "ns3", "nk3"]],
             resumen="Veintinueve de octubre de 1929: la bolsa se hunde, el Banco Mercantil cierra sus puertas e Isaac Lowenthal necesita llegar a la caja fuerte antes que Pell.",
             pasos=[
                 D(("Narrador", "El teletipo de la redacción no para de escupir papel. En la calle, los vendedores de periódicos gritan una sola palabra: crac. Es martes, y nadie sabe aún lo negro que va a ser."),
                   ("Isaac", "La bolsa de Nueva York se ha hundido esta mañana, y el Banco Mercantil ha cerrado a mediodía. Hay mil personas en la puerta pidiendo sus ahorros a gritos."),
                   ("Isaac", "Pell tenía todo su dinero en acciones, y ahora no tiene nada. Un hombre arruinado vende lo que sea, y lo único que le queda para vender es esta ciudad."),
                   ("Isaac", "El director del banco me debe un favor. Me deja entrar por la puerta de atrás a por los papeles de Pell, pero solo no llego vivo entre esa multitud. Acompáñame.")),
                 si(D(("Narrador", "Antes de salir llega un recado de Lucia Varrone: la familia tenía en el Mercantil el dinero de tres años de ron. Si ves algo con su nombre, que se lo lleves a ella."),
                   ("Dani", "Si los Varrone se quedan sin dinero, Piccola Irpinia se va a llenar de cuchillos. Vamos al banco, Isaac, que hoy no espera nadie.")), "nc_bando", 1),
                 si(D(("Narrador", "Antes de salir llega un recado de Nunzia Scarano: la caja de las cervecerías estaba en el Mercantil. Que nadie se entere en Saltmarsh de que no queda ni para el hielo."),
                   ("Dani", "Saltmarsh sin dinero es un barril de pólvora con la mecha corta. Vamos al banco, Isaac, que hoy no espera nadie.")), "nc_bando", 2),
                 si(D(("Narrador", "Antes de salir llega un recado de Maeve Kinnane: la paga de los estibadores estaba en el Mercantil. Fergus ha jurado que la sacará aunque sea a puñetazos."),
                   ("Dani", "Si los estibadores no cobran, mañana arde el puerto entero. Vamos al banco, Isaac, que hoy no espera nadie.")), "nc_bando", 3),
                 {"tipo": "escoltar", "lugar": "nc_sentinel", "destino": "nc_banco", "persona": "Isaac Lowenthal",
                  "texto": "Acompaña a Isaac desde la Redacción de The Calder Sentinel hasta el Banco Mercantil de New Calder, entre la multitud del Centro."},
                 {"tipo": "eliminar", "lugar": "nc_banco", "ya": True, "texto": "Los policías de Briggs están vaciando la caja fuerte para Pell. Que no se lleven los papeles.",
                  "enemigos": [{"n": 4, "clase": "nc_policia_briggs"}]},
                 {"tipo": "recoger", "lugar": "nc_banco", "objeto": "la carpeta de hipotecas del concejal Pell", "texto": "Recoge la carpeta de Pell en el despacho del director del Banco Mercantil."},
                 {"tipo": "policia", "nivel": 1, "texto": "Alguien ha avisado a Briggs de que salís del banco con papeles. Despista a la patrulla."},
                 ir("nc_sentinel", "Vuelve con Isaac a la Redacción de The Calder Sentinel."),
                 D(("Isaac", "Mira esto: Pell ha hipotecado su mansión, sus acciones y hasta la silla del concejo. Y el que le prestó el dinero firma con una sola palabra: Halvorsen."),
                   ("Dani", "La H de aquella tarjeta del Hotel Marlowe. Así que el Consorcio ya es dueño de Pell, y solo le falta ser dueño de lo demás."),
                   ("Isaac", "Exacto. Y Pell tiene prisa: si no le entrega la ciudad antes del invierno, se queda en la calle. Va a apretar a las tres familias hasta que revienten."),
                   ("Isaac", "Esto no basta para un titular. Me falta lo que de verdad lo tumba: el libro donde apunta cada soborno. Si te enteras de dónde lo guarda, avísame el primero."))],
             recompensa={"dinero": 1500}),

        dict(c, id="nc09", titulo="Chema", contacto="Chema", lugar="nc_casa_ugarte", requiere=["nc08"],
             requiere_alguna=[["nv5", "ns5", "nk5"]],
             resumen="El capitán Briggs ha detenido a Chema Lago para que delate a tu familia. Hay que sacarlo de la comisaría antes de que hable.",
             pasos=[
                 D(("Narrador", "En la Casa de Huéspedes Ugarte, el sombrero de Chema está en el suelo del recibidor, aplastado. Remedios lo recoge y le quita el polvo con la mano, despacio."),
                   ("Remedios", "Se lo han llevado esta mañana, tres policías de Briggs. Ni orden ni nada. Chema les ha dicho de todo, como siempre, y le han dado con la porra delante de mis huéspedes."),
                   ("Remedios", "Quieren que cante lo de tu familia, todo lo que habéis hecho estos meses. Y ese chico es valiente, pero el miedo no avisa. Ve a por él antes de que le rompan."),
                   ("Remedios", "Ya lo dicen en el puerto: amigo en la cárcel, ancla en el fondo. O lo subes tú, o se hunde contigo.")),
                 {"tipo": "dar", "arma": "nc_revolver", "balas": 24},
                 ir("nc_comisaria", "Ve a la Comisaría central de New Calder, en el Centro."),
                 D(("Briggs", "Mira quién viene a visitar a su amigo el bocazas. Dime una cosa: ¿cuánto vale para ti un chico de Puerto Bravo que no sabe callarse?"),
                   ("Dani", "Más de lo que tú vas a cobrar en toda tu vida, Briggs. Suéltalo y aquí no ha pasado nada."),
                   ("Briggs", "Pell me paga por saber cosas, y el chico aún no me ha dicho ninguna. Muchachos, a ver si a este de aquí se le suelta antes la lengua.")),
                 {"tipo": "eliminar", "lugar": "nc_comisaria", "ya": True, "texto": "Los policías de Briggs sacan las porras y los revólveres. Abre paso hasta los calabozos.",
                  "enemigos": [{"n": 4, "clase": "nc_policia_briggs"}, {"n": 1, "clase": "nc_policia_briggs", "tipo": "Sargento de Briggs", "salud": 130}]},
                 D(("Chema", "¡Ya era hora! Les he dicho que eras un fantasma, que no existías. No sé si se lo han creído, pero me han pegado como si sí."),
                   ("Chema", "No he cantado nada, te lo juro por mi madre y por el puerto de Puerto Bravo. Sácame de aquí antes de que vuelva ese malnacido con más gente.")),
                 {"tipo": "policia", "nivel": 2, "texto": "Toda la comisaría os busca. Despista a la policía de Briggs con Chema."},
                 ir("nc_casa_ugarte", "Vuelve con Chema a la Casa de Huéspedes Ugarte."),
                 D(("Remedios", "Mírale la cara, pobre. Siéntate, Chema, que te pongo un caldo. Y tú no te vayas, que esto hay que hablarlo."),
                   ("Chema", "Escucha. Esta ciudad se está comiendo a sí misma, y nuestro barrio está en medio. Los Bravos no tienen a nadie que les defienda. Yo podría hacerlo."),
                   ("Chema", "Dame el Barrio de los Bravos. Que lo lleve yo, en tu nombre. Sé que hablo mucho, pero hoy he aguantado. Eso también cuenta, ¿no?"),
                   ("Remedios", "Piénsalo bien. El que reparte el pan se queda con el mejor trozo. Y el que no reparte, se queda solo con el hambre.")),
                 _dec("nc_chema", "Chema te pide el Barrio de los Bravos para llevarlo en tu nombre. ¿Qué haces con él?",
                      ("Confiar en Chema y darle el barrio", "Chema será tu mano derecha y el jefe del Barrio de los Bravos. Si algún día te vas, la ciudad puede quedarse en sus manos.",
                       "Le pones la mano en el hombro y le dices que el barrio es suyo. Chema se queda callado por primera vez desde que lo conoces.", {"fama": 2, "animo": 5}),
                      ("Apartarlo del negocio", "Chema se queda fuera: lo proteges, pero no manda nada. No le gustará, y quien se siente apartado acaba buscando otra mesa.",
                       "Le dices que el barrio lo llevas tú. Chema asiente sin mirarte, coge su sombrero aplastado y sale a la calle sin despedirse.", {"animo": -3}))],
             recompensa={"dinero": 2000}),

        dict(c, id="nc10", titulo="El libro de cuentas de Pell", contacto="Ottavio", lugar="nc_limones", requiere=["nc09"],
             resumen="Ottavio, el pianista ciego del Jardín de Limones, ha oído dónde guarda Pell el libro con todos sus sobornos.",
             pasos=[
                 D(("Narrador", "El Jardín de Limones está casi vacío. Ottavio toca algo lento, con la mano izquierda sola. Cuando entras, deja de tocar sin volver la cabeza."),
                   ("Ottavio", "Te conozco por los pasos. Pisas como la gente del mar, como si el suelo se moviera. Siéntate, que lo que te voy a contar no se toca en el piano."),
                   ("Ottavio", "Anoche vino Pell con su secretario. Se creen que un ciego tampoco oye. Hablaron de un libro de tapas verdes, en la caja de la biblioteca de su mansión."),
                   ("Ottavio", "Ahí apunta cada sobre que ha pagado: a Briggs, a los jueces, a las tres familias. Y lo que el Consorcio le ha pagado a él. Con ese libro, la ciudad entera cambia de dueño.")),
                 {"tipo": "sigilo", "lugar": "nc_mansion_pell", "guardias": 4, "objeto": "el libro de cuentas de tapas verdes",
                  "texto": "Entra en la Mansión Pell, en Ashford Hill, y llega a la biblioteca sin que te oigan los guardias. Agáchate con la X y no corras."},
                 D(("Narrador", "Al abrir la caja suena una campanilla escondida. Un motor arranca en el patio: es la limusina de Pell, que sale con las hojas que arrancó del libro esta misma tarde."),
                   ("Pell", "¡Que no salga nadie de esta casa! Y a mí llevadme al muelle de Halvorsen, deprisa, que esas hojas valen más que la mansión entera.")),
                 {"tipo": "perseguir", "lugar": "nc_mansion_pell", "modelo": "nc_limusina", "nombre": "la limusina del concejal Pell", "salud": 260, "limite": 300,
                  "texto": "Alcanza la limusina de Pell antes de que llegue a los muelles y destrózala. Tienes cinco minutos."},
                 {"tipo": "recoger", "aqui": True, "objeto": "las hojas arrancadas del libro de Pell", "texto": "Recoge las hojas del libro, que han salido volando de la limusina."},
                 ir("nc_limones", "Vuelve al Jardín de Limones con el libro completo."),
                 D(("Ottavio", "Huele a gasolina y a papel. Lo tienes, ¿verdad? Pell ha escapado a pie, pero sin el libro no es más que un hombre gordo con un sombrero caro."),
                   ("Isaac", "Lo sabía. Lo sabía desde el primer día. Dámelo y mañana sale en primera página: el concejal que vendió New Calder, con sus nombres y sus fechas."),
                   ("Callery", "Ese libro es una prueba federal, Lowenthal, no un titular. Con él meto a Pell y a Halvorsen en una celda, y a Briggs con ellos.")),
                 si(D(("Callery", "Tú y yo tenemos un trato desde hace semanas, y lo has cumplido. Dámelo a mí y te prometo que tu nombre no sale en ninguna página."),
                   ("Isaac", "Una promesa federal vale lo que dura un juez honrado en esta ciudad, agente. Que lo piense bien antes de fiarse.")), "nc_callery", 1),
                 si(D(("Callery", "Me dijiste que no a la cara, y eso por lo menos fue honrado. Pero no te voy a prometer nada: si me lo das, lo uso contra todos."),
                   ("Isaac", "Por lo menos ella lo dice a la cara. En esta ciudad eso ya es casi una virtud, aunque no sirva para dormir tranquilo.")), "nc_callery", 2),
                 si(D(("Callery", "Llevas semanas dándome pistas falsas. Lo sé desde la segunda. Dame el libro y quizá olvide que me tomaste por tonta, aunque no te lo aseguro."),
                   ("Isaac", "Vaya. Así que llevabas tiempo jugando con la federal. Me alegro de no haberte contado nunca nada importante.")), "nc_callery", 3),
                 D(("Ottavio", "Yo no veo nada y lo oigo todo. Y lo que oigo es que con ese libro también se puede callar a toda la ciudad. Elige bien, que esto suena una vez."),
                   ("Ottavio", "Yo no te veré la cara cuando elijas. Pero oiré tus pasos al salir de aquí, y sabré si pesan más o menos que cuando entraste.")),
                 _dec("nc_libro", "Tienes el libro de cuentas de Pell, con cada soborno de New Calder. ¿Qué haces con él?",
                      ("Dárselo a Isaac, para el periódico", "Sale en The Calder Sentinel: Pell cae a la vista de todos y la ciudad se queda sin dueño. Lo que pase después dependerá de quién te acompañe.",
                       "Isaac aprieta el libro contra el pecho y sale corriendo hacia la redacción, sin abrigo y sin sombrero.", {"fama": 4}),
                      ("Dárselo a la agente Callery", "La ley federal: Callery irá a por Pell y a por Halvorsen. Si se fía de ti, cerrará los ojos con lo tuyo; si no, irá también a por ti.",
                       "Callery guarda el libro en su cartera de piel y te mira un buen rato antes de darte las gracias.", {"fama": 2}),
                      ("Quedártelo", "El libro se queda contigo y con él puedes chantajear a toda la ciudad: para tu familia, o solo para ti.",
                       "Te guardas el libro dentro del abrigo. Isaac y Callery se miran, y por una vez están de acuerdo en algo: no te van a perdonar.", {"fama": -3}))],
             recompensa={"dinero": 2500}),

        dict(c, id="nc11", titulo="La noche del Consorcio", contacto="Remedios", lugar="nc_casa_ugarte", requiere=["nc10"],
             resumen="Halvorsen ya no espera a Pell: esta noche trae a sus hombres por mar para quedarse con el Barrio de los Bravos y con la Cala del Contrabando.",
             pasos=[
                 D(("Remedios", "Han venido los pescadores de la Gaviota Negra a avisar: hay tres barcos sin luces fondeados frente a la Cala. No son de ron, son de hombres con armas."),
                   ("Remedios", "Halvorsen ya no espera a que Pell le firme nada. Viene a coger la ciudad por las malas, y empieza por lo más pobre, que es lo que menos se defiende: nosotros."),
                   ("Remedios", "Yo me quedo aquí con los huéspedes y con el cucharón. Tú defiende la Plazuela de los Bravos y luego baja a la Cala. Mar de fondo, pecho firme.")),
                 si(D(("Lucia", "Mi padre manda a sus mejores pistoleros al Barrio de los Bravos. No lo hace por cariño: si cae vuestro barrio, el siguiente es Piccola Irpinia."),
                      ("Aurelio", "Yo llegué a esta ciudad de niño, en un barco de vela, sin nada. Ningún forastero con traje me la va a quitar ahora que soy viejo. Ve delante, que te cubrimos.")), "nc_bando", 1),
                 si(D(("Nunzia", "Tano y los destiladores ya están en la Plazuela, con las escopetas. No me des las gracias: Halvorsen quiere mis alambiques, y antes los vuelo yo."),
                      ("Tano", "Mi padre murió por culpa de Pell y de los que le pagan. Esta noche se lo cobro a los que le pagan. Tú ve delante, que yo no fallo.")), "nc_bando", 2),
                 si(D(("Fergus", "Los muchachos del muelle bajan contigo a la Cala. Te di mi palabra, y mi palabra vale más que los barcos de ese Halvorsen."),
                      ("Maeve", "Yo me quedo en El Trébol curando a los heridos. Vuelve enter[o|a], que aún te debo una canción y no me gusta deber nada.")), "nc_bando", 3),
                 si(D(("Chema", "El barrio es mío porque tú me lo diste, y nadie me lo quita. Los chicos del Centro Español están armados y esperan tu señal."),
                   ("Remedios", "Mírale, qué serio. Quien recibe confianza crece un palmo. Vigila que no le crezca también la boca, que la tiene grande de serie.")), "nc_chema", 1),
                 {"tipo": "eliminar", "lugar": "nc_plaza_bravos", "texto": "Ve a la Plazuela de los Bravos y echa a los hombres del Consorcio Halvorsen del barrio.",
                  "enemigos": [{"n": 5, "clase": "nc_halvorsen"}]},
                 si(D(("Narrador", "Entre los muertos de la Plazuela hay un papel doblado con el plano del barrio. La letra es de Chema. Alguien le ha pagado por dibujar dónde duermes."),
                      ("Remedios", "El que se siente apartado acaba buscando otra mesa. Te lo dije. Ahora no hay tiempo de llorarlo: la Cala, corre.")), "nc_chema", 2),
                 si({"tipo": "eliminar", "lugar": "nc_casa_ugarte", "texto": "Gracias al plano de Chema, otro grupo del Consorcio va a por la Casa de Huéspedes Ugarte. Protege a Remedios.",
                     "enemigos": [{"n": 3, "clase": "nc_halvorsen"}]}, "nc_chema", 2),
                 {"tipo": "eliminar", "lugar": "nc_cala", "texto": "Baja a la Cala del Contrabando, en los Patios del Ferrocarril, y acaba con los hombres que desembarcan de los barcos de Halvorsen.",
                  "enemigos": [{"n": 6, "clase": "nc_halvorsen"}, {"n": 1, "clase": "nc_halvorsen", "tipo": "Capitán del Consorcio", "salud": 150}]},
                 D(("Narrador", "Al amanecer, dos de los tres barcos levan anclas y se van. En la arena de la Cala queda un hombre alto, con abrigo largo, que no se ha manchado los zapatos en toda la noche."),
                   ("Halvorsen", "Muy bien. Ha defendido usted un barrio de pescadores con mucho valor. Pero el valor se acaba, y el dinero del Consorcio no se acaba nunca."),
                   ("Halvorsen", "Pell ya no me sirve. Así que hablaremos usted y yo cuando sepa qué va a hacer con esta ciudad. Le doy tres días."),
                   ("Remedios", "Tres días. En Puerto Bravo decimos que el mar da tres avisos y al cuarto se lleva la barca. Ya has oído los tres. Ahora te toca a ti."))],
             recompensa={"dinero": 3000}),
    ]


# ------------------------------------------------------------------------------------ capítulo 76: los seis finales
def finales():
    base = {"capitulo": 76, "requiere": ["nc11"]}
    return [
        _cond(dict(base, id="ncf1", titulo="La mesa de las tres familias", contacto="Isaac", lugar="nc_sentinel",
                   resumen="El libro de Pell sale mañana en primera página. Briggs quiere parar las rotativas, y las tres familias esperan a ver quién manda después.",
                   final_titulo="New Calder: la mesa de las tres familias",
                   final="The Calder Sentinel publica el libro de Pell en tres entregas y la ciudad entera lo lee en los tranvías. Pell dimite, Briggs acaba en una celda federal y Halvorsen se marcha "
                         "en el primer vapor hacia el norte. Don Aurelio, Nunzia Scarano y Fergus Kinnane firman la paz en una mesa del Centro Español, y desde entonces cualquier pleito entre ellos "
                         "se resuelve allí, con tu bisabuel[o|a] en la cabecera: nadie manda en New Calder sin pasar por esa mesa. Isaac gana un premio de periodismo; Ottavio toca en la firma; "
                         "Chema se gana la vida en el puerto y no vuelve a hablarte; Remedios guarda el mantel con las firmas en un cajón de la Casa Ugarte.",
                   pasos=[
                       D(("Isaac", "La primera página ya está compuesta. Los nombres de cada soborno, con sus fechas. Las rotativas arrancan a medianoche."),
                         ("Isaac", "Briggs lo sabe. Viene con sus hombres a romper las máquinas, y si lo consigue, mañana no hay periódico y pasado mañana no hay libro.")),
                       {"tipo": "eliminar", "lugar": "nc_sentinel", "ya": True, "texto": "Los policías de Briggs entran en la Redacción de The Calder Sentinel. Que no toquen las rotativas.",
                        "enemigos": [{"n": 5, "clase": "nc_policia_briggs"}, {"n": 1, "clase": "nc_policia_briggs", "tipo": "Capitán Harlan Briggs", "salud": 160, "intimidar": True}]},
                       D(("Briggs", "Está bien, está bien. Me rindo. Pero que conste en tu periódico, Lowenthal, que yo solo cobraba. Los que pagaban son peores que yo."),
                         ("Isaac", "Constará, Briggs. Con nombre y apellido, como todo lo demás. Ahora ve al Centro Español, que te esperan las tres familias.")),
                       ir("nc_centro_espanol", "Ve al Centro Español de New Calder, en el Barrio de los Bravos. Las tres familias esperan en la sala de baile."),
                       D(("Aurelio", "Pell ha caído y Halvorsen se va. Ahora alguien tiene que decir dónde acaba cada barrio, o mañana nos estamos matando otra vez."),
                         ("Nunzia", "Y ese alguien no va a ser un Varrone, don Aurelio. Ni una Scarano, que yo también sé contar. Tiene que ser quien no tiene apellido en esta guerra."),
                         ("Fergus", "Por mí, quien trajo el libro. Me ha tratado con honor desde el primer día. Si se sienta en la cabecera, yo firmo."),
                         ("Dani", "Pues firmemos. Cada uno en su barrio, la Cala para todos, y si hay pleito, se trae a esta mesa antes que a la calle.")),
                       D(("Narrador", "Ottavio toca en el piano viejo del Centro Español mientras firman. Remedios saca la mejor vajilla. Alguien hace una foto con magnesio, y el fogonazo deja a todos ciegos un instante."),
                         ("Remedios", "Mira tú por dónde. Viniste con una maleta y un paisano bocazas, y ahora tres familias te piden la venia. Barco que no navega, no llega a puerto.")),
                       {"tipo": "dar", "dinero": 2000}],
                   recompensa={"dinero": 6000}), "ncf1"),

        _cond(dict(base, id="ncf2", titulo="El dueño de New Calder", contacto="Pell", lugar="nc_mansion_pell",
                   resumen="Tienes el libro y nunca has jugado para nadie más que para ti. Es el momento de cobrárselo a toda la ciudad, empezando por Pell.",
                   final_titulo="New Calder: el dueño de New Calder",
                   final="Con el libro de Pell en una caja del Banco Mercantil, New Calder entera trabaja para tu bisabuel[o|a]: Pell firma lo que le dictan, Briggs cobra de una sola mano, Halvorsen paga por "
                         "irse sin escándalo y las tres familias pagan por seguir existiendo. La familia que te acogió ya no existe. Lucia, Nunzia y Fergus se van de la ciudad o se callan; "
                         "Isaac no consigue que nadie le publique nada; Callery pide el traslado; Chema y Remedios dejan de hablarte. Tu bisabuel[o|a] se hace más ric[o|a] que nadie en New Calder, y en una casa "
                         "enorme de Ashford Hill escribe, de noche, cartas a Puerto Bravo que nunca envía.",
                   pasos=[
                       D(("Pell", "Así que el libro lo tiene usted. Y no se lo ha dado ni al periódico ni a la federal. Bien. Usted y yo podemos ser socios, y que se maten los demás."),
                         ("Dani", "Socios no, Pell. Usted firma lo que yo le diga, y yo no le doy el libro a Isaac. Ese es todo el trato."),
                         ("Pell", "Es usted peor que Halvorsen. Bueno, peor es mejor, en esta ciudad. Pero su familia no lo va a consentir: ya saben que juega para usted.")),
                       si(D(("Lucia", "Te enseñé los números de mi familia y los has usado para robarnos. Mi padre y yo vamos a por ti con todos nuestros hombres. Es lo único que nos queda."),
                         ("Dani", "Tú querías apartar a tu padre, Lucia. Yo solo he llegado antes. Que vengan todos, que en el Caffè hay sitio de sobra.")), "nc_bando", 1),
                       si({"tipo": "eliminar", "lugar": "nc_caffe_varrone", "texto": "Los Varrone saben que les has traicionado. Ve al Caffè Varrone, en Piccola Irpinia, y acaba con ellos antes de que acaben contigo.",
                           "enemigos": [{"n": 5, "clase": "nc_varrone"}, {"n": 2, "clase": "nc_varrone_duro"}]}, "nc_bando", 1),
                       si(D(("Nunzia", "Te di de comer en mi casa y te fuiste con mis alambiques. Mi marido murió por una traición. No voy a enterrar a mi hijo por otra."),
                         ("Dani", "Entonces no lo mandes a por mí, Nunzia. Porque esta vez no habrá nadie a quien culpar más que a ti misma.")), "nc_bando", 2),
                       si({"tipo": "eliminar", "lugar": "nc_casa_scarano", "texto": "Los Scarano saben que les has traicionado. Ve a la Casa Scarano, en Saltmarsh, y acaba con sus hombres antes de que acaben contigo.",
                           "enemigos": [{"n": 5, "clase": "nc_scarano"}, {"n": 2, "clase": "nc_scarano_duro"}]}, "nc_bando", 2),
                       si(D(("Fergus", "Te di mi palabra y tú me diste la tuya. La mía valía algo. Ven al Almacén Nueve, que esto lo arreglamos como se arregla en los muelles."),
                         ("Dani", "Allí estaré, Fergus. Tu palabra valía mucho. Por eso me ha salido tan cara de romper.")), "nc_bando", 3),
                       si({"tipo": "eliminar", "lugar": "nc_almacen_9", "texto": "Los de Kinnane saben que les has traicionado. Ve al Almacén Nueve, en los Muelles del Este, y acaba con ellos antes de que acaben contigo.",
                           "enemigos": [{"n": 5, "clase": "nc_kinnane"}, {"n": 2, "clase": "nc_estibador"}]}, "nc_bando", 3),
                       {"tipo": "policia", "nivel": 2, "texto": "Briggs todavía no sabe que ahora cobra de ti. Despista a sus patrullas."},
                       ir("nc_mansion_pell", "Vuelve a la Mansión Pell, en Ashford Hill. Halvorsen te espera allí."),
                       D(("Halvorsen", "He perdido muchas partidas en muchas ciudades, pero nunca contra un emigrante con una maleta. Le felicito. Dígame su precio por dejarme ir sin escándalo."),
                         ("Dani", "Su precio es irse en el primer vapor, Halvorsen. Y que el Consorcio no vuelva a pisar New Calder mientras yo viva."),
                         ("Pell", "Ya está. Firmado. La ciudad es suya. Espero que le guste tanto como me gustaba a mí, que no era nada.")),
                       {"tipo": "dar", "dinero": 10000}],
                   recompensa={"dinero": 8000}), "ncf2"),

        _cond(dict(base, id="ncf3", titulo="La ley de Callery", contacto="Callery", lugar="nc_federales",
                   resumen="Callery tiene el libro y se fía de ti. Esta noche se detiene a Pell y a Halvorsen, y la agente necesita a alguien que no le falle.",
                   final_titulo="New Calder: la ley de Callery",
                   final="Callery detiene a Pell y a Halvorsen la misma noche, y el juicio federal llena los periódicos de todo el país. Briggs cae con ellos. Del nombre de tu bisabuel[o|a] no se dice "
                         "una palabra: la agente cumple su trato. Con el dinero de aquellos años compras, a nombre de una sociedad limpia, las destilerías que nadie quiere, y esperas. En 1933 se acaba "
                         "la Ley Seca y la tuya es la primera marca de licor legal de New Calder. Tu familia de entonces sigue en su barrio, sin guerras; Isaac escribe un libro; Ottavio toca en la "
                         "inauguración; Remedios es la primera socia que no paga nada.",
                   pasos=[
                       D(("Callery", "Tengo la orden firmada por un juez de fuera, de los que Pell no compró. Esta noche detengo a Pell y a Halvorsen. Y tú vas a estar a mi lado."),
                         ("Callery", "Halvorsen tiene un pasaje en el vapor de Europa de las cinco. Sus hombres guardan el muelle. Si sube a ese barco, no lo vuelve a ver nadie."),
                         ("Dani", "¿Y lo mío, agente? Yo también salgo en ese libro, en alguna página."),
                         ("Callery", "En ninguna que yo vaya a leer en voz alta. Hice un trato contigo y lo cumpliste. Yo también cumplo los míos.")),
                       {"tipo": "eliminar", "lugar": "nc_muelle_vapor", "texto": "Ve al Muelle de los vapores de Europa y acaba con los hombres del Consorcio que protegen a Halvorsen.",
                        "enemigos": [{"n": 6, "clase": "nc_halvorsen"}]},
                       D(("Halvorsen", "Una agente sola y un emigrante. Qué país tan raro. Muy bien, me rindo. Mis abogados son más caros que esta ciudad entera."),
                         ("Narrador", "Mientras Callery le pone las esposas, una limusina arranca al fondo del muelle. Pell ha venido a despedir a su socio y ahora intenta escapar.")),
                       {"tipo": "perseguir", "lugar": "nc_muelle_vapor", "modelo": "nc_limusina", "nombre": "la limusina del concejal Pell", "salud": 240, "limite": 300,
                        "texto": "Alcanza la limusina de Pell antes de que salga de la ciudad y destrózala. Tienes cinco minutos."},
                       ir("nc_destileria_gull", "Pell está detenido. Ve a la Destilería del Faro, en Gull Point, donde Callery quiere verte una última vez."),
                       D(("Callery", "Pell y Halvorsen ya están en un tren federal. Briggs también. He oído que has comprado esta destilería a nombre de una sociedad muy limpia."),
                         ("Dani", "La ley no va a durar siempre, agente. Cuando se acabe, alguien tendrá que hacer licor decente y pagar impuestos. Prefiero ser yo."),
                         ("Callery", "Entonces nos volveremos a ver en una inspección de hacienda. Y esa vez no pienso cerrar los ojos. Suerte con el negocio."),
                         ("Ottavio", "He venido a oír cómo suena una destilería vacía. Suena a futuro. Ponle un nombre bonito a la botella, que yo no la veré pero la beberé.")),
                       {"tipo": "dar", "dinero": 3000}],
                   recompensa={"dinero": 7000}), "ncf3"),

        _cond(dict(base, id="ncf4", titulo="Sangre en Gull Point", contacto="Callery", lugar="nc_federales",
                   resumen="Callery tiene el libro, pero no se fía de ti. Ahora todos te buscan: la ley, el Consorcio y las familias que salen en sus páginas.",
                   final_titulo="New Calder: sangre en Gull Point",
                   final="La noche de Gull Point dura hasta el amanecer y deja el muelle de las atracciones ardiendo sobre el agua. Callery detiene a Pell con el libro, pero no a tu bisabuel[o|a]: "
                         "no le quedan hombres para hacerlo. Halvorsen se va de la ciudad y Briggs aparece flotando en la Cala. Tu bisabuel[o|a] queda al mando de lo que sobrevive, con una cicatriz "
                         "en la cara y la pistola siempre en el cajón. Tu familia de entonces te debe la vida y te teme; la familia rival jura que algún día se cobrará la deuda. Remedios cierra la "
                         "Casa Ugarte un año entero; Ottavio deja de tocar en el Jardín de Limones.",
                   pasos=[
                       D(("Callery", "Gracias por el libro. Con él tengo a Pell, a Briggs y a medio concejo. Y también a ti, en tres páginas distintas."),
                         ("Callery", "No me mires así. Nunca te fiaste de mí y yo nunca me he fiado de ti. Te doy una noche de ventaja porque me trajiste esto. Después voy a por ti."),
                         ("Dani", "Una noche en esta ciudad es mucho tiempo, agente. Ya lo verá."),
                         ("Narrador", "Antes de que llegues a la puerta, la noticia ya corre: el libro está en manos federales y tu nombre sale en él. Todas las familias que aparecen en sus páginas te culpan a ti.")),
                       {"tipo": "eliminar", "lugar": "nc_paseo", "texto": "Te esperan en el Paseo de la playa de Gull Point: el Consorcio, la policía de Briggs y los que se sienten traicionados. Sobrevive.",
                        "enemigos": [{"n": 3, "clase": "nc_halvorsen"}, {"n": 3, "clase": "nc_policia_briggs"}, {"n": 2, "clase": "nc_scarano"}, {"n": 2, "clase": "nc_kinnane"}]},
                       {"tipo": "eliminar", "lugar": "nc_atracciones", "texto": "Los últimos se han hecho fuertes en el Muelle de las atracciones. Termina esto de una vez.",
                        "enemigos": [{"n": 3, "clase": "nc_varrone_duro"}, {"n": 2, "clase": "nc_estibador"}, {"n": 1, "clase": "nc_halvorsen", "tipo": "Lugarteniente de Halvorsen", "salud": 160}]},
                       {"tipo": "policia", "nivel": 3, "texto": "Callery ha cumplido su palabra: amanece y va a por ti. Despista a los federales."},
                       ir("nc_casa_ugarte", "Vuelve a la Casa de Huéspedes Ugarte."),
                       D(("Remedios", "Siéntate, que te curo eso. No te muevas. Te va a quedar una cicatriz en la cara, de esas que se ven desde la otra punta del muelle."),
                         ("Remedios", "Has ganado, eso dicen. Mandas en lo que queda. Pero escucha a esta vieja: quien siembra plomo no cosecha pan. Alguien vendrá a cobrarse lo de esta noche."),
                         ("Dani", "Que venga. Esta pistola se queda en el cajón, cargada, por si acaso. Y que nadie la toque mientras yo viva.")),
                       {"tipo": "dar", "dinero": 2000}],
                   recompensa={"dinero": 5000}), "ncf4"),

        _cond(dict(base, id="ncf5", titulo="El regreso del vapor", contacto="Chema", lugar="nc_casa_ugarte",
                   resumen="El libro va al periódico, y Chema ya manda en el Barrio de los Bravos. Quizá sea el momento de dejarle la ciudad y volver a casa.",
                   final_titulo="New Calder: el regreso del vapor",
                   final="The Calder Sentinel publica el libro y Pell cae; Halvorsen se marcha sin nada que comprar. Chema Lago se queda con el Barrio de los Bravos y con la parte de tu bisabuel[o|a] "
                         "en el negocio, y durante años manda dinero cada mes a Puerto Bravo, sin fallar ni uno. Tu bisabuel[o|a] vuelve en un mercante, de noche y sin anotarse en ninguna lista, "
                         "y con aquel dinero compra una casa en el puerto que todavía es de tu familia. Desde allí, por carta, sigue siendo quien decide en New Calder. Remedios se queda con sus "
                         "huéspedes; Isaac dirige el periódico; las tres familias respetan el barrio de Chema porque saben quién está detrás.",
                   pasos=[
                       D(("Chema", "Isaac tiene el libro y lo saca mañana. Pero Briggs y los que quedan de Halvorsen van a por él esta noche. Yo llevo a mis chicos; tú lleva a Isaac."),
                         ("Chema", "Y luego hablamos tú y yo. Que tengo algo que decirte y no sé cómo, y eso a mí no me pasa nunca.")),
                       {"tipo": "escoltar", "lugar": "nc_casa_ugarte", "destino": "nc_sentinel", "persona": "Isaac Lowenthal",
                        "texto": "Acompaña a Isaac desde la Casa de Huéspedes Ugarte hasta la Redacción de The Calder Sentinel."},
                       {"tipo": "eliminar", "lugar": "nc_sentinel", "ya": True, "texto": "Los últimos policías de Briggs y hombres del Consorcio esperan en la puerta del periódico. Que Isaac llegue a las rotativas.",
                        "enemigos": [{"n": 3, "clase": "nc_policia_briggs"}, {"n": 3, "clase": "nc_halvorsen"}]},
                       D(("Isaac", "Las rotativas ya giran. Mañana New Calder sabrá quién la vendía. Gracias. No sé qué vas a hacer ahora, pero hazlo lejos de Briggs."),
                         ("Dani", "Lo haré lejos de todos, Isaac. Escribe bien lo que pasó, que algún día alguien de mi familia querrá leerlo.")),
                       ir("nc_plaza_bravos", "Ve a la Plazuela de los Bravos. Chema te espera."),
                       D(("Chema", "Te lo digo de una vez: vete a casa. A Puerto Bravo. Aquí ya no te queda nada que ganar y te quedan muchos que te quieren muerto."),
                         ("Chema", "Yo llevo el barrio, y tu parte del negocio te la mando cada mes. Sin fallar ni uno. Te lo juro por el puerto en el que nacimos los dos."),
                         ("Dani", "Te creo, Chema. Hace unos meses no te habría creído ni la hora. Pero hoy sí. Cuida de Remedios, y no hables más de la cuenta."),
                         ("Chema", "Eso no te lo puedo jurar, que ya me conoces. Lo demás, sí, por estas y por el puerto.")),
                       ir("nc_muelle_vapor", "Ve al Muelle de los vapores de Europa. Sale un mercante hacia España esta noche."),
                       D(("Narrador", "El mercante huele a carbón y a naranjas. Remedios ha venido a despedirte con una tartera de comida y un pañuelo que no usa, porque ella no llora en público."),
                         ("Remedios", "Te fuiste de Puerto Bravo sin nada y vuelves con los bolsillos llenos. Que no se te olvide lo que costó. Y saluda a mi hermana, si sigue viva."),
                         ("Ottavio", "He venido a oír cómo suena tu barco. Suena a despedida, como todos. Llévate la foto del Jardín. Así alguien se acordará de este ciego allí lejos.")),
                       {"tipo": "dar", "dinero": 3000}],
                   recompensa={"dinero": 6000}), "ncf5"),

        _cond(dict(base, id="ncf6", titulo="El precio del silencio", contacto="Ottavio", lugar="nc_limones",
                   resumen="Te has quedado el libro para proteger a tu familia. Pell lo quiere de vuelta a cualquier precio, y alguien en esta ciudad va a pagar ese precio.",
                   final_titulo="New Calder: el precio del silencio",
                   final="Pell aparece muerto en la biblioteca de su mansión y el juez dice que fue el corazón. Halvorsen, sin socio y sin libro, se retira de New Calder. La familia a la que sirve tu bisabuel[o|a] "
                         "se queda con la ciudad, y tu bisabuel[o|a] es su sombra: no sale en ninguna foto, no firma ningún papel, pero nada se decide sin consultarle. El libro queda cerrado con la "
                         "llave de latón de la bodega de la Casa Ugarte, y mientras está cerrado nadie en New Calder se atreve a levantar la voz. Isaac se queda sin su historia; Callery se rinde y se va; "
                         "Remedios guarda el secreto en su bodega sin preguntar nunca qué hay dentro.",
                   pasos=[
                       D(("Ottavio", "Pell ha venido esta mañana con dos hombres nuevos, de los de Halvorsen. No ha tocado el piano. Ha dicho tu nombre tres veces, y la tercera ya no era para hablar."),
                         ("Ottavio", "Si quieres proteger a tu familia, tienes que llegar antes que ellos. Pell está en su mansión, rodeado de guardias, esperando a que alguien le traiga tu cabeza.")),
                       {"tipo": "eliminar", "lugar": "nc_mansion_pell", "texto": "Ve a la Mansión Pell, en Ashford Hill, y acaba con los guardias del Consorcio y de Briggs que protegen al concejal.",
                        "enemigos": [{"n": 4, "clase": "nc_halvorsen"}, {"n": 3, "clase": "nc_policia_briggs"}]},
                       D(("Pell", "Espere, espere. Usted es una persona razonable. Deme el libro y le doy lo que quiera: dinero, un barrio, un puesto en el concejo."),
                         ("Dani", "No quiero nada suyo, Pell. Quiero que mi familia duerma tranquila. Y mientras ese libro exista, usted nunca la va a dejar dormir."),
                         ("Narrador", "Pell se lleva la mano al pecho, se apoya en la mesa de la biblioteca y cae sobre la alfombra. El corazón, dirá mañana el juez. Nadie le contradice.")),
                       {"tipo": "policia", "nivel": 2, "texto": "Alguien ha oído los disparos en Ashford Hill. Despista a la policía."},
                       si(D(("Aurelio", "Has hecho lo que [un hijo|una hija] de esta familia habría hecho, y con más cabeza. Desde hoy, en Piccola Irpinia se te sirve el primer café."),
                            ("Lucia", "Mi padre manda, y yo llevaré los números. Pero las decisiones de verdad las tomaremos contigo, en la trastienda, donde nadie mira.")), "nc_bando", 1),
                       si(D(("Nunzia", "Pell pagó por la muerte de mi marido, y ahora Pell está muerto. No pregunto cómo. En Saltmarsh, a partir de hoy, tu palabra vale como la mía."),
                            ("Tano", "Mi madre manda en la casa. Pero si un día te hace falta alguien que no pregunte, ya sabes dónde encontrarme.")), "nc_bando", 2),
                       si(D(("Fergus", "Los muelles siguen siendo nuestros, y es gracias a ti. Mi hermana dice que tú piensas por los dos. Por una vez, tiene razón."),
                            ("Maeve", "Fergus manda, y yo canto. Pero cuando haya que decidir algo grande, la mesa del fondo del Trébol es tuya.")), "nc_bando", 3),
                       ir("nc_casa_ugarte", "Ve a la Casa de Huéspedes Ugarte y baja a la bodega con el libro."),
                       D(("Narrador", "En la bodega de Remedios hay un arcón de hierro que no se abre desde la guerra de Cuba. Metes dentro el libro de tapas verdes y cierras con la llave de latón."),
                         ("Remedios", "No me digas qué es. Quien guarda la llave guarda el secreto, y desde hoy la llave es tuya. Y toma también tu pagaré: lo que se calla no se cobra."),
                         ("Halvorsen", "He recibido su mensaje. Sin Pell y sin ese libro, aquí no tengo nada que comprar. Me marcho. Pero recuerde: el silencio también se cobra.")),
                       {"tipo": "dar", "dinero": 2500}],
                   recompensa={"dinero": 5500}), "ncf6"),
    ]


# ------------------------------------------------------------------------------------ capítulo 78: el epílogo
def epilogo():
    return {
        "id": "nce1", "titulo": "Lo que quedó en el baúl", "capitulo": 78, "contacto": "Pilar", "lugar": "ayuntamiento", "requiere": ["nc11"],
        "requiere_alguna": [["ncf1", "ncf2", "ncf3", "ncf4", "ncf5", "ncf6"]],
        "resumen": "Has cerrado el diario. La notaria Pilar Ocaña te espera con lo último que quedaba en el fondo del baúl.",
        "pasos": [
            D(("Narrador", "Cierras el diario. Huele a papel viejo y a sal. En la notaría de Puerto Bravo es otra vez el presente, y por la ventana se oye el puerto de siempre."),
              ("Pilar", "Ya lo ha terminado, ¿verdad? Se le nota en la cara. Siéntese, que en el fondo del baúl había un sobre que no le enseñé el primer día, por orden del testamento."),
              ("Encarna", "Yo me he enterado y he venido corriendo. En el bar no se habla de otra cosa. Mi abuela decía que los del Ciudad de Brava se llevaron medio puerto en la maleta.")),
            _cond(D(("Pilar", "En el sobre hay una foto: una mesa larga, tres familias y, en la cabecera, su bisabuel[o|a]. Y cartas, muchas, de bisnietos de tres apellidos distintos."),
                    ("Pilar", "Todos dicen lo mismo con otras palabras: que sus familias siguen vivas gracias a una mesa en un centro de emigrantes. Quieren conocerle, y uno viene en verano."),
                    ("Pilar", "El pagaré de Remedios lleva escrito detrás, con su letra: perdonado el día de la mesa. Por lo visto lo rompió en broma y luego lo guardó de recuerdo."),
                    ("Encarna", "Y el mechero con la V. Lucia se lo regaló, y tu bisabuel[o|a] lo usó para encender los puros de la paz. Eso no lo pone en el diario, eso lo pone en las cartas.")), "ncf1"),
            _cond(D(("Pilar", "El sobre trae un extracto de un banco de New Calder. Hay mucho dinero, más del que yo he visto en un testamento en toda mi carrera, y ahora es suyo."),
                    ("Pilar", "Y una carta sin enviar, de 1951. Dice: lo tuve todo y no me quedó nadie. Si algún día alguien de Puerto Bravo lee esto, que no haga lo que hice yo."),
                    ("Pilar", "Y el pagaré de Remedios volvió por correo, sin cobrar, con una línea escrita detrás: de ti no quiero nada, ni siquiera lo que me debes."),
                    ("Encarna", "El dinero no tiene memoria, pero la gente sí. Haz con eso algo bonito, que bastante pesó ya en aquel baúl.")), "ncf2"),
            _cond(D(("Pilar", "En el sobre hay acciones de una destilería de New Calder que aún existe. La botella lleva su apellido en la etiqueta desde 1933, y usted heredará una parte."),
                    ("Pilar", "Y una nota de una tal agente Callery, de cuando se jubiló: cumplí mi palabra, y usted la suya. Que nadie diga que en New Calder no había gente decente."),
                    ("Pilar", "El pagaré de Remedios lleva una nota: perdonado a cambio de una botella cada Navidad. Por lo visto se cumplió hasta el último año de su vida."),
                    ("Encarna", "Pues pienso pedir una caja para el bar. Con tu apellido en la botella, que se entere todo el puerto.")), "ncf3"),
            _cond(D(("Pilar", "En el diario hay una página manchada, la de la noche de Gull Point. Y en el sobre, un revólver viejo, desactivado, con un permiso de museo para usted."),
                    ("Pilar", "También hay una carta reciente, de unos nietos de una familia de New Calder. Dicen que tienen una deuda pendiente con su apellido. Quieren venir a hablar."),
                    ("Pilar", "El pagaré de Remedios está roto por la mitad y cosido con hilo de remendar redes. Lo devolvió así, para que no olvidara lo que costó aquella noche."),
                    ("Encarna", "Tranquil[o|a], que no vienen a cobrar con plomo. Vienen a cerrar la cuenta, que es distinto. Yo te acompaño, y les pongo un vino, que con vino todo se habla mejor.")), "ncf4"),
            _cond(D(("Pilar", "En el sobre está la escritura de una casa del puerto, comprada en 1930 con dinero de New Calder. La conoce: es la casa de su familia, la de toda la vida."),
                    ("Pilar", "El pariente que ha muerto era nieto de un tal Chema Lago. Su familia guardó el baúl casi cien años, esperando a que alguien de Puerto Bravo viniera a por él."),
                    ("Pilar", "El pagaré de Remedios iba dentro de la tartera de la despedida, sin cobrar. Detrás pone: para la casa del puerto. Lo perdonó para que volviera."),
                    ("Encarna", "Así que tu bisabuel[o|a] sí volvió. Y en el registro pone que no. Ya te digo yo que en este puerto los papeles mienten más que los pescadores.")), "ncf5"),
            _cond(D(("Pilar", "En el fondo del baúl había un libro de tapas verdes, cerrado con un candado. La llave de latón del primer día lo abre. No lo he abierto: eso le toca a usted."),
                    ("Pilar", "Dentro están los nombres de toda una ciudad, y lo que cada uno pagó. Ya no queda nadie vivo de ellos. Pero hay museos y periodistas que darían mucho por leerlo."),
                    ("Pilar", "El pagaré de Remedios estaba atado a la llave de latón. Se lo devolvió con ella, sin cobrar: lo que se calla no se cobra, decía."),
                    ("Encarna", "Tu bisabuel[o|a] guardó ese silencio toda la vida. Ahora decides tú si se sigue guardando o si, por fin, se cuenta.")), "ncf6"),
            ir("bar_gaviota", "Ve al Bar La Gaviota con Encarna. Te invita a algo."),
            D(("Encarna", "Siéntate, que esta la pago yo. Por tu bisabuel[o|a], que se fue en un vapor con una maleta y volvió en un baúl, aunque fuera casi cien años después."),
              ("Narrador", "El pagaré de Remedios vuelve al fondo del baúl, junto al diario y la foto de Ottavio. Hay deudas que nunca se cobran, y por eso precisamente se guardan."),
              ("Encarna", "Todos venimos de alguien que se fue o de alguien que se quedó. Y los dos tuvieron miedo, y los dos fueron valientes. Eso es lo que hay en los baúles."),
              ("Pilar", "Y si algún día alguien de New Calder llama a esta notaría, les diré que aquí sigue la familia. Que el puerto no olvida a los suyos."))],
        "recompensa": {"dinero": 3000},
    }
