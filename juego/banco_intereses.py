"""Los intereses del banco (1.8.5). Opción «intereses_banco» (Opciones, Vida, reputación y consecuencias).

Antes el banco daba cada medianoche el medio por ciento de lo que tenías, o el uno con mucho prestigio, sin tope y
compuesto: con días de 48 minutos, el dinero se doblaba solo en unos meses de juego y no hacía falta hacer nada. Ahora,
de serie, el interés va por tramos (menos cuanto más tienes) y tiene un tope al día; el prestigio alto lo sube un poco.

- «realistas», lo de serie: por tramos y con tope.
- «generosos»: como antes de la 1.8.5, para quien lo prefiera.
- «no»: el banco no da intereses.

Lo llama Extras.cobrar_banco cada medianoche. Los números están en los datos (evolucion.json, sección intereses_banco).
"""
from .i18n import tr
from .ajustes import Ajustes

AJ = Ajustes("intereses_banco", {
    "tramo_1": 20000, "tasa_1": 0.3, "tramo_2": 200000, "tasa_2": 0.1, "tasa_3": 0.0, "tope_dia": 300, "prestigio": 75, "prestigio_pct": 50,
    "antes": 0.5, "antes_prestigio": 1.0,
}, cero=("tasa_1", "tasa_2", "tasa_3", "prestigio_pct"))

MODOS = ("realistas", "generosos", "no")


def modo(p):
    try:
        v = p.cfg["intereses_banco"]
    except (KeyError, TypeError, AttributeError):
        v = "realistas"
    return v if v in MODOS else "realistas"


def interes(p, saldo, prestigio):
    """Lo que da el banco esta medianoche por un saldo, en euros enteros."""
    if saldo <= 0:
        return 0
    m = modo(p)
    if m == "no":
        return 0
    if m == "generosos":
        return int(saldo * (AJ("antes_prestigio") if prestigio >= AJ("prestigio") else AJ("antes")) / 100.0)
    t1, t2 = AJ("tramo_1"), max(AJ("tramo_1"), AJ("tramo_2"))
    i = min(saldo, t1) * AJ("tasa_1") + max(0.0, min(saldo, t2) - t1) * AJ("tasa_2") + max(0.0, saldo - t2) * AJ("tasa_3")
    i /= 100.0
    if prestigio >= AJ("prestigio"):
        i *= 1 + AJ("prestigio_pct") / 100.0
    return int(min(i, AJ("tope_dia")))


def opciones(lista_p):
    return [lista_p("intereses_banco", tr("Intereses del banco"),
                    {"realistas": tr("realistas, por tramos y con tope"), "generosos": tr("generosos, como antes"), "no": tr("sin intereses")},
                    tr("Lo que te da el banco cada medianoche por el dinero que tienes en él. Con realistas, que es lo de serie, el {t1} por ciento hasta {e1} euros, "
                       "el {t2} por ciento de ahí hasta {e2} y nada más allá, con un tope de {tope} euros al día; con mucho prestigio, la mitad más. Con generosos, como antes "
                       "de esta versión: el medio por ciento de todo, o el uno con mucho prestigio, sin tope, y el dinero se dobla solo en unos meses de juego. Con sin "
                       "intereses, el banco solo guarda.").format(t1=("%g" % AJ("tasa_1")).replace(".", ","), e1=AJ.entero("tramo_1"),
                                                                  t2=("%g" % AJ("tasa_2")).replace(".", ","), e2=AJ.entero("tramo_2"), tope=AJ.entero("tope_dia")))]
