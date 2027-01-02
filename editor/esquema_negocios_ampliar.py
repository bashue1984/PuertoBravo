"""Esquema del editor para ampliar y llevar tus negocios (data/datos/negocios_ampliar.json): las máquinas e instalaciones
(juego/ampliar_negocios.py), la cabina de pintura y sus encargos (cabina_pintura.py), la cuenta de la noche
(cuenta_negocio.py), de dónde se paga (pagar_de.py), los ataúdes por teléfono (ataudes_distancia.py), los encargos de tu
taller (encargos_taller.py) y el precio de coste en tu gasolinera (gasolinera_propia.py)."""
from juego import ampliar_negocios, ataudes_distancia, cabina_pintura, cuenta_negocio, encargos_taller, gasolinera_propia, pagar_de
from juego.i18n import tr


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_PCT = tr("Por ciento, de 0 a 100.")
_EUROS = tr("En euros.")

# clave: (etiqueta, ayuda, mínimo, máximo)
_NUM = {
    "venta_pct": (tr("Lo que te dan al venderla de segunda mano"), tr("Por ciento de lo que costó."), 1, 100),
    "revision_dias": (tr("Cada cuántos días le toca revisión"), "", 1, 365),
    "revision_pct": (tr("Lo que cuesta una revisión"), tr("Por ciento de su precio."), 0, 100),
    "averia_suma_pct": (tr("Lo que sube el riesgo de avería cada día sin revisión"), _PCT, 0, 100),
    "averia_min_pct": (tr("Lo que cuesta arreglarla, como poco"), tr("Por ciento de su precio."), 1, 100),
    "averia_max_pct": (tr("Lo que cuesta arreglarla, como mucho"), tr("Por ciento de su precio."), 1, 100),
    "encargos_dia": (tr("Encargos de clientes que puedes pintar en un día"), "", 1, 20),
    "encargos_lista": (tr("Encargos que se ofrecen cada día"), "", 1, 20),
    "filtros_gasto": (tr("Lo que ensucia los filtros cada pintada"), tr("De 0 a 100. Empiezan en 100."), 0, 100),
    "filtros_sucios": (tr("Desde cuánto dejan caer polvo"), tr("De 0 a 100."), 1, 100),
    "filtros_resta": (tr("Nota que se pierde con los filtros sucios"), "", 0, 100),
    "filtros_precio": (tr("Precio de unos filtros nuevos"), _EUROS, 1, 100000),
    "mascarillas_caja": (tr("Mascarillas que trae una caja"), "", 1, 1000),
    "mascarillas_precio": (tr("Precio de una caja de mascarillas"), _EUROS, 1, 100000),
    "sin_mascarilla_salud": (tr("Salud que pierdes al pintar sin mascarilla"), "", 0, 99),
    "practica_bien": (tr("Práctica que da una pintada buena"), tr("De 0 a 100."), 1, 100),
    "practica_mal": (tr("Práctica que da una pintada que no queda bien"), tr("De 0 a 100."), 1, 100),
    "practica_ayuda": (tr("Nota que suma toda la práctica"), "", 0, 100),
    "nota_buena": (tr("Nota desde la que queda perfecto"), tr("De 0 a 100."), 1, 100),
    "nota_mala": (tr("Nota por debajo de la que queda mal"), tr("De 0 a 100."), 1, 100),
    "fama_bien": (tr("Fama del taller que da un encargo perfecto"), "", 1, 100),
    "fama_mal": (tr("Fama del taller que quita uno malo o a medias"), "", 1, 100),
    "propio_pintura_pct": (tr("Lo que gastas en pintura al pintar tu vehículo en la cabina"), tr("Por ciento de lo que cuesta hacerlo a mano."), 1, 100),
    "propio_minutos": (tr("Minutos que lleva pintar tu vehículo en la cabina"), "", 1, 1440),
    "refuerzo_pct": (tr("Lo que mejora la chapa si queda perfecto"), tr("Por ciento de la salud del vehículo."), 0, 100),
    "aviso_pct": (tr("Avisar si un negocio da menos de esta parte de lo suyo"), _PCT, 0, 100),
    "soborno_rastro": (tr("Lo que sube la sospecha al pagar un soborno desde el banco"), tr("Con cero, no deja rastro."), 0, 100),
    "plazo_horas": (tr("Horas que tarda un encargo normal"), "", 1, 240),
    "urgente_horas": (tr("Horas que tarda un encargo urgente"), "", 1, 240),
    "urgente_pct": (tr("Lo que cuesta de más si es urgente"), _PCT, 0, 500),
    "porte": (tr("El porte de cada encargo"), _EUROS, 0, 100000),
    "tope": (tr("Ataúdes de un mismo tipo que se encargan de una vez, como mucho"), "", 1, 1000),
    "flores_lote": (tr("Ramos de flores de cada lote"), "", 1, 1000),
    "perdido_pct": (tr("Probabilidad de que se diga lo que pierdes, en cada coche"), tr("Por ciento. Como mucho, una vez por turno."), 0, 100),
    "nivel_alto_pct": (tr("De los que vienen a tunear, cuántos piden una pieza mejor"), _PCT, 0, 100),
    "nivel_mas_pct": (tr("Lo que paga de más cada nivel"), tr("Por ciento sobre el precio del primero, si el nivel no dice el suyo."), 0, 1000),
    "nivel_minutos_pct": (tr("Lo que tarda de más cada nivel"), _PCT, 0, 1000),
    "litro_pct": (tr("Lo que pagas por litro en tu gasolinera"), tr("Por ciento de lo que paga un cliente."), 1, 100),
    "kwh_pct": (tr("Lo que pagas por la carga eléctrica en tu gasolinera"), tr("Por ciento de lo que paga un cliente."), 1, 100),
    "bidon_pct": (tr("Lo que pagas por un bidón en tu gasolinera"), tr("Por ciento de lo que paga un cliente."), 1, 100),
}

# clave: (cuándo se dice, huecos)
_FRASES = {
    "frases_compra": (tr("Encargas una ampliación"), "{local}, {cosa} y {dias}"),
    "frases_lista": (tr("Una ampliación empieza a funcionar"), "{local} y {cosa}"),
    "frases_averia": (tr("Una ampliación se avería"), "{local}, {cosa} y {euros}"),
    "frases_encargo": (tr("Una ampliación trae un encargo que no dice su propia frase"), "{local}, {cosa} y {euros}"),
    "frases_perfecto": (tr("La pintura queda perfecta"), ""),
    "frases_normal": (tr("La pintura queda bien"), ""),
    "frases_mal": (tr("La pintura queda mal"), ""),
    "frases_polvo": (tr("Los filtros sucios dejan polvo"), ""),
    "frases_sin_mascarilla": (tr("Pintas sin mascarilla"), ""),
    "frases_paga": (tr("El cliente paga"), "{cliente} y {euros}"),
    "frases_nada": (tr("Un negocio no da nada"), "{local} y {motivo}"),
    "frases_poco": (tr("Un negocio da mucho menos de lo suyo"), "{local}, {euros} y {motivo}"),
    "frases_de_los_dos": (tr("Pagas de lo que llevas y del banco"), "{total}, {mano} y {banco}"),
    "frases_del_banco": (tr("Pagas desde el banco"), "{total}"),
    "frases_no_llega": (tr("No te llega el dinero"), "{total}, {mano} y {banco}"),
    "frases_rastro": (tr("Un soborno sale del banco"), ""),
    "frases_pedido": (tr("Encargas ataúdes o flores"), "{local}, {que}, {euros} y {horas}"),
    "frases_llega": (tr("Llega lo encargado"), "{local} y {que}"),
    "frases_devuelto": (tr("Lo encargado ya no tiene dónde entregarse"), "{euros}"),
    "frases_perdido": (tr("Se va un trabajo por no tener la máquina"), "{trabajo}, {maquina} y {euros}"),
    "frases_devuelto_taller": (tr("Devuelves un coche que no puedes hacer"), ""),
}


def _campos(aj):
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in aj._n.items():
        e, ayuda, minimo, maximo = _NUM[k]
        campos.append(c(k, e, "entero", ayuda, minimo=minimo, maximo=maximo, defecto=int(serie)))
    for k in aj._l:
        e, huecos = _FRASES["frases_devuelto_taller" if k == "frases_devuelto" and aj is encargos_taller.AJ else k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip(), grupo=tr("Frases")))
    return campos


_AJUSTES = (("ajuste_ampliaciones", tr("Ampliar tus negocios: números y frases"), ampliar_negocios.AJ),
            ("ajuste_cabina", tr("La cabina de pintura: números y frases"), cabina_pintura.AJ),
            ("ajuste_cuenta_negocio", tr("La cuenta de tus negocios: números y frases"), cuenta_negocio.AJ),
            ("ajuste_pagos", tr("De dónde se pagan negocios y sobornos: números y frases"), pagar_de.AJ),
            ("ajuste_ataudes_distancia", tr("Ataúdes por teléfono: números y frases"), ataudes_distancia.AJ),
            ("ajuste_encargos_taller", tr("Los encargos de tu taller: números y frases"), encargos_taller.AJ),
            ("ajuste_gasolinera_propia", tr("Repostar en tu gasolinera: números"), gasolinera_propia.AJ))

ESQUEMAS = {k: {"titulo": titulo, "campos": _campos(aj)} for k, titulo, aj in _AJUSTES}
ESQUEMAS.update({
    "ampliacion_negocio": {"titulo": tr("Ampliación para un negocio"), "resumen": lambda d: tr("{nombre}: {euros} euros").format(nombre=d.get("nombre", "?"), euros=d.get("precio", 0)), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Cómo se llama"), req=True), c("desc", tr("Para qué sirve"), "largo", tr("Una frase corta.")),
        c("negocios", tr("En qué negocios se ofrece"), "textos", tr("Una clase por línea: todos, tienda, ropa, bar, club, taller, restaurante, general, hotel, gasolinera, gimnasio, granja, nave, cine, "
                                                                 "heladeria, funeraria, taxis, gruas... Vale la clase del negocio, la de su clientela o el edificio construido.")),
        c("precio", tr("Precio fijo"), "entero", _EUROS, minimo=0, maximo=10000000, defecto=1000),
        c("precio_dias", tr("Más estos días de lo que da de base el negocio"), "entero", tr("Así cuesta más en un negocio grande."), minimo=0, maximo=365, defecto=2),
        c("dias", tr("Días que tarda en montarse"), "entero", minimo=0, maximo=60, defecto=1),
        c("ingreso_pct", tr("Lo que sube lo que da el negocio"), "entero", tr("Por ciento."), minimo=0, maximo=500, defecto=0),
        c("ahorro", tr("Lo que ahorra cada día"), "entero", _EUROS, minimo=0, maximo=1000000, defecto=0),
        c("mantenimiento", tr("Lo que cuesta mantenerla cada día"), "entero", _EUROS, minimo=0, maximo=1000000, defecto=0),
        c("averia_pct", tr("Probabilidad de avería cada día"), "decimal", tr("Por ciento. Con cero, no se avería nunca."), minimo=0, maximo=100, defecto=0),
        c("encargo_pct", tr("Probabilidad de traer un encargo cada día"), "decimal", tr("Por ciento. Con cero, no trae."), minimo=0, maximo=100, defecto=0),
        c("encargo_min", tr("Lo que paga un encargo, como poco"), "entero", _EUROS, minimo=0, maximo=10000000, defecto=0),
        c("encargo_max", tr("Lo que paga un encargo, como mucho"), "entero", _EUROS, minimo=0, maximo=10000000, defecto=0),
        c("encargo", tr("Lo que se dice al traer un encargo"), "largo", tr("Huecos: {local}, {cosa} y {euros}."))]},
    "paso_cabina": {"titulo": tr("Un paso de pintar en la cabina"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": [
        c("id", tr("Identificador"), req=True, ayuda=tr("El de protegerse se llama mascarilla: sus opciones las pone el juego.")), c("nombre", tr("Cómo se llama"), req=True),
        c("ayuda", tr("Para qué es"), "largo"), c("sonido", tr("Cómo suena"), "sonido"),
        c("solo_completa", tr("Solo con la cabina completa"), "si_no", defecto=False),
        c("opciones", tr("Las formas de hacerlo"), "lista", sub="opcion_cabina")]},
    "opcion_cabina": {"titulo": tr("Una forma de hacer un paso"), "resumen": lambda d: str(d.get("texto", "?")), "campos": [
        c("texto", tr("Lo que se elige"), "largo", req=True), c("resta", tr("Nota que se pierde"), "entero", tr("Con cero, es la buena."), minimo=0, maximo=100, defecto=0),
        c("dice", tr("Lo que pasa"), "largo")]},
    "encargo_cabina": {"titulo": tr("Encargo de pintura"), "resumen": lambda d: tr("{nombre}: {euros} euros").format(nombre=d.get("nombre", "?"), euros=d.get("precio", 0)), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Qué hay que pintar"), req=True), c("cliente", tr("Quién lo trae, con su artículo")), c("desc", tr("Qué le pasa"), "largo"),
        c("precio", tr("Lo que paga si queda perfecto"), "entero", _EUROS, minimo=1, maximo=10000000, defecto=200),
        c("minutos", tr("Minutos que lleva"), "entero", minimo=15, maximo=1440, defecto=120),
        c("pintura", tr("Botes de pintura que gasta"), "entero", minimo=1, maximo=50, defecto=1)]},
})
SECCIONES = [(k, titulo, k) for k, titulo, _ in _AJUSTES] + [("ampliaciones_negocio", tr("Ampliaciones para tus negocios"), "ampliacion_negocio"),
                                                             ("pasos_cabina", tr("Pasos de la cabina de pintura"), "paso_cabina"),
                                                             ("encargos_cabina", tr("Encargos de la cabina de pintura"), "encargo_cabina")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "produccion_legal"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
