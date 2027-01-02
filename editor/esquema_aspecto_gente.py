"""Esquema del editor para cómo es la gente (1.8.8, issue 213): data/datos/vida_cotidiana.json, sección «aspecto_gente»
(números, palabras y frases con que se describe el aspecto de cada persona), y «detalle_gente» (la ropa, la voz, las manos, el
olor y la forma de andar del grado detallado); juego/aspecto_gente.py y juego/detalle_gente.py."""
from juego.i18n import tr
from juego import aspecto_gente, detalle_gente


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_PCT = tr("Por ciento, de 0 a 100.")
_G_NUM = tr("Cuántos")
_G_PAL = tr("Palabras")
_G_FRA = tr("Frases")
_GEN = tr("[o|a] y [un hombre|una mujer] cambian según la persona descrita.")
_NUM = {
    "rasgo_pct": (tr("Personas de cada cien con algo que se les nota"), _PCT, 0, 100),
    "barba_pct": (tr("Hombres adultos de cada cien con barba o bigote"), _PCT, 0, 100),
    "canas_desde": (tr("Edad a la que empiezan las canas"), "", 1, 120),
    "canas_pct": (tr("Personas de cada cien con canas desde esa edad"), _PCT, 0, 100),
    "canoso_desde": (tr("Edad del pelo blanco o gris"), "", 1, 120),
    "canoso_pct": (tr("Personas de cada cien con el pelo blanco o gris desde esa edad"), _PCT, 0, 100),
    "calvo_desde": (tr("Edad a la que a algunos hombres se les cae el pelo"), "", 1, 120),
    "calvo_pct": (tr("Hombres de cada cien con poco pelo desde esa edad"), _PCT, 0, 100),
    "hereda_pct": (tr("Hijos de cada cien que sacan los ojos, y otros tantos el pelo, de su otra madre o su otro padre"), _PCT, 0, 100),
}
_LISTAS = {
    "frases_completo": (tr("La descripción completa de un adulto"), _G_FRA, tr("Huecos: {altura}, {complexion}, {pelo}, {ojos}, {cara}, {rasgo}.")),
    "frases_breve": (tr("La descripción breve"), _G_FRA, tr("Huecos: {altura}, {pelo}.")),
    "frases_bebe": (tr("Un bebé"), _G_FRA, tr("Huecos: {pelo}, {ojos}, {cara}.")),
    "frases_nino": (tr("Un niño o una niña"), _G_FRA, tr("Huecos: {altura_nino}, {pelo}, {ojos}, {cara}, {rasgo}.")),
    "frases_chico": (tr("Un chico o una chica de trece a diecisiete años"), _G_FRA, tr("Huecos: {altura}, {complexion}, {pelo}, {ojos}, {cara}, {rasgo}.")),
    "frases_hereda_ojos": (tr("Saca los ojos de su otra madre o su otro padre"), _G_FRA, tr("Huecos: {n}.")),
    "frases_hereda_pelo": (tr("Saca el pelo de su otra madre o su otro padre"), _G_FRA, tr("Huecos: {n}.")),
    "alturas": (tr("Estaturas"), _G_PAL, ""), "alturas_nino": (tr("Estaturas de un niño"), _G_PAL, ""),
    "complexiones": (tr("Complexiones"), _G_PAL, ""), "colores": (tr("Colores de pelo"), _G_PAL, tr("En masculino: el pelo rubio.")),
    "colores_canas": (tr("Colores del pelo de los mayores"), _G_PAL, ""), "con_canas": (tr("Pelo con canas"), _G_PAL, tr("Huecos: {color}.")),
    "peinados_h": (tr("Peinados de los hombres"), _G_PAL, tr("Huecos: {color}.")), "peinados_m": (tr("Peinados de las mujeres"), _G_PAL, tr("Huecos: {color}.")),
    "peinados_calvo": (tr("Con poco pelo"), _G_PAL, tr("Huecos: {color}.")), "peinados_bebe": (tr("El pelo de un bebé"), _G_PAL, tr("Huecos: {color}.")),
    "ojos": (tr("Ojos"), _G_PAL, ""), "caras": (tr("Caras"), _G_PAL, ""), "caras_bebe": (tr("Caras de bebé"), _G_PAL, ""),
    "rasgos": (tr("Lo que se le nota a cualquiera"), _G_PAL, ""), "rasgos_h": (tr("Barbas y bigotes"), _G_PAL, ""),
    "rasgos_nino": (tr("Lo que se le nota a un niño"), _G_PAL, ""),
}


_NUM_DETALLE = {
    "ropa_dias": (tr("Cada cuántos días se cambia de ropa"), "", 1, 365),
    "mayor_desde": (tr("Edad desde la que la voz y el paso son de persona mayor"), "", 18, 120),
}
_LISTAS_DETALLE = {
    "frases_detalle": (tr("Lo que se suma a la descripción de un adulto"), _G_FRA, tr("Huecos: {ropa}, {voz}, {manos}, {olor}, {andar}.")),
    "ropa_h": (tr("Ropa de los hombres"), _G_PAL, tr("Va detrás de «lleva».")), "ropa_m": (tr("Ropa de las mujeres"), _G_PAL, tr("Va detrás de «lleva».")),
    "ropa_frio": (tr("Ropa de invierno"), _G_PAL, tr("Va detrás de «lleva».")), "ropa_calor": (tr("Ropa de verano"), _G_PAL, tr("Va detrás de «lleva».")),
    "ropa_epoca": (tr("Ropa de otra época"), _G_PAL, tr("En las localidades de otra época.")),
    "voces": (tr("Voces"), _G_PAL, tr("Con su artículo: la voz grave.")), "voces_mayor": (tr("Voces de las personas mayores"), _G_PAL, tr("Con su artículo: la voz grave.")),
    "manos": (tr("Manos"), _G_PAL, tr("Con su artículo: las manos finas.")), "olores": (tr("Olores"), _G_PAL, tr("Va detrás de «huele a».")),
    "andares": (tr("Formas de andar"), _G_PAL, tr("Una frase entera sin el punto.")), "andares_mayor": (tr("Formas de andar de las personas mayores"), _G_PAL, tr("Una frase entera sin el punto.")),
}


def _campos(aj=aspecto_gente.AJ, numeros=_NUM, listas=_LISTAS, ident="aspecto_gente"):
    campos = [c("id", tr("Identificador"), req=True, defecto=ident, ayuda=tr("Déjalo así: solo se usa el primero."))]
    for k, serie in aj._n.items():
        e, ayuda, minimo, maximo = numeros[k]
        campos.append(c(k, e, "entero", ayuda, minimo=minimo, maximo=maximo, grupo=_G_NUM, defecto=int(serie)))
    for k in aj._l:
        e, grupo, huecos = listas[k]
        campos.append(c(k, e, "textos", " ".join(x for x in (tr("Una por línea; se usa una al azar, siempre la misma para la misma persona."), huecos, _GEN) if x), grupo=grupo))
    return campos


ESQUEMAS = {
    "ajuste_aspecto_gente": {"titulo": tr("Cómo es la gente: números, palabras y frases"),
                             "resumen": lambda d: tr("Con algo que se les nota: {n} de cada cien").format(n=d.get("rasgo_pct", 60)),
                             "campos": _campos()},
    "ajuste_detalle_gente": {"titulo": tr("Cómo es la gente con detalle: ropa, voz, manos, olor y forma de andar"),
                             "resumen": lambda d: tr("Cambian de ropa cada {n} días").format(n=d.get("ropa_dias", 2)),
                             "campos": _campos(detalle_gente.AJ, _NUM_DETALLE, _LISTAS_DETALLE, "detalle_gente")},
}
SECCIONES = [("aspecto_gente", tr("Cómo es la gente: números, palabras y frases"), "ajuste_aspecto_gente"),
             ("detalle_gente", tr("Cómo es la gente con detalle: ropa, voz, manos, olor y forma de andar"), "ajuste_detalle_gente")]
FISICO = c("fisico", tr("Cómo es, escrito a mano"), "largo",
           tr("Su aspecto para quien no ve: hombre o mujer, estatura, pelo, ojos, cara y lo que se le nota. La primera frase es la descripción breve. "
              "Vacío, el juego le da uno, siempre el mismo."))


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    for clave in ("persona", "perfil_esquiva", "perfil_citas"):          # las personas de los datos pueden traer el suyo
        e = esquemas.get(clave)
        if e and not any(x.get("k") == "fisico" for x in e["campos"]):
            e["campos"].append(dict(FISICO))
    pos = next((k for k, x in enumerate(secciones) if x[0] == "escenas_esquiva"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
