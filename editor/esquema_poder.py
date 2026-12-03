"""Esquema del editor para el poder en la ciudad (1.8.3; data/datos/poder.json; juego/poder.py y juego/politica.py): los
secretos y favores de los poderosos (números y frases, las personas con sus secretos y relevos, los caracteres y los
favores) y la política municipal (números y frases, los programas de los candidatos y las ordenanzas del pleno). Añade
además a los pasos de las misiones «secreto» y «gana», y a las opciones de las decisiones lo que se hace con un secreto."""
from juego.i18n import tr
from juego import poder, politica


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_P = tr("De 0 a 100, por ciento.")
_E = tr("En euros.")
_D = tr("Días de juego.")

_GD = tr("Descubrir")
_GC = tr("Chantajear y vender")
_GF = tr("Los favores")
_GT = tr("Quien te chantajea a ti")
# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUM_PODER = {
    "informante_factor": (tr("Lo que cobra un informante"), _GD, tr("Por su precio: 0,5 es la mitad de lo que cuesta sobornar a esa persona."), 0.01, 10),
    "informante_ok": (tr("Probabilidad de que el informante sepa algo"), _GD, _P, 0, 100),
    "grabar_segundos": (tr("Segundos que hay que grabar"), _GD, tr("En la misión corta de grabar con el móvil."), 15, 300),
    "denuncia_nivel": (tr("Nivel de búsqueda si te denuncian"), _GC, tr("De 0 a 5. Con cero, no te buscan."), 0, 5),
    "denuncia_vigilancia": (tr("Vigilancia de fondo que sube si te denuncian"), _GC, tr("De 0 a 100."), 0, 100),
    "venganza_dias_min": (tr("Días hasta la venganza, como poco"), _GC, _D, 1, 365),
    "venganza_dias_max": (tr("Días hasta la venganza, como mucho"), _GC, _D, 1, 365),
    "venganza_multa": (tr("Multa o sanción de la venganza"), _GC, _E, 0, 1000000),
    "prensa_factor": (tr("Lo que paga la prensa"), _GC, tr("Por su precio y por la gravedad del secreto (de 1 a 3)."), 0.01, 100),
    "caer_gravedad": (tr("Gravedad desde la que cae al publicarse"), _GC, tr("De 1 a 3. Por debajo, solo queda tocado."), 1, 4),
    "debil_dias": (tr("Días que queda tocado"), _GC, _D, 1, 365),
    "debil_precio": (tr("Su precio mientras está tocado"), _GC, tr("Multiplica su precio: 0,6 es un 40 por ciento menos."), 0.05, 10),
    "relevo_dias": (tr("Días hasta que llega el relevo de quien cae"), _GC, _D, 1, 365),
    "callar_prestigio": (tr("Prestigio que da callar para siempre"), _GC, tr("Entre los vecinos."), 0, 100),
    "prensa_prestigio": (tr("Prestigio que da sacarlo en la prensa"), _GC, tr("Entre los vecinos."), 0, 100),
    "chantaje_animo": (tr("Ánimo que quita chantajear"), _GC, "", 0, 100),
    "soborno_denuncia": (tr("Si rechaza un soborno, por ciento de su probabilidad de denunciar"), _GC, _P, 0, 100),
    "favores_max": (tr("Favores guardados, como mucho"), _GF, "", 1, 50),
    "juicio_absolucion": (tr("Lo que suma a la absolución la ayuda en el juicio"), _GF, _P, 0, 100),
    "juicio_pena": (tr("Pena con la ayuda en el juicio"), _GF, tr("Por ciento de la que te caería."), 0, 100),
    "licencia_dias": (tr("Días que valen las licencias del favor"), _GF, _D, 1, 365),
    "pleno_votos": (tr("Votos que mueve en el pleno"), _GF, "", 1, 25),
    "testigo_prob": (tr("Probabilidad de que alguien que te vio te llame"), _GT, tr("Por ciento, cada medianoche, si ayer hiciste algo o dejaste una prueba."), 0, 100),
    "testigo_euros_min": (tr("Lo que pide, como poco"), _GT, _E, 0, 1000000),
    "testigo_euros_max": (tr("Lo que pide, como mucho"), _GT, _E, 0, 1000000),
    "testigo_dias": (tr("Días que te da para pagar"), _GT, _D, 1, 30),
    "testigo_asustar": (tr("Probabilidad de asustarle"), _GT, _P, 0, 100),
    "testigo_asustar_fama": (tr("Lo que suma tu fama a asustarle"), _GT, tr("Con toda la fama."), 0, 100),
}
_FRASES_PODER = {
    "cargo_alcalde_h": (tr("Cómo se dice el cargo de un alcalde"), ""), "cargo_alcalde_m": (tr("Y el de una alcaldesa"), ""),
    "frases_descubre": (tr("Descubres un secreto"), "{n}, {cargo}, {secreto}"), "frases_nada_nuevo": (tr("No hay nada más que descubrir"), "{n}"),
    "frases_informante_ok": (tr("El informante sabe algo"), "{n}, {secreto}"), "frases_informante_no": (tr("El informante no sabe nada"), "{n}"),
    "frases_seguir": (tr("Empieza la misión de seguirle"), "{n}, {lugar}, {o}"), "frases_grabar": (tr("Empieza la misión de grabarle"), "{n}, {lugar}"),
    "frases_grabar_ok": (tr("Lo tienes grabado"), "{n}"), "frases_chantaje_ok": (tr("Acepta el chantaje"), "{n}, {o}"),
    "frases_chantaje_denuncia": (tr("Te denuncia al chantajearle"), "{n}"), "frases_venganza_multa": (tr("Venganza: una multa"), "{n}, {euros}"),
    "frases_venganza_inspeccion": (tr("Venganza: una inspección"), "{n}, {negocio}"), "frases_venganza_busqueda": (tr("Venganza: la policía"), "{n}"),
    "frases_prensa": (tr("Lo vendes a la prensa"), "{n}, {secreto}, {euros}"), "frases_cae": (tr("Deja el cargo"), "{n}, {cargo}"),
    "frases_debil": (tr("Queda tocado"), "{n}, {o}"), "frases_relevo": (tr("Llega su relevo"), "{n}, {cargo}, {o}"), "frases_callar": (tr("Callas para siempre"), "{n}"),
    "frases_soborno_ok": (tr("Acepta el soborno"), "{n}, {euros}"), "frases_soborno_no": (tr("Rechaza el soborno"), "{n}"),
    "frases_favor_busqueda": (tr("Favor: dejan de buscarte"), "{n}"), "frases_favor_inspeccion": (tr("Favor: se cierra la inspección"), "{n}, {negocio}"),
    "frases_favor_pruebas": (tr("Favor: se pierden las pruebas"), "{n}"), "frases_favor_juicio": (tr("Favor: ayuda en el juicio de ahora"), "{n}"),
    "frases_favor_juicio_guardado": (tr("Favor: ayuda guardada para el próximo juicio"), "{n}"),
    "frases_favor_licencia": (tr("Favor: las licencias"), "{n}, {dia}"), "frases_favor_pleno": (tr("Favor: votos en el pleno"), "{n}, {votos}, {lado}"),
    "frases_testigo": (tr("Alguien que te vio te llama"), "{quien}, {Quien}, {donde}, {euros}, {dias}"),
    "frases_testigo_prueba": (tr("Alguien con una prueba te llama"), "{quien}, {prueba}, {euros}, {dias}"),
    "frases_testigo_paga": (tr("Le pagas"), "{quien}, {euros}, {el}"), "frases_testigo_recado": (tr("Te pide un recado"), "{Quien}, {lugar}"),
    "frases_testigo_recado_ok": (tr("Recado hecho"), "{Quien}"), "frases_testigo_asusta_ok": (tr("Se asusta"), "{quien}"),
    "frases_testigo_asusta_no": (tr("No se asusta"), "{Quien}"), "frases_testigo_denuncia": (tr("Va a la policía"), "{Quien}"),
    "frases_testigo_prueba_policia": (tr("Le da la prueba a la policía"), "{Quien}, {prueba}"),
    "quien_testigo_h": (tr("Quién te llama, si es un hombre"), tr("Uno por línea, con su artículo en minúscula.")),
    "quien_testigo_m": (tr("Quién te llama, si es una mujer"), tr("Uno por línea, con su artículo en minúscula.")),
    "lado_favor": (tr("Cómo se dice a favor"), ""), "lado_contra": (tr("Cómo se dice en contra"), ""),
}

_GE = tr("Las elecciones")
_GCA = tr("La campaña")
_GPL = tr("El pleno")
_GN = tr("Noticias y cargos")
_NUM_POLITICA = {
    "dias_elecciones": (tr("Días entre unas elecciones y las siguientes"), _GE, _D, 3, 3650),
    "primera_min": (tr("Días hasta la primera campaña, como poco"), _GE, _D, 0, 3650),
    "primera_max": (tr("Días hasta la primera campaña, como mucho"), _GE, _D, 0, 3650),
    "campana_dias": (tr("Días que dura la campaña"), _GE, _D, 1, 60),
    "concejales": (tr("Concejales del pleno"), _GE, "", 3, 101),
    "candidatos_max": (tr("Candidatos, como mucho"), _GE, tr("Al menos dos, si los hay."), 2, 10),
    "apoyo_min": (tr("Apoyo con el que empieza un candidato, como poco"), _GE, tr("Puntos: lo que cuenta es lo que tiene cada uno frente a los demás."), 1, 1000),
    "apoyo_max": (tr("Apoyo con el que empieza, como mucho"), _GE, "", 1, 1000),
    "ruido": (tr("Lo que se mueve el día del recuento"), _GE, tr("Puntos de más o de menos, al azar."), 0, 100),
    "financiar_euros": (tr("Lo que cuesta financiar una campaña"), _GCA, _E, 0, 1000000),
    "financiar_puntos": (tr("Apoyo que suma financiarla"), _GCA, "", 0, 100),
    "comprar_euros": (tr("Lo que cuesta comprar votos"), _GCA, _E, 0, 1000000),
    "comprar_puntos": (tr("Apoyo que suma comprar votos"), _GCA, "", 0, 100),
    "comprar_pillado": (tr("Probabilidad de que te pillen comprando votos"), _GCA, _P, 0, 100),
    "pillado_puntos": (tr("Apoyo que pierde el candidato si te pillan"), _GCA, "", 0, 100),
    "escandalo_puntos": (tr("Apoyo que quita un escándalo"), _GCA, tr("Por la mitad de la gravedad del secreto."), 0, 100),
    "interventor_paga": (tr("Dieta del interventor"), _GCA, _E, 0, 100000),
    "interventor_prestigio": (tr("Prestigio por descubrir una trampa en el recuento"), _GCA, "", 0, 100),
    "fraude_prob": (tr("Probabilidad de que alguien haga trampa en el recuento"), _GCA, _P, 0, 100),
    "fraude_puntos": (tr("Apoyo que le da la trampa si nadie la ve"), _GCA, "", 0, 100),
    "pleno_dias": (tr("Días entre un pleno y el siguiente"), _GPL, _D, 1, 365),
    "pleno_aviso": (tr("Días que se anuncia antes"), _GPL, _D, 1, 60),
    "pleno_ruido": (tr("Votos que se mueven al azar"), _GPL, "", 0, 25),
    "soborno_concejal": (tr("Lo que cuesta sobornar a un concejal"), _GPL, _E, 0, 1000000),
    "soborno_pillado": (tr("Probabilidad de que lo cuente"), _GPL, _P, 0, 100),
    "soborno_max": (tr("Concejales que se dejan sobornar en cada pleno"), _GPL, "", 1, 50),
    "relevo_prob": (tr("Probabilidad de que un cargo cambie de persona con alcalde nuevo"), _GN, _P, 0, 100),
    "precio_min": (tr("Con alcalde nuevo, el precio de cada cargo se multiplica, como poco"), _GN, "", 0.05, 10),
    "precio_max": (tr("Como mucho"), _GN, "", 0.05, 10),
    "noticias_dias": (tr("Días que la radio cuenta una noticia"), _GN, _D, 0, 60),
    "radio_prob": (tr("Probabilidad de que la radio hable de la campaña"), _GN, _P, 0, 100),
    "muro_n": (tr("Noticias del ayuntamiento en El Muelle, como mucho"), _GN, "", 0, 10),
}
_FRASES_POLITICA = {
    "alcalde_inicial": (tr("Quién manda al empezar la partida"), tr("El identificador de una persona con programa, de Las personas con poder.")),
    "tipos_cierre": (tr("Tipos de local a los que afecta la hora de cierre"), tr("Uno por línea, como bar o club.")),
    "tipos_puerto": (tr("Tipos de lugar del puerto que tienen cámara si lo decide el ayuntamiento"), tr("Uno por línea.")),
    "frases_campana": (tr("Empieza la campaña"), "{dias}, {lista}"), "frases_encuesta": (tr("Encuestas"), "{primero}, {segundo}, {pct}"),
    "frases_mitin": (tr("Un mitin"), "{n}, {o}, {programa}, {lema}"), "frases_recuento": (tr("El recuento"), "{lista}, {ganador}, {cargo}"),
    "frases_recuento_uno": (tr("Cada candidato en el recuento"), "{n}, {pct}, {esc}"), "frases_nuevo": (tr("Cambia quien manda"), "{n}, {programa}"),
    "frases_sigue": (tr("Repite quien mandaba"), "{n}"), "frases_fraude": (tr("Trampa en el recuento que nadie ve"), "{n}"),
    "frases_fraude_pillado": (tr("Descubres la trampa de interventor"), "{n}, {euros}"), "frases_interventor": (tr("De interventor, todo limpio"), "{euros}"),
    "frases_financiar": (tr("Financias una campaña"), "{n}, {euros}"), "frases_comprar": (tr("Compras votos"), "{n}, {euros}"),
    "frases_comprar_pillado": (tr("Te pillan comprando votos"), "{n}"), "frases_escandalo": (tr("Destapas un escándalo"), "{n}, {secreto}"),
    "frases_pleno_aviso": (tr("Se anuncia el pleno"), "{dias}, {ordenanza}"), "frases_pleno": (tr("La votación del pleno"), "{ordenanza}, {a}, {c}, {resultado}"),
    "frases_pleno_sale": (tr("Sale adelante"), ""), "frases_pleno_cae": (tr("Se rechaza"), ""), "frases_pleno_fin": (tr("Se acaba una ordenanza"), "{ordenanza}"),
    "frases_soborno_concejal": (tr("Sobornas concejales"), "{n}, {euros}, {lado}"), "frases_soborno_pillado": (tr("Te pillan sobornando concejales"), ""),
    "radio_campana": (tr("La radio cuenta la campaña"), "{n}, {lema}, {dias}, {primero}"), "muro_campana": (tr("El Muelle en campaña"), "{n}"),
    "muro_alcalde": (tr("El Muelle habla de quien manda"), "{n}"),
}
_ENTEROS = {"denuncia_nivel", "venganza_dias_min", "venganza_dias_max", "caer_gravedad", "debil_dias", "relevo_dias", "favores_max", "licencia_dias",
            "pleno_votos", "testigo_dias", "grabar_segundos", "dias_elecciones", "primera_min", "primera_max", "campana_dias", "concejales",
            "candidatos_max", "pleno_dias", "pleno_aviso", "soborno_max", "noticias_dias", "muro_n"}


def _campos(aj, numeros, frases):
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in aj._n.items():
        e, grupo, ayuda, minimo, maximo = numeros[k]
        ent = k in _ENTEROS
        campos.append(c(k, e, "entero" if ent else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if ent or float(serie).is_integer() else serie))
    for k in aj._l:
        e, huecos = frases[k]
        ayuda = huecos if huecos and not huecos.startswith("{") else (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip()
        campos.append(c(k, e, "textos", ayuda, grupo=tr("Frases y listas")))
    return campos


_GENERO = [("h", tr("Hombre")), ("m", tr("Mujer"))]
_EFECTOS = [
    c("patrullas", tr("Patrullas de más por la calle"), "entero", tr("Negativo, de menos."), minimo=-10, maximo=10, grupo=tr("Lo que cambia")),
    c("impuestos", tr("Impuestos y facturas"), "decimal", tr("Multiplica lo que se paga: 1,1 es un 10 por ciento más."), minimo=0.05, maximo=10, grupo=tr("Lo que cambia")),
    c("cierre_bares", tr("Horas de más en el cierre de los bares"), "entero", tr("Negativo, cierran antes."), minimo=-12, maximo=12, grupo=tr("Lo que cambia")),
    c("camaras_puerto", tr("Cámaras de vigilancia en el puerto"), "si_no", tr("Lo que pase allí deja la grabación como prueba."), grupo=tr("Lo que cambia")),
    c("licencias", tr("Precio de las licencias"), "decimal", tr("Lo multiplica."), minimo=0.05, maximo=10, grupo=tr("Lo que cambia")),
    c("precios", tr("Precios de las tiendas"), "decimal", tr("Los multiplica."), minimo=0.05, maximo=10, grupo=tr("Lo que cambia")),
]

ESQUEMAS = {
    "ajuste_poder": {"titulo": tr("Secretos y favores: números y frases"),
                     "resumen": lambda d: tr('Informante al {a} por ciento').format(a=d.get("informante_ok", 70)), "campos": _campos(poder.AJ, _NUM_PODER, _FRASES_PODER)},
    "persona_poder": {"titulo": tr("Persona con poder"), "resumen": lambda d: f"{d.get('nombre', '?')}, {d.get('cargo', '')}", "campos": [
        c("id", tr("Identificador"), req=True),
        c("nombre", tr("Nombre y apellido"), req=True),
        c("genero", tr("Hombre o mujer"), "opcion", ops=_GENERO, defecto="h"),
        c("cargo", tr("Cargo"), ayuda=tr("En minúscula y con su género: concejala de turismo, comisario jefe.")),
        c("precio", tr("Precio de un soborno"), "entero", _E, minimo=0, maximo=10000000),
        c("miedo", tr("Lo que más teme"), ayuda=tr("Se dice tal cual tras «Teme»: perder la vara de mando.")),
        c("caracter", tr("Carácter"), ayuda=tr("El identificador de uno de Los caracteres: cobarde, rencoroso, frio o recto.")),
        c("aguante", tr("Aguante"), "entero", tr("De 0 a 100: cuanto más, más denuncia y más se venga."), minimo=0, maximo=100),
        c("favores", tr("Favores que puede hacer"), "textos", tr("Uno por línea: busqueda, inspeccion, pruebas, juicio, licencia o pleno.")),
        c("lugar", tr("De dónde sale cuando le sigues"), "ref", ref="lugar"),
        c("destinos", tr("Adónde va y dónde se ve con gente"), "refs", tr("Al seguirle va a uno de ellos; al grabarle, se le graba en uno."), ref="lugar"),
        c("programa", tr("Se presenta a alcalde con el programa"), ayuda=tr("Vacío, no se presenta. Si no, el identificador de uno de Los programas.")),
        c("secretos", tr("Sus secretos"), "lista", sub="secreto_poder"),
        c("relevos", tr("Quién le sustituye si cae o cambia el alcalde"), "lista", tr("Se toman por orden."), sub="relevo_poder")]},
    "secreto_poder": {"titulo": tr("Secreto"), "resumen": lambda d: f"{d.get('id', '?')}: {d.get('texto', '')[:60]}", "campos": [
        c("id", tr("Identificador"), req=True),
        c("texto", tr("Qué hizo"), "largo", tr("En minúscula, como si siguiera a su nombre: compra votos por correo..."), req=True),
        c("gravedad", tr("Gravedad"), "entero", tr("De 1 a 3. Con la más alta, si se publica, deja el cargo."), minimo=1, maximo=3, defecto=1)]},
    "relevo_poder": {"titulo": tr("Relevo"), "resumen": lambda d: f"{d.get('nombre', '?')}", "campos": [
        c("nombre", tr("Nombre y apellido"), req=True),
        c("genero", tr("Hombre o mujer"), "opcion", ops=_GENERO, defecto="h"),
        c("cargo", tr("Cargo"), ayuda=tr("Con su género. Vacío, el de la persona a la que sustituye."))]},
    "caracter_poder": {"titulo": tr("Carácter"), "resumen": lambda d: f"{d.get('nombre', '?')}", "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True, ayuda=tr("Se dice tras «Es»: cobarde.")),
        c("denuncia", tr("Probabilidad de denunciarte al chantajearle"), "entero", _P, minimo=0, maximo=100),
        c("venganza", tr("Probabilidad de vengarse después"), "entero", _P, minimo=0, maximo=100),
        c("soborno", tr("Probabilidad de aceptar un soborno"), "entero", _P, minimo=0, maximo=100)]},
    "favor_poder": {"titulo": tr("Favor"), "resumen": lambda d: f"{d.get('id', '?')}: {d.get('nombre', '')}", "campos": [
        c("id", tr("Qué favor es"), "opcion", ops=[(x, x) for x in poder.TIPOS_FAVOR], req=True),
        c("nombre", tr("Cómo se dice"), req=True, ayuda=tr("En minúscula: cerrar una inspección.")),
        c("desc", tr("Qué hace"), "largo")]},
    "ajuste_politica": {"titulo": tr("Política municipal: números y frases"),
                        "resumen": lambda d: tr('Elecciones cada {a} días').format(a=d.get("dias_elecciones", 30)), "campos": _campos(politica.AJP, _NUM_POLITICA, _FRASES_POLITICA)},
    "programa_poder": {"titulo": tr("Programa de un candidato"), "resumen": lambda d: f"{d.get('id', '?')}: {d.get('nombre', '')}", "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True, ayuda=tr("Tras «la alcaldía»: de la mano dura.")),
        c("lema", tr("Lema"), "largo")] + [dict(x) for x in _EFECTOS]},
    "ordenanza_poder": {"titulo": tr("Ordenanza del pleno"), "resumen": lambda d: f"{d.get('id', '?')}: {d.get('nombre', '')}", "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True, ayuda=tr("Con su artículo: la tasa turística.")),
        c("lema", tr("Qué hace, en una frase"), "largo"),
        c("dias", tr("Días que dura si sale adelante"), "entero", _D, minimo=1, maximo=3650, defecto=20),
        c("apoyos", tr("Votos según quien manda"), "textos", tr("Uno por línea: programa=votos, como mano_dura=5. Negativo, los que pierde."))] + [dict(x) for x in _EFECTOS]},
}
SECCIONES = [("poder", tr("Secretos y favores: números y frases"), "ajuste_poder"),
             ("personas_poder", tr("Las personas con poder"), "persona_poder"),
             ("caracteres_poder", tr("Los caracteres de las personas con poder"), "caracter_poder"),
             ("favores_poder", tr("Los favores que se pueden pedir"), "favor_poder"),
             ("politica", tr("Política municipal: números y frases"), "ajuste_politica"),
             ("programas_poder", tr("Los programas de los candidatos"), "programa_poder"),
             ("ordenanzas_poder", tr("Las ordenanzas del pleno"), "ordenanza_poder")]

_CAMPOS_PASO = [
    c("secreto", tr("Secreto del que se entera"), ayuda=tr("En un paso de dar: persona:secreto, como salcedo:votos. Queda en Lo que sé de la gente."),
      si=lambda d: d.get("tipo") == "dar"),
    c("gana", tr("Quién gana las elecciones"), ayuda=tr("En un paso de dar: el identificador de una persona con programa. Se hace el recuento y manda ella."),
      si=lambda d: d.get("tipo") == "dar"),
]
_CAMPOS_DECISION = [
    c("secreto", tr("Secreto con el que se decide"), ayuda=tr("persona:secreto, como salcedo:votos.")),
    c("secreto_uso", tr("Qué se hace con él"), "opcion", tr("Sin valor, nada."),
      ops=[("chantaje", tr("Chantajear: te debe un favor")), ("prensa", tr("Sacarlo en la prensa: cae, y los vecinos lo agradecen")),
           ("vender", tr("Vendérselo a otro: cae, sin agradecimiento"))]),
]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    paso = esquemas.get("paso")
    if paso is not None:
        for campo in _CAMPOS_PASO:
            if not any(x["k"] == campo["k"] for x in paso["campos"]):
                paso["campos"].append(dict(campo))
    dec = esquemas.get("opcion_decision")
    if dec is not None:
        for campo in _CAMPOS_DECISION:
            if not any(x["k"] == campo["k"] for x in dec["campos"]):
                dec["campos"].append(dict(campo))
    pos = next((k for k, x in enumerate(secciones) if x[0] == "grupos_ciudad"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
