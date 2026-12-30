"""Paso de resultados de los juegos clásicos a la bolsa de patrocinios."""
from . import ingresos_juegos


def clasificar(a, b):
    return "victoria" if a > b else "empate" if a == b else "derrota"


def cobrar(p, nombre, resultado, *, deporte=True, rival=None, anio=None, aurora=False):
    # Los juegos antiguos no comparten el interruptor exclusivo del festival.
    if (not nombre or resultado not in ("victoria", "empate", "derrota")
            or ingresos_juegos._modo(p) != "todos"
            or (resultado == "derrota" and p.truco("practicar_al_perder"))):
        return ""
    return ingresos_juegos.liquidar(p, nombre, resultado, deporte=deporte, rival=rival, anio=anio, aurora=aurora)


def partida(p, ctx, resultado, juego, *, mesa=False):
    """Solo finales sin apuesta. Un reto en línea ya se liquidará por su propia vía."""
    if (not juego or resultado == "abandona" or ctx.get("desafio") or ctx.get("apuesta")
            or ctx.get("practica") or ctx.get("patrocinado") or ingresos_juegos._modo(p) != "todos"):
        return ""
    rival = ctx.get("rival")
    nombre = juego.get("nombre")
    final = {"gana": "victoria", "pierde": "derrota", "empate": "empate"}.get(resultado)
    if not mesa:
        if ctx["juego"] == "pruebas":
            # El juego clásico llama «solo» a los puestos del segundo en adelante.
            if not ctx.get("puesto_circuito"):
                return ""
            final = "victoria" if ctx["puesto_circuito"] == 1 else "derrota"
            rival = ctx.get("rival_circuito")
        elif ctx["juego"] not in ("billar", "dardos", "bolos", "golf", "tenis", "pulsos"):
            return ""
    if not final:
        return ""
    ctx["patrocinado"] = True
    return cobrar(p, nombre, final, deporte=not mesa, rival=rival)
