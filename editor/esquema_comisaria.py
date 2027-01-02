"""Esquema del editor para la comisaría por dentro (data/datos/comisaria.json): llevar a los detenidos hasta la celda
(juego/calabozo.py), cómo es cada detenido y sus antecedentes, y los turnos en el mostrador con sus casos
(juego/turno_comisaria.py)."""
from juego.i18n import tr
from juego import calabozo, turno_comisaria

from .esquema_policia_equipo import _campos_de, c

_G_FUGA = tr("Que se escapen al bajarles")
_G_APOYO = tr("Pedir apoyo")
_G_DENTRO = tr("Dentro: el registro, el pasillo y la celda")
_G_SITIO = tr("Dónde")
_PCT = tr("De cada cien veces.")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_CALABOZO = {
    "puerta_metros": (tr("Metros a la puerta para entrar con ellos"), _G_SITIO, "", 2, 30),
    "coche_metros": (tr("Metros al coche patrulla para sacarles"), _G_SITIO, tr("También lo lejos de ti que puede estar un detenido para entrar contigo."), 2, 30),
    "agarra_metros": (tr("Metros a los que agarras a quien corre"), _G_FUGA, tr("Como poco, lo que alcanza Intro al reducir a alguien."), 1, 20),
    "pocas": (tr("Con «pocas veces», por cuánto se multiplica"), _G_FUGA, "", 0, 5),
    "muchas": (tr("Con «a menudo», por cuánto se multiplica"), _G_FUGA, "", 0.1, 10),
    "huyo_antes": (tr("Lo que se suma si ya huyó o se peleó en la calle"), _G_FUGA, tr("En puntos de cada cien."), 0, 100),
    "fuga_tope": (tr("Lo más fácil que puede ser que corra"), _G_FUGA, _PCT, 1, 100),
    "fuga_vel": (tr("Velocidad a la que corre esposado, en metros por segundo"), _G_FUGA, tr("Por la calle, quien huye sin esposas corre a unos 4,6."), 0.5, 15),
    "fuga_metros": (tr("Metros a los que le pierdes"), _G_FUGA, "", 10, 500),
    "fuga_segundos": (tr("Segundos hasta que le pierdes"), _G_FUGA, tr("Con más tiempo en las opciones de accesibilidad, son más."), 5, 600),
    "alto_pct": (tr("Veces que se para si le das el alto"), _G_FUGA, _PCT, 0, 100),
    "alto_cada": (tr("Segundos entre un alto y otro que valga"), _G_FUGA, "", 1, 60),
    "fuga_apercibe_pct": (tr("Apercibimiento si se va alguien peligroso y no pediste apoyo"), _G_FUGA, _PCT, 0, 100),
    "peligroso_desde": (tr("Desde cuántos puntos es peligroso"), _G_FUGA, tr("Lo que suman su carácter y sus antecedentes."), 1, 200),
    "apoyo_segundos": (tr("Segundos que tarda el apoyo"), _G_APOYO, "", 1, 300),
    "apoyo_mult": (tr("Con apoyo, por cuánto se multiplica que corra"), _G_APOYO, "", 0, 1),
    "apoyo_descuento": (tr("Lo que se paga de menos con apoyo, por ciento"), _G_APOYO, "", 0, 100),
    "apoyo_caza": (tr("Segundos que tarda el apoyo en coger a quien corre"), _G_APOYO, "", 1, 120),
    "companero_mult": (tr("Con alguien patrullando contigo, por cuánto se multiplica que corra"), _G_APOYO, "", 0, 1),
    "celda_extra": (tr("Euros de más por cada uno si se hace todo bien"), _G_DENTRO, "", 0, 100000),
    "otros_pct": (tr("Lo que cobras si lo acaban otros, por ciento"), _G_DENTRO, "", 0, 100),
    "escondido_pct": (tr("Detenidos que llevan algo escondido"), _G_DENTRO, _PCT, 0, 100),
    "pasillo_pct": (tr("Veces que dan guerra en el pasillo"), _G_DENTRO, _PCT, 0, 100),
    "mal_cerrada_pct": (tr("Fugas por dejar la celda sin cerrar"), _G_DENTRO, _PCT + " " + tr("Sube con lo peligroso que sea."), 0, 100),
    "empujon_queja_pct": (tr("Quejas por empujar a un detenido"), _G_DENTRO, _PCT, 0, 100),
    "seg_paso": (tr("Segundos entre un momento y el siguiente, como poco"), _G_DENTRO, "", 0.1, 30),
}
_G_LARGO = tr("Lo largo que es el turno")
_G_PAGA = tr("Lo que da")
_G_CUENTA = tr("Lo que cuentan las decisiones")
_TURNO = {
    "casos_corto": (tr("Casos del turno corto"), _G_LARGO, "", 1, 30),
    "casos_normal": (tr("Casos del turno normal"), _G_LARGO, "", 1, 30),
    "casos_largo": (tr("Casos del turno largo"), _G_LARGO, "", 1, 30),
    "horas_corto": (tr("Horas del turno corto"), _G_LARGO, "", 1, 24),
    "horas_normal": (tr("Horas del turno normal"), _G_LARGO, "", 1, 24),
    "horas_largo": (tr("Horas del turno largo"), _G_LARGO, "", 1, 24),
    "preguntas": (tr("Preguntas que puedes hacer en cada caso"), _G_LARGO, tr("0, se decide sin preguntar."), 0, 10),
    "paga_bien": (tr("Euros por un caso bien resuelto"), _G_PAGA, "", 0, 100000),
    "paga_regular": (tr("Euros por un caso resuelto a medias"), _G_PAGA, "", 0, 100000),
    "prestigio_bien": (tr("Prestigio que da un caso bien resuelto"), _G_PAGA, "", 0, 20),
    "prestigio_mal": (tr("Prestigio que quita un caso mal resuelto"), _G_PAGA, "", 0, 20),
    "merito_bien": (tr("Lo que suma para ascender un caso bien resuelto"), _G_CUENTA, tr("1 es un aviso resuelto en la calle."), 0, 10),
    "merito_mal": (tr("Lo que resta uno mal resuelto"), _G_CUENTA, tr("Solo de lo que llevas ganado dentro: nunca baja el rango."), 0, 10),
    "servicio_turno": (tr("Lo que suma de más un turno con más aciertos que fallos"), _G_CUENTA, "", 0, 10),
    "queja_pct": (tr("Quejas que prosperan"), _G_CUENTA, tr("De cada cien. Cambia con el rigor de asuntos internos."), 0, 100),
    "queja_suave_pct": (tr("Quejas que prosperan con «cuenta la mitad»"), _G_CUENTA, tr("De cada cien."), 0, 100),
    "soplo_paga": (tr("Lo que sube la paga de un aviso con soplo, por ciento"), _G_CUENTA, "", 0, 500),
    "soplos_max": (tr("Soplos que se guardan, como mucho"), _G_CUENTA, "", 0, 20),
    "rencor_gente": (tr("Gente de más en el aviso de quien te la guarda"), _G_CUENTA, "", 0, 10),
    "rencores_max": (tr("Gente que te la guarda a la vez, como mucho"), _G_CUENTA, "", 0, 20),
    "luego_min": (tr("Días hasta saber cómo acabó un caso, como poco"), _G_CUENTA, "", 1, 60),
    "luego_max": (tr("Y como mucho"), _G_CUENTA, "", 1, 60),
}
_ET_CALABOZO = {
    "frases_llegas": tr("Al parar en la comisaría"), "frases_bajas": tr("Le sacas del coche"), "frases_fuga": tr("Echa a correr"), "frases_agarras": tr("Le agarras"),
    "frases_alto_si": tr("Se para con el alto"), "frases_alto_no": tr("No se para"), "frases_apoyo_caza": tr("Le coge el apoyo"), "frases_se_va": tr("Se escapa"),
    "frases_fuga_apercibe": tr("Se escapa alguien peligroso sin haber pedido apoyo"), "frases_apoyo_pides": tr("Pides apoyo"), "frases_apoyo_llega": tr("Llega el apoyo"),
    "frases_lejos": tr("Intro lejos de la puerta"), "frases_puerta": tr("Entráis"), "frases_mostrador": tr("El mostrador, antes de registrarle"), "frases_registro_hay": tr("Le registras y llevaba algo"),
    "frases_registro_nada": tr("Le registras y no llevaba nada"), "frases_registro_falta": tr("No le registraste y llevaba algo"), "objetos": tr("Lo que puede llevar escondido"),
    "frases_pasillo": tr("El pasillo, sin incidentes"), "frases_trato_bien": tr("Aciertas con el trato"), "frases_trato_mal": tr("No aciertas con el trato"), "frases_empujon": tr("Le empujas"),
    "frases_celda": tr("Delante de la celda"), "frases_abre": tr("Abres la reja"), "frases_dentro": tr("Entra en la celda"), "frases_esposas": tr("Le quitas las esposas dentro"),
    "frases_esposas_fuera": tr("Le quitas las esposas fuera y corre"), "frases_esposas_suerte": tr("Le quitas las esposas fuera y no pasa nada"), "frases_cierra": tr("Cierras con llave"),
    "frases_cierra_vacia": tr("Cierras con él fuera"), "frases_cerrada": tr("Hacerle entrar con la reja cerrada"), "frases_ya": tr("Algo que ya está hecho"), "frases_fin_bien": tr("Al acabar, todo bien"),
    "frases_fin_esposas": tr("Le dejaste las esposas puestas"), "frases_fin_abierta": tr("Dejaste la reja abierta"), "frases_fin_abierta_fuga": tr("Dejaste la reja abierta y se ha ido"),
    "frases_dejas": tr("Te vas antes de acabar"),
}
_N = "{nombre}"
_HU_CALABOZO = dict({k: _N for k in calabozo.AJ._l if k not in ("objetos", "frases_fuga_apercibe", "frases_apoyo_llega", "frases_mostrador", "frases_registro_nada", "frases_empujon", "frases_abre",
                                                               "frases_esposas", "frases_cierra", "frases_cerrada", "frases_ya", "frases_fin_bien", "frases_fin_esposas", "frases_fin_abierta")},
                    frases_llegas="{lugar}, {nombres}, {ficha}", frases_apoyo_pides="{segundos}", frases_lejos="{nombre}, {lugar}, {situar}", frases_registro_hay="{objeto}",
                    frases_registro_falta="{nombre}, {objeto}", frases_celda="{n}")
_ET_TURNO = {
    "frases_empieza": tr("Al empezar el turno"), "frases_otro": tr("Pasa el siguiente caso"), "frases_sin_preguntas": tr("Se acaban las preguntas"), "frases_fin": tr("Al acabar: cómo ha ido"),
    "frases_fin_bien": tr("Ha ido bien"), "frases_fin_mal": tr("Ha ido mal"), "frases_rango": tr("Suma para el ascenso"), "frases_queja": tr("Una queja que prospera"),
    "frases_queja_nada": tr("Una queja que no va a más"), "frases_hoy": tr("Ya has hecho el turno de hoy"), "frases_soplo": tr("Un aviso con soplo"), "frases_rencor": tr("Un aviso con alguien que te la guarda"),
    "frases_luego": tr("Te cuentan cómo acabó un caso"),
}
_PERSONAS = tr("Los nombres se ponen solos y cambian cada vez: {h1}, {h2}... son hombres y {m1}, {m2}... mujeres. Las marcas como [o|a] eligen la forma del protagonista.")
_TIPOS = [("denuncia", tr("Denuncia")), ("calle", tr("Detener, multar o soltar")), ("testigos", tr("Testigos que se contradicen")), ("versiones", tr("Dos versiones")), ("guardia", tr("En la guardia"))]


def _lo_de_dentro():
    return [c("preguntas", tr("Preguntas que se pueden hacer"), "lista", tr("Lo que se contesta a cada una. No da tiempo a hacerlas todas."), sub="pregunta_comisaria"),
            c("opciones", tr("Respuestas"), "lista", tr("Tres: una bien, una regular y una mal. El juego las desordena. Puede ir vacía si el caso tiene verdades distintas."), sub="opcion_comisaria")]


ESQUEMAS = {
    "ajuste_comisaria_calabozo": {"titulo": tr("De agente: del coche patrulla a la celda"),
                                  "resumen": lambda d: tr("{n} euros más si se hace todo bien").format(n=d.get("celda_extra", 20)),
                                  "campos": _campos_de(calabozo.AJ, _CALABOZO, ("agarra_metros", "pocas", "muchas", "fuga_vel", "apoyo_mult", "companero_mult", "seg_paso"),
                                                       listas={"objetos": (_ET_CALABOZO["objetos"], tr("Uno por línea, con su artículo: una navaja pequeña."))}, etiquetas=_ET_CALABOZO, huecos=_HU_CALABOZO)},
    "ajuste_comisaria_turno": {"titulo": tr("De agente: los turnos dentro de la comisaría"),
                               "resumen": lambda d: tr("{n} casos en un turno normal").format(n=d.get("casos_normal", 5)),
                               "campos": _campos_de(turno_comisaria.AJ, _TURNO, ("prestigio_bien", "prestigio_mal", "merito_bien", "merito_mal", "servicio_turno"), etiquetas=_ET_TURNO,
                                                    huecos={"frases_fin": "{bien}, {regular}, {mal}, {euros}", "frases_luego": "{texto}"})},
    "caracter_detenido": {"titulo": tr("Carácter de un detenido"), "resumen": lambda d: d.get("nombre") or d.get("id", "?"), "campos": [
        c("id", tr("Identificador"), req=True),
        c("nombre", tr("Cómo lo dice la central"), req=True, ayuda=tr("Va detrás de su nombre: parece tranquilo, va de chulo.")),
        c("pct", tr("Lo fácil que es que corra"), "entero", tr("En puntos de cada cien; se suman los de sus antecedentes."), minimo=0, maximo=100, defecto=10),
        c("trato", tr("Lo que le calma en el pasillo"), "opcion", ops=[("hablar", tr("Hablarle con calma")), ("sujetar", tr("Sujetarle y seguir")), ("esperar", tr("Esperar a que se le pase"))], defecto="hablar"),
        c("frases", tr("Lo que hace en el pasillo"), "textos", tr("Una por línea. Hueco: {nombre}.")),
    ]},
    "antecedente_detenido": {"titulo": tr("Antecedentes de un detenido"), "resumen": lambda d: d.get("nombre") or d.get("id", "?"), "campos": [
        c("id", tr("Identificador"), req=True),
        c("nombre", tr("Cómo lo dice la central"), req=True, ayuda=tr("Va detrás de su nombre: no tiene antecedentes.")),
        c("pct", tr("Lo que suma a que corra"), "entero", tr("En puntos de cada cien."), minimo=0, maximo=100, defecto=0),
        c("peso", tr("Cuántas veces sale frente a los demás"), "decimal", tr("El doble de peso, el doble de veces."), minimo=0, maximo=100, defecto=1.0),
    ]},
    "pregunta_comisaria": {"titulo": tr("Pregunta de un caso de la comisaría"), "resumen": lambda d: d.get("t", "?"), "campos": [
        c("t", tr("Lo que preguntas o haces"), req=True), c("r", tr("Lo que te contestan"), "largo", _PERSONAS, req=True)]},
    "opcion_comisaria": {"titulo": tr("Respuesta de un caso de la comisaría"), "resumen": lambda d: d.get("t", "?"), "campos": [
        c("t", tr("Lo que decides"), req=True),
        c("r", tr("Lo que pasa"), "largo", _PERSONAS, req=True),
        c("nota", tr("Cómo está"), "opcion", ops=[("bien", tr("Bien")), ("regular", tr("Regular")), ("mal", tr("Mal"))], defecto="regular"),
        c("queja", tr("Puede acabar en una queja"), "si_no", tr("Y una queja, en un apercibimiento."), defecto=False),
        c("avisos", tr("Lo que trae a los avisos"), "opcion", ops=[("", tr("Nada")), ("soplo", tr("Un soplo: un aviso se pagará mejor")), ("rencor", tr("Alguien que te la guarda: un aviso con más gente"))], defecto=""),
        c("luego", tr("Lo que te cuentan días después"), "largo", tr("Vacío, nada.")),
    ]},
    "verdad_comisaria": {"titulo": tr("Una verdad de un caso de la comisaría"), "resumen": lambda d: ((d.get("opciones") or [{}])[0]).get("t", "?"), "campos": _lo_de_dentro()},
    "caso_comisaria": {"titulo": tr("Caso del mostrador de la comisaría"), "resumen": lambda d: d.get("texto", "?")[:60], "campos": [
        c("id", tr("Identificador"), req=True),
        c("tipo", tr("Clase de caso"), "opcion", ops=_TIPOS, defecto="guardia"),
        c("texto", tr("Lo que pasa"), "largo", _PERSONAS, req=True),
        c("sonido", tr("Sonido"), "texto", tr("Uno de los sonidos del juego, o vacío.")),
    ] + _lo_de_dentro() + [
        c("variantes", tr("Verdades distintas"), "lista", tr("El mismo caso, con otra verdad detrás: cada vez sale una. Cada una lleva sus preguntas y sus respuestas."), sub="verdad_comisaria")]},
}
SECCIONES = [("comisaria_calabozo", tr("De agente: del coche patrulla a la celda"), "ajuste_comisaria_calabozo"),
             ("comisaria_caracteres", tr("De agente: cómo son los detenidos"), "caracter_detenido"),
             ("comisaria_antecedentes", tr("De agente: los antecedentes de los detenidos"), "antecedente_detenido"),
             ("comisaria_turno", tr("De agente: los turnos dentro de la comisaría"), "ajuste_comisaria_turno"),
             ("comisaria_casos", tr("De agente: los casos del mostrador"), "caso_comisaria")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    nuevas = [x for x in SECCIONES if not any(s[0] == x[0] for s in secciones)]
    pos = next((k for k, x in enumerate(secciones) if x[0] == "policia_dureza"), len(secciones) - 1) + 1
    secciones[pos:pos] = nuevas
