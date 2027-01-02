"""Mudarte a casa de tu pareja (1.8.3, issue 83). Opcional: Opciones, Vida, «Mudarte a casa de tu pareja», con sus grados
de las normas de la casa y de los gastos compartidos. Va con la vida en pareja de siempre (convivencia.py): hace falta
poder vivir juntos (la opción de vivir en pareja del contenido para adultos, o estar prometidos o casados).

Cada persona con la que puedes tener pareja tiene su vivienda: un piso o una casa, suya o de alquiler, con su nombre y
su descripción, junto a un sitio de su barrio de siempre; o no tiene casa que ofrecer, porque vive con sus padres o
comparte piso. Lo dicen sus datos (adultos.json y los perfiles de Brava Cita: «vivienda», «casa_nombre», «casa_desc»,
«casa_junto» y «normas»); lo que falte se deduce de forma estable de su sitio de siempre.

Tu pareja te puede pedir que te mudes a su casa, según su carácter, cómo os va, las citas y si ya vivís juntos o no; y tú
se lo puedes proponer desde su ficha o desde su menú en casa. Aceptas, pides tiempo o dices que no. Si te mudas, su casa
pasa a ser un sitio de verdad: sale en las listas de sitios, en el GPS y en el mapa (solo la que conoces), se entra, se
duerme y se guarda la partida allí, y todo lo de vivir en pareja de convivencia.py sigue valiendo, también los hijos
(familia.py usa la casa en la que vivís). La casa no es tuya: no se vende ni se alquila, no tienes armario ni garaje, y
los muebles no se ponen a tu gusto, aunque le puedes regalar uno. Cada semana pagas tu parte de los gastos, y hay sus
normas de la casa: si las incumples, se enfada, y si se repite, te pide que te vayas. Si os separáis, te vas tú, y
vuestros hijos se quedan en su casa. La puerta permanece en el barrio aunque devuelvas las llaves.
En su casa no te puedes esconder de la policía.

La casa se crea al jugar (nunca en los mapas de los datos: el mundo del servidor no cambia) junto a un lugar que ya
existe, y solo en solitario. En una localidad de otra época (New Calder, 1929) no pasa nada de esto.

Los números y las frases están en data/datos/mudanza.json (sección mudanza); las viviendas en viviendas_pareja y las
normas en normas_casa, que un mod puede cambiar.
"""
from . import contenido
from .i18n import tr
import math
import random
import zlib

from .ajustes import Ajustes
from .menus import Menu, Opcion

TIPO = "casa_pareja"                 # el tipo de lugar de la casa de tu pareja: no es un tipo de los mapas
PREFIJO = "casa_pareja_"             # y el principio de su identificador: casa_pareja_<persona>

AJ = Ajustes("mudanza", {
    "afinidad_minima": 72, "afinidad_variacion": 8, "citas_minimas": 4, "conviviendo_rebaja": 10, "espera_dias": 5,
    "pide_prob": 8, "pide_dias_pareja": 5, "pide_nunca_factor": 2.0, "pide_conviviendo_factor": 0.6, "plazo_dias": 3, "tiempo_dias": 3,
    "aceptar_afinidad": 8, "aceptar_animo": 10, "rechazar_afinidad": 6, "tiempo_afinidad": 1, "olvido_afinidad": 2,
    "gasto_dias": 7, "facturas_semana": 60, "pct_poco": 25, "pct_mitad": 50, "pago_afinidad": 1, "impago_afinidad": 8,
    "falta_afinidad": 6, "faltas_suaves": 5, "faltas_normales": 3, "faltas_estrictas": 2, "perdon_dias": 6,
    "normas_suaves": 1, "normas_normales": 2, "normas_estrictas": 3, "dormir_dias": 2, "madrugada_desde": 2, "madrugada_hasta": 6,
    "echar_afinidad": 15, "irte_afinidad": 12, "irte_animo": 6, "mueble_afinidad": 6, "hijos_con_ella": 1,
}, {
    "frases_propone": [tr("{n} te coge de la mano: «Tengo sitio de sobra en {casa}. ¿Y si te vienes a vivir conmigo?»"),
                       tr("{n} juega con unas llaves entre los dedos: «Es una copia de las de {casa}. Son tuyas, si quieres. Vente a vivir conmigo»."),
                       tr("{n}: «Estoy cansad{pa} de despedirnos en la puerta. Múdate a {casa}, conmigo»."),
                       tr("{n} te lo suelta de golpe: «Quiero despertarme contigo todos los días. En {casa} cabemos los dos»."),
                       tr("{n}: «Lo he pensado mucho. {casa} es pequeña, pero es nuestra si tú quieres. ¿Te vienes?»")],
    "frases_propone_conviviendo": [tr("{n}: «Me encanta vivir contigo, pero echo de menos {casa}. ¿Y si nos vamos a mi casa?»"),
                                   tr("{n}: «Aquí estamos bien, pero en {casa} estaríamos mejor. ¿Nos mudamos a mi casa?»")],
    "frases_contestar": [tr("Contéstale desde su ficha, en Vida social, o en persona. Tienes {dias}.")],
    "frases_aceptas": [tr("Le dices que sí. {n} se te echa encima y casi os caéis los dos."), tr("Sí. {n} te besa y empieza a hacer planes en voz alta."),
                       tr("{n} no se lo esperaba tan rápido: se ríe, te abraza y te da las llaves.")],
    "frases_tiempo": [tr("Le pides unos días para pensarlo. {n} asiente: «Claro. Piénsalo con calma»."), tr("{n}: «Vale, no corre prisa. Pero no me tengas esperando mucho»."),
                      tr("{n} intenta disimular, pero se le nota un poco la desilusión: «Tómate tu tiempo»."),],
    "frases_rechazas": [tr("Le dices que no. {n} se queda callad{pa}: «Vale. Lo entiendo». Pero le ha dolido."),
                        tr("{n} se guarda las llaves en el bolsillo: «Bueno. Ya se verá más adelante»."),
                        tr("{n}: «¿No? Pensaba que estábamos en otro punto». Y cambia de tema.")],
    "frases_olvido": [tr("{n} no vuelve a sacar lo de vivir en su casa. No le has contestado, y eso también es una respuesta."),
                      tr("{n} te escribe: «Lo de mudarte... da igual, déjalo». No le has contestado a tiempo.")],
    "frases_tu_si": [tr("{n} se ríe: «¿En serio? Pues claro que sí. Mañana te hago sitio en el armario»."),
                     tr("{n}: «Creía que no me lo ibas a pedir nunca. Sí. Vente a {casa}»."), tr("{n} te abraza antes de contestar. Es que sí.")],
    "frases_tu_pronto": [tr("{n}: «Me gustas mucho, pero mi casa es mi refugio. Todavía es pronto»."),
                         tr("{n}: «Aún no. Vamos poco a poco, ¿vale?»"), tr("{n} te acaricia la cara: «Pregúntamelo más adelante»."),],
    "frases_mudanza": [tr("Cargáis tus cajas entre los dos y las subís a {casa}. Cinta de embalar, una planta y muchas risas: desde hoy vives allí."),
                       tr("Una furgoneta y dos viajes. {n} te hace sitio en el armario y en el baño. Desde hoy vives en {casa}."),
                       tr("{n} te da un llavero con tus llaves de {casa}. Las cajas se quedan por abrir hasta mañana, pero ya vives allí.")],
    "frases_llaves": [tr("Tienes las llaves de {casa}. La tienes en tu lista de sitios y en el GPS, en Mis casas y negocios.")],
    "frases_recuerda": [tr("Recuerda: {casa} es de {n}. No se vende, no se alquila y los muebles los pone {p:él|ella}, aunque le puedes regalar alguno. Cada semana pagas tu parte de los gastos."),],
    "frases_normas": [tr("{n} te explica sus normas de la casa: {normas}."), tr("{n}, medio en broma y medio en serio: «En mi casa, mis normas: {normas}»."),],
    "frases_gastos": [tr("Te toca tu parte de los gastos de {casa}: {euros} euros de alquiler y facturas. Pagado."),
                      tr("{n} te pasa las cuentas de la semana: tu parte son {euros} euros. Pagas."),
                      tr("Hoy tocaban los gastos de casa: pones tus {euros} euros, como cada semana.")],
    "frases_impago": [tr("Esta semana no te llega para tu parte de los gastos de {casa}: {euros} euros. {n} lo paga {p:él|ella} y no dice nada, pero se le nota."),
                      tr("{n}: «¿Otra vez no puedes poner tu parte? Son {euros} euros. Así no»."),],
    "frases_aviso_echar": [tr("{n} te mira muy seri{pa}: «Una más y te vas de mi casa. Lo digo en serio»."), tr("{n}: «Estoy hart{pa} de repetirte las cosas. La próxima, haces las maletas»."),],
    "frases_echa": [tr("{n} te espera con tus cajas en el recibidor: «Se acabó. Vete de mi casa. Ya hablaremos»."),
                    tr("{n} te devuelve tus cosas en dos bolsas: «Te lo avisé. Necesito mi casa de vuelta»."),],
    "frases_te_vas": [tr("Recoges tus cosas de {casa}. {n} te ayuda con las cajas, pero no dice gran cosa."),
                      tr("Le devuelves las llaves de {casa} a {n}. Te vas, con tus cajas y un nudo en la garganta.")],
    "frases_te_vas_ruptura": [tr("Lo vuestro se ha acabado, y {casa} es de {n}: eres tú quien se va. Recoges tus cosas en un par de cajas."),],
    "frases_vuelves": [tr("Vuelves a vivir en {casa}."), tr("Te vas a {casa}: vuelve a ser tu casa.")],
    "frases_sin_casa": [tr("No tienes casa propia en la que vivir: te toca un hotel o comprarte una casa.")],
    "frases_hijos_se_quedan": [tr("Vuestros hijos se quedan con {n}, en su casa: {hijos}. Los ves cuando quieras desde la ficha de {n}."),],
    "frases_hijos_vienen": [tr("Vuestros hijos se vienen con vosotros a {casa}.")],
    "frases_mueble": [tr("Le regalas {mueble} para {casa}. {n} no se lo esperaba y te da un beso."), tr("Llega {mueble} para {casa}. A {n} le encanta: «¿Para mi casa? Gracias»."),],
    "frases_visita": [tr("Es la casa de {n}."), tr("{casa}. Aquí vive {n}.")],
    "frases_no_esconder": [tr("En casa de {n} no te escondes de la policía: no quiere líos. Para eso tienes tus casas y tus escondites.")],
}, cero=("pide_prob", "aceptar_afinidad", "aceptar_animo", "rechazar_afinidad", "tiempo_afinidad", "olvido_afinidad", "facturas_semana",
         "pct_poco", "pct_mitad", "pago_afinidad", "impago_afinidad", "falta_afinidad", "echar_afinidad", "irte_afinidad", "irte_animo",
         "mueble_afinidad", "hijos_con_ella", "conviviendo_rebaja", "afinidad_variacion", "citas_minimas", "pide_dias_pareja", "perdon_dias",
         "normas_suaves", "normas_normales", "normas_estrictas", "madrugada_desde"))

# Las viviendas: «propia» (suya, pagada o con hipoteca) o de alquiler; «ofrece»: si tiene casa que ofrecerte (quien vive con
# sus padres o comparte piso, no); «gasto_semana»: el alquiler o la hipoteca de una semana, sin las facturas; «peso»: lo
# fácil que es que le toque a quien no lo dice en sus datos; «nombres» y «descs»: cómo se llama y cómo es, con {n} su
# nombre y {barrio} el barrio; «motivo_no»: lo que te dice si no tiene casa que ofrecer.
VIVIENDAS_SERIE = [
    {"id": "piso_alquiler", "nombre": tr("piso de alquiler"), "propia": False, "ofrece": True, "gasto_semana": 220, "peso": 34,
     "nombres": [tr("El piso de {n}")],
     "descs": [tr("Un piso de alquiler en {barrio}, pequeño y luminoso, con un balcón que da a la calle y el sofá más cómodo del mundo."),
               tr("Un tercero sin ascensor en {barrio}. Paredes finas, buena luz y una cocina en la que no caben dos."),]},
    {"id": "piso_propio", "nombre": tr("piso propio, con hipoteca"), "propia": True, "ofrece": True, "gasto_semana": 190, "peso": 20,
     "nombres": [tr("El piso de {n}")],
     "descs": [tr("Un piso en {barrio} que {n} está pagando a plazos. Lo tiene todo muy cuidado: cada mueble lo eligió con calma."),]},
    {"id": "casa_propia", "nombre": tr("casa propia, ya pagada"), "propia": True, "ofrece": True, "gasto_semana": 0, "peso": 10,
     "nombres": [tr("La casa de {n}")],
     "descs": [tr("Una casa pequeña en {barrio}, ya pagada, con un patio y una puerta que cruje. Es de {n} y se nota en cada rincón."),]},
    {"id": "casa_alquiler", "nombre": tr("casa de alquiler"), "propia": False, "ofrece": True, "gasto_semana": 260, "peso": 10,
     "nombres": [tr("La casa de {n}")],
     "descs": [tr("Una casa de alquiler en {barrio}, vieja y con encanto, con un huerto diminuto en la parte de atrás."),]},
    {"id": "padres", "nombre": tr("vive con sus padres"), "propia": False, "ofrece": False, "gasto_semana": 0, "peso": 12, "nombres": [], "descs": [],
     "motivo_no": [tr("{n} se ríe: «¿A mi casa? Si vivo con mis padres. ¿Dónde te meto, en el cuarto de la plancha?»"),
                   tr("{n}: «Me encantaría, pero vivo con mis padres. Ahora mismo, imposible».")]},
    {"id": "compartido", "nombre": tr("comparte piso"), "propia": False, "ofrece": False, "gasto_semana": 0, "peso": 14, "nombres": [], "descs": [],
     "motivo_no": [tr("{n}: «Comparto piso con tres personas y un gato. No cabe ni un alfiler más»."),
                   tr("{n}: «En mi piso compartido no podemos vivir los dos. Ya buscaremos algo»."),]},
]
VIVIENDAS = [dict(v) for v in VIVIENDAS_SERIE]

# Las normas de la casa: «grado» 1 las tiene cualquiera, 2 más bien con las normales y 3 con las estrictas; «caracteres»:
# los caracteres o estilos de quien más las pone; «frases_falta»: lo que dice si la incumples, con {n} y {pa}.
NORMAS_SERIE = [
    {"id": "armas", "nombre": tr("nada de armas a la vista"), "grado": 1, "caracteres": ["amable", "timido", "elegante", "clasico"],
     "frases_falta": [tr("{n} ve el arma que llevas en la mano y se queda blanc{pa}: «Te dije que en mi casa, armas no. Guárdala»."),
                      tr("{n}: «¿Otra vez con eso en la mano? En mi casa no. Fuera»."),]},
    {"id": "sustancias", "nombre": tr("nada de sustancias en casa"), "grado": 1, "caracteres": ["amable", "seco", "deportivo", "clasico"],
     "frases_falta": [tr("{n} huele lo que llevas encima: «Eso no entra en mi casa. Ni una vez más»."),
                      tr("{n}: «Te lo he dicho mil veces: en mi casa no quiero esas cosas»."),]},
    {"id": "policia", "nombre": tr("que la policía no venga a buscarte a casa"), "grado": 2, "caracteres": ["timido", "amable", "elegante"],
     "frases_falta": [tr("Se oyen sirenas en la calle y {n} sabe que son por ti: «¿Me traes a la policía a la puerta de casa?»"),
                      tr("{n} mira por la ventana: «Hay patrullas dando vueltas por aquí. Esto no lo quiero en mi casa»."),]},
    {"id": "visitas", "nombre": tr("nada de traer a nadie sin avisar"), "grado": 2, "caracteres": ["seco", "timido", "chulo"],
     "frases_falta": [tr("{n} te mira, mira a quien viene contigo y te vuelve a mirar: «¿Y esto? En mi casa, avisa antes»."),
                      tr("{n}: «No me gusta que me traigas gente a casa sin avisar. Es mi casa»."),]},
    {"id": "dormir", "nombre": tr("avisar si no vienes a dormir"), "grado": 2, "caracteres": ["hablador", "amable", "fiesta"],
     "frases_falta": [tr("{n} te escribe: «Llevas días sin aparecer por casa, ni a dormir. Un mensaje no cuesta nada»."),
                      tr("{n}: «¿Sigues viviendo aquí? Porque no lo parece»."),]},
    {"id": "madrugada", "nombre": tr("nada de llegar de madrugada"), "grado": 3, "caracteres": ["seco", "deportivo", "clasico"],
     "frases_falta": [tr("{n} se despierta con la puerta: «¿Tú sabes qué hora es? Mañana madrugo»."),
                      tr("Entras de puntillas, pero {n} está despiert{pa}: «Otra vez a estas horas. No»."),]},
]
NORMAS = [dict(x) for x in NORMAS_SERIE]
MODOS = ("ambos", "tu", "no")
GRADOS = ("normales", "suaves", "estrictas", "ninguna")
GASTOS = ("mitad", "poco", "nada")


def _lista(v):
    return [str(x) for x in v if str(x).strip()] if isinstance(v, list) else []


def _n(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return serie


def configurar(datos):
    """Los números y las frases (mudanza), las viviendas (viviendas_pareja) y las normas (normas_casa) de los datos."""
    AJ.configurar(datos)
    vs = []
    for d in datos.get("viviendas_pareja") or []:
        if isinstance(d, dict) and d.get("id") and d.get("nombre"):
            vs.append({"id": str(d["id"]), "nombre": str(d["nombre"]), "propia": bool(d.get("propia")), "ofrece": bool(d.get("ofrece", True)),
                       "gasto_semana": max(0, int(_n(d.get("gasto_semana"), 0))), "peso": max(0.0, _n(d.get("peso"), 10)),
                       "nombres": _lista(d.get("nombres")), "descs": _lista(d.get("descs")), "motivo_no": _lista(d.get("motivo_no"))})
    VIVIENDAS[:] = vs or [dict(v) for v in VIVIENDAS_SERIE]
    ns = []
    for d in datos.get("normas_casa") or []:
        if isinstance(d, dict) and d.get("id") and d.get("nombre"):
            ns.append({"id": str(d["id"]), "nombre": str(d["nombre"]), "grado": max(1, min(3, int(_n(d.get("grado"), 2)))),
                       "caracteres": _lista(d.get("caracteres")), "frases_falta": _lista(d.get("frases_falta"))})
    NORMAS[:] = ns or [dict(x) for x in NORMAS_SERIE]


def modo(p):
    v = p.cfg["mudanza_pareja"]
    return v if v in MODOS else MODOS[0]


def grado(p):
    v = p.cfg["mudanza_normas"]
    return v if v in GRADOS else GRADOS[0]


def gastos(p):
    v = p.cfg["mudanza_gastos"]
    return v if v in GASTOS else GASTOS[0]


def en_otra_epoca(p):
    """En una localidad de otra época (New Calder, 1929) juegas como tu bisabuelo o tu bisabuela: aquí no pasa nada de esto."""
    return bool(getattr(getattr(p, "mundo", None), "epoca", None))


def activo(p):
    """¿Se puede hablar de mudarte a su casa? La opción, sin conexión, con vida sentimental y fuera de otra época."""
    return (modo(p) != "no" and contenido.permite(p, "mudanza") and p.vida_sentimental() and not en_otra_epoca(p))


def es_suya(cid):
    """¿Es este identificador el de la casa de una pareja (y no una casa tuya)?"""
    return isinstance(cid, str) and cid.startswith(PREFIJO)


def es_hogar(p, l):
    """¿Es ese lugar tu hogar? Una casa tuya, o la casa de tu pareja si vives allí."""
    if l is None:
        return False
    j = p.j
    if l.tipo == "casa" and l.id in j.propiedades:
        return True
    return l.tipo == TIPO and bool(j.convive) and l.id == j.convive_casa


def huecos(texto, pers=None, **kw):
    """{n} su nombre, {pa} su terminación (a si es mujer), {p:él|ella} lo que cambia con su sexo y [o|a] lo tuyo."""
    from .familia import huecos as _huecos, _pa
    if pers is not None:
        kw.setdefault("n", pers.get("nombre", ""))
        kw.setdefault("pa", _pa(pers))
    return _huecos(texto, None, **kw)


def frase(clave, pers=None, **kw):
    return huecos(AJ.frase(clave), pers, **kw)


def _rng(que, pid):
    return random.Random(zlib.crc32(f"{que}:{pid}".encode("utf-8")))


def _perfil(pers):
    """Lo que dicen los datos de su casa: los suyos y, si viene de Brava Cita, los de su perfil."""
    d = dict(pers or {})
    if d.get("perfil"):
        from . import vida_protagonista as VP
        pf = next((x for x in VP.PERFILES if x.get("id") == d["perfil"]), None)
        if pf:
            for k in ("vivienda", "casa_nombre", "casa_desc", "casa_junto", "normas", "convivir"):
                if k in pf and k not in d:
                    d[k] = pf[k]
    return d


def vivienda_de(pers):
    """La vivienda de una persona: la de sus datos o, si no dice, una estable para esa persona."""
    d = _perfil(pers)
    v = next((x for x in VIVIENDAS if x["id"] == str(d.get("vivienda") or "")), None)
    if v is not None:
        return v
    pesos = [(x, x["peso"]) for x in VIVIENDAS if x["peso"] > 0] or [(x, 1) for x in VIVIENDAS]
    total = sum(w for _, w in pesos)
    r = _rng("vivienda", d.get("id", "")).random() * total
    for x, w in pesos:
        r -= w
        if r <= 0:
            return x
    return pesos[-1][0]


def normas_de(p, pers):
    """Las normas de su casa, según el grado de Opciones: primero las de sus datos y, si faltan, las de su carácter."""
    g = grado(p)
    if g == "ninguna":
        return []
    cuantas = AJ.entero("normas_" + g)
    d = _perfil(pers)
    propias = [x for x in (next((n for n in NORMAS if n["id"] == i), None) for i in _lista(d.get("normas"))) if x is not None]
    out = propias[:cuantas]
    if len(out) < cuantas:
        cara = {str(d.get("caracter") or ""), str(d.get("estilo") or "")}
        tope = {"suaves": 1, "normales": 2, "estrictas": 3}[g]
        resto = [n for n in NORMAS if n not in out and n["grado"] <= tope]
        rng = _rng("normas", d.get("id", ""))
        pesos = [(n, 3.0 if cara & set(n["caracteres"]) else 1.0) for n in resto]
        while pesos and len(out) < cuantas:
            total = sum(w for _, w in pesos)
            r = rng.random() * total
            for k, (n, w) in enumerate(pesos):
                r -= w
                if r <= 0:
                    out.append(n)
                    pesos.pop(k)
                    break
    return out


def normas_txt(p, pers):
    ns = normas_de(p, pers)
    if not ns:
        return ""
    nombres = [n["nombre"] for n in ns]
    return nombres[0] if len(nombres) == 1 else ", ".join(nombres[:-1]) + tr(" y ") + nombres[-1]


def _ancla(p, pers, mapas):
    """El lugar junto al que está su casa: el de sus datos (casa_junto) o, si no, una casa de su barrio de siempre, elegida
    siempre igual para esa persona, o su sitio de siempre. Nunca en el mar, en un recinto ni en una localidad de otra época."""
    d = _perfil(pers)
    todos = {}
    for m in mapas.values():
        if m.tipo in ("mar", "recinto") or getattr(m, "epoca", None):
            continue
        for l in m.lugares_todos.values():
            if not es_suya(l.id):
                todos[l.id] = l
    junto = todos.get(str(d.get("casa_junto") or ""))
    if junto is not None:
        return junto
    sitio = todos.get(str(d.get("lugar") or ""))
    if sitio is None:
        sitio = next((l for l in todos.values() if l.tipo == "casa"), None) or next(iter(todos.values()), None)
        if sitio is None:
            return None
    m = mapas[sitio.mapa]
    try:
        barrio = m.barrio(sitio.x, sitio.y)["id"]
        casas = sorted((l for l in m.lugares_todos.values() if l.tipo == "casa" and m.barrio(l.x, l.y)["id"] == barrio), key=lambda l: l.id)
    except (AttributeError, KeyError, IndexError, TypeError):
        casas = []
    if casas:
        return _rng("casa_junto", d.get("id", "")).choice(casas)
    return sitio


def _situar(lugar, ancla, m):
    """Pone la casa en la misma fachada que el lugar de al lado, en un hueco libre; si no hay, en otra fachada de la manzana."""
    otros = [o for o in m.lugares_todos.values() if o.id != lugar.id]

    def libre(dist):
        return all(math.hypot(o.x - lugar.x, o.y - lugar.y) >= dist for o in otros)
    a = ancla.d
    if "bloque" in a and "xy" not in a:
        lados = [a.get("lado", "S")] + [x for x in ("S", "N", "E", "O") if x != a.get("lado", "S")]
        for dist in (13.0, 8.0):
            for lado in lados:
                for pos in (62, 18, 76, 48, 30, 8, 36, 70, 24):
                    lugar._situar({"bloque": a["bloque"], "lado": lado, "pos": pos, "sonido": lugar.sonido}, m)
                    if libre(dist):
                        lugar.d.update(bloque=list(a["bloque"]), lado=lado, pos=pos)
                        return
    for dx, dy in ((10, 0), (-10, 0), (0, 10), (0, -10), (14, 6), (-14, -6)):
        x, y = m.punto_libre(ancla.x + dx, ancla.y + dy)
        lugar.x, lugar.y = x, y
        if libre(6.0):
            break
    lugar.d["xy"] = [lugar.x, lugar.y]


def _direccion(d, mapas):
    """Solo se guardan los datos de la puerta. Ni permisos, ni llaves, ni una copia de la persona."""
    if not isinstance(d, dict) or not isinstance(d.get("mapa"), str) or not isinstance(d.get("nombre"), str):
        return False
    m, xy = mapas.get(d["mapa"]), d.get("xy")
    return (m is not None and m.tipo not in ("mar", "recinto") and not getattr(m, "epoca", None)
            and isinstance(xy, list) and len(xy) == 2 and all(type(x) in (int, float) for x in xy)
            and 0 <= xy[0] <= m.ancho and 0 <= xy[1] <= m.alto)


def _puerta(p, pid, d, pareja):
    from .mundo import Lugar
    ficha = dict(id=PREFIJO + pid, tipo=TIPO if pareja else "casa", nombre=d["nombre"],
                 desc=d["desc"] if pareja and isinstance(d.get("desc"), str) else tr("Casa"),
                 sonido="lugar_casa", garaje=0, xy=list(d["xy"]))
    if pareja:
        ficha["de_pareja"] = pid
    l = Lugar(ficha, p.mapas[d["mapa"]])
    p.sis.herencias_hogares.ajustar_lugar(l)
    return l


def crear_lugar(p, pers, mapas):
    """El lugar de la casa de una persona, sin ponerlo en ningún mapa. None si no tiene casa que ofrecer o no hay dónde."""
    v = vivienda_de(pers)
    if not v["ofrece"]:
        return None
    ancla = _ancla(p, pers, mapas)
    if ancla is None:
        return None
    from .mundo import Lugar
    m = mapas[ancla.mapa]
    d = _perfil(pers)
    try:
        barrio = m.barrio(ancla.x, ancla.y).get("nombre", m.nombre)
    except (AttributeError, KeyError, IndexError, TypeError):
        barrio = m.nombre
    rng = _rng("casa", pers["id"])
    nombre_pila = str(pers.get("nombre", "")).split(" ")[0] or str(pers.get("nombre", ""))
    nombre = str(d.get("casa_nombre") or "") or (rng.choice(v["nombres"]) if v["nombres"] else tr("La casa de {n}"))
    desc = str(d.get("casa_desc") or "") or (rng.choice(v["descs"]) if v["descs"] else "")
    nombre = nombre.replace("{n}", nombre_pila).replace("{barrio}", barrio)
    desc = desc.replace("{n}", nombre_pila).replace("{barrio}", barrio)
    dl = {"id": PREFIJO + pers["id"], "nombre": nombre, "tipo": TIPO, "desc": f"{desc} " + tr("Es {v}: no es tuya.").format(v=v["nombre"]) if desc else tr("Es {v}: no es tuya.").format(v=v["nombre"]),
          "sonido": "lugar_casa", "garaje": 0, "de_pareja": pers["id"], "xy": [ancla.x, ancla.y]}
    l = Lugar(dl, m)
    dl.pop("xy", None)
    _situar(l, ancla, m)
    p.sis.herencias_hogares.ajustar_lugar(l)
    return l


def limpiar_mapas(mapas):
    """Quita de los mapas las casas de pareja de otra partida: los mapas se comparten entre partidas."""
    for m in mapas.values():
        for dic in (m.lugares, getattr(m, "lugares_todos", {})):
            for k in [k for k in dic if es_suya(k)]:
                dic.pop(k, None)


class Mudanza:
    """Mixin de Partida."""

    def mud(self):
        d = self.j.mudanza if isinstance(getattr(self.j, "mudanza", None), dict) else {}
        self.j.mudanza = d
        d.setdefault("conocidas", [])    # las personas cuya casa conoces: te la han ofrecido o has vivido allí
        d.setdefault("propuesta", None)  # te lo ha pedido y aún no has contestado: {"pid", "dia", "hasta", "tiempo"}
        d.setdefault("hablado", {})      # {persona: día en que se habló por última vez de mudarte a su casa}
        d.setdefault("faltas", 0)        # las normas que has incumplido, que se olvidan con los días
        d.setdefault("falta_dia", 0)
        return d

    def mud_activa(self):
        return activo(self) and self.convivencia_activa()

    def mud_vive_en_su_casa(self):
        j = self.j
        return bool(j.convive) and es_suya(j.convive_casa)

    def mud_casa_de(self, pid):
        """La vivienda ofrecida por la pareja actual. La puerta de una expareja ya no da derechos."""
        return self.lug(PREFIJO + str(pid)) if self.mud_conocida(pid) else None

    def mud_conocida(self, pid):
        j = self.j
        if j.convive == pid and j.convive_casa == PREFIJO + pid:
            return True
        return pid == j.pareja and pid in self.mud()["conocidas"]

    def mud_colocar(self):
        """Las direcciones persisten en esta partida. Los derechos se calculan con el vínculo y el título actuales."""
        mapas, j = self.mapas, self.j
        quiere, guardadas = {}, {}
        if not self.en_servidor:
            st = self.mud()
            if not isinstance(st.get("puertas"), dict):
                st["puertas"] = {}
            guardadas = {pid: d for pid, d in st["puertas"].items()
                         if isinstance(pid, str) and pid and _direccion(d, mapas)}
            pids = set()
            if es_suya(j.convive_casa) and j.convive:
                pids.add(j.convive_casa[len(PREFIJO):])
            if j.pareja and j.pareja in st["conocidas"]:
                pids.add(j.pareja)
            # Una partida antigua puede tener un título sin haber guardado aún sus coordenadas.
            pids.update(k[len(PREFIJO):] for k in j.propiedades if es_suya(k) and k[len(PREFIJO):] not in guardadas)
            for pid in pids:
                pers = self.persona_social(pid)
                if pers is not None and vivienda_de(pers)["ofrece"]:
                    quiere[pid] = pers
            self.sis.herencias_hogares.parejas_conservadas(quiere)
        puertas = set(quiere) | set(guardadas)
        ids = {PREFIJO + x for x in puertas}
        activas = {PREFIJO + x for x in quiere if self.mud_conocida(x) and PREFIJO + x not in j.propiedades}
        hay = {k for m in mapas.values() for k in m.lugares_todos if es_suya(k)}
        if (hay == ids and {k for m in mapas.values() for k in m.lugares if es_suya(k)} == ids
                and {k for k in self.lugares if es_suya(k)} == ids
                and {k for k in ids if self.lugares[k].tipo == TIPO} == activas):
            return
        limpiar_mapas(mapas)
        for k in [k for k in self.lugares if es_suya(k)]:
            self.lugares.pop(k, None)
        # Primero se reservan las fachadas conocidas. Las nuevas buscan otro hueco.
        for pid in sorted(puertas, key=lambda x: (x not in guardadas, x)):
            activa = PREFIJO + pid in activas
            if pid in guardadas:
                l = _puerta(self, pid, guardadas[pid], activa)
            else:
                l = crear_lugar(self, quiere[pid], mapas)
                if l is None:
                    continue
                d = dict(mapa=l.mapa, xy=[l.x, l.y], nombre=l.nombre, desc=l.desc)
                st["puertas"][pid] = d
                if not activa and l.tipo == TIPO:
                    l = _puerta(self, pid, d, False)
            m = mapas[l.mapa]
            m.lugares[l.id] = l
            m.lugares_todos[l.id] = l
            self.lugares[l.id] = l

    def mud_motivo_no(self, pers):
        """Por qué no puedes hablarle ahora de mudarte a su casa, o cadena vacía."""
        if not activo(self):
            if self.en_servidor:
                return tr("En un servidor en línea no te puedes mudar a casa de tu pareja.")
            if en_otra_epoca(self):
                return tr("Aquí, en otra época, eso no toca.")
            return tr("Mudarte a casa de tu pareja está desactivado. Se activa en Opciones, Vida.")
        if not self.convivencia_activa():
            return (tr("Vivir en pareja está desactivado. Se activa en Opciones, Contenido para adultos.") if self.modo_adulto()
                    else tr("Para vivir juntos, primero tenéis que estar prometidos."))
        if self.j.pareja != pers["id"]:
            return tr("{n} y tú no sois pareja.").format(n=pers["nombre"])
        return ""

    # ------------------------------------------------------------------ tú se lo pides
    def _mud_umbral(self, pers):
        rng = _rng("umbral_mudanza", f"{self.j.semilla}:{pers['id']}")
        u = AJ("afinidad_minima") + rng.uniform(-AJ("afinidad_variacion"), AJ("afinidad_variacion"))
        if self.j.convive == pers["id"]:
            u -= AJ("conviviendo_rebaja")                        # ya vivís juntos: cuesta menos dar el paso
        return u

    def mud_pedir(self, pers):
        """Le pides a tu pareja mudarte a su casa. Devuelve (se muda, frase)."""
        motivo = self.mud_motivo_no(pers)
        if motivo:
            return False, motivo
        j, pid = self.j, pers["id"]
        if self.mud_vive_en_su_casa() and j.convive == pid:
            return False, tr("Ya vives en casa de {n}.").format(n=pers["nombre"])
        v = vivienda_de(pers)
        if not v["ofrece"]:
            return False, huecos(random.choice(v["motivo_no"] or [tr("{n} no tiene casa en la que vivir los dos.")]), pers)
        st = self.mud()
        prop = st.get("propuesta")
        if prop and prop.get("pid") == pid:                       # te lo había pedido y no le habías contestado: es que sí
            return True, self.mud_responder(pers, "si")
        r = self.relacion(pid)
        falta = int(st["hablado"].get(pid, -99)) + AJ.entero("espera_dias") - self.dia
        if falta > 0:
            return False, tr("{n} ya te contestó hace poco. Dale tiempo: vuelve a preguntárselo dentro de {falta} {v}.").format(
                n=pers["nombre"], falta=falta, v=tr("día") if falta == 1 else tr("días"))
        st["hablado"][pid] = self.dia
        if pid not in st["conocidas"]:
            st["conocidas"].append(pid)                          # ya sabes dónde vive
        if r.get("afinidad", 0) < self._mud_umbral(pers) or r.get("citas", 0) < AJ("citas_minimas"):
            self.son("afinidad_baja", cat="interfaz", vol=0.5)
            return False, frase("frases_tu_pronto", pers)
        casa = self.mud_casa_de(pid)
        return True, frase("frases_tu_si", pers, casa=casa.nombre if casa else tr("su casa")) + " " + self.mud_mudarse(pers)

    # ------------------------------------------------------------------ te lo pide
    def mud_propuesta(self):
        """Lo que te ha pedido tu pareja y aún no has contestado: (persona, propuesta) o (None, None)."""
        prop = self.mud().get("propuesta")
        if not prop:
            return None, None
        pers = self.persona_social(prop.get("pid"))
        if pers is None or self.j.pareja != prop.get("pid"):
            self.mud()["propuesta"] = None
            return None, None
        return pers, prop

    def mud_propone(self, pers):
        """Tu pareja te pide que te mudes a su casa. Devuelve la frase dicha."""
        st, pid = self.mud(), pers["id"]
        st["propuesta"] = {"pid": pid, "dia": self.dia, "hasta": self.dia + AJ.entero("plazo_dias"), "tiempo": False}
        st["hablado"][pid] = self.dia
        if pid not in st["conocidas"]:
            st["conocidas"].append(pid)
        self.mud_colocar()
        casa = self.mud_casa_de(pid)
        nombre = casa.nombre if casa is not None else tr("su casa")
        dias = AJ.entero("plazo_dias")
        texto = frase("frases_propone_conviviendo" if self.j.convive == pid else "frases_propone", pers, casa=nombre)
        texto += " " + frase("frases_contestar", pers, dias=tr("{d} días").format(d=dias) if dias != 1 else tr("un día"))
        self.son("llaves_pareja", cat="interfaz")
        self.decir(texto)
        return texto

    def mud_responder(self, pers, como):
        """Contestas a su propuesta: «si», «tiempo» o «no». Devuelve la frase."""
        st, pid = self.mud(), pers["id"]
        prop = st.get("propuesta")
        if not prop or prop.get("pid") != pid:
            return tr("{n} no te ha pedido nada.").format(n=pers["nombre"])
        if como == "tiempo":
            if prop.get("tiempo"):
                return tr("Ya le pediste tiempo a {n}. Ahora toca contestar: sí o no.").format(n=pers["nombre"])
            prop["tiempo"] = True
            prop["hasta"] = max(int(prop.get("hasta", self.dia)), self.dia) + AJ.entero("tiempo_dias")
            r = self.relacion(pid)
            r["afinidad"] = max(0, r.get("afinidad", 0) - AJ.entero("tiempo_afinidad"))
            return frase("frases_tiempo", pers) + " " + tr("Tienes hasta el día {d}.").format(d=prop["hasta"])
        st["propuesta"] = None
        st["hablado"][pid] = self.dia
        if como == "no":
            r = self.relacion(pid)
            r["afinidad"] = max(0, r.get("afinidad", 0) - AJ.entero("rechazar_afinidad"))
            self.son("afinidad_baja", cat="interfaz", vol=0.5)
            return frase("frases_rechazas", pers)
        self.sumar_afinidad(pid, AJ.entero("aceptar_afinidad"))
        self.cambiar_animo(AJ("aceptar_animo"))
        return frase("frases_aceptas", pers) + " " + self.mud_mudarse(pers)

    # ------------------------------------------------------------------ mudarte, y vivir allí
    def mud_mudarse(self, pers):
        """Te mudas a su casa (si ya vivía contigo en una casa tuya, os vais los dos a la suya). Devuelve la frase."""
        j, st, pid = self.j, self.mud(), pers["id"]
        if pid not in st["conocidas"]:
            st["conocidas"].append(pid)
        self.mud_colocar()
        casa = self.mud_casa_de(pid)
        if casa is None:
            return tr("No encuentras la casa de {n}.").format(n=pers["nombre"])
        antes = j.convive_casa if j.convive == pid and not es_suya(j.convive_casa) else ""
        if not antes:
            antes = next((c.id for c in self.casas_para_vivir()), "")
        if j.convive != pid:
            j.convive, j.convive_desde = pid, self.dia
            j.convive_hoy = {"visto": self.dia}
            j.peticion_pareja = None
            j.stats["convivencias"] = j.stats.get("convivencias", 0) + 1
        j.convive_casa = casa.id
        j.convive_hoy["visto"] = self.dia
        pet = j.peticion_pareja
        if pet and pet.get("que") == "mueble":
            from . import sistemas
            pet["muebles"] = len(sistemas.muebles_de(j, casa))
        st.update(desde=self.dia, gasto_prox=self.dia + AJ.entero("gasto_dias"), faltas=0, falta_dia=self.dia, antes=antes, aviso=False, dormir_falta=None)
        self.relacion(pid)["ultimo"] = self.dia
        j.stats["mudanzas_pareja"] = j.stats.get("mudanzas_pareja", 0) + 1
        self.son("mudanza_cajas", cat="interfaz")
        self.cambiar_animo(4)
        partes = [frase("frases_mudanza", pers, casa=casa.nombre), frase("frases_llaves", pers, casa=self.nombre_lugar(casa)), frase("frases_recuerda", pers, casa=casa.nombre)]
        nt = normas_txt(self, pers)
        if nt:
            partes.append(frase("frases_normas", pers, normas=nt))
        if hasattr(self, "fam_hijos") and [h for h in self.fam_hijos(pid) if not self.fam_es_adulto(h)] and self.fam_activa():
            partes.append(frase("frases_hijos_vienen", pers, casa=casa.nombre))
        return " ".join(x for x in partes if x)

    def mud_te_vas(self, motivo="pedido", callar=False):
        """Dejas de vivir en su casa: te vas tú (lo decides, te echa o lo habéis dejado). Vuelves a una casa tuya, o a
        ninguna, y vuestros hijos se quedan en su casa. Devuelve la frase."""
        j, st = self.j, self.mud()
        pid = j.convive
        pers = self.persona_social(pid) if pid else None
        casa = self.lug(j.convive_casa)
        j.convive, j.convive_casa, j.peticion_pareja, j.convive_hoy = "", "", None, {}
        for k in ("desde", "gasto_prox", "aviso", "dormir_falta"):
            st.pop(k, None)
        st["faltas"] = 0
        if pers is None:
            self.mud_colocar()
            return ""
        nombre = casa.nombre if casa is not None else tr("su casa")
        r = self.relacion(pid)
        st["hablado"][pid] = self.dia
        if motivo == "pedido":
            r["afinidad"] = max(0, r.get("afinidad", 0) - AJ.entero("irte_afinidad"))
            self.cambiar_animo(-AJ("irte_animo"))
            partes = [frase("frases_te_vas", pers, casa=nombre)]
        elif motivo == "echado":
            r["afinidad"] = max(0, r.get("afinidad", 0) - AJ.entero("echar_afinidad"))
            self.cambiar_animo(-AJ("irte_animo"))
            partes = [frase("frases_echa", pers, casa=nombre)]
        else:
            partes = [frase("frases_te_vas_ruptura", pers, casa=nombre)]
        self.son("mudanza_irse", cat="interfaz")
        # vuestros hijos se quedan en su casa (familia.py: su custodia pasa a tu pareja; lo que decida un divorcio, manda luego)
        if hasattr(self, "fam_hijos") and self.fam_activa() and AJ.entero("hijos_con_ella"):
            hijos = [h for h in self.fam_hijos(pid) if not self.fam_es_adulto(h)]
            for h in hijos:
                h["custodia"] = "pareja"
            if hijos:
                partes.append(frase("frases_hijos_se_quedan", pers, hijos=", ".join(h.get("nombre") or tr("el bebé") for h in hijos)))
        vuelta = self.lug(st.get("antes") or "")
        if vuelta is None or vuelta.id not in j.propiedades or vuelta.tipo != "casa" or self.alquilada(vuelta.id):
            vuelta = next(iter(self.casas_para_vivir()), None)
        st.pop("antes", None)
        if vuelta is not None:
            partes.append(frase("frases_vuelves", pers, casa=self.nombre_lugar(vuelta)))
            if vuelta.mapa == self.mundo.id:
                try:
                    self.gps_a_lugar(vuelta, auto=True, callar=True)
                except Exception:
                    pass
        else:
            partes.append(frase("frases_sin_casa", pers))
        if j.pareja != pid and pid in st["conocidas"]:
            st["conocidas"].remove(pid)
        self.mud_colocar()
        texto = " ".join(x for x in partes if x)
        if not callar:
            self.decir(texto)
        return texto

    def mud_falta(self, norma, pers=None, hablar=True):
        """Has incumplido una norma de su casa: se enfada; repetido, te avisa y luego te pide que te vayas."""
        pers = pers or self.conviviente()
        if pers is None or not activo(self):
            return ""
        st = self.mud()
        st["faltas"] = int(st.get("faltas", 0)) + 1
        st["falta_dia"] = self.dia
        r = self.relacion(pers["id"])
        r["afinidad"] = max(0, r.get("afinidad", 0) - AJ.entero("falta_afinidad"))
        self.son("casa_pareja_enfado", cat="interfaz")
        self.j.stats["normas_incumplidas"] = self.j.stats.get("normas_incumplidas", 0) + 1
        texto = huecos(random.choice(norma.get("frases_falta") or [tr("{n} se enfada: has incumplido una norma de su casa.")]), pers)
        limite = AJ.entero("faltas_" + grado(self)) if grado(self) != "ninguna" else 999
        if st["faltas"] >= limite:
            self.decir(texto)
            return texto + " " + self.mud_te_vas("echado")
        if st["faltas"] >= limite - 1 and not st.get("aviso"):
            st["aviso"] = True
            texto += " " + frase("frases_aviso_echar", pers)
        if hablar:
            self.decir(texto)
        return texto

    def mud_al_entrar(self, l):
        """Al entrar en su casa, donde vives: las normas que se ven al llegar (armas, sustancias, policía, visitas, horas). Si tu
        pareja no está en casa, nadie las ve."""
        if not activo(self) or not self.mud_vive_en_su_casa() or l is None or l.id != self.j.convive_casa:
            return ""
        pers = self.conviviente()
        if pers is None:
            return ""
        j = self.j
        if not self.pareja_en_casa() and getattr(self, "_llegais_juntos", None) != j.convive:
            return ""
        h = int(self.reloj // 60) % 24
        hoy = self.mud().setdefault("vistas", {})                # cada norma, una bronca al día como mucho
        for n in normas_de(self, pers):
            k = n["id"]
            if hoy.get(k) == self.dia:
                continue
            if k == "armas":                                     # según lo que lleves: queja, aviso o falta (armas_en_casa.py)
                dicho = self.sis.armas_casa.norma(n, pers)
                if dicho:
                    hoy[k] = self.dia
                    return dicho
                continue
            mal = ((k == "sustancias" and any(c > 0 for s, c in j.sustancias.items() if s != "alcohol"))
                   or (k == "policia" and j.estrellas > 0)
                   or (k == "visitas" and bool(self.acompanante) and self.acompanante.get("pid") != pers["id"])
                   or (k == "madrugada" and AJ.entero("madrugada_desde") <= h < AJ.entero("madrugada_hasta")))
            if mal:
                hoy[k] = self.dia
                return self.mud_falta(n, pers, hablar=False)     # una sola bronca por vez; la dice el menú de la casa
        return ""

    def mud_irte(self):
        """Decides irte de su casa. Devuelve la frase."""
        if not self.mud_vive_en_su_casa():
            return tr("No vives en casa de tu pareja.")
        return self.mud_te_vas("pedido", callar=True)

    def mud_gastos_txt(self):
        """Lo que pagas cada semana y cuándo toca: para su ficha y el menú de la casa."""
        pers = self.conviviente()
        if pers is None or not self.mud_vive_en_su_casa():
            return ""
        parte = self.mud_parte_gastos(pers)
        if not parte:
            return tr("No pagas gastos de la casa.")
        return tr("Tu parte de los gastos: {e} euros cada {d} días; los próximos, el día {dia}.").format(
            e=parte, d=AJ.entero("gasto_dias"), dia=int(self.mud().get("gasto_prox", self.dia)))

    def mud_parte_gastos(self, pers):
        g = gastos(self)
        if g == "nada":
            return 0
        total = vivienda_de(pers)["gasto_semana"] + AJ("facturas_semana")
        return int(round(total * AJ("pct_poco" if g == "poco" else "pct_mitad") / 100.0))

    def mud_regalar_mueble(self, l, mueble):
        """Le regalas un mueble para su casa: se queda allí, y lo agradece. Devuelve la frase, o vacía si no lo pagas."""
        from . import sistemas
        j = self.j
        tengo = j.muebles.setdefault(l.id, [])
        if mueble[0] in tengo:
            return tr("Eso ya lo tiene puesto.")
        if not self.pagar(mueble[3]):
            return ""
        tengo.append(mueble[0])
        pers = self.conviviente()
        if pers is not None:
            self.sumar_afinidad(pers["id"], AJ.entero("mueble_afinidad"))
        self.son("regalo", cat="interfaz")
        if (j.peticion_pareja or {}).get("que") == "mueble":
            self.peticion_cumplida("mueble")
        sistemas.muebles_de(j, l)
        return frase("frases_mueble", pers, mueble=tr(mueble[2]).lower(), casa=l.nombre)

    # ------------------------------------------------------------------ cada día y cada poco
    def dia_mudanza(self):
        """Cada medianoche: su propuesta (y si se te pasa contestar), los gastos de la semana y las normas que se notan con los días."""
        st = self.mud()
        j = self.j
        for pid in [x for x in st["conocidas"] if x != j.pareja and not (j.convive == x and es_suya(j.convive_casa))]:
            st["conocidas"].remove(pid)                          # lo vuestro se acabó: la puerta queda sin llaves
        self.mud_colocar()
        if self.mud_vive_en_su_casa() and self.casa_comun() is None and not en_otra_epoca(self):
            self.mud_te_vas("sola")                              # su casa ya no está (un mod la ha quitado): te vas, y se dice
            return
        if not activo(self):
            return
        pers, prop = self.mud_propuesta()
        if prop and self.dia > int(prop.get("hasta", self.dia)):
            st["propuesta"] = None
            r = self.relacion(pers["id"])
            r["afinidad"] = max(0, r.get("afinidad", 0) - AJ.entero("olvido_afinidad"))
            self.decir(frase("frases_olvido", pers))
        if self.mud_vive_en_su_casa():
            self._mud_dia_casa()
        elif not prop and modo(self) == "ambos" and self.convivencia_activa():
            self._mud_quiza_propone()

    def _mud_quiza_propone(self):
        j = self.j
        if not j.pareja:
            return
        pers = self.persona_social(j.pareja)
        if pers is None or not vivienda_de(pers)["ofrece"]:
            return
        st, pid = self.mud(), pers["id"]
        r = self.relacion(pid)
        if int(st["hablado"].get(pid, -99)) + AJ.entero("espera_dias") > self.dia:
            return
        if r.get("pareja_dia") is not None and self.dia - int(r["pareja_dia"]) < AJ.entero("pide_dias_pareja"):
            return
        if r.get("afinidad", 0) < self._mud_umbral(pers) or r.get("citas", 0) < AJ("citas_minimas"):
            return
        prob = AJ("pide_prob")
        if self._disposicion(pers) is None:
            prob *= AJ("pide_nunca_factor")                      # quien no deja su casa por nadie prefiere que vengas tú
        if j.convive == pid:
            prob *= AJ("pide_conviviendo_factor")                # ya vivís juntos en tu casa: no corre tanta prisa
        if random.random() * 100 < prob:
            self.mud_propone(pers)

    def _mud_dia_casa(self):
        """Vives en su casa: los gastos de la semana, el olvido de las faltas y la norma de venir a dormir."""
        st, j = self.mud(), self.j
        pers = self.conviviente()
        if pers is None:
            return
        casa = self.casa_comun()
        nombre = casa.nombre if casa is not None else tr("su casa")
        if self.dia >= int(st.get("gasto_prox", self.dia + 1)):
            st["gasto_prox"] = self.dia + AJ.entero("gasto_dias")
            parte = self.mud_parte_gastos(pers)
            if parte > 0:
                if j.dinero + j.banco >= parte:
                    de_mano = min(j.dinero, parte)
                    j.dinero -= de_mano
                    j.banco -= parte - de_mano
                    if AJ.entero("pago_afinidad"):
                        self.sumar_afinidad(pers["id"], AJ.entero("pago_afinidad"))
                    self.son("gastos_casa", cat="interfaz")
                    self.decir(frase("frases_gastos", pers, casa=nombre, euros=parte))
                else:
                    r = self.relacion(pers["id"])
                    r["afinidad"] = max(0, r.get("afinidad", 0) - AJ.entero("impago_afinidad"))
                    self.son("afinidad_baja", cat="interfaz")
                    self.decir(frase("frases_impago", pers, casa=nombre, euros=parte))
        if st.get("faltas", 0) and self.dia - int(st.get("falta_dia", self.dia)) >= AJ.entero("perdon_dias"):
            st["faltas"] = max(0, int(st["faltas"]) - 1)         # con los días, se le pasa
            st["falta_dia"] = self.dia
            if st["faltas"] == 0:
                st["aviso"] = False
        norma = next((n for n in normas_de(self, pers) if n["id"] == "dormir"), None)
        visto = int(j.convive_hoy.get("visto", j.convive_desde) if isinstance(j.convive_hoy, dict) else self.dia)
        if norma is not None and self.dia - 1 - visto >= AJ.entero("dormir_dias") and st.get("dormir_falta") != visto:
            st["dormir_falta"] = visto                           # una bronca por cada racha sin aparecer
            self.mud_falta(norma, pers)

    def actualizar_mudanza(self, dt):
        """Cada poco: que en los mapas estén las casas que conoces, y solo esas."""
        self._t_mudanza = getattr(self, "_t_mudanza", 0.0) - dt
        if self._t_mudanza > 0:
            return
        self._t_mudanza = 2.0
        self.mud_colocar()


# ====================================================================== los menús
def menu_visita(p, l, menu_lugar):
    """La puerta de la casa de tu pareja cuando no vives allí: quién vive, contestar a su propuesta o proponérselo."""
    app = p.app
    pid = str(l.get("de_pareja") or "")
    pers = p.persona_social(pid)
    if pers is None:
        app.decir(f"{l.nombre}. {l.desc}", True)
        return
    ops = [Opcion(frase("frases_visita", pers, casa=l.nombre), ayuda=l.desc)]
    ops += opciones_ficha(p, pers, lambda: None, en_casa=True)
    ops.append(Opcion(tr("Descripción"), lambda: app.decir(l.desc, True), ayuda=tr("Dice cómo es este sitio.")))
    menu_lugar(p, l, ops)


def opciones_ficha(p, pers, refrescar, en_casa=False):
    """En la ficha de tu pareja (Vida social) y en su menú: contestar a su propuesta, pedirle mudarte a su casa o irte."""
    app, j = p.app, p.j
    pid = pers["id"]
    if j.pareja != pid or p.en_servidor or not p.vida_sentimental() or en_otra_epoca(p):
        return []
    ops = []
    _, prop = p.mud_propuesta()
    if prop and prop.get("pid") == pid:
        def contestar():
            def resp(como):
                def f():
                    app.cerrar(mc)
                    app.decir(p.mud_responder(pers, como), True)
                    refrescar()
                return f
            casa = p.mud_casa_de(pid)
            mc = Menu(app, tr("¿Te mudas a {casa}, con {n}?").format(casa=casa.nombre if casa else tr("su casa"), n=pers["nombre"]),
                      [Opcion(tr("Sí, me mudo"), resp("si"), ayuda=tr("Te vas a vivir a su casa. Os acerca mucho. No es tuya: pagas tu parte de los gastos cada semana y hay sus normas de la casa.")),
                       Opcion(tr("Pedirle unos días para pensarlo"), resp("tiempo"), ayuda=tr("Te espera unos días más, una sola vez. Le sienta un poco mal, muy poco.")),
                       Opcion(tr("No, por ahora no"), resp("no"), ayuda=tr("Le duele un poco, y la relación baja algo. Más adelante se puede volver a hablar.")),
                       Opcion(tr("Volver"), lambda: app.cerrar(mc))])
            app.abrir(mc)
        ops.append(Opcion(tr("{n} te ha pedido que te mudes a su casa: contestar. Tienes hasta el día {d}").format(n=pers["nombre"], d=prop["hasta"]), contestar,
                          ayuda=tr("Puedes decir que sí, pedirle unos días para pensarlo o decir que no.")))
        return ops
    if j.convive == pid and p.mud_vive_en_su_casa():
        casa = p.casa_comun()
        from . import convivencia
        ops.append(Opcion(lambda: tr("Vives en su casa, {casa}. {g}").format(casa=p.nombre_lugar(casa) if casa else tr("su casa"), g=p.mud_gastos_txt())
                          + (" " + tr("Sus normas: {x}.").format(x=normas_txt(p, pers)) if normas_txt(p, pers) else "")
                          + (" " + p.peticion_txt() if p.peticion_txt() else "") + tr(" Intro para iros los dos a una casa tuya"),
                          lambda: convivencia.menu_mudanza(p, pers, al_terminar=refrescar),
                          ayuda=tr("Su casa no es tuya: no se vende ni se alquila, no tienes armario ni garaje y los muebles los pone tu pareja, aunque le puedes regalar alguno. "
                                   "Cada semana pagas tu parte de los gastos. Si incumples sus normas, se enfada; si se repite, te pide que te vayas. "
                                   "Intro aquí elige una de tus casas para iros a vivir allí los dos.")))

        def irte():
            def si():
                app.cerrar(mm)
                while len(app.pila) > 1 and app.pila[-1] is not p and isinstance(app.pila[-1], Menu):
                    app.pila.pop()
                app.decir(p.mud_irte(), True)
            mm = Menu(app, tr("¿Te vas de casa de {n}? Seguís siendo pareja, pero le va a doler").format(n=pers["nombre"]),
                      [Opcion(tr("No, me quedo"), lambda: app.cerrar(mm)),
                       Opcion(tr("Sí, irme de su casa"), si, ayuda=tr("Vuelves a una casa tuya, si tienes, o a ninguna. Vuestros hijos se quedan en su casa. La relación se enfría."))])
            app.abrir(mm)
        ops.append(Opcion(tr("Irte de su casa"), irte, ayuda=tr("Dejas de vivir en su casa y vuelves a una tuya, o a ninguna. No rompe la relación, pero la enfría. Vuestros hijos se quedan con tu pareja.")))
        return ops
    if not activo(p) or not p.convivencia_activa():
        return ops
    v = vivienda_de(pers)
    if not v["ofrece"]:
        ops.append(Opcion(tr("{n}: {v}").format(n=pers["nombre"], v=v["nombre"]),
                          ayuda=tr("No tiene casa que ofrecerte: para vivir juntos, tendrá que ser en una tuya.")))
        return ops

    def pedir():
        _ok, texto = p.mud_pedir(pers)
        app.decir(texto, True)
        refrescar()
    ops.append(Opcion(tr("Mudarme a tu casa") if not en_casa else tr("Pedirle mudarte aquí, a su casa"), pedir,
                      ayuda=tr("Le pides irte a vivir a su casa. Dice que sí si os va muy bien y habéis tenido bastantes citas; si no, espera unos días para volver a pedírselo. "
                               "Si ya vive contigo en una casa tuya, os vais los dos a la suya. Su casa no es tuya: pagas tu parte de los gastos y hay sus normas.")))
    return ops


def menu_regalar_mueble(p, l):
    """Regalarle a tu pareja un mueble para su casa: no la amueblas a tu gusto, pero lo agradece."""
    from . import sistemas
    app, j = p.app, p.j

    def regalar(mu):
        def f():
            texto = p.mud_regalar_mueble(l, mu)
            if texto:
                app.decir(texto, True)
            m.refrescar(False)
        return f

    def ops():
        tiene = sistemas.muebles_de(j, l)
        lista = []
        for mu in sistemas.MUEBLES:
            if mu[1] == "garaje":
                continue
            if mu[0] in tiene:
                lista.append(Opcion(tr("{v}: ya lo tiene").format(v=tr(mu[2])), ayuda=tr("Ya está en su casa.")))
            else:
                lista.append(Opcion(tr("{v}: {e} euros").format(v=tr(mu[2]), e=mu[3]), regalar(mu), ayuda=tr(mu[5])))
        lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
        return lista
    m = Menu(app, lambda: tr("Regalarle un mueble para {casa}. Tienes {d} euros").format(casa=l.nombre, d=j.dinero), ops,
             intro=tr("Su casa la amuebla tu pareja: lo que le regales se queda allí, y lo agradece"))
    app.abrir(m)


def opciones_casa(p, l):
    """Lo que añade su casa, donde vives, a su menú: los gastos, las normas, regalarle un mueble e irte."""
    if l.tipo != TIPO or not es_hogar(p, l):
        return []
    app = p.app
    pers = p.conviviente()
    if pers is None:
        return []
    ops = [Opcion(tr("Regalarle un mueble para su casa"), lambda: menu_regalar_mueble(p, l),
                  ayuda=tr("La casa es de tu pareja: no la amueblas a tu gusto, pero le puedes regalar un mueble. Se queda en su casa y os acerca.")),
           Opcion(tr("Tus cosas: en su casa no tienes armario tuyo"),
                  ayuda=tr("Lo que guardas en el armario de tus casas sigue allí. En su casa solo llevas lo de la mochila; para guardar armas, mercancía o dinero, ve a una casa tuya.")),
           Opcion(lambda: frase("frases_no_esconder", pers),
                  ayuda=tr("Vivir en su casa te aleja de tus escondites: aquí no te escondes de la policía. Si te buscan, ve a una casa tuya o a un escondite.")),
           ]
    ops += opciones_ficha(p, pers, lambda: None)
    return ops
