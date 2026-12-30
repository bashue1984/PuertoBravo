"""Esquema del editor para los arquetipos de las sustancias, contenido para adultos (issue 51): cada arquetipo, lo que
añade a la ficha de una sustancia y los números y frases de cómo se pasa el efecto (data/datos/sustancias.json)."""
from juego.i18n import tr


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


RIESGOS = [("sedacion", tr("Duerme el cuerpo")), ("corazon", tr("Fuerza el corazón")), ("confusion", tr("Confunde y desorienta")), ("calor", tr("Calienta el cuerpo"))]

_DET = tr("De 0 a 100: lo que afecta una toma en lo más fuerte. Varias tomas se juntan sin pasar nunca de 100.")

# clave: (etiqueta, pestaña, ayuda, mínimo, máximo, de serie)
_NUMEROS = {
    "leve": (tr("Desde aquí vas un poco tocado"), tr("Niveles"), tr("Lo afectado que vas, de 0 a 100, juntando todo lo que llevas encima."), 1, 100, 15),
    "moderado": (tr("Desde aquí vas bastante afectado"), tr("Niveles"), "", 1, 100, 35),
    "severo": (tr("Desde aquí vas muy afectado"), tr("Niveles"), tr("Así no hay nada íntimo con nadie: ni ligar, ni noches, ni compañía de pago, ni gestos de cariño."), 1, 100, 55),
    "subida_pct": (tr("Por ciento del efecto que tarda en subir"), tr("Fases"), "", 1, 90, 15),
    "bajada_pct": (tr("Por ciento del efecto que pasa bajando"), tr("Fases"), "", 1, 90, 35),
    "subida_fuerza": (tr("Fuerza al empezar a subir, por ciento"), tr("Fases"), "", 1, 100, 50),
    "bajada_fuerza": (tr("Fuerza al acabar de bajar, por ciento"), tr("Fases"), "", 1, 100, 40),
    "mezcla_aviso": (tr("Tomas con el mismo riesgo para avisar de la mezcla"), tr("Mezclas"), tr("Solo cuenta si son de sustancias distintas."), 2, 20, 3),
    "mezcla_riesgo": (tr("Tomas con el mismo riesgo que acaban en el hospital"), tr("Mezclas"), tr("Como una sobredosis."), 2, 20, 4),
}
_FRASES = {
    "frases_nivel_0": (tr("Se te despeja la cabeza"), tr("Una por línea.")),
    "frases_nivel_1": (tr("Empiezas a ir un poco tocado"), tr("Una por línea.")),
    "frases_nivel_2": (tr("Vas bastante afectado"), tr("Una por línea.")),
    "frases_nivel_3": (tr("Vas muy afectado"), tr("Una por línea.")),
    "frases_mezcla": (tr("Aviso de una mezcla peligrosa"), tr("Una por línea.")),
    "frases_sin_consentimiento": (tr("Muy afectado, la otra persona no sigue"), tr("Una por línea, con {n}, el nombre de la otra persona.")),
    "frases_sin_consentimiento_solo": (tr("Muy afectado, no hay nada íntimo"), tr("Una por línea. Para la compañía de pago y el pase privado.")),
}

ESQUEMAS = {
    "arquetipo_sustancia": {"titulo": tr("Arquetipo de sustancia, contenido para adultos"), "resumen": lambda d: tr('{get}: afecta {get2}').format(get=(d.get('nombre', '?')), get2=(d.get('deterioro', 0))), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True),
        c("desc", tr("Lo que hace en el juego"), "largo", tr("Sale en la enciclopedia de sustancias y en la ayuda de F1 de cada sustancia de este tipo. Sin dosis ni nada real."), req=True),
        c("riesgos", tr("Riesgos"), "largo", req=True),
        c("deterioro", tr("Lo que afecta cada toma"), "entero", _DET, minimo=0, maximo=95, defecto=20),
        c("mezcla", tr("Riesgos que se suman al mezclar"), "refs", tr("Tomas de sustancias distintas con el mismo riesgo se suman. Sin ninguno, no se suma con nada."), ref="riesgo_mezcla"),
        c("frase_pico", tr("Lo que se dice al llegar a lo más fuerte"), "largo"), c("frase_bajada", tr("Lo que se dice al empezar a bajar"), "largo")]},
    "ajuste_sustancias": {"titulo": tr("Sustancias: niveles, fases y mezclas, contenido para adultos"),
                          "resumen": lambda d: tr('Muy afectado desde {get}; al hospital con {get2} tomas mezcladas').format(get=(d.get('severo', 55)), get2=(d.get('mezcla_riesgo', 4))),
                          "campos": [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
                          + [c(k, e, "entero", a, minimo=mn, maximo=mx, defecto=d, grupo=g) for k, (e, g, a, mn, mx, d) in _NUMEROS.items()]
                          + [c(k, e, "textos", a, grupo=tr("Frases")) for k, (e, a) in _FRASES.items()]},
}

# Lo que añade a la ficha de una sustancia
CAMPOS_SUSTANCIA = [
    c("inflamable", tr("Restos inflamables en el juego"), "si_no",
      tr("Permite desechar una unidad y elegir si se apagan sus restos. Es una regla ficticia del juego.")),
    c("arquetipo", tr("Arquetipo"), "ref", tr("Su tipo: da la ayuda de la enciclopedia, cuánto afecta, las frases de cada fase y con qué se suma al mezclar."), ref="arquetipo_sustancia"),
    c("deterioro", tr("Lo que afecta cada toma, si no es lo de su arquetipo"), "entero", _DET, minimo=0, maximo=95),
]

SECCIONES = [
    ("arquetipos_sustancias", tr("Arquetipos de sustancias, contenido para adultos"), "arquetipo_sustancia"),
    ("ajustes_sustancias", tr("Sustancias: niveles, fases y mezclas, contenido para adultos"), "ajuste_sustancias"),
]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    campos = esquemas["sustancia"]["campos"]
    pos = next(k for k, x in enumerate(campos) if x["k"] == "desc")
    campos[pos:pos] = [dict(x) for x in CAMPOS_SUSTANCIA]
    pos = next(k for k, x in enumerate(secciones) if x[0] == "sustancias") + 1
    secciones[pos:pos] = SECCIONES
