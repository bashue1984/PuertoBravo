"""Esquema del editor para la policía en los golpes (1.8.4, issue 90; data/datos/policia_golpes.json y
juego/policia_golpes.py): el cerco y el negociador, los medios para detenerte, cuándo disparan a matar, caer sin morir
y el castigo si te cogen, con todas sus frases."""
from juego.i18n import tr
from juego import policia_golpes


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_CERCO = tr("El cerco y el negociador")
_G_MEDIOS = tr("Los medios para detenerte")
_G_LETAL = tr("Cuándo disparan a matar")
_G_CASTIGO = tr("Caer y el castigo")
_G_OPC = tr("Los grados de las opciones")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUMEROS = {
    "asedio_radio": (tr("Metros del sitio del golpe dentro de los que te rodean"), _G_CERCO, tr("Si sigues así de cerca cuando llega la policía, empieza el cerco."), 1, 500),
    "asedio_salir": (tr("Metros a los que rompes el cerco"), _G_CERCO, tr("Si te alejas más, van a por ti."), 1, 1000),
    "asedio_llegada": (tr("Metros a los que tienen que estar los agentes para rodearte"), _G_CERCO, "", 1, 1000),
    "perimetro_m": (tr("Metros a los que se quedan los agentes del cerco"), _G_CERCO, tr("A cubierto y sin disparar."), 1, 200),
    "megafono_cada": (tr("Segundos entre los avisos del megáfono"), _G_CERCO, "", 1, 600),
    "negociador_min": (tr("Segundos hasta la primera llamada del negociador, como poco"), _G_CERCO, "", 0, 600),
    "negociador_max": (tr("Y como mucho"), _G_CERCO, "", 0, 600),
    "negociador_vuelve": (tr("Segundos hasta que vuelve a llamar si cuelgas"), _G_CERCO, "", 1, 600),
    "negociador_veces": (tr("Llamadas del negociador antes de entrar a por ti"), _G_CERCO, "", 1, 20),
    "rehenes_min": (tr("Rehenes en el sitio, como poco"), _G_CERCO, tr("La gente que se queda dentro: clientes y empleados."), 0, 20),
    "rehenes_max": (tr("Y como mucho"), _G_CERCO, "", 0, 20),
    "espray_alcance": (tr("Metros del espray de pimienta"), _G_MEDIOS, "", 0, 20),
    "espray_cada": (tr("Segundos entre dos rociadas"), _G_MEDIOS, "", 0.2, 60),
    "espray_punteria": (tr("Probabilidad de que te dé el espray, por ciento"), _G_MEDIOS, tr("Menos si vas agachado o a cubierto."), 0, 100),
    "espray_dano": (tr("Salud que quita el espray"), _G_MEDIOS, "", 0, 100),
    "espray_seg": (tr("Segundos con los ojos ardiendo"), _G_MEDIOS, "", 0, 60),
    "espray_frena": (tr("Velocidad a pie con los ojos ardiendo, por ciento"), _G_MEDIOS, "", 5, 100),
    "espray_fallo": (tr("Probabilidad de no poder apuntar con los ojos ardiendo, por ciento"), _G_MEDIOS, "", 0, 100),
    "taser_alcance": (tr("Metros del táser"), _G_MEDIOS, "", 0, 30),
    "taser_cada": (tr("Segundos entre dos disparos de táser"), _G_MEDIOS, "", 0.2, 60),
    "taser_punteria": (tr("Probabilidad de que te dé el táser, por ciento"), _G_MEDIOS, "", 0, 100),
    "taser_dano": (tr("Salud que quita el táser"), _G_MEDIOS, "", 0, 100),
    "taser_seg": (tr("Segundos en el suelo sin poder moverte"), _G_MEDIOS, tr("Mientras, si un agente llega a tu lado, te esposa."), 0, 60),
    "pelotas_alcance": (tr("Metros de las pelotas de goma"), _G_MEDIOS, "", 0, 100),
    "pelotas_cada": (tr("Segundos entre dos pelotas de goma"), _G_MEDIOS, "", 0.2, 60),
    "pelotas_punteria": (tr("Probabilidad de que te dé una pelota de goma de cerca, por ciento"), _G_MEDIOS, tr("De lejos, la mitad."), 0, 100),
    "pelotas_dano": (tr("Salud que quita una pelota de goma"), _G_MEDIOS, "", 0, 100),
    "pelotas_frena": (tr("Velocidad a pie tras una pelota de goma, por ciento"), _G_MEDIOS, "", 5, 100),
    "pelotas_frena_seg": (tr("Segundos que te frena una pelota de goma"), _G_MEDIOS, "", 0, 30),
    "esposar_seg": (tr("Segundos que tarda un agente en esposarte en el suelo"), _G_MEDIOS, "", 0.1, 30),
    "perro_cada": (tr("Segundos entre perros policía en un golpe"), _G_MEDIOS, tr("Salen antes que en una persecución cualquiera. Cero: ninguno."), 0, 600),
    "pinchos_cada": (tr("Segundos entre bandas de pinchos en un golpe"), _G_MEDIOS, tr("Cero: ninguna."), 0, 600),
    "nivel_letal": (tr("Nivel de búsqueda con el que llega la unidad especial y disparan a matar"), _G_LETAL, tr("Solo con la opción de las unidades especiales."), 1, 6),
    "custodia_salud": (tr("Salud con la que sales del hospital vigilado, por ciento"), _G_CASTIGO, "", 1, 100),
    "hospital_horas": (tr("Horas en el hospital vigilado"), _G_CASTIGO, "", 0, 240),
    "permanente_salvar": (tr("Con la muerte permanente, probabilidad de sobrevivir a un golpe sangriento, por ciento"), _G_CASTIGO,
                          tr("Cuando disparaban a matar: caes con heridas graves y acabas detenido en vez de muerto."), 0, 100),
    "multa_base": (tr("Multa de base sin juicio"), _G_CASTIGO, "", 0, 1000000),
    "multa_nivel": (tr("Multa de más por cada nivel de búsqueda"), _G_CASTIGO, "", 0, 1000000),
    "multa_pct": (tr("Y por ciento de lo que llevas encima"), _G_CASTIGO, "", 0, 100),
    "calabozo_horas": (tr("Horas de calabozo sin juicio"), _G_CASTIGO, "", 0, 720),
    "calabozo_nivel": (tr("Horas de más por cada nivel de búsqueda"), _G_CASTIGO, "", 0, 720),
    "robo_dias": (tr("Días de condena por el robo a mano armada"), _G_CASTIGO, tr("Con El juicio y la cárcel. Los atenuantes la rebajan."), 0, 365),
    "banda_dias": (tr("Días de más por la banda, si cogen a alguno contigo"), _G_CASTIGO, "", 0, 365),
    "rehenes_dias": (tr("Días de más por amenazar a los rehenes"), _G_CASTIGO, "", 0, 365),
    "agente_dias": (tr("Días de más por herir a un agente"), _G_CASTIGO, "", 0, 365),
    "fianza_pct": (tr("Fianza de un golpe, por ciento de la normal"), _G_CASTIGO, "", 0, 10000),
    "atenuante_entrega": (tr("Rebaja del robo por entregarte, por ciento"), _G_CASTIGO, tr("Al salir con las manos en alto o rendirte con Mayúsculas H."), 0, 100),
    "atenuante_rehenes": (tr("Rebaja del robo por soltar a los rehenes, por ciento"), _G_CASTIGO, "", 0, 100),
    "deposito_dias": (tr("Días que tu vehículo pasa en el depósito"), _G_CASTIGO, "", 0, 60),
    "deposito_precio": (tr("Lo que cuesta sacarlo del depósito"), _G_CASTIGO, "", 0, 1000000),
    "banda_radio": (tr("Metros a los que cogen contigo a los de tu banda"), _G_CASTIGO, "", 0, 500),
    "negociador_siempre": (tr("Probabilidad del negociador con la opción siempre, por ciento"), _G_OPC, "", 0, 100),
    "negociador_a_veces": (tr("Con a veces"), _G_OPC, "", 0, 100),
    "negociador_pocas": (tr("Con pocas veces"), _G_OPC, "", 0, 100),
    "dureza_blandas": (tr("Castigo más blando, por ciento del normal"), _G_OPC, "", 1, 1000),
    "dureza_duras": (tr("Castigo más duro, por ciento del normal"), _G_OPC, "", 1, 1000),
}
_DECIMALES = ("espray_cada", "taser_cada", "pelotas_cada", "pelotas_frena_seg", "esposar_seg")
_LISTAS = {
    "misiones_golpe": (tr("Misiones que son un golpe"), tr("Identificadores de misión, uno por línea: atraco_local, atraco_banco, asalto_proveedor o las de un mod.")),
    "misiones_sin_rehenes": (tr("Golpes sin rehenes"), tr("Identificadores de misión, uno por línea.")),
    "misiones_sin_caida": (tr("Golpes en los que caes como siempre si aún no hay policía"), tr("Identificadores de misión. En un asalto a un proveedor, sus matones no te detienen.")),
    "delitos_letales": (tr("Delitos que hacen que disparen a matar"), tr("El texto del delito, tal como lo dice el juego, uno por línea.")),
}
_HUECOS = {
    "frases_cerco": "{lugar}", "frases_rehenes": "{rehenes}", "frases_negociador": "{negociador}", "frases_negociador_vuelve": "{negociador}",
    "frases_negociador_tuya": "{negociador}", "frases_rehenes_sueltos": "{rehenes}, {negociador}", "frases_amenaza": "{negociador}",
    "frases_negarte": "{negociador}", "frases_asalto": "{negociador}", "frases_letal": "{motivo}", "motivo_delito": "{delito}",
    "frases_hospital": "{hospital}, {horas}", "frases_detenido": "{comisaria}, {lugar}", "frases_banda_presa": "{nombres}", "frases_delata": "{nombres}",
    "frases_no_delata": "{nombres}", "frases_deposito": "{vehiculo}, {dia}, {precio}", "frases_veh_requisado": "{vehiculo}",
    "frases_sin_juicio": "{horas}, {multa}", "cargo_robo": "{lugar}", "cargo_banda": "{n}", "prueba_robo": "{lugar}", "prueba_delator": "{n}",
}


_ETIQUETAS = {
    "frases_cerco": tr("Al rodearte la policía"), "frases_rehenes": tr("Los rehenes que quedan, tras el cerco"), "frases_megafono": tr("Lo que dice el megáfono"),
    "frases_rompes_cerco": tr("Al romper el cerco"), "frases_asalto": tr("Cuando entran a por ti tras negarte"),
    "frases_negociador": tr("La primera llamada del negociador"), "frases_negociador_vuelve": tr("Cuando vuelve a llamar"),
    "frases_negociador_tuya": tr("Cuando le llamas tú"), "frases_rehenes_sueltos": tr("Al soltar a los rehenes"), "frases_amenaza": tr("Al amenazar a los rehenes"),
    "frases_negarte": tr("Al negarte y colgar"), "frases_sales": tr("Al salir con las manos en alto"),
    "frases_espray": tr("Cuando te da el espray de pimienta"), "frases_taser": tr("Cuando te da el táser"), "frases_taser_falla": tr("Cuando falla el táser"),
    "frases_pelotas": tr("Cuando te da una pelota de goma"), "frases_cegado": tr("Al intentar apuntar con los ojos ardiendo"),
    "frases_aturdido": tr("Al intentar atacar tras el táser"), "frases_letal": tr("Cuando pasan a disparar a matar"),
    "motivo_disparas": tr("Por qué: has disparado a los agentes"), "motivo_herido": tr("Por qué: has herido a un agente"),
    "motivo_muerto": tr("Por qué: has matado a un agente"), "motivo_rehenes": tr("Por qué: has amenazado a los rehenes"),
    "motivo_explosivos": tr("Por qué: explosivos o fuego"), "motivo_rendicion": tr("Por qué: has atacado con las manos arriba"),
    "motivo_atropello": tr("Por qué: has atropellado a un agente"), "motivo_especial": tr("Por qué: llega la unidad especial"),
    "motivo_delito": tr("Por qué: otro delito de la lista"), "frases_caido": tr("Al caer herido o herida"),
    "frases_caido_grave": tr("Al sobrevivir a un golpe sangriento, con la muerte permanente"), "frases_hospital": tr("En el hospital vigilado"),
    "frases_detenido": tr("Al llegar a comisaría"), "frases_banda_presa": tr("Los de tu banda que cogen contigo"), "frases_delata": tr("Los que te delatan"),
    "frases_no_delata": tr("Los que no te delatan"), "frases_deposito": tr("Tu vehículo, al depósito"), "frases_veh_requisado": tr("Un vehículo que no es tuyo, requisado"),
    "frases_sin_juicio": tr("El castigo sin juicio"), "frases_con_juicio": tr("Cuando va al juez"), "cargo_robo": tr("El cargo del robo, en el juicio"),
    "cargo_banda": tr("El cargo de la banda"), "cargo_rehenes": tr("El cargo de amenazar a los rehenes"), "cargo_agente": tr("El cargo de herir a agentes"),
    "prueba_robo": tr("La prueba del robo"), "prueba_delator": tr("La prueba de quien te delata"),
    "atenuante_entrega": tr("Detrás del cargo, si te entregaste"), "atenuante_rehenes": tr("Detrás del cargo, si soltaste a los rehenes"),
}


def _etiqueta_frase(k):
    return _ETIQUETAS.get(k) or k.replace("frases_", "").replace("_", " ").capitalize()


def _campos_ajuste():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in policia_golpes.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = _NUMEROS[k]
        entero = float(serie).is_integer() and k not in _DECIMALES
        campos.append(c(k, e, "entero" if entero else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if entero else serie))
    for k in policia_golpes.AJ._l:
        if k in _LISTAS:
            e, ayuda = _LISTAS[k]
            campos.append(c(k, e, "textos", ayuda, grupo=tr("Listas")))
            continue
        huecos = _HUECOS.get(k, "")
        campos.append(c(policia_golpes.AJ.clave_lista(k), _etiqueta_frase(k), "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip()
                        + tr(" Las marcas como [o|a] eligen la forma del protagonista."), grupo=tr("Frases")))
    return campos


ESQUEMAS = {
    "ajuste_policia_golpes": {"titulo": tr("La policía en los golpes: números y frases"),
                              "listas_compartidas": {k: policia_golpes.AJ.clave_lista(k) for k in _NUMEROS if k in policia_golpes.AJ._l},
                              "resumen": lambda d: tr("Condena del robo: {v} días").format(v=d.get("robo_dias", 12)), "campos": _campos_ajuste()},
}
SECCIONES = [("policia_golpes", tr("La policía en los golpes: números y frases"), "ajuste_policia_golpes")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    if any(s[0] == "policia_golpes" for s in secciones):
        return
    pos = next((k for k, x in enumerate(secciones) if x[0] == "joyeria"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
