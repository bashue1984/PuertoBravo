"""La Nochevieja en la plaza (1.8.4, foro): «que cuando sea Nochevieja y se junten en el ayuntamiento tenga una historia,
como cuando vas al cine o al estadio, y que lo puedas ver con tus seres queridos, conocidos, etc.».

La noche de la fiesta (fiestas.py, la de id «nochevieja», o las que digan los datos), en su sitio (la plaza del
Ayuntamiento), Intro en la puerta ofrece «Vivir la Nochevieja en la plaza»: eliges con quién (tu pareja, quien va
contigo, tus hijos, tus amistades y tus conocidos) y la noche se vive por partes y con sonido, como una función de
teatro o un partido: la llegada, el ambiente, la gente, las actuaciones, la cuenta atrás segundo a segundo, las
campanadas con la costumbre del puerto (la cinta de los doce nudos), el deseo, los abrazos, el brindis y los fuegos.
Quien va contigo comenta y reacciona, y al acabar se os nota: la afinidad, la amistad o el cariño suben. Intro adelanta,
N repite, Tabulador dice el momento y Escape sale.

Desde el móvil, en El tiempo, las estaciones y las fiestas, se invita a los tuyos los días antes: quien dice que sí te
espera en la plaza esa noche, y si no apareces, te lo echa en cara al día siguiente.

Hay varios guiones (guiones_nochevieja), y cada noche sale uno de los que valen con el tiempo que hace; cada momento
elige una frase al azar de las suyas. Opciones, El tiempo, las noticias y las fiestas, «La Nochevieja en la plaza»:
completa (de serie), corta (sin actuaciones ni gente: la cuenta atrás, las campanadas, los abrazos y los fuegos) o no
(como antes: solo el ambiente y la frase de medianoche). Todo el contenido está en data/datos/mundo_cuenta.json
(secciones nochevieja y guiones_nochevieja) y en el editor de mods. En un servidor en línea no hay fiestas del
calendario, y tampoco esto.
"""
from .i18n import tr
import random

from .ajustes import Ajustes

AJ = Ajustes("nochevieja", {
    "afinidad": 8, "amistad": 8, "carino": 6, "abrazo_extra": 3, "animo": 10, "viene_pct": 75, "conocido_pct": 45, "hijo_adulto_pct": 70,
    "planton": 4, "invitar_dias": 7, "amigos_max": 6, "conocidos_max": 6, "encuentro_pct": 50, "encuentro_amistad": 3, "minutos_despues": 40,
    "nudos_fallo_pct": 25, "seg_corto": 4, "seg_medio": 7, "seg_largo": 10, "cuenta_desde": 10,
}, {
    "fiestas": ["nochevieja"],
    "frases_opcion": [tr("Vivir la Nochevieja en la plaza")],
    "frases_llegada_sol": [tr("Llegas sol[o|a] a la plaza, pero esta noche nadie está solo del todo: la gente te hace sitio sin preguntar.")],
    "frases_llegada_comp": [tr("Llegas a la plaza con {lista}. Os abrís paso entre la gente hasta un hueco desde el que se ve bien el reloj.")],
    "frases_te_esperan": [tr("{lista} te esperan junto a la fuente, dando saltitos por el frío: «¡Por fin! Creíamos que no venías»."),
                          tr("Entre el gentío oyes tu nombre: son {lista}, que te han guardado sitio bajo el reloj.")],
    "frases_te_espera": [tr("{n} te espera junto a la fuente, dando saltitos por el frío: «¡Por fin! Creía que no venías»."),
                         tr("Entre el gentío oyes tu nombre: es {n}, que te ha guardado sitio bajo el reloj.")],
    "frases_comp_pareja": [tr("{n} se te acerca y te dice al oído: «Me gusta empezar el año así, contigo»."),
                           tr("{n} te coge la mano dentro del bolsillo de tu abrigo y no la suelta.")],
    "frases_comp_hijo": [tr("{n} no para de preguntar cuánto falta, y si los fuegos se oyen desde casa."),
                         tr("{n} se sube a un banco para ver mejor y te pide que no le sueltes la mano.")],
    "frases_comp_amigo": [tr("{n} te da un codazo cómplice: «¿Te acuerdas de lo que nos prometimos el año pasado? Pues este va en serio»."),
                          tr("{n} se ríe de los disfraces de la gente y te va contando quién es quién en la plaza.")],
    "frases_comp_conocido": [tr("{n} te cuenta que es la primera Nochevieja que pasa en la plaza, y que no se la pierde más."),
                             tr("{n} saluda a medio Puerto Bravo: parece que conoce a todo el mundo.")],
    "frases_comp_acompanante": [tr("{n} no se separa de tu lado: «Qué gentío. Menos mal que hemos venido juntos»."),
                                tr("{n} te señala el reloj del Ayuntamiento: «Mira, ya han encendido las luces»."),],
    "frases_encuentro": [tr("Entre la gente te encuentras con {n}, que te reconoce y te da un abrazo por adelantado: «¡Feliz año, aunque todavía no toque!».")],
    "frases_baile_comp": [tr("Bailas con {n} entre la gente, a trompicones y riéndoos de vuestros propios pasos.")],
    "frases_baile_gente": [tr("Te unes al corro de la gente que baila: alguien te coge de la mano y ya no hay quien te saque.")],
    "frases_escuchar": [tr("Te quedas escuchando, con el frío en la cara y la música en el pecho.")],
    "frases_aviso_cuenta": [tr("La megafonía pide silencio: faltan diez segundos. Toda la plaza mira el reloj y empieza a contar.")],
    "frases_numeros": [tr("Diez"), tr("Nueve"), tr("Ocho"), tr("Siete"), tr("Seis"), tr("Cinco"), tr("Cuatro"), tr("Tres"), tr("Dos"), tr("Uno")],
    "frases_cuartos": [tr("Suenan los cuartos. Cada cual saca su cinta de los doce nudos, la costumbre del puerto. ¿Cómo recibes las campanadas?")],
    "frases_nudos": [tr("Con cada campanada, un nudo en la cinta y un deseo. Llegas a la duodécima con los dedos helados y los doce nudos bien prietos.")],
    "frases_nudos_fallo": [tr("Vas bien hasta la novena, pero la cinta se te escurre y los tres últimos nudos te salen a la vez, de cualquier manera. Quien te ve se ríe contigo: dicen que trae suerte igual.")],
    "frases_mano": [tr("Te coges de la mano de quien tienes al lado y contáis las campanadas en voz alta, una a una, con toda la plaza.")],
    "frases_silencio": [tr("Cierras los ojos y escuchas las doce campanadas en silencio, una detrás de otra, mientras la plaza entera contiene el aliento.")],
    "frases_campanadas": [tr("¡Y la duodécima! La plaza estalla en un solo grito: ¡feliz año!")],
    "frases_deseo_pide": [tr("Antes de que se apague el eco, pides tu deseo. ¿Qué pides?")],
    "frases_deseo_salud": [tr("Pides salud para ti y para los tuyos. Es lo primero, dicen los mayores, y esta noche les das la razón.")],
    "frases_deseo_amor": [tr("Pides que el cariño que tienes cerca no se vaya nunca.")],
    "frases_deseo_suerte": [tr("Pides suerte, de la buena, de la que no se compra.")],
    "frases_deseo_paz": [tr("Pides un año tranquilo, sin sustos ni sirenas.")],
    "frases_feliz": [tr("A tu alrededor todo son abrazos, besos y gente que no se conoce de nada felicitándose el año. ¿Qué haces?")],
    "frases_abrazo_uno": [tr("Abrazas a {n} muy fuerte, tanto rato que la gente pasa a vuestro alrededor como el agua alrededor de una roca.")],
    "frases_beso": [tr("Besas a {n} bajo el reloj del Ayuntamiento, mientras a vuestro alrededor la plaza grita feliz año.")],
    "frases_abrazo_todos": [tr("Abrazas a todos los tuyos a la vez, en una piña de brazos, risas y abrigos.")],
    "frases_desconocidos": [tr("Abrazas a quien tienes más cerca, que resulta ser una señora mayor que te da dos besos y te desea un año de los buenos.")],
    "frases_brindis_pide": [tr("Alguien reparte vasitos de espumoso de Villaseca. ¿Por qué brindas?")],
    "frases_brindis_ausentes": [tr("Brindas por los que no están, y por un momento la plaza se queda un poco más callada a tu alrededor.")],
    "frases_brindis_nosotros": [tr("Brindas por los que sí están, mirando a cada uno a los ojos.")],
    "frases_brindis_ano": [tr("Brindas por el año que empieza, que sea mejor que el que se va, que ya es decir.")],
    "frases_fuegos_comp": [tr("{n} se queda con la boca abierta mirando al cielo."), tr("{n} se ríe con cada estallido como si fuera el primero.")],
    "frases_final": [tr("La plaza se va vaciando poco a poco entre cánticos y confeti pisado. Son las {hora} del primer día del año.")],
    "frases_final_comp": [tr("Os despedís en la esquina de la plaza, tú y {lista}, con un último abrazo y la promesa de repetir el año que viene.")],
    "frases_salir": [tr("Te vas antes de las campanadas. Desde lejos se oye la plaza entera contando.")],
    "frases_invitar_viene": [tr("{n} contesta enseguida: «¡Claro que sí! Nos vemos en la plaza para las campanadas»."),
                             tr("{n} te manda un mensaje lleno de signos de exclamación: allí estará.")],
    "frases_invitar_no": [tr("{n} te contesta que lo siente mucho, pero esa noche la pasa con su familia."),
                          tr("{n} te da las gracias, pero ya tiene planes para esa noche.")],
    "frases_invitar_hijo": [tr("{n} da saltos de alegría: ¡las campanadas en la plaza!")],
    "frases_invitar_quitar": [tr("Le dices a {n} que al final lo dejáis para otro año.")],
    "frases_planton": [tr("{n} te escribe: «Te estuvimos esperando en la plaza hasta después de las campanadas. Feliz año, de todas formas»."),
                       tr("{n} te manda un mensaje seco: «Las campanadas, sin ti. Tú sabrás»." )],
}, cero=("afinidad", "amistad", "carino", "abrazo_extra", "animo", "viene_pct", "conocido_pct", "hijo_adulto_pct", "planton", "encuentro_pct",
         "encuentro_amistad", "minutos_despues", "nudos_fallo_pct", "amigos_max", "conocidos_max"))

# Cada guion: {"id", "nombre", "tiempo" (vacío, siempre; «seco», sin lluvia; «lluvia», solo con lluvia), las listas de cada
# momento (llegada, ambiente, gente, actuaciones, cuenta_atras, fuegos, despedida) y "sonido_actuacion" (el de las actuaciones)}
GUIONES_SERIE = [
    {"id": "orquesta", "nombre": tr("La orquesta en el balcón"), "tiempo": "", "sonido_actuacion": "fiesta_verbena",
     "llegada": [tr("La plaza del Ayuntamiento está a rebosar. Del balcón principal cuelgan guirnaldas de luces azules y, debajo, la orquesta afina.")],
     "ambiente": [tr("Huele a castañas asadas y a churros. Los niños corren entre las piernas de los mayores con matasuegras y gorros de papel.")],
     "gente": [tr("Un grupo de pescadores canta a coro una canción del puerto, desafinando con mucho orgullo.")],
     "actuaciones": [tr("La orquesta arranca con el vals de los pescadores y la plaza entera se pone a bailar, con abrigo y bufanda."),
                     tr("La cantante de la orquesta pide que se enciendan los móviles, y la plaza se llena de lucecitas.")],
     "cuenta_atras": [tr("El alcalde sale al balcón, da las gracias a todo el mundo en un discurso cortísimo y la gente le aplaude, sobre todo por lo corto.")],
     "fuegos": [tr("Desde la azotea del Ayuntamiento suben los fuegos: palmeras doradas, cascadas de plata y un trueno final que hace vibrar los cristales.")],
     "despedida": [tr("La orquesta toca la última, la de siempre, y la gente la canta de memoria.")]},
    {"id": "puerto", "nombre": tr("Las sirenas del puerto"), "tiempo": "seco", "sonido_actuacion": "fiesta_carnaval",
     "llegada": [tr("Esta noche la plaza mira al mar: han colgado farolillos desde el Ayuntamiento hasta el paseo, y se oye el puerto a lo lejos.")],
     "ambiente": [tr("La brisa trae olor a sal. Alguien ha montado una barra improvisada con caldo caliente para quien tenga frío.")],
     "gente": [tr("Una pareja de mayores baila agarrada en mitad de la plaza: llevan cincuenta nocheviejas haciéndolo, dice alguien.")],
     "actuaciones": [tr("La banda municipal desfila desde el puerto tocando una marcha alegre, y los niños la siguen marcando el paso."),
                     tr("Un coro de marineros canta una canción de las de faenar, y la plaza se queda en silencio para escucharla.")],
     "cuenta_atras": [tr("En el puerto, todos los barcos encienden sus luces a la vez. La gente aplaude al mar.")],
     "fuegos": [tr("Con la última campanada suenan todas las sirenas del puerto a la vez, y sobre la bahía se abren los fuegos, reflejados en el agua.")],
     "despedida": [tr("Las sirenas se van callando una a una, como si se despidieran.")]},
    {"id": "lluvia", "nombre": tr("Campanadas bajo la lluvia"), "tiempo": "lluvia", "sonido_actuacion": "concierto_pop",
     "llegada": [tr("Llueve sobre la plaza, pero nadie se va: hay paraguas de todos los colores, tan juntos que casi hacen un techo.")],
     "ambiente": [tr("El agua repiquetea en los paraguas y en los toldos de los puestos. Alguien grita que la lluvia en Nochevieja trae dinero, y todos se ríen.")],
     "gente": [tr("Un desconocido te ofrece un hueco bajo su paraguas, y acabáis hablando como si os conocierais de siempre.")],
     "actuaciones": [tr("Bajo una carpa, un grupo de chavales toca versiones de canciones del verano, y la gente baila chapoteando en los charcos.")],
     "cuenta_atras": [tr("La lluvia afloja justo a tiempo, como si también quisiera oír las campanadas.")],
     "fuegos": [tr("Los fuegos se abren entre las nubes bajas y las iluminan desde dentro, de rojo y de oro.")],
     "despedida": [tr("Volvéis a casa empapados y felices, saltando los charcos.")]},
    {"id": "coro", "nombre": tr("El coro de los barrios"), "tiempo": "seco", "sonido_actuacion": "afinar_orquesta",
     "llegada": [tr("La noche está clara y fría. Sobre el Ayuntamiento se ven las estrellas, y la plaza huele a leña de las estufas de los bares.")],
     "ambiente": [tr("Los bares de la plaza sacan bandejas de dulces a la calle. Hay quien ya lleva puesto el gorro del año que viene.")],
     "gente": [tr("Una niña reparte farolillos de papel a quien no tiene, muy seria, como si fuera su trabajo.")],
     "actuaciones": [tr("El coro de los barrios sube a la escalinata: voces de todas las edades, de la lonja, de la colina y del centro, cantando juntas."),
                     tr("Un violinista callejero se arranca con una melodía tan alegre que hasta los de la policía local llevan el ritmo con el pie.")],
     "cuenta_atras": [tr("Se apagan las farolas de la plaza y solo queda encendido el reloj del Ayuntamiento, enorme y blanco.")],
     "fuegos": [tr("Suben los fuegos desde el parque, uno detrás de otro: estrellas verdes, lluvia dorada y una gran rueda de colores que arranca un «¡oooh!» de toda la plaza.")],
     "despedida": [tr("El coro canta una última canción, muy bajito, y la plaza entera la tararea.")]},
]
GUIONES = [dict(g) for g in GUIONES_SERIE]
MOMENTOS = ("llegada", "ambiente", "gente", "actuaciones", "cuenta_atras", "fuegos", "despedida")


def _guion(g):
    d = {"id": str(g["id"]), "nombre": str(g.get("nombre") or g["id"]), "tiempo": str(g.get("tiempo") or ""),
         "sonido_actuacion": str(g.get("sonido_actuacion") or "fiesta_verbena")}
    for k in MOMENTOS:
        v = g.get(k)
        d[k] = [str(x) for x in v if str(x).strip()] if isinstance(v, list) else []
    return d


def configurar(datos):
    """Los números, las frases y los guiones de los datos (mundo_cuenta.json); lo que falte vale lo de serie."""
    AJ.configurar(datos)
    lista = [g for g in (datos.get("guiones_nochevieja") or []) if isinstance(g, dict) and g.get("id")]
    GUIONES[:] = [_guion(g) for g in (lista or GUIONES_SERIE)]


# ====================================================================== cuándo y dónde
def activo(p):
    return p.cfg["nochevieja_plaza"] != "no" and p.fi_activo()


def _fiestas():
    from .fiestas import FIESTAS
    ids = set(AJ.lista("fiestas"))
    return [f for f in FIESTAS if f["id"] in ids]


def _st(p):
    d = p.mcj().get("nochevieja")
    if not isinstance(d, dict):
        d = p.mcj()["nochevieja"] = {}
    d.setdefault("dia", None)          # el día de la Nochevieja a la que has invitado
    d.setdefault("invitados", [])      # [{"tipo", "nombre", "pid" o "hid"}]: quienes dijeron que sí
    d.setdefault("no", [])             # las claves de quienes dijeron que no
    d.setdefault("vivida", None)       # el día de la última que viviste en la plaza
    return d


def fiesta_hoy(p, l=None):
    """La Nochevieja de esta noche (antes de medianoche, durante sus horas), en ese sitio si se dice. None si no toca."""
    if not activo(p):
        return None
    ahora = p.fi_ahora()
    for f in _fiestas():
        if f in ahora and p.fi_es_dia(f, p.dia) and p.reloj / 60.0 >= f["hora_desde"]:
            lf = p.fi_lugar(f)
            if l is None or (lf is not None and lf.id == l.id):
                return f
    return None


def hoy_aqui(p, l):
    """¿Se puede vivir ahora la Nochevieja en este sitio? Una vez por noche."""
    return l is not None and fiesta_hoy(p, l) is not None and _st(p)["vivida"] != p.dia and not getattr(p, "en_servidor", False)


def proxima(p):
    """(día, fiesta) de la próxima Nochevieja a la que se puede invitar: la de hoy hasta medianoche, o la de los próximos días."""
    if not activo(p):
        return None
    for f in _fiestas():
        k = p.fi_proximo(f, AJ.entero("invitar_dias"))
        if k is not None and _st(p)["vivida"] != k:
            return k, f
    return None


# ====================================================================== con quién
def _clave(c):
    return f"{c['tipo']}:{c.get('pid') or c.get('hid') or c['nombre']}"


def candidatos(p):
    """Tu pareja, quien va contigo, tus hijos, tus amistades y tus conocidos: [{"tipo", "nombre", "pid"/"hid"}]."""
    out = []
    j = p.j
    pid = getattr(j, "pareja", "")
    pers = p.persona_social(pid) if pid else None
    if pers is not None:
        out.append({"tipo": "pareja", "nombre": pers["nombre"], "pid": pid})
    a = p.acompanante
    if a and a.get("nombre") and (pers is None or a.get("pid") != pid):
        out.append({"tipo": "acompanante", "nombre": a["nombre"], "pid": a.get("pid")})
    if hasattr(p, "fam_hijos") and p.fam_activa():
        for h in p.fam_hijos():
            if h.get("nombre") and (p.fam_es_adulto(h) or p.fam_contigo(h)):
                out.append({"tipo": "hijo", "nombre": h["nombre"], "hid": h.get("id"), "adulto": bool(p.fam_es_adulto(h))})
    from . import ocio
    amigos = ocio.amigos(p)
    for c in amigos[:AJ.entero("amigos_max")]:
        out.append({"tipo": "amigo", "nombre": c["nombre"]})
    resto = sorted((c for c in j.conocidos if isinstance(c, dict) and c.get("nombre") and c not in amigos), key=lambda c: -int(c.get("amistad", 0) or 0))
    for c in resto[:AJ.entero("conocidos_max")]:
        out.append({"tipo": "conocido", "nombre": c["nombre"]})
    vistos, unicos = set(), []
    for c in out:
        if _clave(c) not in vistos:
            vistos.add(_clave(c))
            unicos.append(c)
    return unicos


def _ficha(p, nombre):
    return next((c for c in p.j.conocidos if isinstance(c, dict) and c.get("nombre") == nombre), None)


def _hijo(p, hid):
    return next((h for h in p.fam_hijos() if h.get("id") == hid), None) if hasattr(p, "fam_hijos") else None


def tipo_txt(c):
    return {"pareja": tr("tu pareja"), "acompanante": tr("va contigo"), "hijo": tr("de tu familia"), "amigo": tr("amistad"),
            "conocido": tr("conocido")}.get(c["tipo"], "")


def lista_txt(nombres):
    nombres = [n for n in nombres if n]
    if not nombres:
        return ""
    if len(nombres) == 1:
        return nombres[0]
    return tr("{a} y {b}").format(a=", ".join(nombres[:-1]), b=nombres[-1])


def invitar(p, c, dia, al_momento=False):
    """Le invitas (por el móvil, o en la plaza si ya es la noche). Devuelve (viene, texto). Quien va contigo viene siempre,
    y tus hijos pequeños también; tu pareja, si no está dolida por un plantón; los demás, según les pille."""
    from . import encuentros
    st = _st(p)
    if st["dia"] != dia:
        st.update(dia=dia, invitados=[], no=[])
    k = _clave(c)
    if any(_clave(x) == k for x in st["invitados"]):
        return True, tr("{n} ya viene.").format(n=c["nombre"])
    if k in st["no"]:
        return False, AJ.frase("frases_invitar_no", n=c["nombre"])
    viene = True
    if c["tipo"] == "pareja":
        if encuentros.dias_de_planton(p, p.relacion(c["pid"])):
            viene = False
    elif c["tipo"] == "hijo":
        viene = not c.get("adulto") or random.random() * 100 < AJ("hijo_adulto_pct")
    elif c["tipo"] in ("amigo", "conocido"):
        ficha = _ficha(p, c["nombre"])
        if ficha is not None and encuentros.dias_de_planton(p, ficha):
            viene = False
        else:
            viene = random.random() * 100 < AJ("viene_pct" if c["tipo"] == "amigo" else "conocido_pct")
    if not viene:
        st["no"].append(k)
        return False, AJ.frase("frases_invitar_no", n=c["nombre"])
    st["invitados"].append({x: c[x] for x in ("tipo", "nombre", "pid", "hid", "adulto") if x in c})
    if c["tipo"] == "acompanante" and al_momento:
        return True, tr("{n} viene contigo.").format(n=c["nombre"])
    if c["tipo"] == "hijo" and not c.get("adulto"):
        return True, AJ.frase("frases_invitar_hijo", n=c["nombre"])
    return True, AJ.frase("frases_invitar_viene", n=c["nombre"])


def quitar(p, c):
    st = _st(p)
    k = _clave(c)
    st["invitados"] = [x for x in st["invitados"] if _clave(x) != k]
    return AJ.frase("frases_invitar_quitar", n=c["nombre"])


def invitados(p, dia=None):
    st = _st(p)
    if dia is not None and st["dia"] != dia:
        return []
    return list(st["invitados"])


def estado_txt(p, c, dia):
    st = _st(p)
    k = _clave(c)
    if st["dia"] == dia and any(_clave(x) == k for x in st["invitados"]):
        return tr("viene")
    if st["dia"] == dia and k in st["no"]:
        return tr("no puede")
    return tr("sin invitar")


def menu_invitar(p, dia, f, en_plaza=None):
    """Con quién: por el móvil, los días antes, o en la plaza esa misma noche. Intro invita o deja de invitar a cada cual."""
    from .menus import Menu, Opcion
    app = p.app
    l = p.fi_lugar(f)

    def alternar(c):
        def g():
            st = _st(p)
            ya = st["dia"] == dia and any(_clave(x) == _clave(c) for x in st["invitados"])
            if ya:
                app.son("movil", cat="interfaz", vol=0.5)
                app.decir(quitar(p, c), True)
            else:
                viene, texto = invitar(p, c, dia, al_momento=en_plaza is not None)
                app.son("afinidad_sube" if viene else "rechazo", cat="interfaz")
                app.decir(texto, True)
            m.refrescar(False)
        return g

    def ops():
        lista = []
        if en_plaza is not None:
            van = [x["nombre"] for x in invitados(p, dia)]
            lista.append(Opcion(lambda: tr("Empezar la noche en la plaza") + (tr(", con {lista}").format(lista=lista_txt(van)) if van else tr(", sin nadie más")),
                                lambda: (app.cerrar(m), en_plaza()), callado=True,
                                ayuda=tr("La Nochevieja se vive por partes, con su sonido: la llegada, la gente, las actuaciones, la cuenta atrás, las campanadas, "
                                         "los abrazos, el brindis y los fuegos. Intro adelanta, N repite, Tabulador dice el momento y Escape sale.")))
        cands = candidatos(p)
        for c in cands:
            lista.append(Opcion(lambda c=c: tr("{n}, {tipo}: {estado}").format(n=c["nombre"], tipo=tipo_txt(c), estado=estado_txt(p, c, dia)), alternar(c), callado=True,
                                ayuda=tr("Intro le invita, o deja de invitarle si ya viene. Tu pareja viene si no está dolida contigo; quien va contigo y tus hijos pequeños, siempre; "
                                         "tus amistades y tus conocidos, si no tienen otros planes. Quien dice que sí te espera en la plaza esa noche, y si no vas, se lo toma mal.")))
        if not cands:
            lista.append(Opcion(tr("No tienes a quién invitar todavía"), ayuda=tr("Tu pareja, quien va contigo, tus hijos y la gente que te ha dado su número salen aquí.")))
        lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
        return lista
    cuando = tr("esta noche") if dia == p.dia else tr("el {dia}").format(dia=p.fecha_txt(dia))
    titulo = tr("{nombre}: {lugar}, {cuando}. ¿Con quién?").format(nombre=f["nombre"][:1].upper() + f["nombre"][1:], lugar=l.nombre if l else "", cuando=cuando)
    m = Menu(app, titulo, ops)
    app.abrir(m)
    return m


# ====================================================================== el móvil y la plaza
def opciones_movil(p, Opcion, cerrar=None):
    """En el móvil, El tiempo, las estaciones y las fiestas: invitar a los tuyos a la próxima Nochevieja."""
    prox = proxima(p)
    if prox is None:
        return []
    dia, f = prox
    n = len(invitados(p, dia))
    return [Opcion(lambda: tr("Invitar a los tuyos a {nombre}").format(nombre=f["nombre"]) + (tr(": vienen {n}").format(n=len(invitados(p, dia))) if invitados(p, dia) else ""),
                   lambda: menu_invitar(p, dia, f), ayuda=tr("Tu pareja, quien va contigo, tus hijos, tus amistades y tus conocidos. Quien dice que sí te espera esa noche en la plaza, "
                                                             "y la vivís juntos. Si no vas, se lo toma mal.") + (" " + tr("Ya vienen {n}.").format(n=n) if n else ""))]


def opcion_lugar(p, l):
    from .menus import Opcion
    f = fiesta_hoy(p, l)
    o = Opcion(AJ.frase("frases_opcion"), lambda: menu_invitar(p, p.dia, f, en_plaza=lambda: vivir(p, l, f)), callado=True,
               ayuda=tr("Eliges con quién: quien te espera ya está, y a los demás les puedes llamar ahora. Luego la noche se vive por partes, con su sonido, "
                        "hasta los fuegos. Una vez por noche."))
    o.nochevieja = True
    return o


def es_suyo(p, l):
    return hoy_aqui(p, l)


def menu_lugar(p, l):
    """La plaza en Nochevieja, si el sitio no tiene menú propio."""
    from .menus import Opcion
    from .menus_juego import _menu_lugar
    _menu_lugar(p, l, [opcion_lugar(p, l), Opcion(l.desc or l.nombre, ayuda=tr("Cómo es este sitio. Intro lo vuelve a leer."))])


def opciones_lugar(p, l, menu):
    """En el menú de un sitio que ya tiene el suyo (el Ayuntamiento con la alcaldía): la Nochevieja, la primera."""
    from .menus import Menu
    if not isinstance(menu, Menu) or menu is p or not hoy_aqui(p, l):
        return
    fuente = menu._fuente

    def ops():
        lista = list(fuente() if callable(fuente) else fuente)
        if any(getattr(o, "nochevieja", False) for o in lista) or not hoy_aqui(p, l):
            return lista
        return [opcion_lugar(p, l)] + lista
    menu._fuente = ops
    if hasattr(menu, "refrescar"):
        menu.refrescar(False)


def anuncio_txt(p, l):
    """Al llegar a la puerta: que se sepa que esta noche se puede vivir aquí."""
    if not hoy_aqui(p, l):
        return ""
    van = [x["nombre"] for x in invitados(p, p.dia)]
    return (" " + tr("Es Nochevieja: Intro para vivirla en la plaza.") + (" " + tr("Te esperan {lista}.").format(lista=lista_txt(van)) if van else ""))


# ====================================================================== la noche, por partes
def _guion_para(p):
    lluvia = bool((p.cl_tiempo() or {}).get("lluvia")) if hasattr(p, "cl_tiempo") else False
    vale = [g for g in GUIONES if not g["tiempo"] or (g["tiempo"] == "lluvia") == lluvia]
    return random.choice(vale or GUIONES or [_guion(GUIONES_SERIE[0])])


def _de(g, k):
    lista = g.get(k) or []
    return random.choice(lista) if lista else ""


def _sumar(p, c, n):
    """Lo que acerca la noche a cada cual: la afinidad de tu pareja o de quien va contigo, el cariño de tus hijos, la amistad."""
    if n <= 0:
        return
    if c["tipo"] == "pareja" and c.get("pid"):
        p.sumar_afinidad(c["pid"], n)
    elif c["tipo"] == "acompanante":
        if p.acompanante:
            p.acompanante["puntos"] = int(p.acompanante.get("puntos", 0)) + n
        if c.get("pid") and c["pid"] in p.j.relaciones:
            p.sumar_afinidad(c["pid"], n)
    elif c["tipo"] == "hijo":
        h = _hijo(p, c.get("hid"))
        if h is not None:
            h["carino"] = max(0.0, min(100.0, float(h.get("carino", 50) or 0) + n))
    else:
        ficha = _ficha(p, c["nombre"])
        if ficha is not None:
            ficha["amistad"] = min(100, int(ficha.get("amistad", 0) or 0) + n)
            ficha["ultimo"] = p.dia


def _n_de(c):
    return AJ.entero({"pareja": "afinidad", "acompanante": "afinidad", "hijo": "carino"}.get(c["tipo"], "amistad"))


def vivir(p, l, f):
    """La Nochevieja en la plaza: una Escena (ciudad_viva.py) con su guion. Devuelve la escena."""
    from .ciudad_viva import Escena
    from .iglesias import hora_dicha
    corta = p.cfg["nochevieja_plaza"] == "corta"
    g = _guion_para(p)
    comp = invitados(p, p.dia)
    nombres = [c["nombre"] for c in comp]
    st = _st(p)
    st["vivida"] = p.dia
    extra = {}                                                   # lo de más que se lleva cada cual: un abrazo, un beso, el baile
    estado = {"campanadas": False}
    titulo = tr("{nombre}: {lugar}").format(nombre=f["nombre"][:1].upper() + f["nombre"][1:], lugar=l.nombre)
    inicio = p.reloj

    def minutos_hasta_fin():
        return max(0.0, (1440.0 - inicio) + AJ("minutos_despues")) if inicio > 720 else AJ("minutos_despues")

    def mas(c, n):
        extra[_clave(c)] = extra.get(_clave(c), 0) + n

    def fin():
        j = p.j
        p.pasar_horas(minutos_hasta_fin() / 60.0)
        j.stats["nocheviejas_plaza"] = j.stats.get("nocheviejas_plaza", 0) + 1
        p.cambiar_animo(AJ("animo"))
        for x in comp:
            _sumar(p, x, _n_de(x) + extra.get(_clave(x), 0))
        st["invitados"] = []
        partes = []
        if comp:
            partes.append(AJ.frase("frases_final_comp", lista=lista_txt(nombres)))
        partes.append(AJ.frase("frases_final", hora=hora_dicha(p.reloj)))
        c.final = " ".join(x for x in partes if x)

    def salir():
        hechos = c.hechos / max(1, c.total)
        p.pasar_horas(minutos_hasta_fin() / 60.0 * max(0.1, hechos))
        if estado["campanadas"]:                                 # te vas después de las campanadas: lo vivido cuenta
            for x in comp:
                _sumar(p, x, _n_de(x) // 2 + extra.get(_clave(x), 0))
            st["invitados"] = []
            c.final = AJ.frase("frases_final", hora=hora_dicha(p.reloj))
        else:
            st["invitados"] = []
            c.final = AJ.frase("frases_salir")
    c = Escena(p, titulo, al_acabar=fin)
    c.al_salir = salir
    c.bucle("fiesta_verbena", 0.3)
    c.bucle("multitud", 0.25)
    seg = lambda k: AJ("seg_" + k)                               # noqa: E731

    dichas = set()

    def comenta(tipo=None):
        """Lo que dice quien va contigo: uno al azar (o el de ese tipo)."""
        cand = [x for x in comp if tipo is None or x["tipo"] == tipo]
        if not cand:
            return ""
        x = random.choice(cand)
        clave = "frases_comp_" + ("hijo" if x["tipo"] == "hijo" else x["tipo"])
        libres = [t for t in AJ.lista(clave) if (x["nombre"], t) not in dichas] or AJ.lista(clave)
        if not libres:
            return ""
        t = random.choice(libres)                                # sin repetir la misma frase de la misma persona, mientras haya otras
        dichas.add((x["nombre"], t))
        return t.replace("{n}", x["nombre"])

    # la llegada
    def llegada():
        c.son("fiesta_cohetes", vol=0.4)
        partes = [_de(g, "llegada")]
        if comp:
            espera = [x["nombre"] for x in comp if x["tipo"] not in ("acompanante",)]
            if len(espera) == 1:
                partes.append(AJ.frase("frases_te_espera", n=espera[0]))
            else:
                partes.append(AJ.frase("frases_te_esperan", lista=lista_txt(espera)) if espera else AJ.frase("frases_llegada_comp", lista=lista_txt(nombres)))
        else:
            partes.append(AJ.frase("frases_llegada_sol"))
        c.decir(" ".join(x for x in partes if x))
    c.paso(0.5, tr("la llegada"), llegada)
    if not corta:
        c.paso(seg("medio"), tr("el ambiente"), lambda: c.decir(" ".join(x for x in (_de(g, "ambiente"), comenta()) if x)))

        def gente():
            t = _de(g, "gente")
            ya = {x["nombre"] for x in comp}
            otros = [k for k in p.j.conocidos if isinstance(k, dict) and k.get("nombre") and k["nombre"] not in ya]
            if otros and random.random() * 100 < AJ("encuentro_pct"):
                k = random.choice(otros)
                k["amistad"] = min(100, int(k.get("amistad", 0) or 0) + AJ.entero("encuentro_amistad"))
                k["ultimo"] = p.dia
                c.son("risa", vol=0.5)
                t = (t + " " if t else "") + AJ.frase("frases_encuentro", n=k["nombre"])
            c.decir(t)
        c.paso(seg("medio"), tr("la gente"), gente)
        acts = list(g.get("actuaciones") or [])
        random.shuffle(acts)
        for k, texto in enumerate(acts[:2]):
            def actuacion(t=texto, k=k):
                c.son(g["sonido_actuacion"], vol=0.7)
                if k == 0:
                    ops = []
                    if comp:
                        x = next((y for y in comp if y["tipo"] == "pareja"), comp[0])
                        ops.append((tr("Bailar con {n}").format(n=x["nombre"]), tr("Os acerca."),
                                    lambda x=x: (mas(x, AJ.entero("abrazo_extra")), c.son("risa", vol=0.5), c.decir(AJ.frase("frases_baile_comp", n=x["nombre"])))))
                    ops.append((tr("Bailar con la gente"), tr("Sube el ánimo."), lambda: (p.cambiar_animo(2), c.decir(AJ.frase("frases_baile_gente")))))
                    ops.append((tr("Escuchar"), tr("Sin moverte de tu sitio."), lambda: c.decir(AJ.frase("frases_escuchar"))))
                    c.elegir(t + " " + tr("¿Qué haces?"), ops)
                else:
                    c.decir(" ".join(x for x in (t, comenta()) if x))
            c.paso(seg("largo"), tr("las actuaciones"), actuacion)
            c.paso(seg("corto"), tr("las actuaciones"), lambda: c.son("aplausos", vol=0.6))
        if comp:
            c.paso(seg("medio"), tr("con los tuyos"), lambda: c.decir(comenta("pareja") or comenta()))
        c.paso(seg("medio"), tr("antes de medianoche"), lambda: (c.son("multitud", vol=0.5), c.decir(_de(g, "cuenta_atras"))))
    # la cuenta atrás, segundo a segundo
    c.paso(seg("corto"), tr("la cuenta atrás"), lambda: (c.son("megafonia_estadio", vol=0.4), c.decir(AJ.frase("frases_aviso_cuenta"))))
    numeros = AJ.lista("frases_numeros")
    desde = max(1, min(len(numeros), AJ.entero("cuenta_desde")))
    for t in numeros[len(numeros) - desde:] if not corta else numeros[-3:]:
        c.paso(1.0, tr("la cuenta atrás"), lambda t=t: (c.son("reloj", vol=0.8), c.decir(t + "...", True)))

    # las campanadas, con la costumbre del puerto
    def cuartos():
        def campanadas(clave):
            def h():
                estado["campanadas"] = True
                c.son("fiesta_nochevieja", vol=0.9)
                if clave == "frases_nudos" and random.random() * 100 < AJ("nudos_fallo_pct"):
                    clave_ = "frases_nudos_fallo"
                else:
                    clave_ = clave
                c.decir(AJ.frase(clave_) + " " + AJ.frase("frases_campanadas"))
            return h
        c.elegir(AJ.frase("frases_cuartos"), [
            (tr("Atar los doce nudos, uno por campanada"), tr("La costumbre del puerto: un nudo y un deseo por cada campanada. Hay que ir rápido."), campanadas("frases_nudos")),
            (tr("Cogerte de la mano y contarlas en voz alta"), tr("Con quien tengas al lado."), campanadas("frases_mano")),
            (tr("Escucharlas en silencio"), tr("Doce campanadas, y nada más."), campanadas("frases_silencio"))])
    c.paso(seg("corto"), tr("las campanadas"), cuartos)

    # el deseo
    if not corta:
        def deseo():
            def d(clave, animo=0):
                return lambda: (p.cambiar_animo(animo) if animo else None, c.decir(AJ.frase(clave)))
            c.elegir(AJ.frase("frases_deseo_pide"), [
                (tr("Salud"), tr("Para ti y para los tuyos."), d("frases_deseo_salud", 1)),
                (tr("Amor"), tr("Que el cariño no se vaya."), d("frases_deseo_amor", 1)),
                (tr("Suerte"), tr("De la buena."), d("frases_deseo_suerte", 1)),
                (tr("Un año tranquilo"), tr("Sin sustos ni sirenas."), d("frases_deseo_paz", 1))])
        c.paso(seg("largo"), tr("el deseo"), deseo)

    # feliz año: los abrazos
    def feliz():
        c.son("aplausos", vol=0.8)
        ops = []
        pareja = next((x for x in comp if x["tipo"] == "pareja"), None)
        if pareja is not None:
            ops.append((tr("Besar a {n}").format(n=pareja["nombre"]), tr("Tu pareja. Os acerca más."),
                        lambda: (mas(pareja, AJ.entero("abrazo_extra") * 2), c.decir(AJ.frase("frases_beso", n=pareja["nombre"])))))
        for x in comp[:4]:
            if x is pareja:
                continue
            ops.append((tr("Abrazar a {n}").format(n=x["nombre"]), tr("Un abrazo largo. Le acerca a ti."),
                        lambda x=x: (mas(x, AJ.entero("abrazo_extra")), c.decir(AJ.frase("frases_abrazo_uno", n=x["nombre"])))))
        if len(comp) > 1:
            ops.append((tr("Abrazar a todos los tuyos a la vez"), tr("Una piña. Os acerca a todos, un poco."),
                        lambda: ([mas(x, max(1, AJ.entero("abrazo_extra") // 2)) for x in comp], c.decir(AJ.frase("frases_abrazo_todos")))))
        ops.append((tr("Felicitar el año a quien tengas más cerca"), tr("A desconocidos. Esta noche, todos son de la familia."),
                    lambda: (p.cambiar_animo(1), c.decir(AJ.frase("frases_desconocidos")))))
        c.elegir(AJ.frase("frases_feliz"), ops)
    c.paso(seg("medio"), tr("feliz año"), feliz)

    # el brindis
    if not corta:
        def brindis():
            def b(clave):
                return lambda: (c.son("tomar_copa", vol=0.7), c.decir(" ".join(x for x in (AJ.frase(clave), comenta()) if x)))
            c.elegir(AJ.frase("frases_brindis_pide"), [
                (tr("Por los que no están"), tr("Un recuerdo."), b("frases_brindis_ausentes")),
                (tr("Por los que estamos aquí"), tr("Por los tuyos."), b("frases_brindis_nosotros")),
                (tr("Por el año que empieza"), tr("Que sea mejor."), b("frases_brindis_ano"))])
        c.paso(seg("medio"), tr("el brindis"), brindis)

    # los fuegos
    def fuegos():
        c.son("fiesta_cohetes", vol=0.9)
        c.decir(" ".join(x for x in (_de(g, "fuegos"), AJ.frase("frases_fuegos_comp", n=random.choice(nombres)) if nombres else "") if x))
    c.paso(seg("medio"), tr("los fuegos"), fuegos)
    c.paso(seg("corto"), tr("los fuegos"), lambda: c.son("fiesta_cohetes", vol=0.7))
    if not corta:
        c.paso(seg("medio"), tr("la despedida"), lambda: (c.son(g["sonido_actuacion"], vol=0.4), c.decir(_de(g, "despedida"))))
    p.app.abrir(c)
    return c


# ====================================================================== el plantón
def paso(p):
    """Cada fotograma (fiestas.py): si invitaste a los tuyos y no fuiste, al día siguiente te lo dicen."""
    d = p.mcj().get("nochevieja")
    if not isinstance(d, dict) or not d.get("invitados") or d.get("dia") is None:
        return
    dia = int(d["dia"])
    if d.get("vivida") == dia:
        d["invitados"] = []
        return
    fin = max((x["hora_hasta"] for x in _fiestas()), default=2)
    if p.dia < dia + 1 or (p.dia == dia + 1 and p.reloj / 60.0 < fin):
        return
    for c in d["invitados"]:
        if c["tipo"] in ("acompanante",) or (c["tipo"] == "hijo" and not c.get("adulto")):
            continue                                             # quien va contigo y tus hijos pequeños no te esperaban solos
        n = AJ.entero("planton")
        if c["tipo"] == "pareja" and c.get("pid"):
            p.sumar_afinidad(c["pid"], -n)
        elif c["tipo"] == "hijo":
            h = _hijo(p, c.get("hid"))
            if h is not None:
                h["carino"] = max(0.0, float(h.get("carino", 50) or 0) - n)
        else:
            ficha = _ficha(p, c["nombre"])
            if ficha is not None:
                ficha["amistad"] = max(0, int(ficha.get("amistad", 0) or 0) - n)
        p.son("movil", cat="interfaz", vol=0.5)
        p.decir(AJ.frase("frases_planton", n=c["nombre"]))
    d["invitados"] = []
    d["no"] = []


# ====================================================================== la opción
def opciones(lista_p, D):
    """La opción, en El tiempo, las noticias y las fiestas, junto a la de las fiestas del calendario (menus_juego.py)."""
    return [lista_p("nochevieja_plaza", tr("La Nochevieja en la plaza"),
                    {"completa": tr("completa, con actuaciones, gente, deseo y brindis"), "corta": tr("corta, de la cuenta atrás a los fuegos"),
                     "no": tr("no, como antes")},
                    tr("La noche de Nochevieja, en la plaza del Ayuntamiento, Intro ofrece vivirla como en el cine o el estadio: eliges con quién (tu pareja, quien va "
                       "contigo, tus hijos, tus amistades y tus conocidos) y la noche se cuenta por partes y con sonido: la llegada, el ambiente, las actuaciones, la "
                       "cuenta atrás, las campanadas con la costumbre del puerto de los doce nudos, el deseo, los abrazos, el brindis y los fuegos. Quien va contigo "
                       "comenta y al acabar se os nota el cariño. Los días antes se invita desde el móvil, en El tiempo, las estaciones y las fiestas; quien dice que "
                       "sí te espera en la plaza, y si no vas, se lo toma mal. Con completa, que es lo de serie, la noche entera. Con corta, solo la cuenta atrás, las "
                       "campanadas, los abrazos y los fuegos. Con no, como antes: el ambiente de la fiesta y la frase de medianoche. Necesita las fiestas del "
                       "calendario. Cámbialo con las flechas izquierda y derecha."),
                    depende=D("fiestas_calendario", cuando=lambda c: c["fiestas_calendario"]))]
