"""Esquema del editor para lo nuevo de los vehículos (issue 58, versión 1.8.0): el tuneo, los claxones, los saltos con
rampa, el paracaídas y sus dianas, los retos de las escuelas, el buceo con propulsor y los pecios; y lo que se añade a las
mejoras del taller y a las carreras (las aéreas)."""
from juego.i18n import tr
from juego import acrobacias, escuelas, pecios, tuneo


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


def _ajuste(aj, numeros, frases, enteros=()):
    """Los campos de una sección de números y frases (Ajustes): cada número con su etiqueta, su ayuda y sus límites, y cada
    lista de frases con los huecos que admite."""
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in aj._n.items():
        e, ayuda, minimo, maximo = numeros[k]
        campos.append(c(k, e, "entero" if k in enteros else "decimal", ayuda, minimo=minimo, maximo=maximo, defecto=int(serie) if float(serie).is_integer() else serie))
    for k in aj._l:
        e, huecos = frases[k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip(), grupo=tr("Frases")))
    return campos


_TUNEO_N = {
    "nitro_segundos": (tr("Segundos que dura cada empujón de nitro"), "", 0.5, 30),
    "nitro_cargas": (tr("Cargas de nitro que da cada nivel"), "", 1, 20),
    "nitro_acel": (tr("Aceleración de más con el nitro, en metros por segundo cada segundo"), tr("La velocidad punta de más la da cada nivel de la mejora (cuánto da cada nivel)."), 0.5, 50),
    "nitro_recarga": (tr("Precio de cada carga de nitro, al recargar en el taller"), "", 0, 100000),
    "nitro_espera": (tr("Segundos entre un nitro y el siguiente"), "", 0, 60),
    "nitro_minima": (tr("Kilómetros por hora a los que hay que ir para usar el nitro"), "", 0, 200),
    "turbo_carga": (tr("Segundos a fondo para que sople el turbo al soltar"), "", 0.1, 30),
    "turbo_velocidad": (tr("Kilómetros por hora desde los que sopla el turbo"), "", 0, 300),
    "petardeo_prob": (tr("Probabilidad de que petardee el escape deportivo al soltar, por ciento"), "", 0, 100),
    "petardeo_velocidad": (tr("Kilómetros por hora desde los que petardea"), "", 0, 300),
    "escape_volumen": (tr("Volumen del rugido del escape deportivo"), tr("De 0 a 1, antes de lo que da cada nivel."), 0.05, 1),
    "detector_radio": (tr("Metros a los que avisa el detector de radares, con el primer nivel"), tr("Cada nivel lo alarga lo que diga la mejora."), 10, 2000),
    "detector_cada": (tr("Segundos entre un aviso de voz del detector y el siguiente"), tr("El pitido suena siempre."), 1, 600),
    "rueda_tiro_pct": (tr("Probabilidad de que una bala que te da en el vehículo te reviente una rueda, por ciento"), tr("Con cero, nunca: los neumáticos a prueba de balas no hacen falta."), 0, 100),
    "oculto_recuerda": (tr("Segundos que vale lo que decidió el compartimento oculto en un cacheo"), tr("Para que el cacheo y la detención que le sigue digan lo mismo."), 5, 3600),
}
_TUNEO_F = {"frases_nitro": (tr("Al usar el nitro"), "{cargas}"), "frases_nitro_vacio": (tr("Sin cargas de nitro"), ""), "frases_nitro_sin": (tr("Un vehículo sin nitro"), ""),
            "frases_detector": (tr("Aviso del detector"), "{donde}"), "frases_rueda_tiro": (tr("Un disparo revienta una rueda"), ""),
            "frases_antibalas": (tr("Una bala rebota en un neumático a prueba de balas"), ""), "frases_oculto_salva": (tr("El compartimento oculto pasa el cacheo"), ""),
            "frases_oculto_falla": (tr("Lo encuentran"), "")}
_SALTOS_N = {
    "aviso": (tr("Metros a los que se avisa de una rampa estando alineado"), "", 10, 500),
    "cerca": (tr("Metros a los que se nota una rampa sin estar alineado"), "", 0, 200),
    "angulo": (tr("Grados que puedes ir torcido para que cuente como alineado"), "", 1, 90),
    "ancho": (tr("Metros a un lado o a otro de la rampa que valen"), "", 1, 20),
    "limpio": (tr("Grados como mucho para que el salto sea limpio"), "", 1, 90),
    "repite": (tr("Segundos entre los toques que suenan al acercarte"), "", 0.1, 5),
    "premio_repetido": (tr("Premio por repetir un salto ya hecho"), tr("Con cero, solo se premia la primera vez."), 0, 100000),
    "dano_corto": (tr("Daño al vehículo si te falta velocidad o caes torcido"), "", 0, 500),
    "dano_mal": (tr("Daño si caes contra un edificio"), "", 0, 500),
}
_SALTOS_F = {"frases_alineado": (tr("Alineado con una rampa"), tr("{metros} y {velocidad}")), "frases_cerca": (tr("Una rampa cerca"), "{donde}"),
             "frases_corto": (tr("Sin velocidad"), "{velocidad}"), "frases_despegue": (tr("Al despegar"), ""), "frases_limpio": (tr("Salto limpio"), "{metros}"),
             "frases_sucio": (tr("Salto torcido"), ""), "frases_mal": (tr("Caer contra algo"), ""), "frases_nuevo": (tr("Salto nuevo en la lista"), tr("{nombre}, {n} y {total}")),
             "frases_todos": (tr("Todos hechos"), ""),
             "frases_gps": (tr("Tras caer, el GPS sigue con la ruta"), "{nombre}"), "frases_gps_piloto": (tr("Tras caer, el piloto sigue con la ruta"), "{nombre}"),
             "frases_gps_fuera": (tr("Tras caer fuera de la calzada, con el GPS marcado"), "{nombre}")}
_PARA_N = {
    "precio": (tr("Precio de un paracaídas"), "", 0, 1000000),
    "gravedad": (tr("Aceleración de la caída libre"), "", 1, 30), "terminal": (tr("Velocidad máxima de caída libre, en metros por segundo"), "", 5, 100),
    "alt_aparato": (tr("Metros a los que hay que volar para saltar del aparato"), "", 30, 5000),
    "alt_auto": (tr("Metros a los que se abre solo el paracaídas"), tr("Con toma dura y sin puntos."), 5, 1000),
    "caida_lateral": (tr("Metros por segundo que te mueves con las flechas en caída libre"), "", 0, 20),
    "bajada": (tr("Metros por segundo que bajas con el paracaídas abierto"), "", 0.5, 30), "bajada_frenando": (tr("Y frenando"), "", 0.5, 30),
    "avance": (tr("Metros por segundo que avanzas abierto"), "", 0, 40), "avance_rapido": (tr("Y con flecha arriba"), "", 0, 40), "avance_lento": (tr("Y frenando"), "", 0, 40),
    "giro": (tr("Grados por segundo que gira"), "", 5, 360), "viento_max": (tr("Viento máximo, en metros por segundo"), tr("Cada salto tiene el suyo."), 0, 30),
    "paso_altura": (tr("Cada cuántos metros suena el tono de la altura"), "", 5, 500),
    "radio_1": (tr("Anillo central de la diana, en metros"), "", 0.5, 500), "puntos_1": (tr("Sus puntos"), "", 1, 1000),
    "radio_2": (tr("Segundo anillo, en metros"), "", 0.5, 500), "puntos_2": (tr("Sus puntos"), "", 1, 1000),
    "radio_3": (tr("Tercer anillo, en metros"), "", 0.5, 500), "puntos_3": (tr("Sus puntos"), "", 1, 1000),
    "radio_4": (tr("Anillo exterior, en metros"), "", 0.5, 1000), "puntos_4": (tr("Sus puntos"), "", 1, 1000),
    "euros_punto": (tr("Euros de premio por cada punto"), "", 0, 10000),
    "dano_toma": (tr("Salud que pierdes en una toma sin frenar"), "", 0, 100), "dano_auto": (tr("Y de más si se abrió solo"), "", 0, 100),
    "dano_tejado": (tr("Salud que pierdes al caer en una azotea"), "", 0, 100),
    "confirmar": (tr("Segundos para confirmar el salto del aparato"), "", 1, 30),
    "diana_lejos": (tr("Metros a los que se busca una diana al saltar de un aparato"), "", 50, 100000),
}
_PARA_F = {"frases_salto": (tr("Al saltar"), tr("{alt} y {viento}")), "frases_abre": (tr("Al abrirlo"), "{alt}"), "frases_auto": (tr("Si se abre solo"), "{alt}"),
           "frases_toma": (tr("Toma suave"), ""), "frases_toma_dura": (tr("Toma dura"), ""), "frases_tejado": (tr("Caer en una azotea"), ""), "frases_agua": (tr("Caer al agua"), ""),
           "frases_diana": (tr("Los puntos de la diana"), tr("{metros}, {diana} y {puntos}")), "frases_fuera": (tr("Sin puntos"), ""), "frases_aparato": (tr("El aparato que se pierde"), "")}
_ESC_N = {
    "cuenta": (tr("Segundos de cuenta atrás"), "", 0, 30), "penal_metro": (tr("Puntos de nota por cada metro lejos de la marca"), "", 0, 100),
    "penal_forzoso": (tr("Puntos de nota de más por un aterrizaje forzoso o un golpe en el muelle"), "", 0, 10000),
    "golpe_muelle": (tr("Metros por segundo desde los que se golpea el muelle"), "", 0.5, 50), "puente_grosor": (tr("Metros de grosor del tablero de un puente"), "", 1, 100),
    "puente_dano": (tr("Daño al estrellarte contra un puente, por ciento"), "", 0, 100), "parado": (tr("Metros por segundo a los que una lancha cuenta como parada"), "", 0.1, 5),
}
_ESC_F = {"frases_empieza": (tr("Al empezar"), tr("{nombre} y {desc}")), "frases_punto": (tr("Un punto"), tr("{n} y {total}")), "frases_bajo_puente": (tr("Bajo el puente"), ""),
          "frases_puente_encima": (tr("Por encima del puente"), "{alt}"), "frases_puente_choque": (tr("Contra el puente"), ""), "frases_bajo": (tr("Demasiado bajo"), "{alt}"),
          "frases_final_aterrizar": (tr("A aterrizar"), ""), "frases_final_atracar": (tr("A atracar"), ""), "frases_golpe_muelle": (tr("Golpe en el muelle"), ""),
          "frases_nota": (tr("La nota"), tr("{tiempo}, {metros} y {nota}")), "frases_fallo": (tr("Reto fallido"), "{motivo}")}
_BUC_N = {
    "precio_equipo": (tr("Precio del equipo de buceo con propulsor"), "", 0, 10000000), "aire_segundos": (tr("Segundos de aire con el equipo"), "", 30, 3600),
    "vel_propulsor": (tr("Metros por segundo con el propulsor"), "", 0.5, 20), "cansancio": (tr("Lo que cansa nadar con el equipo, por ciento del normal"), "", 1, 100),
    "deteccion": (tr("Metros a los que el sonar oye un pecio"), "", 10, 3000), "cada": (tr("Segundos entre un hallazgo y el siguiente, dentro del pecio"), "", 0.5, 120),
    "ping_min": (tr("Segundos entre pings del sonar, muy cerca"), "", 0.1, 30), "ping_max": (tr("Y en el límite"), "", 0.2, 60),
}
_BUC_F = {"frases_llegas": (tr("Al llegar a un pecio"), tr("{nombre} y {desc}")), "frases_encuentras": (tr("Un hallazgo"), "{cosa}"), "frases_vacio": (tr("Pecio vacío"), "{nombre}"),
          "frases_todos": (tr("Todos registrados"), "")}

ESQUEMAS = {
    "ajuste_tuneo": {"titulo": tr("Tuneo: nitro, turbo, escape, detector y compartimento"), "resumen": lambda d: tr('Nitro de {get} segundos, {get2} cargas por nivel').format(get=d.get("nitro_segundos", 3), get2=d.get("nitro_cargas", 2)),
                     "campos": _ajuste(tuneo.AJ, _TUNEO_N, _TUNEO_F, enteros=("nitro_cargas", "nitro_recarga", "petardeo_prob", "rueda_tiro_pct"))},
    "claxon": {"titulo": tr("Claxon a elegir en el taller"), "resumen": lambda d: tr('{get}: {get2} euros').format(get=d.get("nombre", "?"), get2=d.get("precio", 0)), "campos": [
        c("id", tr("Identificador"), req=True, ayuda=tr("Una palabra sin espacios. El primero de la lista es el que se pone como de serie.")),
        c("nombre", tr("Nombre"), req=True), c("sonido", tr("Sonido"), "ref", tr("El que suena con la H al volante."), ref="sonido", req=True, defecto="claxon"),
        c("precio", tr("Precio"), "entero", minimo=0, maximo=1000000, defecto=150), c("desc", tr("Cómo suena, explicado"), "largo")]},
    "ajuste_saltos": {"titulo": tr("Saltos con rampa: números y frases"), "resumen": lambda d: tr('Aviso a {get} metros').format(get=d.get("aviso", 90)),
                      "campos": _ajuste(acrobacias.AJ, _SALTOS_N, _SALTOS_F, enteros=("premio_repetido",))},
    "rampa": {"titulo": tr("Rampa para saltar"), "resumen": lambda d: tr('{get}, en {get2}: {get3} por hora').format(get=d.get("nombre", "?"), get2=d.get("mapa", "?"), get3=d.get("velocidad", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True),
        c("mapa", tr("Localidad"), "ref", ref="mapa", req=True, defecto="puerto_bravo"),
        c("cruce", tr("Cruce del que sale"), "par", tr("Número de avenida desde el oeste y número de calle desde el sur, empezando en cero."), etiquetas=(tr("Cruce: avenida"), tr("Cruce: calle")), req=True),
        c("hacia", tr("Hacia dónde se salta"), "opcion", tr("La vía que sale del cruce en ese sentido, que es el del salto."), ops=[("N", tr("Norte")), ("E", tr("Este")), ("S", tr("Sur")), ("O", tr("Oeste"))], req=True, defecto="N"),
        c("metros", tr("Metros desde el cruce"), "decimal", minimo=5, maximo=85, defecto=30),
        c("velocidad", tr("Kilómetros por hora que hacen falta"), "decimal", minimo=10, maximo=300, defecto=70),
        c("largo", tr("Metros que vuela a esa velocidad"), "decimal", tr("Más rápido, algo más, hasta la mitad de más. Que caiga antes del siguiente cruce."), minimo=5, maximo=80, defecto=28),
        c("premio", tr("Premio del primer salto limpio"), "entero", minimo=0, maximo=1000000, defecto=400),
        c("pista", tr("Pista de dónde está"), "largo", tr("Se lee en el móvil mientras no lo has hecho."))]},
    "ajuste_paracaidas": {"titulo": tr("Paracaídas: números y frases"), "resumen": lambda d: tr('{get} euros, se abre solo a {get2} metros').format(get=d.get("precio", 450), get2=d.get("alt_auto", 45)),
                          "campos": _ajuste(acrobacias.AJP, _PARA_N, _PARA_F, enteros=("precio", "puntos_1", "puntos_2", "puntos_3", "puntos_4", "euros_punto"))},
    "salto_paracaidas": {"titulo": tr("Sitio alto para saltar en paracaídas"), "resumen": lambda d: tr('{get}: {get2} metros').format(get=d.get("lugar", "?"), get2=d.get("altura", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("lugar", tr("Lugar"), "ref", tr("Con Intro en él, a pie, se sube a lo alto para saltar."), ref="lugar", req=True),
        c("altura", tr("Altura, en metros"), "decimal", minimo=30, maximo=5000, defecto=120),
        c("diana", tr("Diana de abajo"), "ref", tr("Sin valor, la más cercana de la localidad."), ref="diana"),
        c("desc", tr("Cómo es el sitio"), "largo")]},
    "diana": {"titulo": tr("Diana para el paracaídas"), "resumen": lambda d: f"{d.get('nombre', '?')} ({d.get('mapa', '?')})", "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre, con su artículo"), req=True, ayuda=tr("Por ejemplo: la diana de la Plaza Mayor.")),
        c("mapa", tr("Localidad"), "ref", ref="mapa", req=True, defecto="puerto_bravo"),
        c("xy", tr("Posición del centro"), "par", tr("En metros desde la esquina suroeste de la localidad. Mejor en una plaza, un parque o una playa."), etiquetas=(tr("Centro: metros al este"), tr("Centro: metros al norte")), decimal=True, req=True)]},
    "ajuste_escuelas": {"titulo": tr("Retos de las escuelas: números y frases"), "resumen": lambda d: tr('{get} puntos de nota por metro').format(get=d.get("penal_metro", 1)),
                        "campos": _ajuste(escuelas.AJ, _ESC_N, _ESC_F)},
    "reto": {"titulo": tr("Reto de una escuela"), "resumen": lambda d: f"{d.get('nombre', '?')} ({d.get('escuela', 'vuelo')})", "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True),
        c("escuela", tr("Escuela"), "opcion", ops=[("vuelo", tr("De vuelo: en un aeropuerto o un helipuerto")), ("barco", tr("De navegación: en un embarcadero"))], req=True, defecto="vuelo"),
        c("mapa", tr("Localidad donde se hace"), "ref", tr("La de los barcos es el mar."), ref="mapa", req=True, defecto="puerto_bravo"),
        c("salida", tr("Lugar donde se apunta"), "ref", tr("El aeropuerto, el helipuerto o el embarcadero."), ref="lugar", req=True),
        c("vehiculo", tr("Lo que te prestan"), "ref", ref="modelo", req=True, defecto="avioneta"),
        c("desc", tr("Qué hay que hacer"), "largo", req=True),
        c("puntos", tr("Puntos del recorrido"), "lista", tr("En orden."), sub="punto_reto"),
        c("final", tr("Cómo acaba"), "opcion", ops=[("pasar", tr("Al pasar por el último punto")), ("aterrizar", tr("Aterrizando junto a la marca")), ("atracar", tr("Parando la lancha junto a la marca"))], defecto="pasar"),
        c("final_xy", tr("La marca del final"), "par", tr("Donde hay que aterrizar o atracar, en metros."), etiquetas=(tr("Marca: metros al este"), tr("Marca: metros al norte")), decimal=True, grupo=tr("Final y medallas")),
        c("final_radio", tr("Metros alrededor de la marca que valen"), "decimal", minimo=5, maximo=1000, defecto=40, grupo=tr("Final y medallas")),
        c("limite", tr("Segundos como mucho"), "decimal", minimo=10, maximo=3600, defecto=240, grupo=tr("Final y medallas")),
        c("oro", tr("Nota para el oro, como mucho"), "decimal", tr("La nota son los segundos, más un castigo por cada metro lejos de la marca."), minimo=1, maximo=10000, defecto=60, grupo=tr("Final y medallas")),
        c("plata", tr("Para la plata"), "decimal", minimo=1, maximo=10000, defecto=90, grupo=tr("Final y medallas")),
        c("bronce", tr("Para el bronce"), "decimal", minimo=1, maximo=10000, defecto=130, grupo=tr("Final y medallas")),
        c("premio_oro", tr("Premio del oro"), "entero", minimo=0, maximo=10000000, grupo=tr("Final y medallas")),
        c("premio_plata", tr("Premio de la plata"), "entero", minimo=0, maximo=10000000, grupo=tr("Final y medallas")),
        c("premio_bronce", tr("Premio del bronce"), "entero", minimo=0, maximo=10000000, grupo=tr("Final y medallas"))]},
    "punto_reto": {"titulo": tr("Punto del reto"), "resumen": lambda d: d.get("nombre") or tr("Punto"), "campos": [
        c("xy", tr("Posición"), "par", etiquetas=(tr("Metros al este"), tr("Metros al norte")), decimal=True, req=True),
        c("radio", tr("Metros alrededor que valen"), "decimal", minimo=5, maximo=500, defecto=25),
        c("alt_min", tr("Altura mínima, en metros"), "decimal", tr("Solo en el aire. Sin valor, ninguna."), minimo=0, maximo=10000),
        c("alt_max", tr("Altura máxima, en metros"), "decimal", tr("Solo en el aire. Es un puente: por debajo pasas, a la altura de su tablero te estrellas y por encima no vale."), minimo=0, maximo=10000),
        c("nombre", tr("Cómo se dice"), ayuda=tr("Por ejemplo: el puente del Rompeolas."))]},
    "ajuste_buceo": {"titulo": tr("Buceo con propulsor: números y frases"), "resumen": lambda d: tr('{get} segundos de aire').format(get=d.get("aire_segundos", 240)),
                     "campos": _ajuste(pecios.AJ, _BUC_N, _BUC_F, enteros=("precio_equipo",))},
    "pecio": {"titulo": tr("Pecio del fondo del mar"), "resumen": lambda d: f"{d.get('nombre', '?')}", "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre, con su artículo"), req=True),
        c("mapa", tr("Localidad"), "ref", tr("Un mar."), ref="mapa", req=True, defecto="mar"),
        c("xy", tr("Posición"), "par", etiquetas=(tr("Metros al este"), tr("Metros al norte")), decimal=True, req=True),
        c("radio", tr("Metros alrededor que son el pecio"), "decimal", minimo=5, maximo=300, defecto=25),
        c("desc", tr("Cómo es, al llegar"), "largo"),
        c("cosas", tr("Lo que guarda"), "lista", tr("Se encuentran de una en una, en cualquier orden, y no vuelven a salir."), sub="cosa_pecio")]},
    "cosa_pecio": {"titulo": tr("Lo que guarda un pecio"), "resumen": lambda d: d.get("nombre", "?"), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Cómo se dice, con su artículo"), req=True),
        c("objeto", tr("Objeto de valor que va a la mochila"), "ref", tr("Sin valor, solo el dinero."), ref="objeto_valor"),
        c("euros", tr("Dinero que se encuentra"), "entero", minimo=0, maximo=10000000)]},
    "altura_carrera": {"titulo": tr("Altura de un punto"), "resumen": lambda d: tr('Entre {get} y {get2} metros').format(get=d.get("min", 0), get2=d.get("max", 0)), "campos": [
        c("min", tr("Altura mínima, en metros"), "decimal", tr("Cero, ninguna."), minimo=0, maximo=10000, defecto=0),
        c("max", tr("Altura máxima, en metros"), "decimal", tr("Cero, ninguna."), minimo=0, maximo=10000, defecto=0)]},
}
SECCIONES = [("tuneo", tr("Tuneo: nitro, turbo, escape, detector y compartimento"), "ajuste_tuneo"), ("claxones", tr("Claxones a elegir en el taller"), "claxon"),
             ("saltos", tr("Saltos con rampa: números y frases"), "ajuste_saltos"), ("rampas", tr("Rampas para saltar"), "rampa"),
             ("paracaidas", tr("Paracaídas: números y frases"), "ajuste_paracaidas"), ("paracaidas_saltos", tr("Sitios altos para saltar en paracaídas"), "salto_paracaidas"),
             ("dianas", tr("Dianas para el paracaídas"), "diana"), ("escuelas", tr("Retos de las escuelas: números y frases"), "ajuste_escuelas"),
             ("retos", tr("Retos de las escuelas de vuelo y de navegación"), "reto"), ("buceo", tr("Buceo con propulsor: números y frases"), "ajuste_buceo"),
             ("pecios", tr("Pecios del fondo del mar"), "pecio")]
EFECTOS = [("nitro", tr("Nitro: un empujón con la tecla S; cada nivel da más punta y más cargas")), ("turbo", tr("Turbo: más aceleración y algo más de punta")),
           ("deportivo", tr("Escape deportivo: el motor ruge y petardea, y la policía te oye de más lejos")), ("claxon", tr("Claxon: se elige de oído entre los claxones")),
           ("antibalas", tr("Neumáticos a prueba de balas: los disparos no revientan las ruedas")), ("detector", tr("Detector de radares: avisa de la policía cerca")),
           ("oculto", tr("Compartimento oculto: lo que llevas puede pasar un cacheo")),
           ("tintados", tr("Lunas tintadas: con las ventanillas subidas no se te ve la cara")),
           ("alarma", tr("Alarma antirrobo")), ("inmovilizador", tr("Inmovilizador")), ("localizador", tr("Localizador GPS"))]
CAMPOS_CARRERA = [
    c("tipo", tr("Tipo de carrera"), "opcion", tr("Las aéreas se apuntan en los aeropuertos y helipuertos de su localidad; las demás, en los sitios de carreras."), ops=[("tierra", tr("En tierra o en el mar")), ("aire", tr("Aérea"))]),
    c("vehiculo", tr("Aparato que te prestan si vas a pie"), "ref", tr("Solo en las aéreas."), ref="modelo", si=lambda d: d.get("tipo") == "aire"),
    c("inscripcion", tr("Inscripción"), "entero", tr("Solo en las aéreas. Si vas a pie, incluye el aparato."), minimo=0, maximo=1000000, si=lambda d: d.get("tipo") == "aire"),
    c("alturas", tr("Altura de cada punto"), "lista", tr("Solo en las aéreas: una por punto, sin contar la salida, en el mismo orden."), sub="altura_carrera", como_pares=("min", "max"), si=lambda d: d.get("tipo") == "aire")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    m = next(cp for cp in esquemas["mejora"]["campos"] if cp["k"] == "efecto")
    m["ops"] = list(m["ops"]) + EFECTOS
    esquemas["carrera"]["campos"] += [dict(x) for x in CAMPOS_CARRERA]
    pos = next(k for k, x in enumerate(secciones) if x[0] == "mejoras") + 1
    secciones[pos:pos] = SECCIONES
