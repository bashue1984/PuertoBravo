"""Esquema del editor para la vida de cada día (1.8.4, foro; data/datos/vida_cotidiana.json): cómo se entera tu pareja de lo
que haces a sus espaldas (juego/pareja_se_entera.py), el café contra el sueño (juego/cafeina.py) y vender una casa tuya
(juego/venta_casa.py). Además, el campo «cafeina» de los productos de las tiendas y de los platos de las cartas."""
from juego.i18n import tr
from juego import cafeina, pareja_se_entera, venta_casa


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_PCT = tr("Por ciento, de 0 a 100.")
_G_AHORA = tr("Al momento")
_G_DIAS = tr("Días después")
_G_CONF = tr("La confianza")
_G_DET = tr("El detective privado")
_G_EFECTO = tr("El efecto")
_G_EXCESO = tr("Tomar mucho")
_G_PRECIO = tr("El precio")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUM_PAREJA = {
    "al_momento_pct": (tr("Con «al momento, como antes»: probabilidad de que se entere en el acto"), _G_AHORA, _PCT, 0, 100),
    "ver_metros": (tr("Metros a los que te ve tu pareja si está en su sitio o en vuestra casa"), _G_AHORA, "", 0, 2000),
    "ver_pct": (tr("Probabilidad de que te vea si está tan cerca"), _G_AHORA, _PCT, 0, 100),
    "conocido_misma_pct": (tr("Probabilidad de que te vea alguien que os conoce, en la localidad de tu pareja"), _G_AHORA, _PCT, 0, 100),
    "conocido_otra_pct": (tr("Y en otra localidad"), _G_AHORA, _PCT, 0, 100),
    "noche_vista": (tr("Multiplicador de esa probabilidad para una noche, que pasa de puertas adentro"), _G_AHORA, "", 0, 10),
    "prensa_pct": (tr("Probabilidad de que salga en la prensa del corazón, con muchos seguidores"), _G_AHORA, _PCT, 0, 100),
    "cuenta_pct": (tr("Cada día: probabilidad de que lo cuente la persona con la que estuviste"), _G_DIAS, _PCT, 0, 100),
    "pistas_pct": (tr("Cada día: probabilidad de que tu pareja note una pista"), _G_DIAS, tr("Por ciento, con la confianza normal. Se multiplica por lo que vigila."), 0, 100),
    "pistas_noche": (tr("Multiplicador de las pistas tras una noche"), _G_DIAS, "", 0, 10),
    "pista_confirma_pct": (tr("Probabilidad de que una pista baste para descubrirlo"), _G_DIAS, tr("Si no basta, sube la sospecha y vigila más."), 0, 100),
    "sospecha_pista": (tr("Sospecha que sube con una pista que no basta"), _G_DIAS, tr("De 0 a 100: se resta de la afinidad para la confianza."), 0, 100),
    "sospecha_baja_dia": (tr("Sospecha que baja cada día"), _G_DIAS, "", 0, 100),
    "olvido_dias": (tr("Días tras los que lo no descubierto ya no cuenta"), _G_DIAS, "", 1, 365),
    "confianza_alta": (tr("Confianza desde la que vigila poco"), _G_CONF, tr("La confianza es la afinidad menos la sospecha, de 0 a 100."), 0, 100),
    "confianza_baja": (tr("Confianza por debajo de la que vigila mucho"), _G_CONF, "", 0, 100),
    "factor_alta": (tr("Multiplicador de las pistas con mucha confianza"), _G_CONF, "", 0, 10),
    "factor_baja": (tr("Multiplicador de las pistas con poca confianza"), _G_CONF, "", 0, 10),
    "dificil": (tr("Multiplicador de todo con «difícil de pillar»"), _G_CONF, "", 0, 1),
    "detective_confianza": (tr("Confianza por debajo de la que puede contratar un detective"), _G_DET, "", 0, 100),
    "detective_pct": (tr("Cada día, probabilidad de que lo contrate"), _G_DET, _PCT, 0, 100),
    "detective_dias": (tr("Días que te sigue"), _G_DET, "", 1, 60),
    "detective_pilla_pct": (tr("Probabilidad de que pille lo que haces mientras te sigue"), _G_DET, _PCT, 0, 100),
    "detective_pasado_pct": (tr("Probabilidad de que descubra lo de los días de antes, al contratarlo"), _G_DET, _PCT, 0, 100),
    "detective_aviso_pct": (tr("Probabilidad, cada seis horas de juego, de notar que te sigue"), _G_DET, _PCT, 0, 100),
}
_FRASES_PAREJA = {
    "frases_te_ve": (tr("Te ve tu pareja"), "{n} y {quien}"),
    "frases_en_casa": (tr("Tu pareja os encuentra en vuestra casa"), "{n} y {quien}"),
    "frases_conocido": (tr("Te ve alguien que os conoce"), "{n} y {quien}"),
    "frases_prensa": (tr("Sale en la prensa del corazón"), "{n} y {quien}"),
    "frases_detective": (tr("Lo descubre su detective"), "{n} y {quien}"),
    "frases_cuenta": (tr("Lo cuenta la persona con la que estuviste"), "{n} y {quien}"),
    "frases_pistas": (tr("Las pistas bastan para descubrirlo"), "{n} y {quien}"),
    "frases_pista": (tr("Una pista que no basta: tu pareja sospecha"), "{n}"),
    "frases_detective_aviso": (tr("Notas que te siguen"), ""),
    "frases_detective_colega": (tr("Y, si eres detective, sabes lo que es"), ""),
    "frases_muelle_foto": (tr("La foto de la prensa, en El Muelle"), "{tu} y {quien}"),
}
_NUM_CAFE = {
    "quita_sueno": (tr("Sueño que quita cada unidad de cafeína, de 0 a 100"), _G_EFECTO, tr("Un café vale una unidad (el campo «cafeina» de cada bebida o producto)."), 0, 100),
    "suelo": (tr("Sueño por debajo del que ya no quita nada"), _G_EFECTO, tr("Para que no sustituya a dormir."), 0, 100),
    "freno_minutos": (tr("Minutos de juego que dura el efecto, por unidad"), _G_EFECTO, "", 0, 1440),
    "freno_pct": (tr("Cuánto más despacio vuelve el sueño mientras dura, por ciento"), _G_EFECTO, _PCT, 0, 100),
    "vida_media_horas": (tr("Horas de juego en que se va del cuerpo la mitad de la cafeína"), _G_EFECTO, "", 0.5, 48),
    "suave": (tr("Multiplicador con la opción suave"), _G_EFECTO, "", 0.05, 1),
    "fuerte": (tr("Multiplicador con la opción fuerte"), _G_EFECTO, "", 1, 5),
    "nervios": (tr("Unidades en el cuerpo desde las que te pones nervioso o nerviosa"), _G_EXCESO, "", 0.5, 50),
    "temblor": (tr("Puntería que se pierde con el pulso que tiembla"), _G_EXCESO, tr("De 0 a 1: 0,1 es un diez por ciento."), 0, 1),
    "insomnio": (tr("Unidades en el cuerpo con las que se duerme peor"), _G_EXCESO, "", 0.5, 50),
    "insomnio_pct": (tr("Cuánto menos descansa el sueño, por ciento"), _G_EXCESO, _PCT, 0, 95),
    "corazon": (tr("Unidades en el cuerpo con las que sufre el corazón"), _G_EXCESO, "", 1, 100),
    "corazon_salud": (tr("Salud que quita"), _G_EXCESO, "", 0, 200),
    "corazon_animo": (tr("Ánimo que quita"), _G_EXCESO, "", 0, 100),
    "tolerancia_dosis": (tr("Tolerancia que sube cada unidad, por ciento"), _G_EXCESO, tr("La tolerancia resta ese tanto por ciento del efecto."), 0, 100),
    "tolerancia_max": (tr("Tolerancia como mucho, por ciento"), _G_EXCESO, "", 0, 100),
    "tolerancia_baja_dia": (tr("Tolerancia que baja cada día"), _G_EXCESO, "", 0, 100),
    "tolerancia_aviso": (tr("Tolerancia desde la que se avisa de que ya casi no hace efecto"), _G_EXCESO, "", 0, 100),
}
_FRASES_CAFE = {
    "frases_despeja": (tr("Al tomarlo, te despeja"), ""), "frases_poco": (tr("Al tomarlo descansado o descansada"), ""),
    "frases_tolerancia": (tr("Ya casi no hace efecto"), ""), "frases_nervios": (tr("Demasiada cafeína: nervios"), ""),
    "frases_corazon": (tr("Muchísima cafeína: el corazón"), ""), "frases_insomnio": (tr("Al dormir con cafeína en el cuerpo"), ""),
}
_NUM_VENTA = {
    "precio_pct": (tr("Lo que te dan por la casa, por ciento de lo que vale"), _G_PRECIO, tr("Con la opción a buen precio, la de serie."), 1, 200),
    "barata_pct": (tr("Con prisa, más barato"), _G_PRECIO, "", 1, 200),
    "cara_pct": (tr("A precio de mercado"), _G_PRECIO, "", 1, 200),
    "muebles_pct": (tr("Lo que te dan por los muebles, por ciento de lo que costaron"), _G_PRECIO, tr("Al vender la casa y al quitar uno."), 0, 100),
    "laboratorio_pct": (tr("Lo que te dan al desmontar el laboratorio, por ciento de lo que cuesta"), _G_PRECIO, "", 0, 100),
}
_FRASES_VENTA = {
    "frases_vendida": (tr("Al venderla"), "{casa} y {euros}"), "frases_hipoteca": (tr("Si tenía hipoteca"), "{deuda}"),
    "frases_mudanza": (tr("Tus cosas se van a la otra casa"), "{otra}"), "frases_mudanza_pareja": (tr("Tu pareja y tú os mudáis"), "{n} y {otra}"),
    "frases_quitar_mueble": (tr("Al quitar un mueble"), "{mueble} y {euros}"), "frases_quitar_laboratorio": (tr("Al desmontar el laboratorio"), "{euros}"),
}
_ENTEROS = ("ver_metros", "olvido_dias", "detective_dias", "freno_minutos")


def _campos(modulo, numeros, frases):
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in modulo.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = numeros[k]
        entero = k in _ENTEROS or (float(serie).is_integer() and k.endswith(("_pct", "_dia", "_salud", "_animo")))
        campos.append(c(k, e, "entero" if entero else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if float(serie).is_integer() else serie))
    for k in modulo.AJ._l:
        e, huecos = frases[k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip(), grupo=tr("Frases")))
    return campos


ESQUEMAS = {
    "ajuste_pareja_se_entera": {"titulo": tr("Cómo se entera tu pareja: números y frases"),
                                "resumen": lambda d: tr("Lo no descubierto se olvida a los {n} días").format(n=d.get("olvido_dias", 10)),
                                "campos": _campos(pareja_se_entera, _NUM_PAREJA, _FRASES_PAREJA)},
    "ajuste_cafeina": {"titulo": tr("El café contra el sueño: números y frases"),
                       "resumen": lambda d: tr("Cada unidad quita {n} de sueño").format(n=d.get("quita_sueno", 10)),
                       "campos": _campos(cafeina, _NUM_CAFE, _FRASES_CAFE)},
    "ajuste_venta_casa": {"titulo": tr("Vender una casa: números y frases"),
                          "resumen": lambda d: tr("Te dan el {n} por ciento").format(n=d.get("precio_pct", 75)),
                          "campos": _campos(venta_casa, _NUM_VENTA, _FRASES_VENTA)},
}
SECCIONES = [("pareja_se_entera", tr("Cómo se entera tu pareja de lo que haces a sus espaldas"), "ajuste_pareja_se_entera"),
             ("cafeina", tr("El café y las bebidas energéticas contra el sueño"), "ajuste_cafeina"),
             ("venta_casa", tr("Vender una casa tuya"), "ajuste_venta_casa")]

_CAMPO_CAFEINA = c("cafeina", tr("Cafeína que lleva, en cafés"), "decimal",
                   tr("Un café vale 1, un té algo más de medio, una bebida energética algo más de uno y medio. Con la vida realista quita un poco de sueño y retrasa que vuelva. "
                      "Vacío o cero: no lleva."), minimo=0, maximo=10)


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    for nombre in ("producto", "plato_carta"):
        e = esquemas.get(nombre)
        if e is not None and not any(x["k"] == "cafeina" for x in e["campos"]):
            pos = next((k for k, x in enumerate(e["campos"]) if x["k"] == "desc"), len(e["campos"]))
            campo = dict(_CAMPO_CAFEINA)
            grupo = next((x.get("grupo") for x in e["campos"] if x["k"] == "sed" and x.get("grupo")), None)
            if grupo:
                campo["grupo"] = grupo
            e["campos"].insert(pos, campo)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "tiendas_portatil"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
