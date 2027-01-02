"""Los asientos de un vehículo cuando se juega en línea: cuáles tiene, cuál toca y dónde está cada uno.

Este archivo está dos veces, igual byte a byte: juego/asientos_plan.py y servidor/asientos_plan.py (el servidor se instala
solo con su copia). Un cambio en uno se copia al otro (pruebas/test_asientos_enlinea.py).

Un asiento es un identificador que viaja por la red: «conductor», «delante_der» (el copiloto), «delante_centro»,
«detras_izq», «detras_der», «detras_centro», «fila3_izq»... y, en una moto, «moto» (detrás de quien conduce). Con las
plazas del vehículo, contando la de quien conduce, y cuántas van delante se sabe cuáles hay. Sin textos: los nombres
los pone el juego, en su idioma."""

import re

CONDUCTOR = "conductor"
_VALIDO = re.compile(r"conductor|moto\d{0,2}|(delante|detras|fila\d{1,2})_(izq|der|centro)")
MAX_PLAZAS = 60
VEL_PARADO = 3.0                                                 # en metros por segundo: por debajo, se sube y se cambia de sitio
METROS = 14.0                                                    # desde más lejos no se llega a la puerta
LADOS = {"izq": -0.9, "der": 0.9, "centro": 0.0}
LARGO_FILA = 1.4


def leer(crudo):
    """El asiento que llega por la red, o None si no es ninguno."""
    return crudo if isinstance(crudo, str) and _VALIDO.fullmatch(crudo) else None


def plazas_validas(crudo):
    """[plazas, delante, moto] que dice un juego, limpio; o None si no lo es."""
    if not isinstance(crudo, (list, tuple)) or len(crudo) != 3:
        return None
    for n in crudo:
        if isinstance(n, float) and n != n:
            return None
    try:
        plazas, delante = int(crudo[0]), int(crudo[1])
    except (TypeError, ValueError, OverflowError):
        return None
    plazas = max(1, min(MAX_PLAZAS, plazas))
    return [plazas, max(1, min(3, delante, plazas)), 1 if crudo[2] else 0]


def asientos(plazas, delante=2, moto=False):
    """Los asientos en los que puede ir alguien que no conduce, de delante atrás y de izquierda a derecha."""
    plazas = max(1, min(MAX_PLAZAS, int(plazas)))
    if moto:
        return ["moto" if k == 0 else "moto%d" % (k + 1) for k in range(plazas - 1)]
    delante = max(1, min(3, int(delante), plazas))
    out = ["delante_der"] if delante == 2 else ["delante_centro", "delante_der"] if delante == 3 else []
    quedan, fila = plazas - delante, 2
    while quedan > 0:
        nombre = "detras" if fila == 2 else "fila%d" % fila
        lados = ("centro",) if quedan == 1 else ("izq", "der") if quedan == 2 else ("izq", "centro", "der")
        out += [nombre + "_" + lado for lado in lados]
        quedan -= len(lados)
        fila += 1
    return out


def _orden(asiento):
    """Lo que se prefiere sin elegir: el copiloto, y luego, fila a fila, los de las puertas antes que el del centro."""
    fila, _, lado = asiento.partition("_")
    return fila_de(asiento), {"der": 0, "izq": 1, "": 0}.get(lado, 2)


def primero_libre(lista, ocupados, preferencia=""):
    """El primer asiento libre, o None. Con «delante» o «detras», primero los de esa parte."""
    libres = sorted((a for a in lista if a not in ocupados), key=_orden)
    if preferencia in ("delante", "detras"):
        libres.sort(key=lambda a: (fila_de(a) == 1) != (preferencia == "delante"))
    return libres[0] if libres else None


def fila_de(asiento):
    """1, la de quien conduce; 2, la de detrás; y así."""
    if asiento.startswith("moto"):
        return 2 if asiento == "moto" else int(asiento[4:] or 2)
    fila = asiento.partition("_")[0]
    if fila in ("conductor", "delante"):
        return 1
    return 2 if fila == "detras" else int(fila[4:])


def sitio(asiento, moto=False):
    """Dónde está un asiento respecto al centro del vehículo, en metros: (a la derecha, hacia delante)."""
    if moto or asiento.startswith("moto"):
        return 0.0, 0.2 if asiento == CONDUCTOR else 0.9 - 0.8 * fila_de(asiento)
    lado = -0.9 if asiento == CONDUCTOR else LADOS[asiento.partition("_")[2]]
    return lado, 0.4 - LARGO_FILA * (fila_de(asiento) - 1)


def gente(crudo, tope=12):
    """Quién más va en el vehículo de un jugador, de su propio mundo, limpio: {asiento: nombre}."""
    out = {}
    for f in crudo[:tope] if isinstance(crudo, list) else ():
        if isinstance(f, (list, tuple)) and len(f) == 2 and isinstance(f[1], str) and leer(f[0]) not in (None, CONDUCTOR):
            nombre = " ".join("".join(ch for ch in f[1] if ch.isprintable()).split())[:40]
            if nombre:
                out[f[0]] = nombre
    return out


def decidir(lista, pedido, mio, jugadores, otros, preferencia=""):
    """Lo que contesta quien arbitra a quien pide un asiento: (asiento, None, None) o (None, motivo, quién lo ocupa).
    «mio» es el que ya tiene, «jugadores» y «otros», {asiento: nombre} de quienes van dentro."""
    ocupados = dict(otros)
    ocupados.update(jugadores)
    if not pedido:
        a = primero_libre(lista, ocupados, preferencia)
        return (a, None, None) if a else (None, "lleno", None)
    if pedido not in lista:
        return None, "no_hay", None
    if pedido in ocupados and pedido != mio:
        return None, "ocupado", ocupados[pedido]
    return pedido, None, None
