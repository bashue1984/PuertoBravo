"""Esquema del editor para los turnos de cocinero y de camarero que se juegan (data/datos/vida_honrada.json): los números y
las frases, la carta y la clientela (juego/turnos_base.py)."""
from juego.i18n import tr
from juego import turnos_base
from .esquema_vida_honrada import _campos, c

_PCT = tr("Por ciento, de 0 a 100.")
_FACIL, _NORMAL, _DIFICIL = tr("Con dificultad fácil."), tr("Con dificultad normal."), tr("Con dificultad difícil.")


def _tres(clave, etiqueta, minimo, maximo):
    return {f"{clave}_{d}": (f"{etiqueta}, {n}", a, minimo, maximo) for d, n, a in (("facil", tr("en fácil"), _FACIL), ("normal", tr("en normal"), _NORMAL), ("dificil", tr("en difícil"), _DIFICIL))}


_NUM = {
    **_tres("mesas", tr("Mesas de un turno"), 1, 30), **_tres("platos", tr("Cocinero: platos por comanda, como mucho"), 1, 10),
    **_tres("personas", tr("Camarero: personas por mesa, como mucho"), 1, 8), **_tres("carta", tr("Camarero: cosas que tiene la carta del día"), 2, 40),
    "paciencia_comanda": (tr("Cocinero: segundos que espera una comanda"), tr("Más los de cada plato."), 5, 600), "paciencia_plato": (tr("Cocinero: segundos de más por cada plato"), "", 5, 600),
    "paciencia_mesa": (tr("Camarero: segundos que espera una mesa en cada paso"), tr("Pedir, que le sirvas y que le cobres."), 5, 600),
    "entra_cada": (tr("Cada cuántos segundos entra otra mesa"), "", 5, 600), "tarda_cocina": (tr("Camarero: segundos que tarda la cocina"), "", 0, 600),
    "tardan_comer": (tr("Camarero: segundos que tardan en comer"), "", 0, 600), "paciencia_facil_pct": (tr("La paciencia en fácil, en por ciento"), "", 10, 1000),
    "paciencia_dificil_pct": (tr("La paciencia en difícil, en por ciento"), "", 10, 1000), "reloj_mucho_pct": (tr("Los relojes con el doble de tiempo, en por ciento"), "", 100, 1000),
    "preguntar_pct": (tr("Camarero: paciencia que gasta volver a preguntar"), _PCT, 0, 100), "sin_sal_pct": (tr("Cocinero: probabilidad de que lo pidan sin sal"), _PCT, 0, 100),
    "nota_plato_normal": (tr("Cocinero: nota de un plato con un fallo"), _PCT, 0, 100), "nota_quemado": (tr("Cocinero: nota más baja de un plato servido"), _PCT, 0, 100),
    "nota_error": (tr("Nota que quita cada error"), _PCT, 0, 100), "nota_aviso": (tr("Nota que quita impacientarse"), _PCT, 0, 100),
    "bien_desde": (tr("Nota desde la que una mesa sale contenta"), _PCT, 1, 100), "regular_desde": (tr("Nota desde la que una mesa sale regular"), _PCT, 1, 100),
    "nota_buena": (tr("Camarero: nota desde la que te felicitan"), _PCT, 1, 100), "nota_mala": (tr("Camarero: nota por debajo de la que se quejan"), _PCT, 1, 100),
    "propina_pct": (tr("Camarero: propina, en por ciento de la cuenta"), "", 0, 100), "propina_desde": (tr("Camarero: nota desde la que dejan propina"), _PCT, 1, 100),
    "horas": (tr("Camarero: horas de la jornada"), "", 1, 24),
}
_FRASES = {
    "frases_cocina": (tr("Cocinero: al empezar"), ""), "frases_comanda": (tr("Cocinero: llega una comanda"), "{mesa}, {cliente}, {platos}"), "frases_sin_sal": (tr("Cocinero: la piden sin sal"), ""),
    "frases_quemado": (tr("Cocinero: el plato se ha quemado"), ""), "frases_plato": (tr("Cocinero: un plato listo, y quedan más"), ""), "frases_sale": (tr("Cocinero: sale la comanda"), "{mesa}, {opina}"),
    "frases_sala": (tr("Camarero: al empezar"), "{lugar}"), "frases_mesa": (tr("Camarero: se sienta una mesa"), "{mesa}, {cliente}"), "frases_lista": (tr("Camarero: la comanda está lista"), "{mesa}"),
    "frases_cuenta": (tr("Camarero: piden la cuenta"), "{mesa}"), "frases_llevas": (tr("Camarero: llevas la comanda"), "{mesa}"), "frases_leer_bien": (tr("Camarero: la nota está bien"), ""),
    "frases_leer_mal": (tr("Camarero: la nota está mal"), "{pide}"), "frases_servido": (tr("Camarero: el plato era suyo"), ""), "frases_no_mio": (tr("Camarero: el plato no era suyo"), "{quien}"),
    "frases_mal_comanda": (tr("Camarero: la comanda estaba mal apuntada"), "{mesa}"), "frases_cobras": (tr("Camarero: cobras"), "{euros}, {mesa}, {opina}"),
    "frases_cobras_mas": (tr("Camarero: les cobras de más"), ""), "frases_cobras_menos": (tr("Camarero: les cobras de menos"), "{total}, {falta}"),
    "frases_aviso": (tr("Una mesa se impacienta"), "{mesa}"), "frases_se_van": (tr("Una mesa se va sin esperar más"), "{mesa}"), "frases_ultima": (tr("No queda nadie"), ""),
    "frases_fin_sala": (tr("Camarero: fin del turno"), "{bien}, {total}, {hora}"), "frases_nota_buena": (tr("Camarero: te felicitan"), ""), "frases_nota_mala": (tr("Camarero: se quejan"), ""),
}
_SONIDO = tr("Nombres de sonidos del juego, uno por línea; suena uno al azar.")
_LISTAS = {
    "tipos_sala": (tr("Camarero: en qué tipos de lugar se trabaja"), tr("Uno por línea: comida, bar, taberna, pizzeria.")),
    "sonidos_comanda": (tr("Sonido: llega una comanda"), _SONIDO), "sonidos_mesa": (tr("Sonido: se sienta una mesa"), _SONIDO), "sonidos_listo": (tr("Sonido: la comanda está lista"), _SONIDO),
    "sonidos_nota": (tr("Sonido: apuntas algo"), _SONIDO), "sonidos_cobro": (tr("Sonido: cobras"), _SONIDO),
    "gente_h": (tr("Quién se sienta: hombres"), tr("Uno por línea, como se dice: «el hombre de la barba».")), "gente_m": (tr("Quién se sienta: mujeres"), tr("Una por línea, como se dice: «la mujer de las botas».")),
}

ESQUEMAS = {
    "ajuste_turnos_hosteleria": {"titulo": tr("Los turnos de cocinero y de camarero: números y frases"), "resumen": lambda d: tr("{n} mesas en normal").format(n=d.get("mesas_normal", 4)),
                                 "campos": _campos(turnos_base.AJ, _NUM, _FRASES, _LISTAS)},
    "plato_turno": {"titulo": tr("Algo de la carta"), "resumen": lambda d: d.get("nombre", d.get("id", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Cómo se dice"), req=True, ayuda=tr("En minúscula y sin artículo: «sopa del día».")),
        c("fuego", tr("Cómo se cocina"), "opcion", tr("Las bebidas solo las sirve el camarero."), ops=[("hervir", tr("A la olla")), ("freir", tr("A la sartén")), ("no", tr("Sin fuego")), ("", tr("Es una bebida: no se cocina"))], defecto=""),
        c("precio", tr("Precio"), "entero", tr("En euros."), minimo=1, maximo=10000, defecto=5)]},
    "cliente_turno": {"titulo": tr("Clientela de los turnos"), "resumen": lambda d: d.get("nombre", d.get("id", "?")), "campos": [
        c("id", tr("Identificador"), req=True), c("nombre", tr("Quiénes son"), req=True, ayuda=tr("Como se dice: «una familia con niños».")),
        c("peso", tr("Cuánto abunda"), "entero", minimo=1, maximo=1000, defecto=5), c("paciencia_pct", tr("Su paciencia, en por ciento"), "entero", minimo=10, maximo=1000, defecto=100),
        c("propina_pct", tr("Su propina, en por ciento de la normal"), "entero", minimo=0, maximo=1000, defecto=100),
        c("contento", tr("Lo que hacen si van contentos"), "textos", tr("Una por línea; se dice una al azar.")), c("enfado", tr("Lo que hacen si no"), "textos", tr("Una por línea; se dice una al azar."))]},
}
SECCIONES = [("ajuste_turnos_hosteleria", tr("Los turnos de cocinero y de camarero: números y frases"), "ajuste_turnos_hosteleria"),
             ("carta_turnos", tr("Los turnos de cocinero y de camarero: la carta"), "plato_turno"), ("clientes_turnos", tr("Los turnos de cocinero y de camarero: la clientela"), "cliente_turno")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "ajuste_puesto_mercado"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
