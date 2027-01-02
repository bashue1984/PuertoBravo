"""Puertas de justicia en una misma acera, sin trasladar la prisión."""
import math


def puertas(mapa):
    """La cárcel y la comisaría reales, y la posición del depósito sin lugar ficticio."""
    fila = getattr(mapa, "_puertas_justicia", None)
    if fila and all(mapa.lugares.get(l.id) is l for l in fila[:2]):
        return fila
    return None


def _fila(m, prision, comisaria, guardadas):
    """Tres entradas en una misma acera, también si la prisión está en un extremo."""
    ejes = [(1, 0), (0, 1)]
    if prision.get("lado") in ("E", "O"):
        ejes.reverse()
    vecinos = [(l.x, l.y) for l in m.lugares_todos.values() if l not in (prision, comisaria)]
    for dx, dy in ejes:
        def punto(d):
            return prision.x + dx * d, prision.y + dy * d

        for paso in (20, 18, 16):
            for a, b in ((-1, 1), (1, 2), (-1, -2)):
                fila = (punto(a * paso), punto(b * paso))
                if (any(math.dist(p, v) < 15 for p in fila for v in vecinos)
                        or any(math.dist(p, v) < 6 for p in fila for v in guardadas)):
                    continue
                inicio = min(0, a, b) * paso
                if all(m.superficie(*punto(i)) == "acera" for i in range(inicio, inicio + 2 * paso + 1)):
                    return fila
    return None


def preparar(p, guardadas=None):
    """Los mapas se reutilizan. Deshacer la fila local antes de entrar en un servidor."""
    en_red = getattr(p, "en_servidor", False) or getattr(p.app, "enlace", None) is not None
    for m in p.mapas.values():
        previa = getattr(m, "_puertas_justicia", None)
        if previa:
            previa[1].x, previa[1].y = m._comisaria_anterior
            del m._puertas_justicia, m._comisaria_anterior
        if en_red or m.tipo != "ciudad":
            continue
        prision = next((l for l in m.lugares.values() if l.id == "mf_prision" or l.tipo in ("prision", "carcel")), None)
        comisaria = next((l for l in m.lugares.values() if l.tipo == "comisaria"), None)
        if prision is None or comisaria is None:
            continue
        fila = _fila(m, prision, comisaria, (guardadas or {}).get(m.id, ()))
        if fila:
            m._comisaria_anterior = comisaria.x, comisaria.y
            (comisaria.x, comisaria.y), deposito = fila
            m._puertas_justicia = prision, comisaria, deposito
