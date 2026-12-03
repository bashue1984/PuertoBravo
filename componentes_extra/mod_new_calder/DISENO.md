# New Calder, 1929: diseño del mod

Mod de serie desde la 1.8.3 (como Rocaviva): `componentes_extra/mod_new_calder/crear.py` escribe `data/mods/new_calder.json`.
Solo se juega sin conexión. Todo inventado: ningún nombre, personaje, frase ni trama sale de juegos ni de películas.
La ambientación es la de la Ley Seca en una ciudad portuaria de la costa este de Estados Unidos en 1929, con familias
de emigrantes italianos, una banda irlandesa de los muelles y emigrantes españoles de Puerto Bravo.

## El marco: la herencia y el baúl

En el presente, en Puerto Bravo, la notaria Pilar Ocaña (en el Ayuntamiento) te cita: un pariente lejano de Estados Unidos
ha muerto y te deja un baúl que fue de tu bisabuel[o|a]. Esa persona se fue de Puerto Bravo en septiembre de 1929 en el
vapor «Ciudad de Brava» y nunca volvió. En el baúl hay un diario, una llave de latón, una foto de un club con un piano,
un mechero de plata con una V grabada y un pagaré sin cobrar.

Al abrir el baúl (un lugar de salida «a pie» junto al Ayuntamiento, que se abre al acabar la primera misión) se viven las
memorias del diario: **eres tu bisabuel[o|a]**, en New Calder, otoño de 1929. Lo que juegas allí es lo que pasó.
Se puede volver al presente cuando se quiera (la salida «Cerrar el diario y volver a Puerto Bravo»).
El mapa tiene `"epoca": 1929`: no se llega volando ni en tren; solo por el baúl.

Los finales cambian la herencia del presente: el epílogo, de vuelta en la notaría, dice qué queda de aquello
(dinero, una pieza para el museo, una carta, unos descendientes que vienen a verte).

## La ciudad (mapa `new_calder`, prefijo `nc_`)

Ciudad portuaria en la desembocadura del río Calder. Diez avenidas y nueve calles. Ocho barrios:

| id | barrio | manda | qué es |
|---|---|---|---|
| nc_irpinia | Piccola Irpinia | Familia Varrone | barrio italiano: cafés, panaderías, la iglesia de San Rocco, ropa tendida entre ventanas |
| nc_muelles | Muelles del Este | Los de Kinnane | muelles de carga, almacenes, la taberna irlandesa El Trébol de Hierro |
| nc_saltmarsh | Saltmarsh | Familia Scarano | cervecerías cerradas por la ley, almacenes de hielo, destilerías escondidas |
| nc_centro | Centro | nadie | Ayuntamiento, banco, comisaría, el diario The Calder Sentinel, la estación de tranvías |
| nc_ashford | Ashford Hill | nadie (los ricos) | mansiones, el club de campo, la casa del concejal Pell |
| nc_bravos | Barrio de los Bravos | nadie al principio (tu casa) | los emigrantes de Puerto Bravo y de toda España: la Casa de Huéspedes Ugarte, el Centro Español |
| nc_gull | Gull Point | Familia Varrone | el paseo de la playa: el muelle de atracciones, clubs de jazz clandestinos, el casino |
| nc_patios | Patios del Ferrocarril | Los de Kinnane | vías muertas, cocheras de tranvía, la Cala del Contrabando donde atracan las goletas |

Los tres bandos con territorio: **Familia Varrone**, **Familia Scarano**, **Los de Kinnane**.

## Los personajes (y su voz)

Del juego, en el presente: **Encarna** (Bar La Gaviota), el **Narrador**. El protagonista habla como «Dani» en los diálogos.

En el presente:
- **Pilar** — Pilar Ocaña, la notaria de Puerto Bravo. Seca, precisa, con algo de humor.

En 1929:
- **Remedios** — Remedios Ugarte, de Puerto Bravo, dueña de la Casa de Huéspedes Ugarte. Cincuentona, viuda, madre de todos
  los emigrantes. Recibe a tu bisabuel[o|a] en el muelle. Habla claro y con refranes del puerto.
- **Chema** — Chema Lago, de Puerto Bravo, viajó en el mismo vapor. Joven, valiente y bocazas; acabará siendo tu mano
  derecha (o tu traidor, según lo que elijas).
- **Lucia** — Lucia Varrone, hija de don Aurelio. Fría, culta, lleva los números de la familia y quiere mandar ella.
- **Aurelio** — don Aurelio Varrone, viejo jefe de Piccola Irpinia. Llegó de niño en un barco de vela. Paternal y cruel.
- **Nunzia** — Nunzia Scarano, viuda de Saltmarsh, rival de los Varrone. Su marido murió en una guerra con ellos.
  Lleva las cervecerías escondidas. Práctica, sarcástica, temible.
- **Tano** — Tano Scarano, su hijo. Impulsivo, quiere vengar a su padre.
- **Fergus** — Fergus Kinnane, jefe irlandés de los Muelles del Este. Estibador, puños de hierro, palabra de honor.
- **Maeve** — Maeve Kinnane, su hermana, lleva El Trébol de Hierro. Más lista que Fergus. Canta.
- **Callery** — Ruth Callery, agente federal de la Prohibición. Honrada, terca, sola contra todos.
- **Briggs** — Harlan Briggs, capitán de la policía de New Calder. Corrupto: cobra de todos.
- **Pell** — Thaddeus Pell, concejal y dueño de la política de la ciudad. Quiere vender New Calder al Consorcio Halvorsen,
  un sindicato de fuera, y enfrenta a las tres familias para que se desangren.
- **Isaac** — Isaac Lowenthal, periodista de The Calder Sentinel. Busca la historia que tumbe a Pell.
- **Halvorsen** — Magnus Halvorsen, el hombre del Consorcio. Aparece al final.
- **Ottavio** — Ottavio, el pianista ciego del club El Jardín de Limones. Lo oye todo. Es quien sale en la foto del baúl.

## El árbol de la historia (capítulos 70 a 78)

- 70 «New Calder: la herencia» — prólogo en el presente (nc00).
- 71 «New Calder: el vapor de Puerto Bravo» — llegada y primeros trabajos (nc01 a nc07), decisión de bando.
- 72 «New Calder: los Varrone» — rama Varrone (nv1 a nv5).
- 73 «New Calder: los Scarano» — rama Scarano (ns1 a ns5).
- 74 «New Calder: los de Kinnane» — rama Kinnane (nk1 a nk5).
- 75 «New Calder: el martes negro» — el crac de octubre de 1929 y la guerra (nc08 a nc11).
- 76 «New Calder: el jefe de la ciudad» — los finales (ncf1 a ncf6).
- 77 «New Calder: encargos y vida» — misiones sueltas.
- 78 «New Calder: lo que quedó en el baúl» — epílogo en el presente (nce1).

Decisiones (claves) y sus valores:
- `nc_callery` (nc06): 1 te haces informante de Callery de verdad; 2 la rechazas; 3 finges ser su informante y le das pistas falsas.
- `nc_bando` (nc07): 1 Varrone; 2 Scarano; 3 Kinnane.
- `nc_trato_v`, `nc_trato_s`, `nc_trato_k` (cuarta misión de cada rama): 1 leal a la familia; 2 juegas para ti y preparas tu propio golpe.
- `nc_chema` (nc09): 1 confías en Chema y le das el Barrio de los Bravos; 2 lo apartas.
- `nc_libro` (nc10): qué haces con el libro de cuentas de Pell: 1 al periódico de Isaac; 2 a Callery; 3 te lo quedas para chantajear a toda la ciudad.

Los seis finales (todos acaban con tu bisabuel[o|a] mandando, de una manera u otra, salvo el último):
1. **ncf1 «La mesa de las tres familias»** (`nc_libro:1` y `nc_chema:2`): el libro sale en el periódico, Pell cae, y las tres familias firman
   la paz en tu mesa: eres quien arbitra New Calder. Herencia: el mechero, una foto de la mesa y el respeto de tres familias
   cuyos bisnietos te escriben.
2. **ncf2 «El dueño de New Calder»** (`nc_libro:3` y dos o más tratos a 2 o `nc_trato_*:2` de tu rama): chantajeas a la
   ciudad entera, te quitas de en medio a tu familia y mandas tú, solo. Herencia: mucho dinero, y una carta de remordimiento.
3. **ncf3 «La ley de Callery»** (`nc_libro:2` y `nc_callery:1`): entregas a Pell y a Halvorsen a la agente; ella cierra los
   ojos con lo tuyo y la ciudad queda en tus manos legales: compras las destilerías para cuando acabe la ley. Herencia: una
   empresa de licores que aún existe, con tu apellido.
4. **ncf4 «Sangre en Gull Point»** (`nc_libro:2` y `nc_callery` no es 1): Callery no se fía de ti; guerra abierta con todos;
   ganas, pero a un precio. Herencia: una cicatriz en el diario, la pistola y una deuda con una familia que te viene a buscar.
5. **ncf5 «El regreso del vapor»** (`nc_libro:1` y `nc_chema:1`): dejas New Calder a Chema y vuelves a Puerto Bravo con el
   dinero: eres jefe de lejos. Herencia: la casa de la familia en Puerto Bravo se compró con aquello.
6. **ncf6 «El precio del silencio»** (`nc_libro:3` con lealtad a tu familia): te quedas el libro para proteger a tu familia;
   Pell muere, Halvorsen se retira, tu familia manda y tú eres su sombra. Herencia: el libro de cuentas, cerrado con la llave
   de latón.

Tras cualquier final se abre **nce1 «Lo que quedó en el baúl»** en la notaría de Puerto Bravo, con un diálogo distinto según
el final (pasos con `si_clave`/`si_cruce`).

## Encargos (capítulo 77)

Seis o siete misiones sueltas: carrera de contrabandistas por la Cala, reparto de leche con botellas de ron, el pianista
Ottavio y su partitura robada, una boda italiana que proteger, una pelea de boxeo amañada, recados para el Centro Español.

## Época

Coches de época (berlina de 1928, camioneta de reparto, camión de hielo, sedán de la policía, motocicleta con sidecar,
goleta del ron), armas de época (subfusil de tambor, revólver, escopeta recortada, puño americano, navaja de afeitar),
tranvía, radio de válvulas, gramófono, jazz. Los diálogos no nombran tecnología moderna (ni móviles ni nada de hoy).
Los diálogos no dicen cantidades con moneda (ni dólares ni euros): «el dinero», «los billetes», «un buen fajo», «la paga».
La recompensa la cuenta el juego en su moneda.

## El argumento, misión a misión

Lugares: los ids `nc_*` de `ciudad.py` (lee la lista entera antes de escribir). En Puerto Bravo: `ayuntamiento` (la
notaría de Pilar), `bar_gaviota` (Encarna), `pb_baul_new_calder` (el baúl). Los enemigos: `nc_varrone`, `nc_varrone_duro`,
`nc_scarano`, `nc_scarano_duro`, `nc_kinnane`, `nc_estibador`, `nc_halvorsen` (hombres del Consorcio),
`nc_policia_briggs` (policías corruptos de Briggs). Armas para dar: `nc_revolver`, `nc_tambor`, `nc_recortada`,
`nc_navaja`. Coches para robar o perseguir: `nc_berlina`, `nc_reparto`, `nc_hielo`, `nc_limusina`, `nc_sidecar`.

### Prólogo y llegada (historia_llegada.py)
- **nc00 «El baúl de la notaría»** (cap. 70, Pilar, `ayuntamiento`, requiere `m01`). Pilar te lee el testamento de un
  pariente de Estados Unidos y te enseña el baúl (diario, llave, foto, mechero con la V, pagaré). Encarna te acompaña
  (ella conoce la historia de los que se fueron en el «Ciudad de Brava»). Al final Pilar dice que el baúl queda en la
  notaría, a tu disposición (el lugar `pb_baul_new_calder` se abre al completar esta misión).
- **nc01 «El vapor de Puerto Bravo»** (cap. 71, Remedios, `nc_casa_ugarte`, requiere `nc00`). El diario empieza en el
  muelle: llegas en el vapor con Chema Lago. Remedios os recoge. Los muchachos de Kinnane cobran «el peaje de los baúles»
  a los recién llegados y le quitan a Chema la maleta. Eliminar en `nc_muelle_vapor`, recoger la maleta, volver.
- **nc02 «Ron de la Cofradía»** (Remedios). La goleta «Gaviota Negra» de unos pescadores de Puerto Bravo trae ron escondido
  en latas de sardinas a la `nc_cala`. Robar la camioneta de leche (`nc_reparto`) y entregarla cargada en la bodega de la
  `nc_casa_ugarte` sin romperla; policía nivel 1 (patrulla de Briggs).
- **nc03 «El Jardín de Limones»** (Lucia Varrone, `nc_caffe_varrone`). Lucia quiere el ron de Puerto Bravo para su club.
  Ruta de reparto y un asalto de los Scarano al `nc_limones` (eliminar). Conoces a Ottavio, el pianista ciego, que te
  reconoce por los pasos (será clave al final: lo oye todo).
- **nc04 «La viuda de Saltmarsh»** (Nunzia, `nc_casa_scarano`). Nunzia sabe lo del ron. Te pide seguir al contable de los
  Varrone hasta el `nc_banco` y vigilar; descubres que los Varrone y Pell tienen cuentas juntas.
- **nc05 «Los muelles de Kinnane»** (Fergus, `nc_almacen_9`). Fergus te devuelve la maleta de Chema y te ofrece trabajo:
  perseguir el camión del hielo que les han robado unos hombres de fuera (son del Consorcio Halvorsen, aún no lo sabes).
  Maeve canta en El Trébol.
- **nc06 «La agente Callery»** (Callery, `nc_federales`). Redada federal en la Cala: huyes (policía nivel 2). Después
  Callery te cita en secreto y te ofrece un trato. Decisión `nc_callery` (1 informante de verdad / 2 rechazarla / 3 fingir).
- **nc07 «La fiesta del concejal»** (Pell, `nc_mansion_pell`). Fiesta en Ashford Hill con las tres familias. Escolta a
  Remedios (que cocina en la fiesta) y vigila la reunión: oyes a Pell hablar con Halvorsen de «dejar que se maten entre
  ellos y comprar lo que quede». Cada familia te pide que estés con ella. Decisión `nc_bando` (1 Varrone, 2 Scarano,
  3 Kinnane), con `banda` y `banda_puntos` como en Rocaviva.

### Las tres ramas (historia_ramas.py), cinco misiones cada una, como las de Rocaviva
- **Varrone (nv1-nv5, cap. 72, `si_clave` nc_bando, `si_opcion` 1)**: Lucia y don Aurelio. Guerra con los Scarano por el
  Jardín de Limones y el puerto; una boda en San Rocco; Lucia quiere apartar a su padre. **nv4**: decisión `nc_trato_v`
  (1 leal / 2 juegas para ti). **nv5**: el golpe contra los Scarano en Saltmarsh; con la opción 2, te quedas tú los alambiques.
- **Scarano (ns1-ns5, cap. 73, nc_bando = 2)**: Nunzia y Tano. Las destilerías, el camión del hielo, la venganza por el
  marido muerto (que en realidad mató Briggs por encargo de Pell, no los Varrone: lo descubres). **ns4**: `nc_trato_s`.
  **ns5**: Tano quiere matar a don Aurelio; tú decides cómo acaba.
- **Kinnane (nk1-nk5, cap. 74, nc_bando = 3)**: Fergus y Maeve. La huelga de los estibadores, los barcos del Consorcio que
  quieren quitarles el puerto, Maeve que quiere sacar a Fergus del negocio. **nk4**: `nc_trato_k`. **nk5**: la batalla del
  Almacén Nueve contra los hombres de Halvorsen.
Cada rama tiene su escena con Chema (que se va haciendo importante) y con Callery según `nc_callery` (pasos con
`si_clave`). La primera de cada rama requiere `nc07`.

### El martes negro (historia_final.py)
- **nc08 «El martes negro»** (cap. 75, Isaac, `nc_sentinel`, requiere `nc07` y `requiere_alguna` [[nv3, ns3, nk3]]).
  29 de octubre de 1929: el crac. El banco Mercantil cierra; colas en la calle. Pell se ha arruinado y necesita vender la
  ciudad a Halvorsen cuanto antes. Isaac te pide escoltarlo hasta el banco entre la multitud y recoger papeles.
- **nc09 «Chema»** (Chema, `nc_casa_ugarte`, requiere `nc08` y `requiere_alguna` [[nv5, ns5, nk5]]). Briggs detiene a
  Chema para que delate a tu familia. Lo sacas (eliminar policías de Briggs en `nc_comisaria`, policía nivel 2). Decisión
  `nc_chema` (1 confías en él y le das el Barrio de los Bravos / 2 lo apartas).
- **nc10 «El libro de cuentas de Pell»** (Ottavio, `nc_limones`, requiere `nc09`). Ottavio ha oído dónde guarda Pell su
  libro de sobornos. Sigilo en `nc_mansion_pell`, recoger el libro, perseguir la limusina de Pell. Decisión `nc_libro`
  (1 al periódico / 2 a Callery / 3 te lo quedas).
- **nc11 «La noche del Consorcio»** (Remedios, `nc_casa_ugarte`, requiere `nc10`). Halvorsen trae a sus hombres por mar.
  Defiendes el Barrio de los Bravos y la Cala (eliminar `nc_halvorsen`), con aliados distintos según `nc_bando`.

### Los seis finales (historia_final.py, cap. 76, requieren `nc11`), con `final_titulo` y `final` como en Rocaviva
Las condiciones están arriba, en «Los seis finales». Cada combinación posible de decisiones debe tener al menos un final
disponible (compruébalo en código: recorre todas las combinaciones). Cada final con acción y un diálogo de cierre.
Recompensas grandes (4000 a 8000).

### Epílogo (historia_final.py)
- **nce1 «Lo que quedó en el baúl»** (cap. 78, Pilar, `ayuntamiento`, `requiere_alguna` [[ncf1..ncf6]]). De vuelta en el
  presente: Pilar te enseña lo último del baúl, que cambia con el final (pasos de diálogo con las mismas condiciones de los
  finales). Encarna también. Termina con una reflexión sobre de dónde venimos.

### Encargos (historia_encargos.py, cap. 77)
Seis misiones sueltas que requieren `nc01` o `nc07`, con `vehiculo_libre` cuando haga falta: la carrera de la Cala
(tipo `carrera`), el reparto de leche con ron (ruta), la partitura robada de Ottavio (seguir y recoger), una boda en San
Rocco que proteger (escoltar y eliminar), el combate amañado del gimnasio Il Martello (decisión: perder o ganar), y
recados para el Centro Español (ruta).
