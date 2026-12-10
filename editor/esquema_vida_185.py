"""Esquema del editor para votar y ser miembro de mesa, ir al baño (1.8.5, issue 114) y lo que publican los tuyos en El
Muelle (1.8.5, foro 979): data/datos/vida_cotidiana.json, secciones «votar», «bano» y «muelle_gente»; juego/votar.py,
juego/bano.py y juego/muelle_gente.py."""
from juego.i18n import tr
from juego import bano, muelle_gente, votar


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_PCT = tr("Por ciento, de 0 a 100.")
_G_VOTO = tr("Votar")
_G_MESA = tr("La mesa electoral")
_G_TRAMPA = tr("La trampa en la mesa")
_G_GANAS = tr("Las ganas")
_G_SITIO = tr("Ir")
_G_PUBLICAR = tr("Lo que publican")
_G_EFECTO = tr("Lo que cambia la relación")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUM_VOTAR = {
    "abre": (tr("Hora a la que abren los colegios electorales"), _G_VOTO, "", 0, 23),
    "cierra": (tr("Hora a la que cierran"), _G_VOTO, "", 1, 24),
    "voto_puntos": (tr("Lo que suma tu voto en la encuesta del candidato"), _G_VOTO, "", 0, 20),
    "voto_prestigio": (tr("Prestigio por votar"), _G_VOTO, "", 0, 20),
    "mesa_pct": (tr("Probabilidad de que te toque ser miembro de mesa"), _G_MESA, _PCT, 0, 100),
    "mesa_abre": (tr("Hora a la que se constituyen las mesas"), _G_MESA, "", 0, 23),
    "formacion_horas": (tr("Horas que dura la formación"), _G_MESA, "", 0, 12),
    "mesa_horas": (tr("Horas que pasas en la mesa"), _G_MESA, "", 1, 16),
    "mesa_dieta": (tr("Euros de dieta por la mesa"), _G_MESA, "", 0, 10000),
    "mesa_prestigio": (tr("Prestigio por hacerlo limpio"), _G_MESA, "", 0, 20),
    "falta_multa": (tr("Multa si no te presentas"), _G_MESA, "", 0, 100000),
    "fraude_puntos": (tr("Lo que sube en el recuento el candidato al que apuntas votos de más"), _G_TRAMPA, "", 0, 50),
    "fraude_pillado_pct": (tr("Probabilidad de que te pillen"), _G_TRAMPA, _PCT, 0, 100),
    "sin_formacion_pillado": (tr("Por cuánto se multiplica sin la formación"), _G_TRAMPA, "", 1, 5),
    "fraude_multa": (tr("Multa si te pillan"), _G_TRAMPA, "", 0, 1000000),
    "fraude_pillado_puntos": (tr("Lo que baja el candidato si te pillan"), _G_TRAMPA, "", 0, 50),
}
_FRASES_VOTAR = {
    "frases_votas": (tr("Votas en la urna"), "{n}"), "frases_correo": (tr("Votas por correo"), "{n}"), "frases_ya_votado": (tr("Ya has votado"), ""),
    "frases_mesa_toca": (tr("Te toca la mesa"), "{cargo}"), "frases_mesa_no": (tr("No te toca"), ""), "frases_formacion": (tr("La formación"), ""),
    "frases_mesa": (tr("El día en la mesa"), "{euros}"), "frases_mesa_fraude": (tr("Haces trampa"), "{n}"),
    "frases_mesa_pillado": (tr("Te pillan haciendo trampa"), "{n}, {euros}"), "frases_falta": (tr("No te presentaste"), "{euros}"),
}
_NUM_BANO = {
    "horas": (tr("Horas de juego, con el ritmo realista, hasta no poder más"), _G_GANAS, "", 1, 72),
    "beber_suma": (tr("Lo que suben las ganas por cada cien de sed que quitas bebiendo"), _G_GANAS, "", 0, 200),
    "durmiendo": (tr("Por cuánto se multiplica durmiendo"), _G_GANAS, "", 0, 1),
    "aviso": (tr("Ganas a las que avisa"), _G_GANAS, tr("De 0 a 100."), 1, 100),
    "urge": (tr("Ganas a las que dice que necesitas un baño ya"), _G_GANAS, tr("De 0 a 100."), 1, 100),
    "muestra": (tr("Ganas desde las que sale Ir al baño en el menú de los sitios"), _G_SITIO, tr("De 0 a 100."), 0, 100),
    "precio_min": (tr("Lo menos que cuesta el servicio de un local"), _G_SITIO, "", 0, 1000),
    "precio_max": (tr("Lo más que cuesta"), _G_SITIO, "", 0, 1000),
    "minutos": (tr("Minutos que se tarda"), _G_SITIO, "", 0, 60),
    "accidente_animo": (tr("Ánimo que se pierde si se te escapa"), _G_GANAS, "", 0, 100),
    "alivio_animo": (tr("Ánimo que se gana al ir con muchas ganas"), _G_SITIO, "", 0, 100),
}
_LISTAS_BANO = {"tipos_gratis": (tr("Tipos de lugar donde el baño es gratis"), tr("Un tipo de lugar por línea. Tus casas y tus negocios siempre son gratis.")),
                "tipos_pago": (tr("Tipos de lugar donde el servicio se paga"), tr("Un tipo de lugar por línea."))}
_FRASES_BANO = {"frases_aviso": (tr("Tienes ganas"), ""), "frases_urge": (tr("Lo necesitas ya"), ""), "frases_ir": (tr("Vas al baño"), ""),
                "frases_ir_pago": (tr("Vas al baño de un local"), "{euros}"), "frases_accidente": (tr("Se te escapa"), ""), "frases_sin_ganas": (tr("No tienes ganas"), "")}
_NUM_MUELLE = {
    "cada_dia": (tr("Publicaciones de los tuyos cada día"), _G_PUBLICAR, "", 0, 20),
    "pareja_pct": (tr("Probabilidad de que tu pareja publique hoy"), _G_PUBLICAR, _PCT, 0, 100),
    "gusta": (tr("Lo que acerca un Me gusta"), _G_EFECTO, "", -20, 20),
    "bonito": (tr("Lo que acerca un comentario bonito"), _G_EFECTO, "", -20, 20),
    "borde": (tr("Lo que acerca un comentario borde (negativo, aleja)"), _G_EFECTO, "", -50, 20),
    "borde_pareja": (tr("Lo mismo con tu pareja"), _G_EFECTO, "", -50, 20),
    "conocido_gusta": (tr("Con un conocido de la calle: Me gusta"), _G_EFECTO, "", -20, 20),
    "conocido_bonito": (tr("Con un conocido: comentario bonito"), _G_EFECTO, "", -20, 20),
    "conocido_borde": (tr("Con un conocido: comentario borde"), _G_EFECTO, "", -50, 20),
}
_FRASES_MUELLE = {
    "frases_pareja": (tr("Lo que publica tu pareja"), "{n}, {barrio}, {ciudad}"), "frases_amigo": (tr("Lo que publica alguien con quien te llevas bien"), "{n}, {barrio}, {ciudad}"),
    "frases_conocido": (tr("Lo que publica un conocido de la calle"), "{n}, {barrio}, {ciudad}"), "frases_gusta": (tr("Le das a Me gusta"), "{n}"),
    "frases_bonito": (tr("Comentas algo bonito"), "{n}"), "frases_borde": (tr("Comentas algo borde"), "{n}"),
    "frases_borde_pareja": (tr("Comentas algo borde a tu pareja"), "{n}"), "frases_ya": (tr("Ya has dicho algo ahí"), ""),
}
_DECIMALES = ("voto_puntos", "sin_formacion_pillado", "durmiendo")


def _campos(modulo, numeros, frases, listas=None):
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in modulo.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = numeros[k]
        decimal = k in _DECIMALES
        campos.append(c(k, e, "decimal" if decimal else "entero", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=serie if decimal else int(serie)))
    for k in modulo.AJ._l:
        if listas and k in listas:
            e, ayuda = listas[k]
            campos.append(c(k, e, "textos", ayuda, grupo=tr("Sitios")))
            continue
        e, huecos = frases[k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip(), grupo=tr("Frases")))
    return campos


ESQUEMAS = {
    "ajuste_votar": {"titulo": tr("Votar y ser miembro de mesa: números y frases"),
                     "resumen": lambda d: tr("Te toca la mesa el {n} por ciento de las veces").format(n=d.get("mesa_pct", 25)),
                     "campos": _campos(votar, _NUM_VOTAR, _FRASES_VOTAR)},
    "ajuste_bano": {"titulo": tr("Ir al baño: números, sitios y frases"),
                    "resumen": lambda d: tr("De {a} a {b} euros en los locales").format(a=d.get("precio_min", 2), b=d.get("precio_max", 5)),
                    "campos": _campos(bano, _NUM_BANO, _FRASES_BANO, _LISTAS_BANO)},
    "ajuste_muelle_gente": {"titulo": tr("Lo que publican los tuyos en El Muelle: números y frases"),
                            "resumen": lambda d: tr("{n} publicaciones al día").format(n=d.get("cada_dia", 4)),
                            "campos": _campos(muelle_gente, _NUM_MUELLE, _FRASES_MUELLE)},
}
SECCIONES = [("votar", tr("Votar y ser miembro de mesa"), "ajuste_votar"),
             ("bano", tr("Ir al baño"), "ajuste_bano"),
             ("muelle_gente", tr("Lo que publican los tuyos en El Muelle"), "ajuste_muelle_gente")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "desarme"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
