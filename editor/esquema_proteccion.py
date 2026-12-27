"""Esquema del editor para la protección por piezas (vida.json, protecciones y proteccion_piezas): cada prenda de la armería, y
los números y las frases de juego/proteccion_piezas.py."""
from juego.i18n import tr
from juego.proteccion_piezas import AJ
from .esquema_policia_equipo import c

_G_PARAR, _G_REPARAR, _G_PESO = tr("Parar los golpes"), tr("Reparar"), tr("El peso")
_G_VISTA, _G_CASCO = tr("Que se fijen en ti"), tr("Enemigos con casco")
_PCT = tr("De 0 a 100.")
# {clave: (etiqueta, grupo, ayuda, mínimo, máximo)}
_NUM = {
    "para_pct": (tr("Lo que para una prenda en su zona, por ciento del golpe"), _G_PARAR, tr("Es también lo más que se para de un golpe con todo lo que se lleve."), 1, 80),
    "resto_cuerpo": (tr("Lo que para fuera de su zona una prenda para el cuerpo, por ciento"), _G_PARAR, tr("Para las que no dicen el suyo."), 0, 100),
    "herida_evita_pct": (tr("Probabilidad de que una protección de brazos o de piernas evite la herida"), _G_PARAR, _PCT, 0, 100),
    "avisa_pct": (tr("Se avisa de que le queda poco por debajo de este tanto por ciento"), _G_PARAR, _PCT, 0, 99),
    "reparar_pct": (tr("Reparar algo roto del todo cuesta este tanto por ciento de su precio"), _G_REPARAR, tr("Con menos daño, menos."), 1, 500),
    "reparar_min": (tr("Euros que cuesta como poco"), _G_REPARAR, "", 0, 10000),
    "reparar_sin_perder": (tr("Reparaciones que la dejan como nueva"), _G_REPARAR, tr("Con 2, desde la tercera aguanta menos."), 0, 100),
    "reparar_pierde_pct": (tr("Lo que pierde en cada una de las siguientes, por ciento de lo que aguantaba nueva"), _G_REPARAR, "", 0, 100),
    "reparar_suelo_pct": (tr("Lo menos que aguanta por mucho que se repare, por ciento"), _G_REPARAR, "", 1, 100),
    "reparar_conviene_pct": (tr("El armero aconseja comprar otra por debajo de este tanto por ciento"), _G_REPARAR, "", 1, 100),
    "peso_libre": (tr("Kilos que se llevan sin notarlos"), _G_PESO, "", 0, 200),
    "velocidad_kilo": (tr("Velocidad que quita cada kilo de más, por ciento"), _G_PESO, "", 0, 50),
    "velocidad_suelo": (tr("Velocidad que queda como poco, por ciento"), _G_PESO, "", 10, 100),
    "cansancio_kilo": (tr("Lo que cansa de más al correr cada kilo, por ciento"), _G_PESO, "", 0, 100),
    "ruido_kilo": (tr("Metros de más a los que te oye un vigilante, por cada kilo"), _G_PESO, "", 0, 5),
    "peso_suave_pct": (tr("Con «suave», qué parte del peso se nota, por ciento"), _G_PESO, "", 1, 100),
    "policia_metros": (tr("Metros a los que se fija un agente"), _G_VISTA, "", 1, 100),
    "policia_pct": (tr("Probabilidad de que se fije, por cada prenda a la vista"), _G_VISTA, tr("Se mira cada tres segundos."), 0, 100),
    "policia_espera": (tr("Segundos hasta que otro se vuelve a fijar"), _G_VISTA, "", 1, 36000),
    "policia_vigila": (tr("Lo que sube la vigilancia de fondo cuando se fija"), _G_VISTA, _PCT, 0, 100),
    "gente_metros": (tr("Metros a los que se fija la gente"), _G_VISTA, "", 1, 100),
    "gente_pct": (tr("Probabilidad de que alguien se fije, por cada prenda a la vista"), _G_VISTA, tr("Se mira cada tres segundos."), 0, 100),
    "gente_espera": (tr("Segundos hasta que alguien se vuelve a fijar"), _G_VISTA, "", 1, 36000),
    "gente_vigila": (tr("Lo que sube la vigilancia de fondo cuando se fija la gente"), _G_VISTA, _PCT, 0, 100),
    "vista_suave_pct": (tr("Con «suave», por ciento de las veces"), _G_VISTA, "", 1, 100),
    "casco_aguanta": (tr("Lo que aguanta el casco de un enemigo"), _G_CASCO, "", 1, 1000),
    "casco_para_pct": (tr("Lo que para de cada golpe, por ciento"), _G_CASCO, "", 0, 100),
    "casco_muchos_pct": (tr("Con «muchos», enemigos con arma de fuego que lo llevan, por ciento"), _G_CASCO, tr("Los tipos de enemigo marcados con casco lo llevan siempre."), 0, 100),
}
# {clave: (etiqueta, huecos)}
_FRASES = {
    "frases_rota": (tr("Una prenda deja de parar"), "{pieza}"), "frases_queda_poco": (tr("A una prenda le queda poco"), "{pieza}"),
    "frases_conviene": (tr("El armero aconseja comprar otra"), ""), "frases_policia": (tr("Un agente se fija en ti"), "{pieza}"),
    "frases_gente": (tr("La gente se fija en ti"), "{pieza}"), "frases_puerta": (tr("No te dejan entrar así"), "{pieza}"),
    "frases_casco": (tr("Le das a un enemigo con casco"), "{nombre}"), "frases_casco_roto": (tr("Le rompes el casco"), "{nombre}"),
}
_SONIDOS = {"sonidos_poner": tr("Cómo suena ponerse o quitarse una prenda"), "sonidos_rota": tr("Cómo suena romperse"),
            "sonidos_reparar": tr("Cómo suena repararla"), "sonidos_casco": tr("Cómo suena un golpe contra un casco")}


def _campos():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in AJ._n.items():
        e, grupo, ayuda, minimo, maximo = _NUM[k]
        entero = float(serie).is_integer() and k not in ("peso_libre", "velocidad_kilo", "cansancio_kilo")
        campos.append(c(k, e, "entero" if entero else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo, defecto=int(serie) if entero else serie))
    for k in AJ._l:
        if k in _SONIDOS:
            campos.append(c(k, _SONIDOS[k], "refs", tr("Uno o varios sonidos del juego o de tu mod: suena uno al azar."), ref="sonido", grupo=tr("Sonidos")))
        elif k in _FRASES:
            e, huecos = _FRASES[k]
            campos.append(c(k, e, "textos", tr("Una por línea; se dice una al azar. ") + ((tr("Huecos: ") + huecos + ". ") if huecos else "") + tr("[o|a] cambia con tu protagonista."), grupo=tr("Frases")))
        else:
            campos.append(c(k, tr("Tipos de lugar donde no te dejan entrar así, con «realista»"), "textos", tr("Uno por línea, con su identificador: banco, joyeria, casino..."), grupo=tr("Listas")))
    return campos


_UNA = {"si": lambda d: not d.get("piezas")}                     # lo que solo tiene una prenda suelta, no un equipo completo
ESQUEMAS = {
    "proteccion": {"titulo": tr("Protección de la armería"), "resumen": lambda d: tr('{get}: blindaje {get2}').format(get=(d.get('nombre', '?')), get2=(d.get('blindaje', '?'))), "campos": [
        c("id", tr("Identificador"), req=True, ayuda=tr("El juego trae chaleco, chaleco_ligero, chaleco_discreto, chaleco_pesado, pechera, casco, gorra_reforzada, brazos, piernas y equipo_tactico. Con uno de "
          "esos cambias esa prenda. El nombre, el precio y la descripción del chaleco se cambian en los objetos de tienda.")),
        c("nombre", tr("Nombre"), req=True),
        c("precio", tr("Precio"), "entero", req=True, minimo=0),
        c("blindaje", tr("Lo que aguanta"), "entero", tr("El daño que para antes de romperse; el chaleco, 100. Con la protección sencilla, el blindaje en el que te deja."), req=True, minimo=1, maximo=400, defecto=150),
        c("zona", tr("Para qué zona es"), "opcion", tr("En cada zona se lleva una sola prenda. Sin valor, el cuerpo."),
          ops=[("cuerpo", tr("El cuerpo")), ("cabeza", tr("La cabeza")), ("brazos", tr("Los brazos")), ("piernas", tr("Las piernas"))], **_UNA),
        c("absorbe", tr("Lo que para de un golpe en su zona, por ciento"), "entero", tr("Vacío, 80, que es también lo más que cuenta."), minimo=1, maximo=80, **_UNA),
        c("resto", tr("Lo que para de un golpe en otra zona, por ciento"), "entero", tr("Vacío, 40 en las del cuerpo y nada en las demás."), minimo=0, maximo=80, **_UNA),
        c("cabeza", tr("Lo que quita del daño de más de un golpe en la cabeza, por ciento"), "entero", tr("Para los cascos: 90 lo quita casi todo."), minimo=0, maximo=100, **_UNA),
        c("peso", tr("Lo que pesa, en kilos"), "decimal", tr("Hasta 4 kilos entre todo no se nota. Un chaleco pesa 3 y uno pesado, 12."), minimo=0, maximo=100, **_UNA),
        c("se_ve", tr("Se ve que la llevas"), "si_no", tr("Con sí, la policía y la gente se pueden fijar. Con no, es discreta."), **_UNA),
        c("piezas", tr("Es un equipo completo con estas prendas"), "textos", tr("Uno por línea, los identificadores de otras protecciones: se compran y se ponen todas a la vez. Vacío, es una sola prenda.")),
        c("solo_piezas", tr("Solo con la protección por piezas"), "si_no", tr("Con sí, no se vende a quien juega con la protección sencilla.")),
        c("desc", tr("Descripción"), "largo", tr("La dice F1 en la armería.")),
        c("desc_piezas", tr("Descripción con la protección por piezas"), "largo", tr("Vacía, la misma. Después se dice sola la zona, lo que aguanta, lo que pesa y si se ve."))]},
    "ajuste_proteccion_piezas": {"titulo": tr("La protección por piezas: números y frases"),
                                 "resumen": lambda d: tr("Reparar cuesta hasta el {n} por ciento del precio").format(n=d.get("reparar_pct", 60)), "campos": _campos()},
}
SECCIONES = [("proteccion_piezas", tr("La protección por piezas: números y frases"), "ajuste_proteccion_piezas")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    nuevas = [x for x in SECCIONES if not any(s[0] == x[0] for s in secciones)]
    pos = next((k for k, x in enumerate(secciones) if x[0] == "protecciones"), len(secciones) - 1) + 1
    secciones[pos:pos] = nuevas
