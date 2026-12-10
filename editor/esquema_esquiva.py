"""Esquema del editor para la persona que no se deja conquistar (1.8.5, foro 999 a 1001): data/datos/vida_cotidiana.json,
secciones «persona_esquiva» (números, frases y sus sitios), «perfiles_esquiva» (sus dos fichas, mujer y hombre) y
«escenas_esquiva» (los encuentros antes de que te dé su número); juego/esquiva.py."""
from juego.i18n import tr
from juego import esquiva


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_PCT = tr("Por ciento, de 0 a 100.")
_G_SALE = tr("Cuándo sale")
_G_PIDE = tr("Lo que pide")
_G_SER = tr("Ser alguien")
_G_PRUEBA = tr("Sus pruebas")
_GRADOS = {"normal": tr("en normal"), "dificil": tr("en difícil"), "muy_dificil": tr("en muy difícil")}


def _por_grado(base, etiqueta, grupo, ayuda, minimo, maximo):
    return {f"{base}_{g}": (etiqueta + ", " + t, grupo, ayuda, minimo, maximo) for g, t in _GRADOS.items()}


_NUM = {}
_NUM.update(_por_grado("aparece", tr("Días de cada cien que sale a algún sitio"), _G_SALE, _PCT, 0, 100))
_NUM.update(_por_grado("numero", tr("Confianza para darte su número"), _G_PIDE, tr("De 0 a 100."), 0, 100))
_NUM.update(_por_grado("gana", tr("Lo que acerca con ella, por ciento de lo que acerca con los demás"), _G_PIDE, "", 1, 100))
_NUM.update(_por_grado("pareja", tr("Química para ser pareja"), _G_PIDE, tr("De 0 a 100."), 0, 100))
_NUM.update(_por_grado("pruebas", tr("Citas a la hora cumplidas para ser pareja"), _G_PRUEBA, "", 0, 20))
_NUM.update(_por_grado("noche", tr("Días de pareja antes de la primera noche"), _G_PIDE, "", 0, 365))
_NUM.update(_por_grado("promesa", tr("Días de pareja antes de prometeros"), _G_PIDE, "", 0, 365))
_NUM.update({
    "reconoce_pct": (tr("Te reconoce con este tanto por ciento de la confianza para el número"), _G_PIDE, _PCT, 0, 100),
    "pierde_pct": (tr("Lo que aleja con ella, por ciento de lo que aleja con los demás"), _G_PIDE, "", 100, 500),
    "promesa_afinidad": (tr("Química para prometeros"), _G_PIDE, tr("De 0 a 100."), 0, 100),
    "afinidad_numero": (tr("Química con la que entra en tu vida social"), _G_PIDE, tr("De 0 a 100."), 0, 100),
    "aviso_dia": (tr("Día de la partida en que se empieza a hablar de ella"), _G_SALE, "", 0, 365),
    "pista_pct": (tr("Probabilidad de que se sepa por dónde anda hoy"), _G_SALE, _PCT, 0, 100),
    "fuera_min": (tr("Días que deja de verse tras algo que no le gusta, como poco"), _G_SALE, "", 0, 60),
    "fuera_max": (tr("Y como mucho"), _G_SALE, "", 0, 60),
    "prueba_pct": (tr("Probabilidad de que te cite cada medianoche"), _G_PRUEBA, _PCT, 0, 100),
    "prueba_margen": (tr("Minutos de margen antes y después de la hora"), _G_PRUEBA, "", 1, 240),
    "prueba_afinidad": (tr("Química que gana si llegas a tiempo"), _G_PRUEBA, "", 0, 100),
    "prueba_falla": (tr("Química que pierde si no vas"), _G_PRUEBA, "", 0, 100),
    "pedir_pronto": (tr("Confianza que pierde si le pides el número antes de tiempo"), _G_PIDE, "", 0, 100),
    "elegancia": (tr("Elegancia con la que lo que acerca un encuentro suma uno"), _G_PIDE, tr("De 0 a 100, la de tus joyas y tu ropa."), 0, 100),
})
for _k in (1, 2, 3):
    _NUM[f"misiones_{_k}"] = (tr("Misiones completadas, nivel {k}").format(k=_k), _G_SER, tr("En el grado difícil; en normal, la mitad, y en muy difícil, vez y media."), 0, 10000)
    _NUM[f"dinero_{_k}"] = (tr("Euros, entre el bolsillo y el banco, nivel {k}").format(k=_k), _G_SER, "", 0, 1000000000)
    _NUM[f"fama_{_k}"] = (tr("Fama, en la calle o entre los vecinos, nivel {k}").format(k=_k), _G_SER, tr("De 0 a 100: la más alta de las dos."), 0, 100)
    _NUM[f"propiedades_{_k}"] = (tr("Propiedades, nivel {k}").format(k=_k), _G_SER, "", 0, 1000)
_FRASES = {
    "frases_aviso": (tr("El rumor del principio"), "{h:él|ella}"), "frases_aparece": (tr("Está aquí, aún sin conoceros"), "{quien}, {h:él|ella}"),
    "frases_pista": (tr("Se sabe por dónde anda hoy"), "{quien}, {lugar}, {desde}, {hasta}"), "frases_sin_pista": (tr("No se sabe nada hoy"), "{quien}"),
    "frases_se_va": (tr("Se va, al acabar un encuentro"), "{Quien}"), "frases_nivel_1": (tr("Aún no eres nadie: nivel 1"), ""),
    "frases_nivel_2": (tr("Aún no eres nadie: nivel 2"), ""), "frases_nivel_3": (tr("Aún no eres nadie: nivel 3"), ""),
    "frases_numero_pronto": (tr("Le pides el número antes de tiempo"), "{Quien}"), "frases_numero_si": (tr("Te da su número"), "{Quien}, {n}"),
    "frases_reconoce": (tr("Te reconoce"), "{Quien}"), "frases_prueba": (tr("Te cita a una hora"), "{n}, {hora}, {lugar}"),
    "frases_prueba_ok": (tr("Llegas a tiempo"), "{n}"), "frases_prueba_falla": (tr("No fuiste"), "{n}"),
    "frases_veto_pareja": (tr("Aún no quiere ser tu pareja"), "{n}"), "frases_veto_otra": (tr("Tienes otra pareja"), "{n}"),
    "frases_veto_noche": (tr("Aún no quiere pasar la noche"), "{n}"), "frases_veto_promesa": (tr("Aún no quiere prometerse"), "{n}"),
    "frases_perdida": (tr("Se va para siempre"), "{n}"),
}


def _campos():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in esquiva.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = _NUM[k]
        campos.append(c(k, e, "entero", ayuda, minimo=minimo, maximo=maximo, grupo=grupo, defecto=int(serie)))
    for k in esquiva.AJ._l:
        if k == "sitios":
            campos.append(c(k, tr("Sus sitios"), "textos", tr("Uno por línea, como lugar@desde-hasta: mirador@19-23 es el lugar mirador de siete a once de la noche. "
                                                             "Hasta las 24 como mucho."), grupo=tr("Sitios")))
            continue
        e, huecos = _FRASES[k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip(), grupo=tr("Frases")))
    return campos


def _perfil(persona):
    """Su ficha: la de una persona de la vida social, con lo que además usa la vida en pareja."""
    campos = [dict(x) for x in persona["campos"]]
    for x in campos:
        if x["k"] == "id":
            x["t"], x["ops"] = "opcion", [("esquiva_m", tr("esquiva_m: la mujer")), ("esquiva_h", tr("esquiva_h: el hombre"))]
            x["ayuda"] = tr("esquiva_m sale si te atraen las mujeres; esquiva_h, si te atraen los hombres.")
    campos += [c("hijos", tr("Si quiere hijos"), "opcion", ops=[("si", tr("Sí")), ("dudas", tr("Tiene dudas")), ("no", tr("No"))]),
               c("encanta", tr("Lo que le encanta en la intimidad"), "textos", tr("Identificadores, uno por línea, como en las demás personas.")),
               c("curiosidad", tr("Lo que le da curiosidad"), "textos", tr("Identificadores, uno por línea.")),
               c("no_quiere", tr("Lo que no quiere"), "textos", tr("Identificadores, uno por línea.")),
               c("orgullo", tr("Orgullo"), "entero", minimo=0, maximo=100),
               c("vivienda", tr("Su vivienda"), "texto", tr("piso_alquiler, piso_propio, casa_alquiler, casa_propia, compartido o padres.")),
               c("casa_nombre", tr("Nombre de su casa")), c("casa_desc", tr("Cómo es su casa"), "largo"),
               c("casa_junto", tr("Junto a qué lugar está su casa"), "texto"),
               c("normas", tr("Las normas de su casa"), "textos", tr("Identificadores, uno por línea: visitas, armas, policia, sustancias, dormir, madrugada."))]
    return {"titulo": tr("La persona que no se deja conquistar: su ficha"), "resumen": lambda d: tr('{get}, {get2} años').format(get=d.get('nombre', '?'), get2=d.get('edad', '?')),
            "campos": campos}


ESQUEMAS = {
    "ajuste_esquiva": {"titulo": tr("La persona que no se deja conquistar: números, sitios y frases"),
                       "resumen": lambda d: tr("Su número con {n} de confianza, en difícil").format(n=d.get("numero_dificil", 60)),
                       "campos": _campos()},
    "eleccion_esquiva": {"titulo": tr("Reacción en un encuentro"), "resumen": lambda d: d.get("texto", "")[:70], "campos": [
        c("texto", tr("Lo que haces"), req=True), c("ayuda", tr("Ayuda, con F1"), "largo"), c("respuesta", tr("Lo que pasa"), "largo", tr("Huecos: {quien}, {Quien}, {h:él|ella}.")),
        c("confianza", tr("Confianza"), "entero", tr("Negativo, baja. Por debajo de menos cinco, además deja de verse unos días."), minimo=-100, maximo=100),
        c("dias_fuera", tr("Días que deja de verse"), "entero", tr("Cero: los que toque."), minimo=0, maximo=60)]},
    "escena_esquiva": {"titulo": tr("Encuentro con la persona que no se deja conquistar"), "resumen": lambda d: d.get("texto", "?")[:70], "campos": [
        c("id", tr("Identificador"), req=True),
        c("texto", tr("Lo que pasa"), "largo", req=True, ayuda=tr("Huecos: {quien}, {Quien}, {h:él|ella}.")),
        c("fase_min", tr("Desde la fase"), "entero", tr("0, aún no la has visto; 1, la has visto; 2, habéis hablado; 3, te reconoce."), minimo=0, maximo=3, defecto=0),
        c("fase_max", tr("Hasta la fase"), "entero", minimo=0, maximo=3, defecto=3),
        c("elecciones", tr("Reacciones"), "lista", sub="eleccion_esquiva", req=True)]},
}
SECCIONES = [("persona_esquiva", tr("La persona que no se deja conquistar: números, sitios y frases"), "ajuste_esquiva"),
             ("perfiles_esquiva", tr("La persona que no se deja conquistar: sus fichas"), "perfil_esquiva"),
             ("escenas_esquiva", tr("La persona que no se deja conquistar: encuentros"), "escena_esquiva")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    esquemas["perfil_esquiva"] = _perfil(esquemas["persona"])
    pos = next((k for k, x in enumerate(secciones) if x[0] == "muelle_gente"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
