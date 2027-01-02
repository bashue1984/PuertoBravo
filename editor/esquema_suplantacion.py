"""Esquema del editor para hacerse pasar por policía (1.8.4, foro; data/datos/policia_golpes.json, sección suplantacion,
y juego/suplantacion.py): el disfraz de policía y la placa de un agente muerto, con la búsqueda especial cuando se
descubre. El disfraz se vende con los demás uniformes (se edita en Uniformes, con «Es un disfraz de policía»)."""
from juego.i18n import tr
from juego import suplantacion


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_DIS = tr("El disfraz de policía")
_G_PLACA = tr("La placa de un agente muerto")
_G_CAZA = tr("La búsqueda especial")
_PCT = tr("Por ciento, de 0 a 100.")
_MIN = tr("Minutos del juego.")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUMEROS = {
    "disfraz_metros": (tr("Metros a los que un agente o un coche patrulla se fija en el disfraz"), _G_DIS, "", 1, 200),
    "disfraz_sube": (tr("Sospecha que sube cada segundo con un agente cerca"), _G_DIS, tr("Al llegar a 100, te calan."), 0.1, 1000),
    "disfraz_baja": (tr("Sospecha que baja cada segundo sin agentes cerca"), _G_DIS, "", 0.1, 1000),
    "comisaria_metros": (tr("Metros de la puerta de una comisaría a los que te calan en el acto"), _G_DIS, "", 1, 200),
    "disfraz_puntos": (tr("Puntos de búsqueda por suplantar a un agente"), _G_DIS, tr("Una estrella son 1 punto; dos, 4."), 0, 100),
    "suave": (tr("Multiplicador de la sospecha con el grado suave"), _G_DIS, "", 0, 10),
    "atentos": (tr("Multiplicador de la sospecha con el grado atentos"), _G_DIS, "", 0.01, 10),
    "sospecha_cada": (tr("Segundos entre dos sonidos de sospecha"), _G_DIS, "", 0.2, 30),
    "testigo_prob": (tr("Probabilidad de que quien ve un delito de lejos te tome por agente y no denuncie"), _G_DIS, _PCT, 0, 100),
    "testigo_metros": (tr("Metros por debajo de los que alguien de la calle sí se da cuenta"), _G_DIS, "", 0, 200),
    "aparta_metros": (tr("Metros a los que la gente se aparta a tu paso"), _G_DIS, "", 1, 100),
    "aparta_cada": (tr("Segundos entre dos avisos de que la gente se aparta"), _G_DIS, "", 1, 3600),
    "placa_prob": (tr("Probabilidad de que un agente abatido lleve la placa encima"), _G_PLACA, _PCT, 0, 100),
    "descubre_min": (tr("Minutos hasta que se descubre que su dueño está muerto, como poco"), _G_PLACA, _MIN, 1, 100000),
    "descubre_max": (tr("Y como mucho"), _G_PLACA, _MIN, 1, 100000),
    "uso_visto": (tr("Probabilidad de que alguien se fije al usarla"), _G_PLACA, _PCT, 0, 100),
    "visto_minutos": (tr("Entonces se descubre en estos minutos, como mucho"), _G_PLACA, _MIN, 0, 100000),
    "duda_normal": (tr("Probabilidad de que la gente dude, con el grado normal"), _G_PLACA, _PCT, 0, 100),
    "duda_creible": (tr("Con el grado creíble"), _G_PLACA, _PCT, 0, 100),
    "duda_dudosa": (tr("Con el grado dudosa"), _G_PLACA, _PCT, 0, 100),
    "duda_llama": (tr("Probabilidad de que quien duda llame a la policía"), _G_PLACA, _PCT, 0, 100),
    "duda_puntos": (tr("Puntos de búsqueda de esa llamada"), _G_PLACA, "", 0, 100),
    "placa_puntos": (tr("Puntos de búsqueda por enseñársela a un agente de verdad"), _G_PLACA, "", 0, 100),
    "requisa_vel": (tr("Velocidad hasta la que se puede requisar un vehículo"), _G_PLACA, "", 0.1, 60),
    "requisa_metros": (tr("Metros hasta los que se alcanza el vehículo"), _G_PLACA, "", 1, 50),
    "persona_metros": (tr("Metros hasta los que se alcanza a una persona"), _G_PLACA, "", 1, 50),
    "caza_nivel_suave": (tr("Nivel de búsqueda mínimo, con la búsqueda suave"), _G_CAZA, "", 1, 5),
    "caza_nivel_normal": (tr("Con la normal"), _G_CAZA, "", 1, 5),
    "caza_nivel_dura": (tr("Con la dura"), _G_CAZA, "", 1, 5),
    "caza_minutos_suave": (tr("Minutos que dura, con la búsqueda suave"), _G_CAZA, _MIN, 1, 100000),
    "caza_minutos_normal": (tr("Con la normal"), _G_CAZA, _MIN, 1, 100000),
    "caza_minutos_dura": (tr("Con la dura"), _G_CAZA, _MIN, 1, 100000),
    "unidad_cada_normal": (tr("Segundos entre unidades de intervención, con la normal"), _G_CAZA, "", 5, 3600),
    "unidad_cada_dura": (tr("Con la dura"), _G_CAZA, "", 5, 3600),
    "control_cada": (tr("Segundos entre controles por delante, en un vehículo"), _G_CAZA, "", 5, 3600),
    "caza_puntos": (tr("Peso del delito en la causa, si te juzgan"), _G_CAZA, "", 0, 100),
}
_HUECOS = {
    "frases_placa_cuerpo": "{h:él|ella}, {o}", "frases_placa_coger": "{agente}, {min}, {max}, {h:él|ella}, {o}", "frases_placa_coger_otra": "{agente}, {h:él|ella}, {o}", "frases_placa_coger_tarde": "{agente}, {h:él|ella}, {o}", "frases_descubierta": "{agente}, {h:él|ella}, {o}",
    "frases_requisa": "{h:él|ella}, {o}", "frases_requisa_duda": "{h:él|ella}, {o}", "frases_paso": "{quien}, {Quien}", "frases_paso_duda": "{quien}, {Quien}",
    "frases_info": "{quien}, {Quien}, {rumor}", "frases_info_duda": "{quien}, {Quien}", "frases_policia_reconoce": "{agente}, {h:él|ella}, {o}",
}
_LISTAS = {"quien_h": tr("Cómo se dice un hombre de la calle"), "quien_m": tr("Cómo se dice una mujer de la calle")}
_ENTEROS = ("disfraz_metros", "comisaria_metros", "testigo_prob", "testigo_metros", "aparta_metros", "aparta_cada", "placa_prob", "descubre_min", "descubre_max",
            "uso_visto", "visto_minutos", "duda_normal", "duda_creible", "duda_dudosa", "duda_llama", "requisa_metros", "caza_nivel_suave", "caza_nivel_normal",
            "caza_nivel_dura", "caza_minutos_suave", "caza_minutos_normal", "caza_minutos_dura", "unidad_cada_normal", "unidad_cada_dura", "control_cada")


def _campos_ajuste():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in suplantacion.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = _NUMEROS[k]
        entero = k in _ENTEROS
        campos.append(c(k, e, "entero" if entero else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if entero else serie))
    for k in suplantacion.AJ._l:
        if k in _LISTAS:
            campos.append(c(k, _LISTAS[k], "textos", tr("Uno por línea, con su artículo."), grupo=tr("Listas")))
            continue
        huecos = _HUECOS.get(k, "")
        campos.append(c(k, k.replace("frases_", "").replace("_", " ").capitalize(), "textos",
                        (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip()
                        + tr(" Las marcas como [o|a] eligen la forma del protagonista."), grupo=tr("Frases")))
    return campos


ESQUEMAS = {
    "ajuste_suplantacion": {"titulo": tr("El disfraz de policía y la placa robada: números y frases"),
                            "resumen": lambda d: tr("Placa en el {v} por ciento de los agentes").format(v=d.get("placa_prob", 75)), "campos": _campos_ajuste()},
}
SECCIONES = [("suplantacion", tr("El disfraz de policía y la placa robada: números y frases"), "ajuste_suplantacion")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    if any(s[0] == "suplantacion" for s in secciones):
        return
    pos = next((k for k, x in enumerate(secciones) if x[0] == "policia_golpes"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
