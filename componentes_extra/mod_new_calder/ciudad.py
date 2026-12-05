"""La ciudad de New Calder en 1929: el mapa, sus barrios y lugares, la puerta del baúl en Puerto Bravo, los bandos, las
armas y los coches de época, la iglesia, el taller, las carreras, la comida y los peces.

Lo escribe en el mod el generador (crear.py). Las misiones están aparte (historia_*.py).
"""
from comun import ARMAS, VEHICULOS, KINNANE, MAPA, SCARANO, VARRONE, L, P, clon, lugar


# ======================================================================================== el mapa
def mapa():
    return {
        "id": MAPA, "tipo": "ciudad", "nombre": "New Calder", "epoca": 1929, "transporte": False, "trafico": 5, "peatones": 7,
        "nombre_objeto": "Disco de pizarra",
        "guia_llegada": GUIA_LLEGADA,
        "avenidas": ["Avenida del Calder", "Avenida Whitcombe", "Avenida de San Rocco", "Avenida Halstead", "Avenida del Ayuntamiento",
                     "Avenida Marlowe", "Avenida de los Astilleros", "Avenida Ashford", "Avenida del Faro", "Camino de Gull Point"],
        "calles": ["Calle del Hielo", "Calle de las Barricas", "Calle Delancey Norte", "Calle del Mercado", "Calle de los Emigrantes",
                   "Calle Pemberton", "Calle de las Cocheras", "Paseo de la Playa", "Calle del Rompeolas"],
        "barrios": [
            {"id": "nc_irpinia", "nombre": "Piccola Irpinia", "i": [0, 2], "j": [0, 2], "ambiente": "amb_nc_irpinia", "banda": VARRONE,
             "vehiculos": ["nc_berlina", "nc_reparto", "nc_sidecar", "bici"],
             "descripcion": "Piccola Irpinia: casas de ladrillo rojo con escaleras de incendios, ropa tendida de ventana a ventana, panaderías que abren antes del alba "
                            "y la iglesia de San Rocco. Aquí manda la Familia Varrone, y aquí nadie ha visto nunca nada.",
             "descripcion_conquistado": "Piccola Irpinia: casas de ladrillo rojo con escaleras de incendios, ropa tendida de ventana a ventana, panaderías que abren antes "
                                        "del alba y la iglesia de San Rocco. Hubo un tiempo en que esto era de los Varrone."},
            {"id": "nc_saltmarsh", "nombre": "Saltmarsh", "i": [3, 5], "j": [0, 1], "ambiente": "amb_nc_saltmarsh", "banda": SCARANO,
             "vehiculos": ["nc_hielo", "nc_reparto", "nc_berlina"],
             "descripcion": "Saltmarsh: las cervecerías que la ley cerró, fábricas de hielo y almacenes que huelen a malta. Por fuera todo está parado; por dentro, "
                            "los alambiques de la Familia Scarano no se apagan nunca.",
             "descripcion_conquistado": "Saltmarsh: las cervecerías que la ley cerró, fábricas de hielo y almacenes que huelen a malta. Los alambiques de los Scarano "
                                        "ya no son de los Scarano."},
            {"id": "nc_muelles", "nombre": "Muelles del Este", "i": [6, 8], "j": [0, 2], "ambiente": "amb_nc_muelles", "banda": KINNANE,
             "vehiculos": ["nc_hielo", "nc_reparto", "nc_berlina", "nc_sidecar"],
             "descripcion": "Muelles del Este: grúas de cadena, almacenes de madera y el muelle de los vapores de Europa. Los estibadores de Fergus Kinnane "
                            "descargan lo que dice el manifiesto, y también lo que no dice.",
             "descripcion_conquistado": "Muelles del Este: grúas de cadena, almacenes de madera y el muelle de los vapores de Europa. Los de Kinnane ya no "
                                        "deciden qué se descarga."},
            {"id": "nc_centro", "nombre": "Centro", "i": [3, 5], "j": [2, 5], "ambiente": "amb_ciudad",
             "vehiculos": ["nc_berlina", "nc_limusina", "nc_reparto", "nc_sidecar", "bici"],
             "descripcion": "El Centro de New Calder: el Ayuntamiento con su cúpula, el banco, la comisaría central, el diario The Calder Sentinel y los "
                            "escaparates de la calle del Mercado. Aquí se reparte la ciudad entre trajes caros, y no es de nadie."},
            {"id": "nc_bravos", "nombre": "Barrio de los Bravos", "i": [0, 2], "j": [3, 5], "ambiente": "amb_ciudad",
             "vehiculos": ["nc_reparto", "bici", "nc_berlina"],
             "descripcion": "El Barrio de los Bravos: calles estrechas donde viven los que llegaron de Puerto Bravo y de toda España. Se oye gallego, "
                            "asturiano y andaluz, huele a caldo y a pan de maíz, y en la Casa de Huéspedes Ugarte siempre hay una cama para quien baja del vapor."},
            {"id": "nc_ashford", "nombre": "Ashford Hill", "i": [6, 8], "j": [3, 5], "ambiente": "amb_residencial",
             "vehiculos": ["nc_limusina", "nc_berlina"],
             "descripcion": "Ashford Hill: mansiones con verja, jardines recortados y el club de campo. Aquí viven el concejal Pell, los jueces y los banqueros, "
                            "que de día defienden la ley seca y de noche beben whisky del bueno."},
            {"id": "nc_patios", "nombre": "Patios del Ferrocarril", "i": [0, 2], "j": [6, 7], "ambiente": "amb_industrial", "banda": KINNANE,
             "vehiculos": ["nc_hielo", "nc_reparto", "nc_sidecar"],
             "descripcion": "Los Patios del Ferrocarril: vías muertas, vagones oxidados, las cocheras de los tranvías y, al final, la Cala del Contrabando, "
                            "donde las goletas del ron atracan sin luces. Lo vigilan los de Kinnane.",
             "descripcion_conquistado": "Los Patios del Ferrocarril: vías muertas, vagones oxidados, las cocheras de los tranvías y la Cala del Contrabando. "
                                        "Los de Kinnane ya no vigilan las vías."},
            {"id": "nc_gull", "nombre": "Gull Point", "i": [3, 8], "j": [6, 7], "ambiente": "amb_nc_gull", "banda": VARRONE,
             "vehiculos": ["nc_berlina", "nc_limusina", "nc_sidecar", "bici"],
             "descripcion": "Gull Point: el paseo de la playa, el muelle de las atracciones con su noria, los clubs de jazz detrás de puertas sin cartel y el casino "
                            "del faro. De noche, la música se oye desde el mar. Los Varrone cobran de cada copa que se sirve.",
             "descripcion_conquistado": "Gull Point: el paseo de la playa, el muelle de las atracciones con su noria, los clubs de jazz detrás de puertas sin cartel "
                                        "y el casino del faro. De cada copa ya no cobran los Varrone."},
        ],
        "bloques": {"4,3": "plaza", "1,4": "plaza", "7,4": "hierba", "6,3": "hierba", "4,7": "arena", "5,7": "arena", "6,7": "arena", "7,7": "arena",
                    "8,7": "arena", "7,0": "muelle", "8,0": "muelle", "6,2": "muelle", "0,7": "plaza", "2,7": "plaza"},
        "casetes": [[40, 60], [150, 290], [260, 120], [330, 470], [420, 230], [500, 520], [560, 90], [610, 360], [90, 430], [220, 540]],
        "lugares": lugares_ciudad() + tranvias(),
    }


def tranvias():
    """New Calder trae su propio tranvía de 1929 (el mapa no pide el transporte de hoy): una línea que da la vuelta a la ciudad."""
    paradas = [("nc_tranvia_1", "Parada de tranvía de San Rocco", L(1, 0, "S", 62)),
               ("nc_tranvia_2", "Parada de tranvía de Saltmarsh", L(4, 0, "S", 62)),
               ("nc_tranvia_3", "Parada de tranvía de los Muelles", L(7, 1, "S", 62)),
               ("nc_tranvia_4", "Parada de tranvía de Ashford Hill", L(7, 4, "N", 62)),
               ("nc_tranvia_5", "Parada de tranvía del Faro", L(7, 6, "N", 62)),
               ("nc_tranvia_6", "Parada de tranvía de los Almacenes", L(4, 4, "S", 62)),     # la del Centro
               ("nc_tranvia_7", "Parada de tranvía de las Cocheras", L(1, 6, "N", 62)),
               ("nc_tranvia_8", "Parada de tranvía de los Emigrantes", L(1, 3, "S", 62))]
    return [lugar(i, n, "tranvia", d, "Un poste de hierro con un letrero esmaltado y un banco de madera. El tranvía amarillo da la vuelta a New Calder "
                                         "tocando la campana en cada parada.", orden=k)
            for k, (i, n, d) in enumerate(paradas, 1)]


def lugares_ciudad():
    return [
        # ---------------------------------------------------------------- Piccola Irpinia
        lugar("nc_caffe_varrone", "Caffè Varrone", "comida", L(1, 1, "S"),
              "Mesas de mármol, una cafetera de cobre del tamaño de un niño y fotos de un pueblo de montaña en las paredes. En la trastienda, don Aurelio "
              "Varrone recibe a quien viene a pedirle un favor."),
        lugar("nc_san_rocco", "Iglesia de San Rocco", "monumento", L(0, 1, "S"),
              "Una iglesia pequeña de ladrillo con un San Rocco de madera que sacan en procesión en agosto. Las velas las pagan los Varrone.", sonido="lugar_iglesia"),
        lugar("nc_panaderia", "Panadería Sorrentino", "tienda", L(1, 0, "N"),
              "Pan de pueblo, rosquillas de anís y, debajo del mostrador, botellas que no son de leche. Aquí se compra comida y se oyen cosas."),
        lugar("nc_casa_irpinia", "Piso de la calle del Hielo", "casa", L(0, 0, "E"),
              "Dos habitaciones sobre una sastrería, con estufa de carbón y una ventana a la escalera de incendios. El garaje es un patio con portón.", precio=5200, garaje=1),
        lugar("nc_gimnasio", "Gimnasio de boxeo Il Martello", "gimnasio", L(2, 0, "S"),
              "Un sótano con un cuadrilátero de lona, sacos remendados y un entrenador que fuma puros. Aquí se amañan peleas y se forjan matones."),
        lugar("nc_farmacia", "Farmacia Benedetti", "farmacia", L(2, 2, "S"),
              "Frascos de cristal y un mostrador de roble. Con receta, el boticario vende whisky medicinal: la ley lo permite."),
        lugar("nc_empenos", "Casa de empeños del Tío Nino", "empenos", L(0, 2, "E"),
              "Relojes de bolsillo, anillos de boda y un saxofón en el escaparate. El Tío Nino paga poco y no pregunta nada."),
        lugar("nc_sastreria", "Sastrería Ferrante", "ropa", L(2, 1, "O"),
              "Trajes a medida de raya diplomática, sombreros de fieltro y vestidos de flecos. Los mejores trajes de la ciudad, y los bolsillos más hondos."),
        # ---------------------------------------------------------------- Saltmarsh
        lugar("nc_cerveceria", "Cervecería Hoffstadt", "monumento", L(4, 0, "S"),
              "Una cervecería de ladrillo con la chimenea apagada y un cartel de cerrado por la ley. Por las rejillas del sótano sale vapor y olor a malta: "
              "es la destilería escondida de Nunzia Scarano.", sonido="amb_nc_saltmarsh"),
        lugar("nc_casa_scarano", "Casa Scarano", "monumento", L(5, 1, "S"),
              "Una casa estrecha con un huerto de tomates en la azotea. Aquí vive la viuda Scarano, y aquí se decide qué pasa en Saltmarsh.", sonido="lugar_casa"),
        lugar("nc_hielo", "Fábrica de Hielo del Norte", "negocio", L(3, 1, "S"),
              "Una fábrica de barras de hielo con sus camiones. Tapadera perfecta: un camión de hielo puede llevar cualquier cosa debajo.",
              sonido="lugar_taller", precio=26000, ingresos=600, requiere="nc07", vehiculo="nc_hielo"),
        lugar("nc_desguace", "Chatarrería de Saltmarsh", "desguace", L(3, 0, "S"),
              "Montañas de chapa, ruedas de radios y un perro atado. Aquí desaparecen los coches que nadie debe volver a ver."),
        lugar("nc_taller", "Garaje Donnelly", "taller", L(5, 0, "N"),
              "Un garaje con foso, gatos hidráulicos y una mecánica que arregla un motor de oído. Sabe poner fondos dobles en cualquier coche."),
        lugar("nc_proveedor", "Almacén de las barricas", "monumento", L(5, 0, "E"),
              "Un almacén de barricas vacías y de otras que no lo están. Se compra y se vende sin papeles."),
        lugar("nc_gasolinera", "Surtidor de gasolina de Saltmarsh", "tienda", L(5, 1, "E"),
              "Un surtidor rojo de manivela delante de una tienda de recambios. Gasolina, aceite y bujías.", surtidor=True),
        lugar("nc_circuito", "Salida de la carrera de Saltmarsh", "carrera", L(4, 1, "S"),
              "Una calle recta entre almacenes donde los repartidores de ron se juegan el sueldo a ver quién corre más."),
        # ---------------------------------------------------------------- Muelles del Este
        lugar("nc_muelle_vapor", "Muelle de los vapores de Europa", "monumento", P(7, 0, 40, 20),
              "El muelle donde atracan los vapores de pasajeros. Baúles, maletas atadas con cuerda, familias enteras con los papeles en la mano, "
              "y un inspector que grita nombres que no sabe pronunciar.", sonido="nc_sirena_vapor"),
        lugar("nc_trebol", "Taberna El Trébol de Hierro", "taberna", L(6, 1, "S"),
              "Una taberna irlandesa disfrazada de tienda de té. Detrás de la cortina, barra de caoba, violines y Maeve Kinnane sirviendo lo que no se puede servir."),
        lugar("nc_almacen_9", "Almacén Nueve", "monumento", P(8, 0, 40, 40),
              "El almacén más grande de los muelles. Fergus Kinnane tiene aquí su despacho, entre cajas que dicen maquinaria y huelen a whisky.", sonido="amb_nc_muelles"),
        lugar("nc_lonja", "Lonja del pescado de los Muelles", "pescaderia", L(6, 0, "N"),
              "Pescado de la bahía en cajas de madera con hielo, subastado a gritos al amanecer."),
        lugar("nc_pesca", "Espigón de los Muelles", "pesca", P(6, 2, 20, 40),
              "Un espigón de piedra donde los estibadores pescan en el descanso. Pican lubinas y bacalaos.", sonido="lugar_embarcadero", agua="mar"),
        lugar("nc_pension", "Hotel Marlowe", "hotel", L(7, 2, "S"),
              "Un hotel de siete pisos con ascensor de reja y botones de uniforme. Los viajantes de comercio duermen aquí, y los federales también."),
        lugar("nc_concesionario", "Automóviles Halstead", "concesionario", L(8, 2, "O"),
              "Un salón de exposición con suelo de mármol y coches relucientes del año. Se paga al contado o a plazos, como todo en 1929."),
        lugar("nc_comida_muelle", "Puesto de ostras de la Lonja", "comida", L(8, 1, "S"),
              "Un puesto de madera donde se comen ostras de pie, con pan negro y café que quema."),
        # ---------------------------------------------------------------- Centro
        lugar("nc_ayuntamiento", "Ayuntamiento de New Calder", "monumento", L(4, 2, "S"),
              "Un edificio de piedra blanca con cúpula y escalinata. En el segundo piso está el despacho del concejal Thaddeus Pell.", sonido="lugar_banco"),
        lugar("nc_banco", "Banco Mercantil de New Calder", "banco", L(5, 3, "S"),
              "Columnas, ventanillas de latón y una cola de gente que compra acciones con dinero prestado. Todo el mundo se cree rico este otoño."),
        lugar("nc_comisaria", "Comisaría central de New Calder", "comisaria", L(3, 3, "S"),
              "Una comisaría de ladrillo con farolas verdes en la puerta. El capitán Harlan Briggs tiene el despacho del fondo y un cajón que nunca se cierra."),
        lugar("nc_sentinel", "Redacción de The Calder Sentinel", "periodico", L(3, 3, "E"),
              "Máquinas de escribir, humo de tabaco y la rotativa temblando en el sótano. Isaac Lowenthal escribe aquí lo que nadie se atreve a firmar."),
        lugar("nc_federales", "Oficina federal de la Prohibición", "monumento", L(5, 2, "N"),
              "Un despacho de dos habitaciones encima de una zapatería, con un mapa de la ciudad lleno de alfileres. Aquí trabaja la agente Ruth Callery.",
              sonido="lugar_banco"),
        lugar("nc_plaza", "Plaza del Ayuntamiento", "monumento", P(4, 3, 36, 36),
              "Una plaza con un quiosco de música, limpiabotas y vendedores de periódicos gritando titulares.", fuente=True, sonido="lugar_fuente"),
        lugar("nc_almacenes", "Grandes Almacenes Pemberton", "tienda", L(4, 4, "S"),
              "Cinco plantas de todo: ultramarinos, sombreros, radios de válvulas y un ascensorista con guantes blancos."),
        lugar("nc_hospital", "Hospital de la Misericordia", "hospital", L(5, 4, "S"),
              "Un hospital de monjas y médicos jóvenes, con salas largas de camas de hierro. No preguntan de dónde viene una bala si se paga la cama."),
        lugar("nc_loteria", "Banca de apuestas El Trébol de Cuatro Hojas", "loteria", L(3, 4, "S"),
              "Una barbería con una puerta al fondo donde se apuesta a los números, a los caballos y a lo que haga falta."),
        lugar("nc_empleo", "Oficina de colocación del puerto", "empleo", L(3, 4, "E"),
              "Una ventanilla con una cola de hombres y mujeres con la gorra en la mano. Aquí se busca trabajo honrado, cuando lo hay."),
        lugar("nc_taxi", "Parada de coches de alquiler", "taxi", L(5, 3, "E"),
              "Tres coches negros de alquiler con sus chóferes de gorra esperando junto al bordillo."),
        lugar("nc_cine", "Cine Majestic", "cine", L(4, 2, "E"),
              "Un palacio del cine con lámparas de cristal y un órgano. Este otoño ponen las primeras películas habladas, y la gente sale a la calle cantando."),
        lugar("nc_armeria", "Armería y deportes Hale", "armeria", L(5, 5, "O"),
              "Cañas de pescar y escopetas de caza en el escaparate; en la trastienda, lo que se pida, si se conoce la contraseña."),
        # ---------------------------------------------------------------- Barrio de los Bravos
        lugar("nc_casa_ugarte", "Casa de Huéspedes Ugarte", "monumento", L(0, 3, "S"),
              "Una casa de cuatro pisos con olor a caldo, camas en cada rincón y un retrato del puerto de Puerto Bravo en el comedor. Remedios Ugarte "
              "recibe aquí a los que bajan del vapor.", sonido="lugar_casa"),
        lugar("nc_centro_espanol", "Centro Español de New Calder", "monumento", L(1, 3, "N"),
              "El casino de los emigrantes: dominó, gaitas los domingos, una biblioteca de periódicos atrasados de España y una mesa del fondo "
              "donde se presta dinero a quien no tiene.", sonido="lugar_bar"),
        lugar("nc_plaza_bravos", "Plazuela de los Bravos", "monumento", P(1, 4, 36, 36),
              "Una plazuela con una fuente de hierro que los emigrantes pagaron entre todos. Tiene grabado el escudo de Puerto Bravo.", fuente=True, sonido="lugar_fuente"),
        lugar("nc_cuarto_ugarte", "Tu cuarto en la Casa de Huéspedes Ugarte", "casa", L(0, 3, "E"),
              "Un cuarto pequeño en el tercer piso de la pensión de Remedios, con una cama de hierro, un lavamanos, un baúl para tus cosas y una ventana "
              "que da a la calle de los Emigrantes. Remedios te lo deja por poco a los de Puerto Bravo: aquí puedes dormir, guardar lo tuyo y la partida.",
              precio=300, requiere="nc01", sonido="lugar_casa"),
        lugar("nc_casa_bravos", "Cuarto en la calle de los Emigrantes", "casa", L(0, 4, "E"),
              "Una habitación con balcón y cocina de carbón, encima de una tienda de ultramarinos españoles. Barata y con cochera en el patio.", precio=2800, garaje=1),
        lugar("nc_casa_comidas", "Casa de Comidas La Coruñesa", "comida", L(2, 5, "S"),
              "Caldo, pulpo, tortilla y vino que la ley no deja servir y que aquí llaman mosto. Cocina la señora Herminda, que no se ha casado con nadie."),
        lugar("nc_academia", "Escuela nocturna para emigrantes", "academia", L(1, 5, "S"),
              "Un aula con pupitres de madera donde por las noches se aprende inglés, cuentas y oficios."),
        lugar("nc_ong", "Socorros Mutuos del Centro Español", "ong", L(2, 3, "S"),
              "Una sociedad de socorro: si te pones enfermo o te quedas sin trabajo, los paisanos te ayudan. Siempre faltan manos."),
        lugar("nc_volver", "El diario de 1929: volver al presente", "salida", L(2, 4, "S"),
              "Aquí, en el cuarto de la pensión donde escribía su diario, se cierra el libro y se vuelve al presente, a la notaría de Puerto Bravo.",
              sonido="nc_baul", a_mapa="puerto_bravo", a_lugar="pb_baul_new_calder", a_pie=True, horas=0.25, sonido_paso="nc_baul",
              opcion="Cerrar el diario y volver a Puerto Bravo, al presente",
              llegada="Cierras el diario. El olor a papel viejo se va, y vuelves a estar en la notaría de Puerto Bravo, con el baúl abierto delante."),
        # ---------------------------------------------------------------- Ashford Hill
        lugar("nc_mansion_pell", "Mansión Pell", "monumento", L(8, 5, "S"),
              "Una mansión de columnas blancas con un jardín de rosas y perros sueltos. El concejal Thaddeus Pell da aquí sus fiestas de los sábados.", sonido="lugar_fuente"),
        lugar("nc_club_campo", "Club de campo de Ashford", "comida", L(7, 3, "N"),
              "Manteles blancos, camareros de chaqueta y té servido en tazas de porcelana. En las tazas hay de todo menos té."),
        lugar("nc_casa_ashford", "Casa de ladrillo de Ashford Hill", "casa", L(7, 5, "S"),
              "Una casa de dos plantas con porche, chimenea y cochera para dos coches. Una casa de gente respetable.", precio=64000, garaje=2),
        lugar("nc_atico", "Apartamento del Hotel Halstead", "casa", L(6, 4, "O"),
              "Un apartamento en el último piso de un hotel de lujo, con mayordomo compartido y vistas al puerto.", precio=38000, garaje=1),
        lugar("nc_parque", "Parque de Ashford", "monumento", P(7, 4, 36, 36),
              "Un parque con estanque, cisnes y bancos de hierro donde las niñeras pasean los cochecitos.", sonido="amb_parque", fuente=True),
        lugar("nc_juzgado", "Juzgado del condado", "monumento", L(6, 5, "S"),
              "Un juzgado de piedra con un juez que firma lo que le traen, si se lo traen con un sobre.", sonido="lugar_banco"),
        # ---------------------------------------------------------------- Patios del Ferrocarril
        lugar("nc_cala", "Cala del Contrabando", "monumento", P(0, 7, 30, 40),
              "Una cala oscura entre las rocas, al final de las vías, donde las goletas atracan sin luces y descargan cajas a la carrera.", sonido="lugar_embarcadero"),
        lugar("nc_cocheras", "Cocheras de los tranvías", "monumento", L(1, 6, "S"),
              "Naves largas donde duermen los tranvías. Por la noche, entre los vagones, se cargan camiones que no llevan pasajeros.", sonido="lugar_taller"),
        lugar("nc_vagon", "Vagón abandonado de la vía muerta", "tesoro", P(2, 7, 40, 30),
              "Un vagón de mercancías oxidado en una vía que no lleva a ninguna parte. Dicen que alguien escondió aquí algo que nunca volvió a buscar."),
        lugar("nc_casa_patios", "Casa del guardagujas", "casa", L(0, 6, "E"),
              "Una caseta de guardagujas reformada, con estufa y un huerto entre las vías. Nadie viene por aquí.", precio=2400, garaje=1),
        lugar("nc_protectora", "Refugio de perros del ferrocarril", "protectora", L(2, 6, "S"),
              "Un ferroviario jubilado recoge aquí a los perros que vagan por las vías. Se los da a quien los quiera bien."),
        # ---------------------------------------------------------------- Gull Point
        lugar("nc_limones", "El Jardín de Limones", "club", L(6, 6, "S"),
              "El mejor club clandestino de la ciudad: se entra por una floristería, se dice la contraseña y se baja a un sótano con limoneros pintados, "
              "orquesta de jazz y el piano de Ottavio. Es de los Varrone.", sonido="amb_nc_jazz"),
        lugar("nc_casino", "Casino del Faro", "casino", L(8, 6, "S"),
              "Ruleta, dados y mesas de cartas en lo alto del faro viejo. El dinero que entra aquí se lava solo."),
        lugar("nc_atracciones", "Muelle de las atracciones", "feria", P(6, 7, 36, 50),
              "Una noria, un tiovivo de caballos de madera y casetas de tiro al blanco sobre el muelle. El organillo no para."),
        lugar("nc_paseo", "Paseo de la playa de Gull Point", "monumento", P(5, 7, 36, 50),
              "Un paseo de tablas sobre la arena, con bañistas de traje a rayas, puestos de perritos calientes y el mar.", sonido="amb_nc_gull"),
        lugar("nc_gramofono", "Discos El Gramófono de Oro", "tienda", L(4, 6, "S"),
              "Gramófonos de bocina, discos de pizarra de jazz y de ópera y partituras para piano. Se oye música desde la acera.", sonido="lugar_nc_gramofono"),
        lugar("nc_pesca_gull", "Muelle de pesca de Gull Point", "pesca", P(8, 7, 40, 40),
              "La punta del muelle, con los pescadores de caña y las gaviotas esperando.", sonido="lugar_embarcadero", agua="mar"),
        lugar("nc_carrera_gull", "Salida de la carrera del Faro", "carrera", L(7, 6, "S"),
              "La salida de la carrera nocturna de los contrabandistas: del paseo al faro, sin luces y sin frenos."),
        lugar("nc_perritos", "Puesto de perritos de Gull Point", "comida", L(5, 6, "S"),
              "Un carrito con toldo a rayas: perritos calientes, cacahuetes tostados y limonada."),
        lugar("nc_destileria_gull", "Destilería del Faro", "negocio", L(3, 6, "S"),
              "Una antigua fábrica de conservas con un alambique de cobre de tres pisos. Quien la tenga, tiene el mejor whisky de la costa.",
              sonido="amb_nc_saltmarsh", precio=48000, ingresos=950, requiere="nc11"),
    ]


def lugares_fuera():
    """Lo que el mod pone fuera de New Calder: el baúl de la herencia, junto al Ayuntamiento de Puerto Bravo."""
    return [
        {"id": "pb_baul_new_calder", "mapa": "puerto_bravo", "nombre": "El baúl de la herencia, en la notaría del Ayuntamiento", "tipo": "salida",
         "bloque": [6, 3], "lado": "N", "pos": 62, "sonido": "nc_baul", "a_mapa": MAPA, "a_lugar": "nc_volver", "a_pie": True, "horas": 0.25,
         "requiere": "nc00", "sonido_paso": "nc_baul",
         "opcion": "Abrir el baúl y leer el diario de tu bisabuel[o|a]: New Calder, 1929",
         "llegada": "Abres el diario por la primera página y el olor a papel viejo te lleva lejos: New Calder, otoño de 1929. Ahora eres tu bisabuel[o|a].",
         "desc": "El baúl que te dejó la herencia, guardado en la notaría de Pilar Ocaña: un diario, una llave de latón, una foto de un club con un piano, "
                 "un mechero de plata con una V grabada y un pagaré sin cobrar. Al abrir el diario se viven sus memorias de 1929."},
    ]


# ======================================================================================== bandos, armas y coches
def bandas():
    """Los tres bandos son de 1929 («epoca»): solo pelean por los barrios de New Calder, y las bandas de hoy no vienen aquí."""
    return [
        {"id": "nc_varrone", "nombre": VARRONE, "tipos": ["nc_varrone", "nc_varrone_duro"], "refuerzo": "nc_varrone_duro", "epoca": 1929},
        {"id": "nc_scarano", "nombre": SCARANO, "tipos": ["nc_scarano", "nc_scarano_duro"], "refuerzo": "nc_scarano_duro", "epoca": 1929},
        {"id": "nc_kinnane", "nombre": KINNANE, "tipos": ["nc_kinnane", "nc_estibador"], "refuerzo": "nc_estibador", "epoca": 1929},
    ]


# Lo que el diario cuenta al llegar a New Calder (opción «Al llegar a otra época, el diario te dice qué puedes hacer»)
GUIA_LLEGADA = ("Lo que se puede hacer en New Calder. La historia del diario sigue con Remedios Ugarte, en su Casa de Huéspedes del Barrio de los Bravos: "
                "ella te da los primeros encargos, y después las familias te buscan a ti. Para dormir y guardar tus cosas, Remedios te deja un cuarto en su "
                "pensión cuando la ayudes con el vapor; hay también cuartos y casas en venta, y el Hotel Marlowe para pasar una noche. Para ganarte la vida: "
                "la Oficina de colocación del puerto, la camioneta de la leche y el camión del hielo, las carreras de los contrabandistas y el casino de Gull Point. "
                "Los barrios son de la Familia Varrone, la Familia Scarano y Los de Kinnane, y se pueden conquistar. Lo que encuentres aquí es de 1929: en el "
                "presente, un coleccionista lo paga bien. Para volver al presente, ve a la salida «El diario de 1929: volver al presente».")


def objetos_valor():
    """Lo que se encuentra en 1929 al atracar, en la guantera o en el bolsillo de alguien. Solo sale en 1929, y en el presente vale más."""
    return [
        {"id": "nc_reloj_bolsillo", "nombre": "un reloj de bolsillo de plata", "peso": 1, "valor": 140, "donde": ["atraco", "caido"], "epoca": 1929},
        {"id": "nc_petaca", "nombre": "una petaca de plata con ron de contrabando", "peso": 1, "valor": 60, "donde": ["atraco", "guantera"], "epoca": 1929},
        {"id": "nc_pitillera", "nombre": "una pitillera de plata grabada", "peso": 1, "valor": 90, "donde": ["atraco", "caido"], "epoca": 1929},
        {"id": "nc_alfiler", "nombre": "un alfiler de corbata con una perla", "peso": 1, "valor": 160, "donde": ["atraco", "caido"], "epoca": 1929},
        {"id": "nc_disco_jazz", "nombre": "un disco de pizarra de jazz", "peso": 1, "valor": 40, "donde": ["guantera"], "epoca": 1929},
        {"id": "nc_fichas_casino", "nombre": "unas fichas del Casino del Faro", "peso": 1, "valor": 70, "donde": ["caido", "guantera"], "epoca": 1929},
        {"id": "nc_acciones", "nombre": "unos títulos de acciones de 1929", "peso": 1, "valor": 30, "donde": ["guantera", "caido"], "epoca": 1929},
    ]


def tipos_enemigo():
    return [
        {"id": "nc_varrone", "nombre": "Hombre de los Varrone", "arma": "nc_revolver", "armas": ["nc_revolver", "nc_navaja", "nc_tambor"], "salud": 75, "punteria": 0.44,
         "frases": ["¡Esto es Piccola Irpinia!", "¡Don Aurelio te manda saludos!", "¡A por [él|ella], que no salga del barrio!"]},
        {"id": "nc_varrone_duro", "nombre": "Pistolero de los Varrone", "arma": "nc_tambor", "armas": ["nc_tambor", "nc_revolver"], "salud": 95, "punteria": 0.48, "voz": "grave",
         "frases": ["Nada personal. Son negocios.", "La familia no olvida."]},
        {"id": "nc_scarano", "nombre": "Hombre de los Scarano", "arma": "nc_recortada", "armas": ["nc_recortada", "nc_revolver", "nc_navaja"], "salud": 75, "punteria": 0.42,
         "frases": ["¡Saltmarsh es de la viuda!", "¡Esto por el señor Scarano!", "¡Rodeadl[o|a] entre las barricas!"]},
        {"id": "nc_scarano_duro", "nombre": "Destilador de los Scarano", "arma": "nc_tambor", "armas": ["nc_tambor", "nc_recortada"], "salud": 90, "punteria": 0.46,
         "frases": ["Aquí dentro el aire arde. Y tú también.", "La viuda paga bien por tu cabeza."]},
        {"id": "nc_kinnane", "nombre": "Muchacho de Kinnane", "arma": "puno_americano", "armas": ["puno_americano", "nc_revolver", "bate"], "salud": 80, "punteria": 0.4,
         "frases": ["¡Los muelles son de Kinnane!", "¡Al agua con [él|ella]!", "¡Que suene el silbato, que hay pelea!"]},
        {"id": "nc_estibador", "nombre": "Estibador de Kinnane", "arma": "nc_recortada", "armas": ["nc_recortada", "nc_tambor", "puno_americano"], "salud": 100, "punteria": 0.45,
         "voz": "grave", "frases": ["Fergus dice que aquí no se pasa.", "Tengo los brazos de cargar sacos de cien kilos."]},
        {"id": "nc_halvorsen", "nombre": "Hombre del Consorcio", "arma": "nc_tambor", "armas": ["nc_tambor", "nc_revolver"], "salud": 100, "punteria": 0.5,
         "frases": ["El Consorcio compra esta ciudad.", "Esto es solo el principio."]},
        {"id": "nc_policia_briggs", "nombre": "Policía de Briggs", "arma": "nc_revolver", "armas": ["nc_revolver", "nc_recortada"], "salud": 85, "punteria": 0.45,
         "frases": ["¡Alto, en nombre del capitán!", "El capitán quiere hablar contigo. Muert[o|a] o viv[o|a]."]},
    ]


def vehiculos():
    return [
        clon(VEHICULOS, "sedan", id="nc_berlina", epoca=1929, nombre="Berlina Stanton de 1928", vel_max=24, acel=5.5, salud=150, valor=900, precio=6200, motor="motor_nc_berlina", tono=0.85,
             desc="Una berlina negra de cuatro puertas con estribos, faros redondos y una bocina que suena a pato. El coche de todo el mundo en 1929."),
        clon(VEHICULOS, "furgoneta", id="nc_reparto", epoca=1929, nombre="Camioneta de reparto de leche", vel_max=20, salud=150, valor=600, precio=4800, motor="motor_nc_berlina", tono=1.0,
             trabajo="paqueteria", desc="Una camioneta blanca con botellas que tintinean. Lleva leche por la mañana y otra cosa por la noche. Con la tecla J haces el reparto."),
        clon(VEHICULOS, "camion", id="nc_hielo", epoca=1929, nombre="Camión del hielo", vel_max=18, salud=280, valor=1000, precio=11000, motor="motor_nc_berlina", tono=0.7,
             trabajo="camion", desc="Un camión con caja aislada y barras de hielo envueltas en arpillera. Debajo del hielo cabe un cargamento entero. Con la tecla J haces transportes."),
        clon(VEHICULOS, "lujo", id="nc_limusina", epoca=1929, nombre="Limusina de doce cilindros", vel_max=32, salud=260, valor=5200, precio=48000, motor="motor_nc_berlina", tono=0.75,
             desc="Una limusina larga y blindada en secreto, con cristales gruesos y asientos de cuero. El coche de los jefes."),
        clon(VEHICULOS, "moto", id="nc_sidecar", epoca=1929, nombre="Motocicleta con sidecar", vel_max=26, salud=90, valor=700, precio=3600,
             desc="Una motocicleta verde con sidecar, gafas de piloto y un claxon de pera. Rápida por los callejones."),
    ]


def armas():
    return [
        clon(ARMAS, "subfusil", id="nc_tambor", epoca=1929, nombre="Subfusil de tambor", dano=17, alcance=28, cadencia=0.09, cargador=50, precio=2600, sonido="disparo_nc_tambor",
             desc="El subfusil de los gánsteres: un cargador redondo de cincuenta balas y un tableteo que se oye en todo el barrio. Mantén pulsado el disparo."),
        clon(ARMAS, "pistola", id="nc_revolver", epoca=1929, nombre="Revólver de seis tiros", dano=24, cadencia=0.45, cargador=6, precio=380,
             desc="Un revólver de tambor, pesado y fiable. Seis balas y a recargar."),
        clon(ARMAS, "escopeta", id="nc_recortada", epoca=1929, nombre="Escopeta recortada", dano=62, alcance=14, cadencia=1.1, precio=700,
             desc="Una escopeta de dos cañones serrados para que quepa bajo el abrigo. De cerca no perdona."),
        clon(ARMAS, "navaja", id="nc_navaja", epoca=1929, nombre="Navaja de barbero", dano=26, precio=40,
             desc="Una navaja de afeitar con mango de nácar. En la barbería afeita; en el callejón, otra cosa."),
    ]


def iglesias():
    return [
        {"id": "san_rocco_nc", "lugar": "nc_san_rocco", "cura": "padre Ercole", "cura_genero": "h", "cura_caracter": "sereno",
         "cura_desc": "El padre Ercole Bellini, párroco de San Rocco. Llegó de Italia con veinte años; casa, bautiza y entierra a todo el barrio, "
                      "y sabe más secretos que nadie en New Calder.",
         "abre": 7, "cierra": 20, "misas": ["8:00", "19:00"], "misas_sabado": ["19:00"], "misas_domingo": ["9:00", "11:30"],
         "patron": "San Rocco", "fiesta_cada": 30, "fiesta_dia": 16, "fiesta_misa": "11:00", "procesion": "18:00",
         "coro_dia": "jueves", "coro_hora": "20:00", "boda_precio": 400,
         "charla_saludo": ["{cura}: «Entra, entra. Aquí dentro da igual de qué familia seas: Dios no cobra protección»."],
         "charla_iglesia": ["{cura}: «Este San Rocco lo trajeron en la bodega de un barco de vela, envuelto en una manta. Los que lo trajeron dormían en la cubierta»."],
         "charla_fe": ["{cura}: «Rezo por los que vienen a confesarse y por los que deberían venir. Los segundos son más»."],
         "charla_vida": ["{cura}: «En esta ciudad todo el mundo vino buscando algo. Unos lo encuentran trabajando y otros lo cogen sin pedir permiso»."],
         "charla_consejo": ["{cura}: «Si un día mandas en algo, acuérdate de que la gente te obedece por miedo o por cariño. El miedo dura menos»."]},
    ]


def talleres_mapa():
    return [{"id": "donnelly", "lugar": "nc_taller", "especialidad": "general", "jefe": "Kitty Donnelly", "companero": "Seamus", "maquinas": ["elevador"],
             "clases": ["pequena", "grande"]}]


def carreras():
    return [
        {"id": "nc_c1", "nombre": "Vuelta a Saltmarsh", "mapa": MAPA, "premio": 500, "tiempo": 90, "puntos": [[3, 0], [6, 0], [6, 2], [3, 2], [3, 0]]},
        {"id": "nc_c2", "nombre": "Carrera del Faro", "mapa": MAPA, "premio": 750, "tiempo": 110, "puntos": [[6, 6], [9, 6], [9, 8], [3, 8], [3, 6], [6, 6]]},
    ]


def comidas():
    return [{"nombre": "Espaguetis con albóndigas de la nonna", "precio": 8, "salud": 35},
            {"nombre": "Caldo gallego de la Casa Ugarte", "precio": 6, "salud": 30},
            {"nombre": "Ostras de la bahía con pan negro", "precio": 12, "salud": 38},
            {"nombre": "Estofado irlandés de cordero", "precio": 10, "salud": 45}]


def peces():
    return [{"nombre": "una lubina rayada de la bahía", "valor": 40, "peso": 18, "aguas": ["mar"], "mapas": [MAPA]},
            {"nombre": "un bacalao del Calder", "valor": 30, "peso": 20, "aguas": ["mar"], "mapas": [MAPA]},
            {"nombre": "una platija de los muelles", "valor": 18, "peso": 22, "aguas": ["mar"], "mapas": [MAPA]}]
