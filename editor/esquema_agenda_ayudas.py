"""Esquema del editor para la agenda del móvil, los marcadores, las ayudas al volante y en el combate y la ventana para baja
visión (1.8.3; data/datos/agenda_ayudas.json; juego/agenda.py, juego/marcadores.py, juego/ayudas_juego.py y
juego/baja_vision.py): sus números, sus frases, las ideas para ahora y los colores de la ventana."""
from juego.i18n import tr
from juego import agenda, ayudas_juego, marcadores


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_AGE = tr("La agenda")
_G_IDE = tr("Ideas para ahora")
_G_MAR = tr("Los marcadores")
_G_CRU = tr("La velocidad fija")
_G_FIJ = tr("El enemigo fijado")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUM_AGENDA = {
    "dias_vista": (tr("Días que se ven en la agenda"), _G_AGE, "", 1, 60),
    "antelacion_normal": (tr("Minutos antes en que se avisa"), _G_AGE, tr("Con la opción de serie. Con cero, solo a la hora."), 0, 600),
    "antelacion_pronto": (tr("Minutos antes en que se avisa, con más antelación"), _G_AGE, "", 0, 1440),
    "hora_dia": (tr("Hora a la que se avisa de lo que solo tiene día"), _G_AGE, tr("De 0 a 23."), 0, 23),
    "margen": (tr("Minutos que sigue saliendo lo ya empezado"), _G_AGE, tr("Y en los que todavía se avisa si llegas tarde."), 0, 600),
    "dias_funciones": (tr("Días de funciones de teatro y conciertos que se ven"), _G_AGE, tr("La próxima de cada sala de la localidad."), 0, 14),
    "max_recordatorios": (tr("Recordatorios tuyos como mucho"), _G_AGE, "", 1, 500),
    "ideas_max": (tr("Ideas que se proponen"), _G_IDE, "", 1, 10),
    "ideas_metros": (tr("Metros a los que se buscan"), _G_IDE, "", 50, 20000),
}
_FRASES_AGENDA = {"frases_aviso_antes": (tr("Aviso antes de la hora"), "{minutos}, {texto}"), "frases_aviso_hora": (tr("Aviso a la hora"), "{texto}"),
                  "frases_aviso_dia": (tr("Aviso de lo que solo tiene día"), "{texto}"), "frases_al_cargar": (tr("Al cargar, varias cosas hoy"), "{n}, {cuando}, {texto}"),
                  "frases_al_cargar_una": (tr("Al cargar, una cosa hoy"), "{cuando}, {texto}"), "frases_sin_ideas": (tr("Cuando no hay ideas"), "")}
_NUM_MARCADORES = {
    "radar_metros": (tr("Metros a los que salen en el radar"), _G_MAR, "", 10, 5000),
    "maximo": (tr("Marcadores como mucho"), _G_MAR, "", 1, 1000),
    "ofertas_max": (tr("Marcadores que te pasan, en espera, como mucho"), _G_MAR, "", 1, 100),
}
_FRASES_MARCADORES = {"frases_recibido": (tr("Te pasan uno"), "{nombre}, {marca}"), "frases_aceptado": (tr("Lo aceptas"), "{marca}"),
                      "frases_enviado": (tr("Lo pasas"), "{nombre}, {marca}"), "frases_llegas": (tr("Llegas a su localidad"), "{localidad}, {marca}")}
_NUM_AYUDAS = {
    "crucero_paso_kmh": (tr("Kilómetros por hora que sube o baja con Mayúsculas y las flechas"), _G_CRU, "", 1, 50),
    "crucero_min_kmh": (tr("Velocidad mínima que se puede fijar, en kilómetros por hora"), _G_CRU, "", 1, 100),
    "crucero_freno": (tr("Cuánto frena para bajar a la velocidad fija"), _G_CRU, tr("Una parte del freno del vehículo: 0,45 es algo menos de la mitad."), 0.05, 2),
    "tocado_pct": (tr("Por debajo de esta vida, en tanto por ciento, está tocado"), _G_FIJ, "", 1, 100),
    "malherido_pct": (tr("Por debajo de esta, malherido"), _G_FIJ, "", 1, 100),
    "a_punto_pct": (tr("Por debajo de esta, a punto de caer"), _G_FIJ, "", 1, 100),
    "tono_lleno": (tr("Tono del acierto con la vida entera"), _G_FIJ, tr("Con la opción del acierto según la vida. 1 es el tono normal; 2, una octava más agudo."), 0.3, 5),
    "tono_vacio": (tr("Tono del acierto a punto de caer"), _G_FIJ, "", 0.3, 5),
}
_FRASES_AYUDAS = {"frases_crucero_puesto": (tr("Velocidad fija"), "{kmh}"), "frases_crucero_quitado": (tr("Velocidad libre"), ""),
                  "frases_rafaga_empieza": (tr("Empieza la ráfaga"), ""), "frases_rafaga_para": (tr("Para la ráfaga"), ""),
                  "frases_entero": (tr("Entero"), ""), "frases_tocado": (tr("Tocado"), ""), "frases_malherido": (tr("Malherido"), ""),
                  "frases_a_punto": (tr("A punto de caer"), ""), "frases_huyendo": (tr("Huyendo"), "")}
_ENTEROS = ("dias_vista", "antelacion_normal", "antelacion_pronto", "hora_dia", "margen", "dias_funciones", "max_recordatorios", "ideas_max", "ideas_metros",
            "radar_metros", "maximo", "ofertas_max", "crucero_paso_kmh", "crucero_min_kmh", "tocado_pct", "malherido_pct", "a_punto_pct")


def _campos(aj, numeros, frases):
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in aj._n.items():
        e, grupo, ayuda, minimo, maximo = numeros[k]
        campos.append(c(k, e, "entero" if k in _ENTEROS else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if float(serie).is_integer() else serie))
    for k in aj._l:
        e, huecos = frases[k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip(), grupo=tr("Frases")))
    return campos


_CON = [("vehiculo", tr("Al volante")), ("pie", tr("A pie")), ("vehiculo_danado", tr("Con tu vehículo dañado")),
        ("alta_mar", tr("Si se puede salir a alta mar")), ("botin_pirata", tr("Con un botín de la tripulación pirata encima")), ("golpe_pirata", tr("En una tripulación pirata, con golpes que dar"))]
_NECESIDAD = [("hambre", tr("Hambre")), ("sed", tr("Sed")), ("sueno", tr("Sueño")), ("higiene", tr("Higiene"))]
_COLOR = tr("Un color como #rrggbb, por ejemplo #ffff00 para el amarillo.")

ESQUEMAS = {
    "ajuste_agenda": {"titulo": tr("La agenda del móvil: números y frases"),
                      "resumen": lambda d: tr('Avisa {a} minutos antes; se ven {b} días').format(a=d.get("antelacion_normal", 30), b=d.get("dias_vista", 7)),
                      "campos": _campos(agenda.AJ, _NUM_AGENDA, _FRASES_AGENDA)},
    "idea_ahora": {"titulo": tr("Idea para ahora"),
                   "resumen": lambda d: d.get("texto", ""),
                   "campos": [
                       c("id", tr("Identificador"), req=True),
                       c("texto", tr("Lo que se propone"), req=True, ayuda=tr("Por ejemplo: Comer algo. Se dice con el sitio y los metros.")),
                       c("tipos", tr("Tipos de lugar"), "textos", tr("Uno por línea, como comida, cine o banco: el más cercano que esté abierto. «mision» propone la misión de la historia más cercana."), req=True),
                       c("desde", tr("Desde la hora"), "decimal", tr("De 0 a 24."), minimo=0, maximo=24, defecto=0),
                       c("hasta", tr("Hasta la hora"), "decimal", tr("Más de 24 pasa de medianoche: 26 son las 2 de la madrugada."), minimo=0, maximo=48, defecto=24),
                       c("dinero_min", tr("Dinero que hace falta llevar, como poco"), "entero", minimo=0, maximo=10000000, defecto=0),
                       c("dinero_max", tr("Dinero que se lleva, como mucho"), "entero", tr("Sin valor, da igual: para proponer trabajos a quien va justo."), minimo=0, maximo=10000000),
                       c("salud_max", tr("Solo con la salud por debajo de"), "entero", tr("Sin valor, da igual."), minimo=0, maximo=100),
                       c("necesidad", tr("Solo con esta necesidad, en la vida realista"), "opcion", ops=_NECESIDAD),
                       c("necesidad_min", tr("Y por encima de"), "entero", tr("De 0 a 100."), minimo=0, maximo=100, defecto=50),
                       c("con", tr("Solo"), "opcion", ops=_CON),
                       c("sin_busqueda", tr("Solo si no te busca la policía"), "si_no"),
                       c("sin_armas", tr("Solo si no llevas armas de fuego"), "si_no"),
                       c("propia", tr("Solo en sitios tuyos"), "si_no", tr("Como una casa tuya, para dormir.")),
                       c("prioridad", tr("Prioridad"), "entero", tr("Más alta, se propone antes aunque esté algo más lejos."), minimo=0, maximo=10, defecto=0),
                       c("disponible", tr("Se propone"), "si_no", tr("Desmárcala en un mod para quitar una de serie."), defecto=True)]},
    "ajuste_marcadores": {"titulo": tr("Los marcadores personales: números y frases"),
                          "resumen": lambda d: tr('En el radar hasta {a} metros').format(a=d.get("radar_metros", 250)),
                          "campos": _campos(marcadores.AJ, _NUM_MARCADORES, _FRASES_MARCADORES)},
    "ajuste_ayudas_juego": {"titulo": tr("La velocidad fija, la ráfaga y el enemigo fijado: números y frases"),
                            "resumen": lambda d: tr('De {a} en {a} kilómetros por hora').format(a=d.get("crucero_paso_kmh", 10)),
                            "campos": _campos(ayudas_juego.AJ, _NUM_AYUDAS, _FRASES_AYUDAS)},
    "tema_pantalla": {"titulo": tr("Colores de la ventana para baja visión"),
                      "resumen": lambda d: d.get("nombre", d.get("id", "")),
                      "campos": [
                          c("id", tr("Combinación"), "opcion", req=True, ops=[("clasico", tr("Los de siempre")), ("amarillo_negro", tr("Amarillo sobre negro")),
                                                                              ("blanco_azul", tr("Blanco sobre azul")), ("negro_blanco", tr("Negro sobre blanco")),
                                                                              ("blanco_negro", tr("Blanco sobre negro"))]),
                          c("nombre", tr("Nombre"), ayuda=tr("Solo para reconocerla en el editor: en Opciones sale con el suyo.")),
                          c("fondo", tr("Color del fondo"), ayuda=_COLOR), c("texto", tr("Color del texto"), ayuda=_COLOR),
                          c("titulo", tr("Color del título"), ayuda=_COLOR), c("estado", tr("Color de la línea de estado"), ayuda=_COLOR),
                          c("banda", tr("Color del fondo de la línea de estado"), ayuda=_COLOR)]},
}
SECCIONES = [("agenda", tr("La agenda del móvil: números y frases"), "ajuste_agenda"),
             ("ideas_ahora", tr("Ideas para ahora"), "idea_ahora"),
             ("marcadores_personales", tr("Los marcadores personales: números y frases"), "ajuste_marcadores"),
             ("ayudas_juego", tr("La velocidad fija, la ráfaga y el enemigo fijado: números y frases"), "ajuste_ayudas_juego"),
             ("temas_pantalla", tr("Colores de la ventana para baja visión"), "tema_pantalla")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "puertas_pasajeros"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
