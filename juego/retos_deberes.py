"""La misma pregunta comprobable para deberes ordinarios y correcciones."""
import random

from .i18n import tr


def crear(azar=None, anterior=None):
    azar = azar or random.Random()
    a, b = azar.randint(1, 9), azar.randint(1, 9)
    if isinstance(anterior, dict) and (a, b) == (anterior.get("a"), anterior.get("b")):
        b = b % 9 + 1
    valores = [a + b - 1, a + b, a + b + 1]
    azar.shuffle(valores)
    return {"a": a, "b": b, "valores": valores}


def valido(pregunta):
    return (isinstance(pregunta, dict)
            and all(type(pregunta.get(k)) is int and 1 <= pregunta[k] <= 9 for k in ("a", "b"))
            and isinstance(pregunta.get("valores"), list)
            and len(pregunta["valores"]) == 3
            and all(type(n) is int for n in pregunta["valores"])
            and set(pregunta["valores"]) == {pregunta["a"] + pregunta["b"] + n for n in (-1, 0, 1)})


def presentar(pregunta):
    if not valido(pregunta):
        return None
    a, b = pregunta["a"], pregunta["b"]
    return (tr("¿Cuánto es {a} más {b}?").format(a=a, b=b),
            [str(n) for n in pregunta["valores"]], pregunta["valores"].index(a + b))


def explicar(pregunta):
    a, b = pregunta["a"], pregunta["b"]
    pasos = ", ".join(str(n) for n in range(a + 1, a + b + 1))
    return tr("Empieza en {a} y añade {b} unidades: {pasos}. La respuesta correcta es {total}. Ahora prueba otra pregunta.").format(
        a=a, b=b, pasos=pasos, total=a + b)
