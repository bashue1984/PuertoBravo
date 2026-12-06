"""Esquema del editor para la joyería, el oro y las piedras preciosas (1.8.4, foro; data/datos/joyeria.json y
juego/joyeria.py): los números y las frases, los materiales que salen de la mina y las piezas que se compran, se encargan
y se hacen en el taller. Y en el formulario del lugar, el tipo «Joyería» con su seguridad y quien atiende."""
from juego.i18n import tr
from juego import joyeria


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_PREC = tr("Precios de la joyería")
_G_TALLER = tr("El taller y el oficio")
_G_REL = tr("Las joyas en las relaciones")
_G_ATRACO = tr("El atraco y lo robado")
_G_OPC = tr("Los grados de la opción")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUMEROS = {
    "metal_compra_pct": (tr("Lo que cobra la joyería por el metal, por ciento de su valor"), _G_PREC, tr("Por encima de lo que paga al comprártelo: así no se gana dinero de la nada."), 1, 1000),
    "metal_venta_pct": (tr("Lo que paga por tu metal, por ciento de su valor"), _G_PREC, "", 0, 100),
    "piedra_bruto_pct": (tr("Lo que vale una piedra en bruto, por ciento de tallada"), _G_PREC, "", 1, 100),
    "talla_pct": (tr("Lo que cobra la casa por tallar, por ciento del valor tallado"), _G_PREC, "", 0, 100),
    "venta_pct": (tr("Lo que paga por tus piedras y joyas, por ciento de su valor"), _G_PREC, "", 0, 100),
    "compra_pct": (tr("Lo que cobra por sus joyas, por ciento de su valor"), _G_PREC, tr("Por encima de lo que paga."), 1, 1000),
    "encargo_dias": (tr("Días hasta que un encargo está listo"), _G_PREC, "", 0, 60),
    "encargo_calidad": (tr("Calidad de lo que hace el maestro de la casa"), _G_PREC, tr("De 0 a 100."), 0, 100),
    "casa_quilates": (tr("Quilates de las piedras que pone la casa"), _G_PREC, "", 0.05, 20),
    "casa_calidad": (tr("Calidad de las piedras y joyas de la casa"), _G_PREC, "", 0, 100),
    "grabado_precio": (tr("Precio de un grabado"), _G_PREC, "", 0, 100000),
    "banco_precio": (tr("Lo que cuesta usar el banco del taller para una pieza tuya"), _G_TALLER, "", 0, 100000),
    "talla_min": (tr("Mano que hace falta para tallar tú"), _G_TALLER, tr("De 0 a 100."), 0, 100),
    "talla_rotura": (tr("Probabilidad de romper la piedra con la mano justa, por ciento"), _G_TALLER, tr("Baja con más mano y con un buen compás."), 0, 100),
    "taller_paga": (tr("Paga de base de un turno en el taller"), _G_TALLER, "", 0, 100000),
    "taller_paga_calidad": (tr("Lo que suma a la paga un trabajo perfecto"), _G_TALLER, "", 0, 100000),
    "taller_horas": (tr("Horas de un turno en el taller"), _G_TALLER, "", 0.25, 16),
    "pieza_horas": (tr("Horas que lleva hacer una pieza tuya"), _G_TALLER, "", 0.25, 16),
    "habilidad_turno": (tr("Mano que sube un turno, con un compás normal"), _G_TALLER, "", 0.1, 50),
    "habilidad_pieza": (tr("Mano que sube cada pieza o talla tuya"), _G_TALLER, "", 0, 50),
    "compas_golpes": (tr("Golpes del juego de oído al compás"), _G_TALLER, "", 2, 40),
    "regalo_base": (tr("Afinidad de regalar una joya de referencia"), _G_REL, tr("Una joya del valor de referencia; más o menos según lo que valga."), 0, 100),
    "regalo_ref": (tr("Valor de referencia de una joya regalada, en euros"), _G_REL, "", 1, 1000000),
    "regalo_max": (tr("Afinidad máxima de una joya regalada"), _G_REL, "", 1, 100),
    "grabado_bonus": (tr("Afinidad de más si lleva su nombre grabado"), _G_REL, "", 0, 100),
    "pedida_rebaja": (tr("Afinidad que rebaja el anillo de pedida al pediros que os prometáis"), _G_REL, "", 0, 100),
    "pedida_animo": (tr("Ánimo de más al ponerle el anillo de pedida"), _G_REL, "", 0, 100),
    "boda_afinidad": (tr("Afinidad de las alianzas en la boda"), _G_REL, "", 0, 100),
    "boda_prestigio": (tr("Prestigio de las alianzas en la boda"), _G_REL, "", 0, 100),
    "atraco_caja_pct": (tr("Lo que te llevas de la caja en dinero, por ciento"), _G_ATRACO, tr("Lo gordo son las piezas de las vitrinas."), 0, 100),
    "piezas_s1": (tr("Piezas que te llevas de una joyería de seguridad 1"), _G_ATRACO, "", 0, 50),
    "piezas_s2": (tr("Y de una de seguridad 2"), _G_ATRACO, "", 0, 50),
    "piezas_s3": (tr("Y de una de seguridad 3"), _G_ATRACO, "", 0, 50),
    "guardias_s1": (tr("Guardias de una joyería de seguridad 1"), _G_ATRACO, "", 0, 12),
    "guardias_s2": (tr("Y de una de seguridad 2"), _G_ATRACO, "", 0, 12),
    "guardias_s3": (tr("Y de una de seguridad 3"), _G_ATRACO, tr("Con seguridad 3, armados."), 0, 12),
    "busqueda_s1": (tr("Estrellas de búsqueda al atracar una de seguridad 1"), _G_ATRACO, "", 1, 5),
    "busqueda_s2": (tr("Y una de seguridad 2"), _G_ATRACO, "", 1, 5),
    "busqueda_s3": (tr("Y una de seguridad 3"), _G_ATRACO, "", 1, 5),
    "perista_pct": (tr("Lo que paga el perista por una joya robada, por ciento de su valor"), _G_ATRACO, tr("Con el mercado negro, por el precio del barrio de hoy."), 0, 100),
    "investigacion_pct": (tr("Probabilidad de una investigación por cada venta al perista, por ciento"), _G_ATRACO, "", 0, 100),
    "investigacion_poca": (tr("Multiplicador con la policía que investiga poco"), _G_ATRACO, "", 0, 10),
    "investigacion_mucha": (tr("Multiplicador con la policía que investiga mucho"), _G_ATRACO, "", 0, 10),
    "receptacion_puntos": (tr("Puntos de búsqueda de una receptación"), _G_ATRACO, "", 0, 1000),
    "tasador_aviso_pct": (tr("Probabilidad de que la joyería llame a la policía al ver una robada, por ciento"), _G_ATRACO, "", 0, 100),
    "generosa": (tr("Multiplicador de hallazgos y mano con la opción generosa"), _G_OPC, "", 0.1, 10),
    "exigente": (tr("Multiplicador con la opción exigente"), _G_OPC, "", 0.1, 10),
}
_FRASES = {
    "frases_hallazgo": (tr("Al encontrar algo en la mina"), "{cosas}"),
    "frases_entrar": (tr("Al entrar en la joyería"), "{joyero}"),
    "frases_tasacion": (tr("Al tasar cada cosa"), "{joyero}, {cosa}, {euros}"),
    "frases_robada": (tr("Al ver en el mostrador una joya robada"), "{joyero}"),
    "frases_avisa": (tr("Cuando la joyería llama a la policía"), ""),
    "frases_rota": (tr("Al romperse una piedra al tallarla"), ""),
    "frases_tallada": (tr("Al quedar tallada una piedra"), "{cosa}"),
    "frases_pieza_hecha": (tr("Al acabar una pieza tuya"), "{cosa}, {euros}, {joyero}"),
    "frases_turno": (tr("Al acabar un turno en el taller"), "{encargo}, {euros}"),
    "frases_encargo": (tr("Al encargar una joya"), "{joyero}, {dias}"),
    "frases_encargo_listo": (tr("Al recoger un encargo"), "{joyero}, {cosa}"),
    "frases_regalo": (tr("Al regalar una joya"), "{n}, {cosa}"),
    "frases_grabado_regalo": (tr("Detrás, si lleva grabado"), "{grabado}"),
    "frases_pedida": (tr("Al ponerle el anillo de pedida"), "{cosa}, {n}"),
    "frases_alianzas": (tr("Al poneros las alianzas en la boda"), "{cosa}, {n}"),
    "frases_atraco": (tr("Al quedarte con las piezas del atraco"), "{n}, {joyeria}"),
    "frases_perista": (tr("Al vender una joya robada al perista"), "{euros}, {cosa}"),
    "frases_investigacion": (tr("Cuando la policía investiga la receptación"), "{joyeria}"),
    "frases_herencia": (tr("En el testamento, si heredas las joyas"), "{difunto}, {cosas}"),
    "frases_herencia_otra": (tr("En el testamento, si las hereda otra persona"), "{difunto}, {quien}"),
}
_ENTEROS = ("metal_compra_pct", "metal_venta_pct", "piedra_bruto_pct", "talla_pct", "talla_min", "talla_rotura", "venta_pct", "compra_pct", "encargo_dias",
            "encargo_calidad", "casa_calidad", "grabado_precio", "banco_precio", "taller_paga", "taller_paga_calidad", "compas_golpes", "regalo_base", "regalo_ref",
            "regalo_max", "grabado_bonus", "pedida_rebaja", "pedida_animo", "boda_afinidad", "atraco_caja_pct", "piezas_s1", "piezas_s2", "piezas_s3",
            "guardias_s1", "guardias_s2", "guardias_s3", "busqueda_s1", "busqueda_s2", "busqueda_s3", "perista_pct", "investigacion_pct", "receptacion_puntos",
            "tasador_aviso_pct")


def _campos_ajuste():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in joyeria.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = _NUMEROS[k]
        campos.append(c(k, e, "entero" if k in _ENTEROS else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if float(serie).is_integer() else serie))
    for k in joyeria.AJ._l:
        e, huecos = _FRASES[k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip(), grupo=tr("Frases")))
    return campos


TIPOS_MATERIAL = [("metal", tr("Metal, por gramos")), ("piedra", tr("Piedra preciosa, por quilates"))]
USOS = [("", tr("Ninguno")), ("pedida", tr("Anillo de pedida: ayuda al pedir que os prometáis")), ("boda", tr("Alianzas: se ponen en la boda"))]
GUSTOS = [("joya", tr("Las joyas")), ("reloj", tr("Los relojes"))]

ESQUEMAS = {
    "ajuste_joyeria": {"titulo": tr("La joyería: números y frases"), "resumen": lambda d: tr("Paga un {v} por ciento de lo que vale").format(v=d.get("venta_pct", 60)),
                       "campos": _campos_ajuste()},
    "material_joyeria": {"titulo": tr("Material de joyería"), "resumen": lambda d: tr("{n}: {t}, {p} euros").format(n=d.get("nombre", "?"), t=d.get("tipo", "?"), p=d.get("precio", "?")), "campos": [
        c("id", tr("Identificador"), req=True),
        c("nombre", tr("Nombre"), req=True, ayuda=tr("En minúscula y sin artículo: oro, rubí.")),
        c("un", tr("Con su artículo"), ayuda=tr("Como va en una frase: un rubí, una esmeralda, unos gramos de oro.")),
        c("tipo", tr("Qué es"), "opcion", ops=TIPOS_MATERIAL, req=True, defecto="piedra"),
        c("precio", tr("Euros el gramo o el quilate"), "decimal", tr("El de una piedra tallada de calidad media."), minimo=0, maximo=1000000, defecto=500, req=True),
        c("prob", tr("Probabilidad por vagoneta en la mina, por ciento"), "decimal", tr("Cero: no sale en la mina."), minimo=0, maximo=100, defecto=2),
        c("min", tr("Gramos o quilates, como poco"), "decimal", minimo=0.01, maximo=10000, defecto=0.2),
        c("max", tr("Y como mucho"), "decimal", minimo=0.01, maximo=10000, defecto=1.5)]},
    "pieza_joyeria": {"titulo": tr("Pieza de joyería"), "resumen": lambda d: tr("{n}: mano {h}").format(n=d.get("nombre", "?"), h=d.get("habilidad", 0)), "campos": [
        c("id", tr("Identificador"), req=True),
        c("nombre", tr("Nombre"), req=True, ayuda=tr("En minúscula y sin artículo: anillo de pedida, collar.")),
        c("un", tr("Con su artículo"), ayuda=tr("Como va en una frase: un collar, unas alianzas de boda.")),
        c("desc", tr("Descripción"), "largo", tr("Se dice como ayuda en los menús.")),
        c("gramos", tr("Gramos de metal que lleva"), "decimal", minimo=0.1, maximo=10000, defecto=5, req=True),
        c("piedra", tr("Puede llevar una piedra"), "si_no"),
        c("habilidad", tr("Mano que hace falta para hacerla tú"), "entero", tr("De 0 a 100."), minimo=0, maximo=100, defecto=20),
        c("hechura", tr("Euros del trabajo, con calidad media"), "entero", minimo=0, maximo=1000000, defecto=100, req=True),
        c("uso", tr("Uso especial"), "opcion", ops=USOS, defecto=""),
        c("regalo", tr("Gusto que toca al regalarla"), "opcion", tr("Si a quien la recibe le encantan las joyas o los relojes, le llega más."), ops=GUSTOS, defecto="joya"),
        c("clase", tr("Dónde se lleva puesta"), "texto", tr("anillo, reloj, pulsera, cadena, collar, pendiente o gemelos: el sitio del cuerpo sale de la sección «Las joyas que llevas puestas». "
                                                          "Vacío: un anillo, o un reloj si su gusto es reloj."))]},
}
SECCIONES = [("joyeria", tr("La joyería: números y frases"), "ajuste_joyeria"), ("materiales_joyeria", tr("Materiales de joyería: metales y piedras"), "material_joyeria"),
             ("piezas_joyeria", tr("Piezas de joyería"), "pieza_joyeria")]
TIPO_LUGAR = ("joyeria", tr("Joyería: tasar, vender, comprar, encargar y el taller del oficio; se puede atracar"))
CAMPOS_LUGAR = [
    c("seguridad", tr("Seguridad de la joyería"), "entero", tr("De 1 a 3: guardias, piezas que te llevas al atracarla y búsqueda. Sin valor, 2."), minimo=1, maximo=3,
      si=lambda d: d.get("tipo") == "joyeria"),
    c("joyero", tr("Quién atiende"), "texto", tr("Va al principio de una frase: Doña Rosario, El joyero."), si=lambda d: d.get("tipo") == "joyeria"),
]


def aplicar(esquemas, secciones, tipos_lugar=None):
    esquemas.update(ESQUEMAS)
    if tipos_lugar is not None and not any(t[0] == TIPO_LUGAR[0] for t in tipos_lugar):
        tipos_lugar.append(TIPO_LUGAR)
    campos = esquemas.get("lugar", {}).get("campos")
    if campos is not None:
        for cp in CAMPOS_LUGAR:
            if not any(x["k"] == cp["k"] for x in campos):
                campos.append(dict(cp))
    pos = next((k for k, x in enumerate(secciones) if x[0] == "lineas_ferry"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
