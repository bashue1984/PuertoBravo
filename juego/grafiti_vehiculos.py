"""El estado físico de una pintura no carga el sistema de combate."""


def marca(n):
    return n if type(n) is int and 1 <= n <= 4 else 0


def guardar(v, ficha):
    n = marca(getattr(v, "grafiti", None))
    if n:
        ficha["grafiti"] = n
    else:
        ficha.pop("grafiti", None)


def cargar(v, ficha):
    n = marca(ficha.get("grafiti"))
    if n:
        v.grafiti = n
    else:
        v.__dict__.pop("grafiti", None)
