"""Los intereses del banco (1.8.5). Opción «intereses_banco» (Opciones, Vida, reputación y consecuencias).

Antes el banco daba cada medianoche el medio por ciento de lo que tenías, o el uno con mucho prestigio, sin tope y
compuesto: con días de 48 minutos, el dinero se doblaba solo en unos meses de juego y no hacía falta hacer nada. Ahora,
de serie, el interés va por tramos (menos cuanto más tienes) y tiene un tope al día; el prestigio alto lo sube un poco.

- «realistas», lo de serie: por tramos y con tope.
- «generosos»: como antes de la 1.8.5, para quien lo prefiera.
- «no»: el banco no da intereses.

Lo llama Extras.cobrar_banco cada medianoche. Lo que te da se dice en el parte de la noche («El banco te ha dado...»),
salvo con la opción «aviso_intereses» apagada, y el banco recuerda lo que te dio la última vez (j.banco_intereses, que se
guarda con la partida y con el personaje en línea). Los números y la frase están en los datos (evolucion.json, sección
intereses_banco).
"""
from .i18n import tr
from . import hacienda_local as HL
from .ajustes import Ajustes
from .formato import euros

AJ = Ajustes("intereses_banco", {
    "tramo_1": 20000, "tasa_1": 0.3, "tramo_2": 200000, "tasa_2": 0.1, "tasa_3": 0.0, "tope_dia": 300, "prestigio": 75, "prestigio_pct": 50,
    "antes": 0.5, "antes_prestigio": 1.0,
}, {
    "frases_cobrados": [tr("El banco te ha dado {euros} de intereses.")],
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
    if saldo <= 0 or not HL.intereses(p):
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


def avisar(p):
    try:
        return bool(p.cfg["aviso_intereses"])
    except (KeyError, TypeError, AttributeError):
        return True


def cobrados(p, n):
    """El banco acaba de dar n euros: se apunta y se dice (a medianoche, dentro del parte de la noche)."""
    p.j.banco_intereses.ultimo = int(n)
    p.j.banco_intereses.dia = int(getattr(p, "dia", -1))
    HL.interes_pagado(p, n)
    if avisar(p):
        p.decir(AJ.frase("frases_cobrados", euros=euros(int(n))))


def ultimo_txt(p):
    """Lo que dice el banco de sus últimos intereses."""
    e = p.j.banco_intereses
    if not HL.intereses(p):
        return tr("Los intereses bancarios están suspendidos en este municipio.")
    if modo(p) == "no":
        return tr("Intereses: este banco no da intereses. Se cambia en Opciones, Vida, reputación y consecuencias")
    if e.ultimo <= 0:
        return tr("Intereses: todavía no te ha dado ninguno. Los da cada medianoche si tienes dinero en la cuenta")
    hace = int(getattr(p, "dia", e.dia)) - int(e.dia)
    if hace <= 0:
        return tr("Intereses: esta medianoche te ha dado {euros}").format(euros=euros(e.ultimo))
    if hace == 1:
        return tr("Intereses: la última vez te dio {euros}, ayer").format(euros=euros(e.ultimo))
    return tr("Intereses: la última vez te dio {euros}, hace {n} días").format(euros=euros(e.ultimo), n=hace)


def opciones(lista_p, si_no):
    return [lista_p("intereses_banco", tr("Intereses del banco"),
                    {"realistas": tr("realistas, por tramos y con tope"), "generosos": tr("generosos, como antes"), "no": tr("sin intereses")},
                    tr("Lo que te da el banco cada medianoche por el dinero que tienes en él. Con realistas, que es lo de serie, el {t1} por ciento hasta {e1} euros, "
                       "el {t2} por ciento de ahí hasta {e2} y nada más allá, con un tope de {tope} euros al día; con mucho prestigio, la mitad más. Con generosos, como antes "
                       "de esta versión: el medio por ciento de todo, o el uno con mucho prestigio, sin tope, y el dinero se dobla solo en unos meses de juego. Con sin "
                       "intereses, el banco solo guarda.").format(t1=("%g" % AJ("tasa_1")).replace(".", ","), e1=AJ.entero("tramo_1"),
                                                                  t2=("%g" % AJ("tasa_2")).replace(".", ","), e2=AJ.entero("tramo_2"), tope=AJ.entero("tope_dia"))),
            si_no("aviso_intereses", tr("Decir los intereses del banco"),
                  tr("Con sí, que es lo de serie, cada medianoche en que el banco te da intereses se dice en el parte de la noche, por ejemplo «El banco te ha "
                     "dado 60 euros de intereses». Con no, se suman igual pero en silencio. Lo que te dio la última vez lo dice siempre el banco, junto al "
                     "saldo. También en línea."))]
