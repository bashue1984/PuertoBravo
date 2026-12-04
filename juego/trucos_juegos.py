"""Resultados de práctica: no cambian la jugada ni convierten una derrota en victoria."""
from .i18n import tr


def resultado(p, juego, gana, coste=0):
    """Se llama una vez al liquidar una partida. None es empate o juego sin rival."""
    if not p.truco("practicar_al_perder") or gana is None:
        return ""
    estado = p.tru().setdefault("resultados_juegos", {})
    cuenta = estado.setdefault(juego, {"victorias": 0, "practicas": 0})
    clave = "victorias" if gana else "practicas"
    cuenta[clave] = int(cuenta.get(clave, 0)) + 1
    if gana:
        return ""
    # Es una devolución, no dinero ganado: no infla las estadísticas de ingresos.
    coste = max(0, int(coste))
    p.j.dinero += coste
    return (tr("Cuenta como práctica. Recuperas {n} euros; no cuenta como derrota.").format(n=coste)
            if coste else tr("Cuenta como práctica, no como derrota."))


def abandono_menu(p, juego, estado, pendiente, coste):
    """Callback de cierre: una apuesta sin resolver se devuelve solo una vez."""
    if pendiente():
        texto = resultado(p, juego, False, coste())
        if texto:
            estado()
            p.decir(texto, True)


def resumen(p):
    resultados = p.tru().get("resultados_juegos", {})
    if not resultados:
        return ""
    victorias = sum(int(v.get("victorias", 0)) for v in resultados.values())
    practicas = sum(int(v.get("practicas", 0)) for v in resultados.values())
    return tr("Juegos: {victorias} victorias y {practicas} prácticas.").format(victorias=victorias, practicas=practicas)
