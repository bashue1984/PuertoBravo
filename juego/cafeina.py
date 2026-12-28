"""El café, el té y las bebidas energéticas contra el sueño (1.8.4, foro).

Con la vida realista (necesidades.py) solo dormir quitaba el sueño. Ahora lo que lleva cafeína (el campo «cafeina» de cada
bebida de las cartas y de cada producto de las tiendas, en vida.json: un café vale 1, un té algo más de la mitad, una
bebida energética algo más de uno y medio, una pastilla de cafeína 2) quita un poco de sueño y, durante un rato, hace
que vuelva más despacio. No sustituye a dormir: por debajo de un mínimo (suelo) ya no quita nada.

Se toma como la comida y la bebida: en la barra de un bar, una cafetería, una churrería o la máquina expendedora, y lo
que se compra en el súper, la gasolinera o el bazar se lleva encima y se toma desde el inventario. La cafeína se va del
cuerpo poco a poco (vida_media_horas). Tomar mucho tiene sus efectos: con bastante en el cuerpo, nervios y temblor de
pulso al apuntar; al dormir con ella encima, se descansa menos; y si te pasas mucho, el corazón: salud y ánimo. Si se
abusa, el cuerpo se acostumbra (tolerancia) y cada taza hace menos; baja sola unos días sin abusar.

La opción «Café y bebidas energéticas contra el sueño» (apagado | suave | normal | fuerte) dice cuánto hacen. Los números y
las frases están en data/datos/vida_cotidiana.json (sección cafeina).
"""
import math

from . import nucleo_estado
from .partida_local import local

from .i18n import tr
from .ajustes import Ajustes, quien_es

AJ = Ajustes("cafeina", {
    "quita_sueno": 10, "suelo": 25, "freno_minutos": 120, "freno_pct": 50, "vida_media_horas": 5,
    "nervios": 3, "temblor": 0.1, "insomnio": 2, "insomnio_pct": 50, "corazon": 6, "corazon_salud": 8, "corazon_animo": 6,
    "tolerancia_dosis": 5, "tolerancia_max": 60, "tolerancia_baja_dia": 8, "tolerancia_aviso": 35, "suave": 0.5, "fuerte": 1.5,
}, {
    "frases_despeja": [tr("Notas cómo te despejas.")],
    "frases_poco": [tr("Te sabe bien, pero con lo descansad[o|a] que estás apenas lo notas.")],
    "frases_tolerancia": [tr("Ya casi no te hace efecto: el cuerpo se ha acostumbrado. Unos días con menos café y volverá a despejarte.")],
    "frases_nervios": [tr("Te tiemblan las manos y no paras quiet[o|a]: demasiada cafeína. Así apuntas peor.")],
    "frases_corazon": [tr("El corazón te da un vuelco y luego se dispara. Te mareas: te has pasado mucho con la cafeína.")],
    "frases_insomnio": [tr("Das vueltas en la cama sin pegar ojo: la cafeína todavía corre por tu cuerpo. Descansas menos.")],
}, cero=("suelo", "freno_minutos", "freno_pct", "temblor", "insomnio_pct", "corazon_salud", "corazon_animo", "tolerancia_dosis", "tolerancia_max",
         "tolerancia_baja_dia", "quita_sueno"))

GRADOS = ("normal", "suave", "fuerte", "apagado")


def grado(p):
    try:
        v = p.cfg["cafeina"]
    except (KeyError, TypeError):
        v = "normal"
    return {"apagado": 0.0, "suave": AJ("suave"), "fuerte": AJ("fuerte")}.get(v, 1.0)


def activo(p):
    """¿Hace algo la cafeína? Con la vida realista (sin sueño no hay nada que quitar) y la opción encendida."""
    try:
        return grado(p) > 0 and p.vida_realista()
    except Exception:
        return False


def estado(p, q=None):
    """Lo que se guarda: {"cuerpo" (cafeína que llevas), "freno" (minuto hasta el que el sueño vuelve despacio),
    "tolerancia" (0 a 100), "nervios" y "aviso_tol" (ya dicho)}."""
    actor = p.j if q is None else q
    e = getattr(actor, "cafeina", None)
    if not isinstance(e, dict):
        e = actor.cafeina = {}
    if actor is not p.j:
        # En los saltos, el reloj global se actualiza después de varios tramos del cuerpo.
        e.setdefault("minuto", ahora(p))
    e.setdefault("cuerpo", 0.0)
    e.setdefault("freno", 0)
    e.setdefault("tolerancia", 0.0)
    e.setdefault("nervios", False)
    e.setdefault("aviso_tol", False)
    return e


def ahora(p):
    return p.dia * 1440 + p.reloj


def unidades(d):
    try:
        dosis = float((d or {}).get("cafeina", 0) or 0)
        return max(0.0, dosis) if math.isfinite(dosis) else 0.0
    except (TypeError, ValueError, OverflowError):
        return 0.0


def es_pastilla(d):
    """Lo que lleva cafeína y no se come ni se bebe: una pastilla."""
    return unidades(d) > 0 and not d.get("bebida") and d.get("tipo") != "bebida" and not float(d.get("hambre", 0) or 0) and not float(d.get("sed", 0) or 0)


# ====================================================================== tomarla
def tomar(p, d, q=None):
    """Te tomas algo con cafeína (un plato de una carta o un producto). Devuelve lo que se dice, con un espacio delante, o
    cadena vacía si no lleva o la opción está apagada."""
    u = unidades(d)
    if u <= 0 or not activo(p):
        return ""
    j = p.j if q is None else q
    jugador = j is p.j
    if not jugador and (not local(p) or j.salud <= 0 or j.muerto or getattr(j, "desaparecido", False)
                        or any(getattr(j, k, None) is not None for k in ("po_id", "pe_id", "id_red"))):
        return ""
    e = estado(p, j)
    g = grado(p)
    tol = max(0.0, min(100.0, float(e["tolerancia"])))
    eficacia = g * (1.0 - tol / 100.0)
    partes = []
    if j.sueno > AJ("suelo") and eficacia > 0:
        j.sueno = max(AJ("suelo"), j.sueno - AJ("quita_sueno") * u * eficacia)
        if jugador:
            partes.append(AJ.frase("frases_despeja"))
    elif jugador:
        partes.append(AJ.frase("frases_poco"))
    e["freno"] = int(max(float(e["freno"]), e.get("minuto", ahora(p))) + AJ("freno_minutos") * u * eficacia)
    e["cuerpo"] = float(e["cuerpo"]) + u
    e["tolerancia"] = min(AJ("tolerancia_max"), tol + AJ("tolerancia_dosis") * u)
    if e["tolerancia"] >= AJ("tolerancia_aviso") and not e["aviso_tol"]:
        e["aviso_tol"] = True
        if jugador:
            partes.append(AJ.frase("frases_tolerancia"))
    if e["cuerpo"] >= AJ("corazon"):
        dano = AJ("corazon_salud") * g
        if jugador:
            j.salud = max(1.0, j.salud - dano)
            p.cambiar_animo(-int(round(AJ("corazon_animo"))))
            p.son("latido", cat="interfaz", vol=0.8)
            partes.append(AJ.frase("frases_corazon"))
        else:
            j.salud -= min(max(0., j.salud - 1.), nucleo_estado.limitar_dano(p, j, dano))
        e["nervios"] = True
    elif e["cuerpo"] >= AJ("nervios") and not e["nervios"]:
        e["nervios"] = True
        if jugador:
            p.son("latido", cat="interfaz", vol=0.5)
            partes.append(AJ.frase("frases_nervios"))
    if not jugador:
        return ""
    j.stats["cafes"] = j.stats.get("cafes", 0) + 1
    return " " + quien_es(" ".join(x for x in partes if x))


# ====================================================================== con el paso del tiempo
def factor_sueno(p, q=None):
    """Cuánto sube el sueño despierto: menos mientras dura el efecto."""
    if not activo(p):
        return 1.0
    e = getattr(p.j if q is None else q, "cafeina", None)
    if isinstance(e, dict) and e.get("minuto", ahora(p)) < float(e.get("freno", 0)):
        return max(0.0, 1.0 - AJ("freno_pct") / 100.0 * min(1.0, grado(p)))
    return 1.0


def factor_descanso(p, q=None):
    """Cuánto descansa el sueño de verdad: menos con la cafeína todavía en el cuerpo. Lo dice al dormir."""
    if not activo(p):
        return 1.0
    e = getattr(p.j if q is None else q, "cafeina", None)
    if isinstance(e, dict) and float(e.get("cuerpo", 0)) >= AJ("insomnio"):
        if q is None or q is p.j:
            p.decir(quien_es(AJ.frase("frases_insomnio")))
        return max(0.05, 1.0 - AJ("insomnio_pct") / 100.0)
    return 1.0


def pasar(p, minutos, q=None):
    """La cafeína se va del cuerpo poco a poco."""
    actor = p.j if q is None else q
    e = getattr(actor, "cafeina", None)
    if not isinstance(e, dict):
        return
    if actor is not p.j:
        if not local(p):
            return
        antes = e.get("minuto", ahora(p))
        e["minuto"] = antes + max(0., minutos)
        dias = int(e["minuto"] // 1440 - antes // 1440)
        if dias:
            dia(p, actor, dias)
    if not float(e.get("cuerpo", 0) or 0):
        return
    e["cuerpo"] = float(e["cuerpo"]) * 0.5 ** (max(0.0, minutos) / max(1.0, AJ("vida_media_horas") * 60.0))
    if e["cuerpo"] < 0.05:
        e["cuerpo"] = 0.0
    if e["cuerpo"] < AJ("nervios"):
        e["nervios"] = False


def temblor(p, q=None):
    """Lo que resta a la puntería el pulso que tiembla (negativo), o 0."""
    if not activo(p):
        return 0.0
    e = getattr(p.j if q is None else q, "cafeina", None)
    if isinstance(e, dict) and float(e.get("cuerpo", 0) or 0) >= AJ("nervios"):
        return -AJ("temblor")
    return 0.0


def dia(p, q=None, dias=1):
    """A medianoche, la tolerancia baja si no abusas."""
    e = getattr(p.j if q is None else q, "cafeina", None)
    if not isinstance(e, dict):
        return
    e["tolerancia"] = max(0.0, float(e.get("tolerancia", 0) or 0) - dias * AJ("tolerancia_baja_dia"))
    if e["tolerancia"] < AJ("tolerancia_aviso") / 2.0:
        e["aviso_tol"] = False


def estado_txt(p):
    """Para la tecla V: si vas con el café encima."""
    if not activo(p):
        return ""
    e = getattr(p.j, "cafeina", None)
    if not isinstance(e, dict):
        return ""
    c = float(e.get("cuerpo", 0) or 0)
    if c >= AJ("nervios"):
        return quien_es(tr(" Vas pasad[o|a] de cafeína: te tiembla el pulso."))
    if ahora(p) < float(e.get("freno", 0) or 0):
        return quien_es(tr(" El café todavía te tiene despiert[o|a]."))
    return ""


def ayuda_txt(p, d):
    """Para la ayuda F1 de lo que lleva cafeína."""
    if unidades(d) <= 0:
        return ""
    if not activo(p):
        return tr(" Lleva cafeína; contra el sueño solo hace algo con la vida realista y la opción del café encendida.")
    return tr(" Lleva cafeína: quita un poco de sueño y durante un rato vuelve más despacio. No sustituye a dormir, y tomar mucho pone nervioso.")


def opciones(lista_p, D):
    """La opción, junto a la vida realista (menus_juego.py)."""
    return [lista_p("cafeina", tr("Café y bebidas energéticas contra el sueño"),
                    {"normal": tr("normal"), "suave": tr("suave"), "fuerte": tr("fuerte"), "apagado": tr("apagado")},
                    tr("Con la vida realista, el café, el té, las bebidas energéticas y las pastillas de cafeína quitan un poco de sueño y, durante un rato, hacen que vuelva "
                       "más despacio. No sustituyen a dormir: si ya estás descansad[o|a], apenas hacen nada. Se toman en la barra de los bares, las cafeterías, las churrerías "
                       "y las máquinas expendedoras, y lo que compras en el súper, la gasolinera o el bazar lo llevas encima y te lo tomas desde el inventario, como la comida. "
                       "Tomar mucho tiene sus efectos: nervios y temblor de pulso al apuntar, dormir peor con la cafeína en el cuerpo y, si te pasas mucho, el corazón, que "
                       "te quita salud y ánimo. Si abusas, el cuerpo se acostumbra y cada vez hace menos, hasta que pasan unos días. La tecla V dice si vas con el café encima. "
                       "Con normal, que es lo de serie, como se ha dicho; suave, la mitad; fuerte, la mitad más; apagado, el café solo quita la sed, como antes. "
                       "Cámbialo con las flechas izquierda y derecha."),
                    depende="vida_realista")]
