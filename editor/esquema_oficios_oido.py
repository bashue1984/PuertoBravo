"""Esquema del editor para los oficios que se trabajan de oído (data/datos/oficios_oido.json): los números y las frases, cada
oficio, lo que trae cada turno (juego/oido_datos.py) y la empresa propia (juego/empresa_oficio.py)."""
from juego.i18n import tr
from juego import empresa_oficio, oido_datos
from .esquema_vida_honrada import _campos, c

_PCT = tr("Por ciento, de 0 a 100.")
_SEG = tr("Segundos de verdad.")
_NIVELES = (("facil", tr("en fácil")), ("normal", tr("en normal")), ("dificil", tr("en difícil")))


def _tres(clave, etiqueta, maximo):
    return {f"{clave}_{d}": (f"{etiqueta}, {n}", "", 1, maximo) for d, n in _NIVELES}


_NUM = {
    **_tres("casos", tr("Trabajos por jornada de electricista, cerrajero y veterinario"), 20),
    **_tres("circuitos", tr("Electricista: circuitos del cuadro"), 12), **_tres("averias", tr("Electricista: averías a la vez"), 10),
    **_tres("pines", tr("Cerrajero: pines de la cerradura"), 10), **_tres("llamadas", tr("Centralita: llamadas por turno"), 30),
    **_tres("tramos", tr("Locutor: tramos del programa"), 30),
    "alturas": (tr("Cerrajero: alturas de cada pin"), "", 3, 20), "intentos": (tr("Cerrajero: veces que se puede girar la llave mal"), "", 1, 20),
    "reloj_electricista": (tr("Electricista: plazo de cada avería"), _SEG, 10, 1000), "reloj_cerrajero": (tr("Cerrajero: plazo de cada puerta"), _SEG, 10, 1000),
    "reloj_veterinario": (tr("Veterinario: plazo de cada animal"), _SEG, 10, 1000), "aviso_reloj": (tr("Cuándo se avisa de que se acaba el tiempo"), _SEG, 1, 100),
    "reloj_facil_pct": (tr("Los plazos en fácil, en por ciento"), "", 10, 1000), "reloj_dificil_pct": (tr("Los plazos en difícil, en por ciento"), "", 10, 1000),
    "reloj_mucho_pct": (tr("Los plazos con el doble de tiempo, en por ciento"), "", 100, 1000),
    "linea_espera": (tr("Centralita: lo que aguanta una llamada"), _SEG, 10, 1000), "llamada_cada": (tr("Centralita: cada cuánto entra otra llamada"), _SEG, 5, 1000),
    "unidad_ocupada": (tr("Centralita: lo que tarda en volver una unidad"), _SEG, 5, 1000), "accion_segundos": (tr("Centralita: lo que tarda cada pregunta"), _SEG, 0, 60),
    "cancion_segundos": (tr("Locutor: lo que dura el final de la canción"), _SEG, 6, 120), "entrada_bien": (tr("Locutor: margen para entrar bien"), _SEG, 0.1, 5),
    "entrada_regular": (tr("Locutor: margen para entrar casi bien"), _SEG, 0.2, 10), "silencio_max": (tr("Locutor: silencio que se aguanta"), _SEG, 1, 60),
    "fragmento_segundos": (tr("Locutor: lo que dura cada trozo de un oyente"), _SEG, 1, 60),
    "nota_palabras": (tr("Nota que quita pedir las palabras con la H"), _PCT, 0, 100), "nota_error": (tr("Nota que quita un error"), _PCT, 0, 100),
    "nota_sano": (tr("Electricista: nota que quita desmontar un circuito sano"), _PCT, 0, 100), "nota_tarde": (tr("Nota más alta si sale mal o no da tiempo"), _PCT, 0, 100),
    "nota_calambre": (tr("Electricista: nota que quita un calambrazo"), _PCT, 0, 100), "nota_rota": (tr("Cerrajero: nota más alta si se rompe la cerradura"), _PCT, 0, 100),
    "nota_mordisco": (tr("Veterinario: nota que quita un mordisco"), _PCT, 0, 100), "nota_repetir": (tr("Centralita: nota que quita volver a preguntar el sitio"), _PCT, 0, 100),
    "bien_desde": (tr("Nota desde la que un trabajo está bien hecho"), _PCT, 1, 100),
    "paga_minima_pct": (tr("Lo que se cobra con nota cero, en por ciento"), _PCT, 0, 100), "categoria_pct": (tr("Lo que sube la paga cada categoría"), _PCT, 0, 100),
    "aprendiz_pct": (tr("Lo que cobra un aprendiz sin título, en por ciento"), _PCT, 1, 100), "antiguedad_cada": (tr("Cada cuántas jornadas sube la antigüedad"), "", 1, 1000),
    "antiguedad_pct": (tr("Lo que sube la paga cada vez por antigüedad"), _PCT, 0, 100), "antiguedad_max_pct": (tr("Tope de la antigüedad, en por ciento"), "", 1, 300),
    "prestigio_bien": (tr("Prestigio de una buena jornada"), "", 0, 20), "prestigio_mal": (tr("Prestigio que quita una mala"), "", 0, 20), "animo_bien": (tr("Ánimo de una buena jornada"), "", 0, 100),
    "multa_rota": (tr("Cerrajero: lo que cuesta una cerradura rota"), "", 0, 100000), "seguidores": (tr("Locutor: seguidores que gana un programa perfecto"), "", 0, 100000),
    "calambre_salud": (tr("Salud que quita un calambrazo"), "", 0, 100), "mordisco_salud": (tr("Salud que quita un mordisco o una coz"), "", 0, 100),
    "nervios_accion": (tr("Veterinario: nervios que da cada vez que se le toca"), _PCT, 1, 100), "nervios_calma": (tr("Veterinario: nervios que quita una caricia"), _PCT, 1, 100),
    "baja_accidentes": (tr("Accidentes en un turno que traen una baja"), "", 1, 20), "baja_dias": (tr("Días de baja"), "", 1, 60), "baja_paga": (tr("Lo que se cobra por día de baja"), "", 0, 10000),
    "grave_prestigio": (tr("Prestigio que quita un error grave"), "", 0, 100), "grave_animo": (tr("Ánimo que quita un error grave"), "", 0, 100),
    "graves_suspension": (tr("Errores graves en un turno que traen una suspensión"), "", 1, 20), "suspension_dias": (tr("Días de suspensión"), "", 1, 60),
    "ladron_antecedente_pct": (tr("Cerrajero: probabilidad de acabar fichado por abrir a un ladrón"), _PCT, 0, 100),
    "cerradura_precio": (tr("Lo que cuesta la cerradura nueva de tu casa"), "", 1, 100000), "cerradura_dias": (tr("Días que protege una cerradura nueva"), "", 1, 1000),
    "cerradura_robo_pct": (tr("Cuánto baja el riesgo de robo"), _PCT, 0, 100), "ganzua_ruido_pct": (tr("Cuánto baja el ruido de la ganzúa si eres cerrajero"), _PCT, 0, 100),
    "emisora_reputacion": (tr("Nombre que gana tu emisora con un buen programa tuyo"), "", 0, 100),
}
_FRASES = {
    "frases_aprendiz": (tr("Al trabajar sin título"), ""), "frases_otro_caso": (tr("Al pasar al siguiente trabajo"), ""), "frases_reloj": (tr("Se acaba el tiempo"), ""), "frases_tarde": (tr("No ha dado tiempo"), ""),
    "frases_fin": (tr("Al acabar la jornada"), "{oficio}, {bien}, {total}, {nota}, {euros}"), "frases_fin_nada": (tr("Al irse sin hacer nada"), ""), "frases_sube": (tr("Al ascender"), "{categoria}"),
    "frases_falta_titulo": (tr("Ascendería, pero falta el título"), "{categoria}, {titulo}"), "frases_baja": (tr("Baja por accidente"), "{dia}, {euros}"), "frases_de_baja": (tr("Aún de baja"), "{dia}"),
    "frases_suspension": (tr("Suspensión"), "{dia}"), "frases_suspendido": (tr("Aún con la suspensión"), "{dia}"), "frases_hoy_ya": (tr("Ya ha trabajado hoy"), ""),
    "frases_electricista": (tr("Electricista: al empezar"), ""), "frases_calambre": (tr("Electricista: calambrazo"), ""), "frases_luz_bien": (tr("Electricista: todo arreglado"), ""), "frases_luz_mal": (tr("Electricista: queda avería"), ""),
    "frases_cerrajero": (tr("Cerrajero: al empezar"), ""), "frases_abre": (tr("Cerrajero: la puerta se abre"), ""), "frases_no_gira": (tr("Cerrajero: la llave no gira"), ""), "frases_rota": (tr("Cerrajero: la cerradura se rompe"), ""),
    "frases_abres_dueno": (tr("Cerrajero: era su casa"), ""), "frases_abres_ladron": (tr("Cerrajero: era un ladrón"), ""), "frases_niegas_dueno": (tr("Cerrajero: te niegas y era su casa"), ""),
    "frases_niegas_ladron": (tr("Cerrajero: te niegas y era un ladrón"), ""), "frases_ladron_antecedente": (tr("Cerrajero: queda en tu ficha"), ""),
    "frases_veterinario": (tr("Veterinario: al empezar"), ""), "frases_calma": (tr("Veterinario: lo calmas"), ""), "frases_nervioso": (tr("Veterinario: se pone nervioso"), ""), "frases_ataque": (tr("Veterinario: te hace daño"), ""),
    "frases_cura_bien": (tr("Veterinario: aciertas"), ""), "frases_cura_mal": (tr("Veterinario: fallas"), ""), "frases_muere": (tr("Veterinario: el animal muere"), ""), "frases_dosis_mal": (tr("Veterinario: la dosis no era esa"), ""),
    "frases_centralita": (tr("Centralita: al empezar"), ""), "frases_suena": (tr("Centralita: entra una llamada"), "{n}"), "frases_histeria": (tr("Centralita: no se le entiende"), ""), "frases_tranquila": (tr("Centralita: se calma"), ""),
    "frases_salen": (tr("Centralita: sale una unidad"), "{unidad}, {lugar}"), "frases_llegan_bien": (tr("Centralita: llegan a tiempo"), ""), "frases_unidad_mal": (tr("Centralita: no era esa unidad"), ""),
    "frases_lugar_mal": (tr("Centralita: no era ese sitio"), ""), "frases_ocupada": (tr("Centralita: la unidad está fuera"), "{unidad}"), "frases_cuelga": (tr("Centralita: la llamada se corta"), "{n}"),
    "frases_muerte": (tr("Centralita: alguien muere"), ""), "frases_broma_bien": (tr("Centralita: cuelgas una broma"), ""), "frases_broma_mal": (tr("Centralita: no era una broma"), ""), "frases_broma_unidad": (tr("Centralita: mandas una unidad a una broma"), ""),
    "frases_locutor": (tr("Locutor: al empezar"), ""), "frases_entrada_bien": (tr("Locutor: entras a tiempo"), ""), "frases_entrada_regular": (tr("Locutor: entras casi a tiempo"), ""), "frases_pisas": (tr("Locutor: pisas la canción"), ""),
    "frases_silencio": (tr("Locutor: silencio en antena"), ""), "frases_nivel_bien": (tr("Locutor: la voz, en su nivel"), ""), "frases_nivel_bajo": (tr("Locutor: la voz, baja"), ""), "frases_nivel_alto": (tr("Locutor: la voz, alta"), ""),
    "frases_cortas_bien": (tr("Locutor: cortas a tiempo"), ""), "frases_cortas_mal": (tr("Locutor: cortas a quien no debías"), ""), "frases_no_cortas": (tr("Locutor: no cortas a tiempo"), ""), "frases_escuchas": (tr("Locutor: acaba la llamada"), ""),
    "frases_seguidores": (tr("Locutor: seguidores nuevos"), "{n}"), "frases_arreglo_propio": (tr("Arreglas la luz de algo tuyo"), "{averia}"), "frases_cerradura": (tr("Cerradura nueva en tu casa"), "{casa}"),
}
_LISTAS = {"averias_electricas_casa": (tr("Averías de tus casas que arregla un electricista"), tr("Una por línea, con las mismas palabras que en las averías de las casas y los negocios."))}

_NUM_EMP = {
    "rep_inicial": (tr("Nombre de la empresa al abrir"), _PCT, 1, 100), "rep_bien": (tr("Nombre que da un encargo bien hecho"), _PCT, 0, 100), "rep_mal": (tr("Nombre que quita uno mal hecho"), _PCT, 0, 100),
    "rep_caduca": (tr("Nombre que quita dejar caducar uno"), _PCT, 0, 100), "rep_error": (tr("Nombre que quita un error de tu gente"), _PCT, 0, 100), "rep_emisora": (tr("Nombre que da al día tener una emisora"), _PCT, 0, 100),
    "encargo_dias": (tr("Días que espera un encargo"), "", 1, 30), "encargos_max": (tr("Encargos a la vez, como mucho"), "", 1, 20), "encargo_pct": (tr("Probabilidad de encargo al día, sin nombre"), _PCT, 0, 100),
    "encargo_rep_pct": (tr("Lo que suma a esa probabilidad el nombre a 100"), _PCT, 0, 100), "paga_rep_pct": (tr("Lo que sube la paga con el nombre a 100"), "", 0, 300),
    "error_pct": (tr("Probabilidad al día de un error, por persona"), _PCT, 0, 100), "error_coste": (tr("Lo que cuesta ese error"), "", 0, 100000),
    "traspaso_pct": (tr("Lo que se cobra al traspasarla con el nombre a 100, en por ciento de la licencia"), "", 0, 1000),
}
_FRASES_EMP = {
    "frases_abre": (tr("Al abrir la empresa"), "{nombre}"), "frases_encargo": (tr("Llega un encargo"), "{nombre}, {lugar}, {dia}, {euros}"), "frases_bien": (tr("Encargo bien hecho"), "{nombre}, {euros}"),
    "frases_mal": (tr("Encargo mal hecho"), ""), "frases_caduca": (tr("Un encargo caduca"), "{nombre}, {lugar}"), "frases_noche": (tr("Lo que deja tu gente"), "{nombre}, {euros}"),
    "frases_noche_mal": (tr("Tu gente cuesta más de lo que deja"), "{nombre}, {euros}"), "frases_sin_pagar": (tr("No llega para los sueldos"), "{nombre}"), "frases_error": (tr("Un error de tu gente"), "{nombre}, {euros}"),
    "frases_cierra": (tr("Al traspasarla"), "{nombre}, {euros}"),
}
_LISTAS_EMP = {"tipos_sitio": (tr("En qué tipos de lugar hay encargos"), tr("Uno por línea: tienda, bar, comida..."))}

_RITMOS = [("seguido", tr("seguido")), ("irregular", tr("a ratos, sin orden")), ("a_golpes", tr("a golpes, con ritmo"))]
_ZONAS = [("corazon", tr("el corazón")), ("pulmones", tr("los pulmones")), ("barriga", tr("la barriga")), ("patas", tr("las patas")), ("boca", tr("la boca"))]
_UNIDADES = [("ambulancia", tr("la ambulancia")), ("policia", tr("la policía")), ("bomberos", tr("los bomberos")), ("rescate", tr("el equipo de rescate"))]
_CLASES = [("cancion", tr("una canción que acaba")), ("nivel", tr("el nivel de la voz")), ("directo", tr("un oyente que habla por trozos")), ("oyente", tr("un oyente que pregunta"))]
_SONIDO = tr("Un sonido del juego o de tu mod, o vacío.")


def _es(clase):
    return lambda d: d.get("clase", "oyente") == clase


ESQUEMAS = {
    "ajuste_oficios_oido": {"titulo": tr("Los oficios de oído: números y frases"), "resumen": lambda d: tr("{n} trabajos en normal").format(n=d.get("casos_normal", 3)), "campos": _campos(oido_datos.AJ, _NUM, _FRASES, _LISTAS)},
    "ajuste_empresa_oficio": {"titulo": tr("Tu empresa de un oficio: números y frases"), "resumen": lambda d: tr("{n} encargos a la vez").format(n=d.get("encargos_max", 4)), "campos": _campos(empresa_oficio.AJ, _NUM_EMP, _FRASES_EMP, _LISTAS_EMP)},
    "categoria_oido": {"titulo": tr("Categoría de un oficio"), "resumen": lambda d: tr("{nombre}, con {n} jornadas bien hechas").format(nombre=d.get("nombre", "?"), n=d.get("bien", 0)), "campos": [
        c("nombre", tr("Cómo se dice"), req=True, ayuda=tr("Con las marcas de género: «cerrajer[o|a]».")), c("bien", tr("Jornadas bien hechas que pide"), "entero", minimo=0, maximo=10000, defecto=4),
        c("titulo", tr("Título que pide, además del del oficio"), "ref", ref="titulo_estudios")]},
    "oficio_oido": {"titulo": tr("Un oficio que se trabaja de oído"), "resumen": lambda d: d.get("nombre", d.get("id", "?")), "campos": [
        c("id", tr("Identificador"), "opcion", tr("Cada uno tiene su manera de jugarse; aquí se cambia lo demás."), req=True, defecto="electricista",
          ops=[("electricista", tr("electricista")), ("cerrajero", tr("cerrajero")), ("veterinario", tr("veterinario")), ("centralita", tr("centralita de emergencias")), ("locutor", tr("locutor de radio"))]),
        c("nombre", tr("Cómo se dice"), req=True, ayuda=tr("En minúscula y con las marcas de género.")), c("titulo", tr("Título de la pantalla del turno"), req=True), c("desc", tr("Qué se hace"), "largo"),
        c("lugares", tr("Lugares donde se trabaja"), "textos", tr("Identificadores de lugares, uno por línea.")), c("tipos", tr("O tipos de lugar"), "textos", tr("Uno por línea: comisaria, hospital...")),
        c("titulos", tr("Títulos que valen"), "textos", tr("Identificadores de títulos o de grados, uno por línea. Vale cualquiera."), req=True),
        c("aprendiz", tr("Se puede trabajar sin título, de aprendiz"), "si_no"), c("limpio", tr("No admite antecedentes graves"), "si_no"),
        c("paga", tr("Paga de una jornada perfecta"), "entero", minimo=1, maximo=100000, defecto=160), c("horas", tr("Horas de la jornada"), "entero", minimo=1, maximo=24, defecto=6),
        c("categorias", tr("Categorías, de menos a más"), "lista", tr("Se asciende con jornadas bien hechas."), sub="categoria_oido"),
        c("circuitos", tr("Electricista: nombres de los circuitos"), "textos", tr("Uno por línea."), si=lambda d: d.get("id") == "electricista"),
        c("sitios", tr("Electricista: dónde hay averías"), "textos", tr("Uno por línea, como se dice: «un piso del centro»."), si=lambda d: d.get("id") == "electricista")]},
    "averia_electrica": {"titulo": tr("Avería eléctrica"), "resumen": lambda d: d.get("nombre", d.get("id", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Qué es"), req=True, ayuda=tr("«un cable suelto».")), c("sonido", tr("Cómo suena"), "texto", _SONIDO + " " + tr("Vacío: el circuito calla.")),
        c("tono", tr("Tono"), "decimal", tr("1 es el del sonido; más, más agudo."), minimo=0.3, maximo=3, defecto=1.0), c("ritmo", tr("Ritmo"), "opcion", ops=_RITMOS, defecto="seguido"),
        c("dice", tr("Cómo suena, con palabras"), req=True), c("arreglo", tr("Cómo se arregla"), req=True)]},
    "caso_cerrajero": {"titulo": tr("Alguien que pide que le abran"), "resumen": lambda d: str(d.get("dice", "?"))[:60], "campos": [
        c("id", tr("Identificador"), req=True), c("dice", tr("Quién es y qué cuenta"), "largo", req=True), c("prueba", tr("Lo que enseña si se le pide una prueba"), "largo", tr("Que dé una pista clara de si vive allí."), req=True),
        c("vive", tr("Vive allí de verdad"), "si_no")]},
    "paciente_veterinario": {"titulo": tr("Animal de la consulta"), "resumen": lambda d: d.get("nombre", d.get("id", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Cómo se dice"), req=True), c("sonido", tr("Su voz"), "texto", _SONIDO), c("peso_min", tr("Peso mínimo, en kilos"), "entero", minimo=1, maximo=5000, defecto=5),
        c("peso_max", tr("Peso máximo, en kilos"), "entero", minimo=1, maximo=5000, defecto=20), c("nervios", tr("Lo nervioso que llega"), "entero", _PCT, minimo=0, maximo=90, defecto=20), c("ataque", tr("Sonido si se revuelve"), "texto", _SONIDO)]},
    "mal_animal": {"titulo": tr("Mal de un animal"), "resumen": lambda d: d.get("nombre", d.get("id", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Qué tiene"), req=True, ayuda=tr("«una bronquitis».")), c("zona", tr("Dónde se nota"), "opcion", ops=_ZONAS, defecto="corazon", req=True),
        c("queja", tr("Lo que cuenta su familia"), req=True), c("dice", tr("Lo que se nota, con palabras"), req=True), c("sonido", tr("Lo que se oye"), "texto", _SONIDO + " " + tr("Vacío: silencio, que también es una pista.")),
        c("tono", tr("Tono"), "decimal", minimo=0.3, maximo=3, defecto=1.0), c("cada", tr("Cada cuántos segundos suena"), "decimal", minimo=0.1, maximo=10, defecto=1.0), c("irregular", tr("Suena sin compás"), "si_no"),
        c("medicina", tr("La medicina"), req=True), c("dosis", tr("Miligramos por kilo"), "entero", minimo=1, maximo=1000, defecto=2), c("grave", tr("Equivocarse puede matarlo"), "si_no"),
        c("animales", tr("Solo en estos animales"), "textos", tr("Identificadores de los animales de la consulta, uno por línea. Vacío: todos."))]},
    "llamada_emergencia": {"titulo": tr("Llamada a la centralita"), "resumen": lambda d: str(d.get("dice", "?"))[:60], "campos": [
        c("id", tr("Identificador"), req=True), c("dice", tr("Lo que dice al descolgar"), "largo", req=True), c("donde", tr("Cómo dice el sitio"), "largo", tr("Con el hueco {lugar}, que es un sitio de la localidad."), req=True),
        c("que", tr("Lo que pasa"), "largo", req=True), c("unidad", tr("A quién hay que mandar"), "opcion", ops=_UNIDADES, defecto="policia"), c("fondo", tr("Lo que se oye de fondo"), "texto", _SONIDO),
        c("fondo_dice", tr("El fondo, con palabras")), c("nervios", tr("Hay que tranquilizar antes"), "si_no"), c("grave", tr("Un error cuesta una vida"), "si_no"), c("broma", tr("Es una broma"), "si_no")]},
    "respuesta_radio": {"titulo": tr("Respuesta a un oyente"), "resumen": lambda d: d.get("texto", "?"), "campos": [
        c("texto", tr("Lo que haces"), req=True), c("nota", tr("Nota"), "entero", _PCT, minimo=0, maximo=100, defecto=50), c("dice", tr("Lo que pasa"), "largo", req=True)]},
    "tramo_radio": {"titulo": tr("Tramo de un programa de radio"), "resumen": lambda d: d.get("nombre", d.get("id", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("clase", tr("Qué es"), "opcion", ops=_CLASES, defecto="oyente", req=True, recarga=True), c("nombre", tr("El título de la canción o quién llama"), req=True),
        c("sonido", tr("La canción"), "texto", _SONIDO, si=_es("cancion")), c("dice", tr("Lo que se dice"), "largo", tr("En una canción, lo que dices al entrar; en un oyente, lo que pregunta."), si=lambda d: d.get("clase", "oyente") in ("cancion", "oyente")),
        c("trozos", tr("Lo que va diciendo"), "textos", tr("Un trozo por línea."), si=_es("directo")),
        c("corta_en", tr("En qué trozo lo dice"), "entero", tr("Contando desde cero: hay que cortar justo antes. Menos uno: no dice nada malo."), minimo=-1, maximo=50, defecto=-1, si=_es("directo")),
        c("opciones", tr("Lo que se le puede contestar"), "lista", sub="respuesta_radio", si=_es("oyente"))]},
    "empresa_oficio": {"titulo": tr("Empresa de un oficio"), "resumen": lambda d: d.get("nombre", d.get("id", "?")), "campos": [
        c("id", tr("De qué oficio"), "opcion", ops=[("electricista", tr("electricista")), ("cerrajero", tr("cerrajero")), ("veterinario", tr("veterinario"))], defecto="electricista", req=True),
        c("nombre", tr("Cómo se dice"), req=True, ayuda=tr("«tu empresa de electricidad».")), c("desc", tr("Qué hace y qué pide"), "largo"), c("nombres", tr("Nombres que puede tener"), "textos", tr("Uno por línea. {apellido} es el tuyo.")),
        c("licencia", tr("Lo que cuesta abrirla"), "entero", minimo=1, maximo=10000000, defecto=3000), c("categoria", tr("Categoría que pide"), "entero", tr("Cero es la primera."), minimo=0, maximo=10, defecto=1),
        c("encargo", tr("Lo que se cobra por un encargo"), "entero", minimo=1, maximo=100000, defecto=140), c("empleados_max", tr("Gente que cabe"), "entero", minimo=0, maximo=50, defecto=4),
        c("sueldo", tr("Sueldo de cada persona al día"), "entero", minimo=0, maximo=10000, defecto=60), c("ingreso_empleado", tr("Lo que trae cada persona al día"), "entero", minimo=0, maximo=10000, defecto=100)]},
}
SECCIONES = [("ajuste_oficios_oido", tr("Los oficios de oído: números y frases"), "ajuste_oficios_oido"), ("oficios_oido", tr("Los oficios de oído: cada oficio"), "oficio_oido"),
             ("averias_electricas", tr("Los oficios de oído: averías del electricista"), "averia_electrica"), ("casos_cerrajero", tr("Los oficios de oído: quién llama al cerrajero"), "caso_cerrajero"),
             ("pacientes_veterinario", tr("Los oficios de oído: animales de la consulta"), "paciente_veterinario"), ("males_animales", tr("Los oficios de oído: males de los animales"), "mal_animal"),
             ("llamadas_emergencia", tr("Los oficios de oído: llamadas a la centralita"), "llamada_emergencia"), ("tramos_radio", tr("Los oficios de oído: tramos de la radio"), "tramo_radio"),
             ("ajuste_empresa_oficio", tr("Tu empresa de un oficio: números y frases"), "ajuste_empresa_oficio"), ("empresas_oficio", tr("Tu empresa de un oficio: las que se pueden abrir"), "empresa_oficio")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "clientes_turnos"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
