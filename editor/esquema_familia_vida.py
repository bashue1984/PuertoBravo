"""Esquema del editor para las salidas en familia y la vida de los hijos adultos (1.8.4, issue 96; data/datos/familia_vida.json
y juego/familia_vida.py): los números y las frases, los planes de las salidas, lo que pasa por el camino, lo que deja cada
momento en cómo crece tu hijo, y los trabajos, parejas, problemas, consejos y contactos de un hijo o una hija adulta."""
from juego.i18n import tr
from juego import familia_vida


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_P = tr("De 0 a 100, por ciento.")
_G1 = tr("Las salidas")
_G2 = tr("Cómo crece")
_G3 = tr("La vida de un hijo adulto")
_G4 = tr("Ayudarle")
_NUM = {
    "salida_desde": (tr("Hora desde la que se sale"), _G1, "", 0, 23),
    "salida_hasta": (tr("Hora hasta la que se sale"), _G1, "", 1, 24),
    "salida_lectivo_desde": (tr("Entre semana, hora desde la que sale un niño o un adolescente"), _G1, tr("Antes, tiene clase."), 0, 24),
    "precio_bebe_pct": (tr("Lo que paga un bebé, por ciento de una persona adulta"), _G1, _P, 0, 100),
    "precio_nino_pct": (tr("Lo que paga un niño o una niña"), _G1, _P, 0, 100),
    "precio_adolescente_pct": (tr("Lo que paga un adolescente"), _G1, _P, 0, 100),
    "precio_adulto_pct": (tr("Lo que paga un hijo adulto"), _G1, tr("Lo pagas tú: le invitas."), 0, 100),
    "camino_horas": (tr("Horas del camino, en cada sentido"), _G1, "", 0, 5),
    "suceso_pct": (tr("Probabilidad de que pase algo por el camino"), _G1, _P, 0, 100),
    "suceso_movidas_pct": (tr("Y con la opción en movidas"), _G1, _P, 0, 100),
    "pareja_afinidad": (tr("Afinidad con tu pareja si viene"), _G1, "", 0, 100),
    "animo_salida": (tr("Ánimo que te da una salida"), _G1, "", 0, 100),
    "carino_hermanos": (tr("Cariño de más al salir varios hermanos juntos"), _G1, "", 0, 100),
    "crianza_inicial": (tr("Valor inicial de cada rasgo"), _G2, tr("Estudios, valores, salud y confianza, de 0 a 100."), 0, 100),
    "fama_umbral": (tr("Fama en la calle desde la que tu hijo pierde valores"), _G2, tr("Lo que ve en casa."), 0, 100),
    "fama_valores_dia": (tr("Valores que pierde cada día por tu fama"), _G2, "", 0, 20),
    "prestigio_umbral": (tr("Prestigio desde el que gana valores"), _G2, "", 0, 100),
    "prestigio_valores_dia": (tr("Valores que gana cada día por tu prestigio"), _G2, "", 0, 20),
    "peligro_valores_dia": (tr("Valores que pierde cada día con peligro en casa"), _G2, tr("Con la alarma de los servicios sociales por encima de su umbral."), 0, 20),
    "descuido_confianza_dia": (tr("Confianza que pierde cada día que está descuidado"), _G2, "", 0, 20),
    "cambio_dias": (tr("Días entre un cambio y otro en su vida"), _G3, tr("Con la opción en normal."), 1, 60),
    "agitada_dias": (tr("Y con la opción en agitada"), _G3, "", 1, 60),
    "tranquila_dias": (tr("Y con la opción en tranquila"), _G3, "", 1, 60),
    "avanza_pct": (tr("Probabilidad de que cambie de trabajo o estudios"), _G3, _P, 0, 100),
    "pareja_pct": (tr("Probabilidad de que cambie su vida en pareja"), _G3, _P, 0, 100),
    "problema_pct": (tr("Probabilidad de un problema nuevo"), _G3, tr("Se multiplica por lo fácil que es que se tuerza: sus valores, lo que te quiere y la opción."), 0, 100),
    "problema_tranquila": (tr("Lo que multiplica con la opción en tranquila"), _G3, "", 0, 10),
    "problema_agitada": (tr("Lo que multiplica con la opción en agitada"), _G3, "", 0, 10),
    "problema_dias": (tr("Días que dura un problema antes de arreglarse o empeorar"), _G3, "", 1, 60),
    "resuelve_pct": (tr("Probabilidad de que un problema se arregle solo"), _G3, _P, 0, 100),
    "empeora_pct": (tr("Probabilidad de que empeore"), _G3, _P, 0, 100),
    "noticia_carino": (tr("Cariño desde el que te llama para contarte lo que le pasa"), _G3, "", 0, 100),
    "consejo_base": (tr("Probabilidad de que te haga caso, si el consejo no dice la suya"), _G3, _P, 0, 100),
    "consejo_carino_pct": (tr("Lo que pesa su cariño en que te haga caso"), _G3, tr("Por ciento de lo que pasa de 50."), 0, 200),
    "consejo_ok_carino": (tr("Cariño que gana si te hace caso"), _G3, "", 0, 100),
    "consejo_mal_carino": (tr("Cariño que pierde si no"), _G3, "", 0, 100),
    "rato_carino": (tr("Cariño de más al pasar un rato con un hijo adulto"), _G3, "", 0, 100),
    "saber_minutos": (tr("Minutos que pasan al saber de su vida"), _G3, "", 0, 600),
    "dinero_carino_cada": (tr("Euros que dan un punto de cariño"), _G4, "", 1, 100000),
    "dinero_carino_max": (tr("Cariño, como mucho, por darle dinero"), _G4, "", 0, 100),
    "sueldo_negocio": (tr("Sueldo que le pagas en tu negocio"), _G4, tr("En euros, cada tantos días."), 0, 100000),
    "negocio_dias": (tr("Cada cuántos días se le paga"), _G4, "", 1, 60),
    "negocio_carino": (tr("Cariño al darle trabajo"), _G4, "", 0, 100),
    "contacto_prestigio": (tr("Prestigio que hace falta para recomendarle a tus vecinos"), _G4, "", 0, 100),
    "contacto_fama": (tr("Fama en la calle que hace falta para presentarle a tu gente"), _G4, "", 0, 100),
    "contacto_carino": (tr("Cariño al usar un contacto, si no dice el suyo"), _G4, "", 0, 100),
}
_ENTEROS = ("salida_desde", "salida_hasta", "salida_lectivo_desde", "cambio_dias", "agitada_dias", "tranquila_dias", "problema_dias", "saber_minutos",
            "dinero_carino_cada", "sueldo_negocio", "negocio_dias")
_HN = tr("{n} tu hijo o tu hija, con {o}, {el}, {lo} y {h:él|ella}; [o|a] y [papá|mamá] lo tuyo")
_FRASES = {
    "frases_salida": (tr("Salís de casa"), _HN + ", {lugar}"),
    "frases_salida_adulto": (tr("Quedas con tu hijo adulto"), _HN + ", {lugar}"),
    "frases_pareja_viene": (tr("Tu pareja viene también"), "{pareja}"),
    "frases_vuelta": (tr("La vuelta a casa"), _HN + ", {hora}"),
    "frases_vuelta_adulto": (tr("Os despedís, con tu hijo adulto"), _HN + ", {hora}"),
    "frases_saber": (tr("Te pone al día de su vida"), _HN),
    "frases_saber_distante": (tr("Te cuenta lo justo, porque estáis distantes"), _HN),
    "frases_noticia_llamada": (tr("Te llama para contarte algo"), _HN + ", {noticia}"),
    "frases_sin_problema": (tr("No tiene ningún problema"), _HN),
    "frases_consejo_ok": (tr("Te hace caso"), _HN),
    "frases_consejo_mal": (tr("No te hace caso"), _HN),
    "frases_dinero": (tr("Le das dinero"), _HN + ", {euros}"),
    "frases_dinero_empeora": (tr("Le das dinero y lo empeora"), _HN + ", {euros}"),
    "frases_negocio_si": (tr("Le das trabajo en tu negocio"), _HN + ", {negocio}"),
    "frases_negocio_deja": (tr("Deja tu negocio"), _HN + ", {negocio}"),
    "frases_negocio_sueldo": (tr("Le pagas el sueldo"), _HN + ", {euros}"),
    "frases_contacto": (tr("Usas tus contactos"), _HN + ", {resultado}"),
    "frases_rato_fin": (tr("Al acabar un rato con tu hijo adulto"), _HN),
}


def _campos():
    aj = familia_vida.AJ
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in aj._n.items():
        e, grupo, ayuda, minimo, maximo = _NUM[k]
        ent = k in _ENTEROS
        campos.append(c(k, e, "entero" if ent else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if ent or float(serie).is_integer() else serie))
    for k in aj._l:
        e, huecos = _FRASES[k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + tr("Huecos: ") + huecos + ".").strip(), grupo=tr("Frases")))
    return campos


_ETAPAS = tr("Una por línea: bebe, nino, adolescente o adulto.")
_RASGO = tr("Puede ser negativo: lo que baja.")


def _rasgos(ayuda=""):
    return [c(k, e, "decimal", ayuda, minimo=-100, maximo=100) for k, e in
            (("estudios", tr("Estudios")), ("valores", tr("Valores")), ("salud", tr("Salud")), ("confianza", tr("Confianza")))]


ESQUEMAS = {
    "ajuste_familia_vida": {"titulo": tr("Salidas en familia e hijos adultos: números y frases"),
                            "resumen": lambda d: tr("Un cambio en su vida cada {a} días").format(a=d.get("cambio_dias", 3)), "campos": _campos()},
    "rasgos_hijo": {"titulo": tr("Rasgos de tu hijo"), "resumen": lambda d: ", ".join(f"{k} {v}" for k, v in d.items()) or "-", "campos": _rasgos(_RASGO)},
    "plan_hijos": {"titulo": tr("Salida con tus hijos"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True, ayuda=tr("Como se dice en el menú: Ir al cine.")),
        c("plan", tr("Plan de pareja del que sale"), ayuda=tr("El identificador de una actividad de las citas (paseo, cine, cena, museo, bolos...): de allí salen el sitio y el precio, si este plan no dice los suyos.")),
        c("lugares", tr("Lugares"), "textos", tr("Tipos o identificadores de lugar, uno por línea. Se va al más cercano. Vacío, los del plan de pareja.")),
        c("precio", tr("Precio para dos personas adultas"), "entero", tr("Vacío, el del plan de pareja. Cada niño paga su parte según su edad."), minimo=0, maximo=100000),
        c("etapas", tr("Para qué edades"), "textos", _ETAPAS, req=True),
        c("horas", tr("Horas que dura, sin el camino"), "decimal", minimo=0, maximo=24, defecto=1.5),
        c("ambiente", tr("Sonido de ambiente"), ayuda=tr("El identificador de un sonido que se repite mientras estáis allí: amb_parque, lugar_cine...")),
        c("sonido", tr("Sonido al llegar"), ayuda=tr("El identificador de un sonido que suena una vez.")),
        c("carino", tr("Cariño que gana"), "decimal", minimo=-100, maximo=100), c("cuidado", tr("Cuidado que gana"), "decimal", tr("Solo de niño o adolescente."), minimo=-100, maximo=100),
        c("desarrollo", tr("Lo que deja en cómo crece"), "objeto", sub="rasgos_hijo"),
        c("ayuda", tr("Explicación"), "largo"),
        c("escenas_bebe", tr("Lo que pasa con un bebé"), "textos", _HN),
        c("escenas_nino", tr("Lo que pasa con un niño o una niña"), "textos", tr("También se usa si no hay de su edad. ") + _HN),
        c("escenas_adolescente", tr("Lo que pasa con un adolescente"), "textos", _HN),
        c("escenas_adulto", tr("Lo que pasa con un hijo adulto"), "textos", _HN)]},
    "suceso_salida": {"titulo": tr("Algo que pasa por el camino"), "resumen": lambda d: str(d.get("id", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("etapas", tr("Para qué edades"), "textos", _ETAPAS, req=True),
        c("fama_min", tr("Fama en la calle que hace falta"), "entero", tr("Para lo que solo pasa si en la calle te conocen."), minimo=0, maximo=100),
        c("sonido", tr("Sonido"), ayuda=tr("El identificador de un sonido del juego.")),
        c("texto", tr("Lo que pasa"), "largo", _HN, req=True),
        c("frase", tr("Cómo acaba, si no hay nada que elegir"), "largo", _HN),
        c("opciones", tr("Lo que puedes hacer"), "lista", tr("La última es lo que pasa con Escape."), sub="opcion_suceso_salida")]},
    "opcion_suceso_salida": {"titulo": tr("Lo que puedes hacer"), "resumen": lambda d: str(d.get("texto", "?")), "campos": [
        c("texto", tr("Texto"), req=True), c("ayuda", tr("Explicación")), c("frase", tr("Lo que pasa"), "largo", _HN),
        c("coste", tr("Lo que cuesta"), "entero", minimo=0, maximo=100000), c("carino", tr("Cariño"), "decimal", _RASGO, minimo=-100, maximo=100),
        c("desarrollo", tr("Lo que deja en cómo crece"), "objeto", sub="rasgos_hijo")]},
    "crianza_hijo": {"titulo": tr("Lo que deja un momento en cómo crece"), "resumen": lambda d: str(d.get("id", "?")), "campos": [
        c("id", tr("Momento"), req=True, ayuda=tr("El identificador de un momento con tus hijos: deberes, cuento, jugar, comer...")),
        c("desarrollo", tr("Lo que deja"), "objeto", sub="rasgos_hijo")]},
    "ocupacion_hijo": {"titulo": tr("En qué anda un hijo adulto"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True, ayuda=tr("Corto, para el menú: Busca trabajo.")),
        c("texto", tr("Lo que te cuenta"), "largo", _HN + ", {negocio}"),
        c("inicio", tr("Puede ser lo primero al hacerse adulto"), "si_no"),
        c("mal", tr("Es mal camino"), "si_no", tr("Pesa más cuanto peores sus valores y menos te quiera.")),
        c("tuyo", tr("Es trabajar en tu negocio"), "si_no", tr("Solo uno: el que se usa al darle un puesto.")),
        c("peso", tr("Peso al elegir"), "decimal", minimo=0, maximo=100, defecto=1),
        c("requiere", tr("Rasgos que hacen falta, como poco"), "objeto", sub="rasgos_hijo"),
        c("requiere_bajo", tr("Rasgos por debajo de los que pasa"), "objeto", sub="rasgos_hijo"),
        c("siguientes", tr("A qué puede pasar"), "textos", tr("Identificadores, uno por línea."))]},
    "pareja_hijo": {"titulo": tr("La vida en pareja de un hijo adulto"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True), c("texto", tr("Lo que te cuenta"), "largo", _HN + ", {pareja}, {novio}"),
        c("inicio", tr("Es como empieza"), "si_no"), c("nueva", tr("Aparece alguien nuevo"), "si_no", tr("Se inventa el nombre de su pareja.")),
        c("siguientes", tr("A qué puede pasar"), "textos", tr("Identificadores, uno por línea; el primero es lo más normal."))]},
    "problema_hijo": {"titulo": tr("Un problema de un hijo adulto"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True), c("texto", tr("Lo que le pasa"), "largo", _HN),
        c("noticia", tr("Lo que te dice al llamarte"), "largo", _HN),
        c("mal", tr("Es mal camino"), "si_no"), c("dinero", tr("Dinero que lo arregla"), "entero", tr("Vacío, el dinero no lo arregla."), minimo=0, maximo=1000000),
        c("dinero_empeora", tr("El dinero lo empeora"), "si_no"),
        c("peor", tr("En qué se convierte si empeora"), ayuda=tr("El identificador de otro problema. Vacío, no empeora.")),
        c("ocupacion", tr("Lo deja en"), ayuda=tr("Un trabajo o unos estudios (su identificador): el despido le deja buscando trabajo.")),
        c("pareja", tr("Le deja en"), ayuda=tr("Un estado de pareja: una ruptura le deja sin pareja."))]},
    "consejo_hijo": {"titulo": tr("Un consejo a tu hijo adulto"), "resumen": lambda d: str(d.get("texto", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("texto", tr("Texto"), req=True), c("ayuda", tr("Explicación")),
        c("para", tr("Para qué trabajos o problemas"), "textos", tr("Identificadores, uno por línea.")),
        c("para_pareja", tr("Para qué estados de pareja"), "textos", tr("Identificadores, uno por línea.")),
        c("requiere", tr("Rasgos que hacen falta"), "objeto", sub="rasgos_hijo"),
        c("base", tr("Probabilidad de que te haga caso"), "entero", tr("Sube con su cariño y sus valores."), minimo=0, maximo=100),
        c("ocupacion", tr("Lo que pasa a hacer si te hace caso"), ayuda=tr("Un identificador de trabajo o estudios.")),
        c("ocupacion_si_mal", tr("Lo que pasa a hacer si andaba en mal camino"), ayuda=tr("Un identificador de trabajo o estudios.")),
        c("resuelve", tr("Arregla el problema"), "si_no"), c("pareja_avanza", tr("Su vida en pareja va a más"), "si_no"),
        c("carino", tr("Cariño de más si te hace caso"), "decimal", minimo=-100, maximo=100)]},
    "contacto_hijo": {"titulo": tr("Un contacto tuyo para tu hijo adulto"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True), c("ayuda", tr("Explicación")),
        c("requiere", tr("Qué hace falta"), "opcion", ops=[("prestigio", tr("Prestigio entre los vecinos")), ("fama", tr("Fama en la calle"))], defecto="prestigio"),
        c("ocupacion", tr("En qué le deja"), ayuda=tr("Un identificador de trabajo.")),
        c("carino", tr("Cariño"), "decimal", minimo=-100, maximo=100), c("valores", tr("Valores que gana o pierde"), "decimal", _RASGO, minimo=-100, maximo=100),
        c("resultado", tr("Lo que pasa"), "largo", _HN)]},
}
SECCIONES = [("familia_vida", tr("Salidas en familia e hijos adultos: números y frases"), "ajuste_familia_vida"),
             ("planes_hijos", tr("Salidas con tus hijos"), "plan_hijos"),
             ("sucesos_salida", tr("Lo que pasa por el camino en una salida"), "suceso_salida"),
             ("crianza_hijos", tr("Lo que deja cada momento en cómo crece tu hijo"), "crianza_hijo"),
             ("ocupaciones_hijo", tr("Hijos adultos: en qué andan"), "ocupacion_hijo"),
             ("parejas_hijo", tr("Hijos adultos: su vida en pareja"), "pareja_hijo"),
             ("problemas_hijo", tr("Hijos adultos: sus problemas"), "problema_hijo"),
             ("consejos_hijo", tr("Hijos adultos: los consejos"), "consejo_hijo"),
             ("contactos_hijo", tr("Hijos adultos: tus contactos"), "contacto_hijo")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "avisos_familia"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
