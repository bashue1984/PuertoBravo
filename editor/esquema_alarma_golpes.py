"""Esquema del editor para la alarma y el botín de los atracos (data/datos/policia_golpes.json, sección alarma_golpes, y
juego/alarma_golpes.py): cuánto tarda la policía según lo limpio que sea el trabajo y lo que cuesta un botín más alto."""
from juego.i18n import tr
from juego import alarma_golpes


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_MARGEN = tr("Con margen: cuánto tarda la policía")
_G_LIMPIO = tr("Con margen: lo limpio del trabajo")
_G_SIN = tr("Sin margen")
_G_BOTIN = tr("El botín alto y muy alto")
_PUNTOS = tr("Puntos sobre 100: un trabajo limpio empieza en 100.")
_SEG = tr("En segundos de verdad.")
_CIEN = tr("Por ciento de lo normal: 100 es lo de siempre.")
_NIVEL = tr("Se suma al nivel de búsqueda del local, hasta 5.")
_MAS = tr("Por ciento de más de tiempo sin que te vean.")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUMEROS = {
    "margen_local": (tr("Lo que tarda como mucho en un local sin guardia"), _G_MARGEN, _SEG, 0, 600),
    "margen_guardia": (tr("Lo que tarda como mucho en un local con guardia"), _G_MARGEN, _SEG, 0, 600),
    "margen_grande": (tr("Lo que tarda como mucho en un sitio grande"), _G_MARGEN, _SEG + " " + tr("Los sitios grandes están en la lista de tipos."), 0, 600),
    "margen_minimo": (tr("Con menos segundos que estos, llega ya"), _G_MARGEN, _SEG, 0, 600),
    "redondo_desde": (tr("Desde cuántos puntos un trabajo es redondo"), _G_MARGEN, _PUNTOS, 1, 100),
    "redondo_pct": (tr("Probabilidad de que nadie llame en un trabajo redondo, por ciento"), _G_MARGEN, tr("Solo en locales pequeños sin guardia."), 0, 100),
    "redondo_nivel": (tr("Nivel de búsqueda más alto de un local pequeño"), _G_MARGEN, "", 1, 5),
    "tiro": (tr("Lo que resta cada tiro que se oye"), _G_LIMPIO, _PUNTOS, 0, 100),
    "tiros_tope": (tr("Lo que restan los tiros, como mucho"), _G_LIMPIO, _PUNTOS, 1, 100),
    "herido": (tr("Lo que resta cada persona herida"), _G_LIMPIO, _PUNTOS + " " + tr("Los guardias no cuentan."), 0, 100),
    "heridos_tope": (tr("Lo que restan los heridos, como mucho"), _G_LIMPIO, _PUNTOS, 1, 100),
    "testigo": (tr("Lo que resta cada testigo"), _G_LIMPIO, _PUNTOS, 0, 100),
    "testigos_tope": (tr("Lo que restan los testigos, como mucho"), _G_LIMPIO, _PUNTOS, 1, 100),
    "agente": (tr("Lo que resta que haya policía cerca"), _G_LIMPIO, _PUNTOS, 0, 100),
    "alarma_antes": (tr("Lo que resta que la alarma salte antes de tiempo"), _G_LIMPIO, _PUNTOS + " " + tr("En un golpe preparado."), 0, 100),
    "lento_cada": (tr("Cuántos segundos de más restan un punto"), _G_LIMPIO, "", 0.1, 600),
    "lento_tope": (tr("Lo que resta entretenerse, como mucho"), _G_LIMPIO, _PUNTOS, 0, 100),
    "apagon": (tr("Lo que suma un apagón en el barrio"), _G_LIMPIO, _PUNTOS, 0, 100),
    "noche": (tr("Lo que suma hacerlo de noche"), _G_LIMPIO, _PUNTOS, 0, 100),
    "testigos_metros": (tr("Metros a los que alguien es testigo"), _G_LIMPIO, "", 1, 500),
    "agentes_metros": (tr("Metros a los que la policía está cerca"), _G_LIMPIO, "", 1, 1000),
    "tiempo_libre": (tr("Lo que puedes tardar sin que reste"), _G_LIMPIO, _SEG + " " + tr("Aparte de lo que tarde en abrirse la caja."), 1, 3600),
    "ruido_segundos": (tr("Cuánto dura el recuerdo de un tiro en un atraco sin guardia"), _G_LIMPIO, _SEG, 1, 600),
    "noche_desde": (tr("La noche empieza a esta hora"), _G_LIMPIO, "", 0, 23),
    "noche_hasta": (tr("La noche acaba a esta hora"), _G_LIMPIO, "", 0, 23),
    "sin_margen_alarma": (tr("Cuándo salta la alarma desde que empiezas"), _G_SIN, _SEG, 0, 600),
    "sin_margen_llegan": (tr("Cuánto tarda la policía desde que salta"), _G_SIN, _SEG, 0, 600),
    "sin_margen_patrulla": (tr("Cuánto tarda en aparecer la primera patrulla"), _G_SIN, _SEG, 0.1, 60),
    "botin_alto": (tr("Dinero de las cajas con el botín alto"), _G_BOTIN, _CIEN, 1, 10000),
    "botin_muy_alto": (tr("Dinero de las cajas con el botín muy alto"), _G_BOTIN, _CIEN, 1, 10000),
    "nivel_alto": (tr("Niveles de búsqueda de más en un local, con el botín alto"), _G_BOTIN, _NIVEL, 0, 5),
    "nivel_muy_alto": (tr("Niveles de búsqueda de más en un local, con el muy alto"), _G_BOTIN, _NIVEL, 0, 5),
    "nivel_grande_alto": (tr("Niveles de búsqueda de más en un sitio grande, con el botín alto"), _G_BOTIN, _NIVEL, 0, 5),
    "nivel_grande_muy_alto": (tr("Niveles de búsqueda de más en un sitio grande, con el muy alto"), _G_BOTIN, _NIVEL, 0, 5),
    "despiste_alto": (tr("Lo que cuesta de más despistarlos tras un local, con el botín alto"), _G_BOTIN, _MAS, 0, 1000),
    "despiste_muy_alto": (tr("Lo que cuesta de más despistarlos tras un local, con el muy alto"), _G_BOTIN, _MAS, 0, 1000),
    "despiste_grande_alto": (tr("Lo que cuesta de más despistarlos tras un sitio grande, con el botín alto"), _G_BOTIN, _MAS, 0, 1000),
    "despiste_grande_muy_alto": (tr("Lo que cuesta de más despistarlos tras un sitio grande, con el muy alto"), _G_BOTIN, _MAS, 0, 1000),
}
_DECIMALES = ("lento_cada", "sin_margen_patrulla")
# clave: (etiqueta, huecos)
_FRASES = {
    "frases_limpio": (tr("Un trabajo limpio"), ""), "frases_regular": (tr("Hay margen, pero menos del que podía haber"), "{motivos}"),
    "frases_ya": (tr("La policía llega sin margen"), "{motivos}"), "frases_nadie": (tr("Un golpe redondo: nadie llama"), ""),
    "frases_salta": (tr("Se acaba el margen y salen a buscarte"), ""), "frases_tiro_espera": (tr("Un tiro acaba con la ventaja"), ""),
    "frases_sin_margen": (tr("Sin margen, salta la alarma"), ""), "frases_botin": (tr("Te buscan más por el botín"), ""),
    "motivo_tiros": (tr("Por qué: los tiros"), ""), "motivo_heridos": (tr("Por qué: gente herida"), ""), "motivo_testigos": (tr("Por qué: testigos"), ""),
    "motivo_agentes": (tr("Por qué: policía cerca"), ""), "motivo_alarma": (tr("Por qué: la alarma antes de tiempo"), ""),
    "motivo_lento": (tr("Por qué: entretenerse"), ""), "motivo_buscado": (tr("Por qué: ya te buscaban"), ""),
}


def _campos():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in alarma_golpes.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = _NUMEROS[k]
        campos.append(c(k, e, "decimal" if k in _DECIMALES else "entero", ayuda, minimo=minimo, maximo=maximo, grupo=grupo, defecto=serie))
    campos.append(c("tipos_grandes", tr("Tipos de lugar que son sitios grandes"), "textos", tr("Uno por línea, con su identificador: banco, casino, joyeria..."), grupo=tr("Listas")))
    for k, (e, huecos) in _FRASES.items():
        ayuda = tr("Detrás de «porque», sin mayúscula ni punto. Una por línea.") if k.startswith("motivo_") else tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")
        campos.append(c(k, e, "textos", ayuda.strip(), grupo=tr("Frases")))
    return campos


ESQUEMAS = {"ajuste_alarma_golpes": {"titulo": tr("La alarma y el botín de los atracos: números y frases"), "campos": _campos()}}
SECCIONES = [("alarma_golpes", tr("La alarma y el botín de los atracos: números y frases"), "ajuste_alarma_golpes")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "policia_golpes"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
