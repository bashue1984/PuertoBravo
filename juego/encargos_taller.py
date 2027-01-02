"""Qué encargos entran en tu propio taller (menus_taller.Turno).

- Sin la máquina que pide un trabajo, ese coche no entra: no se te ofrece algo que no puedes hacer. De vez en cuando se
  oye lo que se ha perdido por no tenerla, con lo que habría dejado (opción «Encargos que pierdes en tu taller»). Los
  que ya trajo tu grúa esperan en la puerta hasta que la compres.
- Un coche que ya habías aceptado y no puedes hacer se devuelve sin castigo: ni nota ni fama.
- Los clientes piden también piezas mejores: inyectores, bomba de gasolina, latiguillos metálicos y bomba de freno, que
  son los niveles altos de sus mejoras y pagan más (opción «Los clientes piden piezas mejores»).

Los números y las frases, en negocios_ampliar.json (ajuste_encargos_taller)."""
from . import talleres as T
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr

AJ = Ajustes("ajuste_encargos_taller", {"perdido_pct": 35, "nivel_alto_pct": 30, "nivel_mas_pct": 45, "nivel_minutos_pct": 15}, {
    "frases_perdido": [tr("Antes ha preguntado alguien por otro trabajo: {trabajo}. Necesitas {maquina} y no lo tienes: se ha ido a otro taller, y eran {euros}.")],
    "frases_devuelto": [tr("Le explicas que aquí no lo puedes hacer y le devuelves el coche. Lo entiende: no cuenta en tu contra.")],
}, cero=("perdido_pct", "nivel_alto_pct", "nivel_mas_pct", "nivel_minutos_pct"))


def se_puede(turno, a):
    """¿Están en el taller las máquinas que pide este trabajo?"""
    return not a["requiere"] or turno.tiene(a["requiere"])


def falta(turno):
    """La máquina que le falta al coche que tienes entre manos, con su nombre; vacío si no falta ninguna."""
    c = turno.coche
    if turno.propio is None or turno.suelto or turno.con_caja or not c or c.get("red") or c["fase"] == "diagnostico" or se_puede(turno, c["averia"]):
        return ""
    return maquina_txt(c["averia"]["requiere"])


def maquina_txt(ident):
    m = T.maquina(ident)
    n = m["nombre"] if m else ident
    return n[:1].lower() + n[1:]


def devolver(turno):
    """El coche que no puedes hacer vuelve con su dueño, sin nota y sin fama."""
    turno.son("cliente_contento", vol=0.4)
    return (AJ.frase("frases_devuelto", turno.rng) + " " + turno._fin_coche(contar=None)).strip()


def perdido(turno):
    """De vez en cuando, y una vez por turno: el trabajo que se ha ido por no tener la máquina."""
    modo = turno.p.cfg["taller_perdidos"]
    if turno.propio is None or turno.suelto or turno.con_caja or turno.perdido_dicho or modo == "no":
        return ""
    if modo != "siempre" and turno.rng.random() * 100 >= AJ("perdido_pct"):
        return ""
    lista = [a for a in T.AVERIAS if a["clase"] in ("grande", "chapa", "tuneo") and a["requiere"] and not turno.tiene(a["requiere"])]
    if not lista:
        return ""
    turno.perdido_dicho = True
    a = turno.rng.choice(lista)
    return AJ.frase("frases_perdido", turno.rng, trabajo=a["trabajo"].lower(), maquina=maquina_txt(a["requiere"]), euros=euros(a["precio"]))


def de_nivel(a, n):
    """El trabajo de tuneo que pide un cliente para el nivel n: su pieza y sus pasos, y, desde el segundo, más caro y más largo."""
    x = T.averia_nivel(a, n)
    niv = a.get("niveles") or []
    if not niv or n <= 1:
        return x
    d = niv[min(len(niv), n) - 1]
    return dict(x, precio=d["precio"] or int(round(a["precio"] * (1 + (n - 1) * AJ("nivel_mas_pct") / 100.0))),
                minutos=int(a["minutos"] * (1 + (n - 1) * AJ("nivel_minutos_pct") / 100.0)),
                trabajo=d["trabajo"] or x["trabajo"], sintomas=d["sintomas"] or x["sintomas"])


def elegir(turno, lista):
    """Uno de los trabajos que pueden entrar, al azar; en los que tienen niveles, también cuál pide."""
    rng = turno.rng
    con_niveles = [a for a in lista if len(a.get("niveles") or []) > 1]
    mejores = turno.propio is not None and turno.p.cfg["taller_niveles"]
    if mejores and con_niveles and lista[0]["clase"] == "tuneo" and rng.random() * 100 < AJ("nivel_alto_pct"):
        a = rng.choice(con_niveles)
        return de_nivel(a, rng.randint(2, len(a["niveles"])))
    a = rng.choice(lista)
    if not a.get("niveles"):
        return a
    n = rng.randint(1, len(a["niveles"]))
    return de_nivel(a, n) if mejores else T.averia_nivel(a, n)


def opciones(si_no, lista_p, D):
    """Las dos opciones, en Vida, reputación y consecuencias (opciones_mas.py)."""
    return [lista_p("taller_perdidos", tr("Encargos que pierdes en tu taller"),
                    {"a_veces": tr("se dicen de vez en cuando"), "siempre": tr("se dicen en cada turno"), "no": tr("no se dicen")},
                    tr("En tu taller solo entran los trabajos que puedes hacer con tus máquinas. Con esto te enteras de lo que se va a otro taller por no tener el elevador o la cabina, "
                       "y de lo que habría dejado. Cámbialo con las flechas izquierda y derecha."), depende="vida_talleres"),
            si_no("taller_niveles", tr("Los clientes piden piezas mejores"),
                  tr("En tu taller, algunos clientes que vienen a tunear quieren inyectores, bomba de gasolina, latiguillos metálicos o una bomba de freno nueva, y pagan más que por lo básico. "
                     "Con no, todos pagan lo mismo, como antes."), depende="vida_talleres")]
