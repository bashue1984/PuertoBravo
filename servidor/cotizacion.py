"""Las cuentas del mercado de casas, negocios, armas y vehículos (issue 171): una sola fórmula, la misma sin conexión y en
un servidor.

Este archivo está dos veces, igual byte a byte: juego/cotizacion.py y servidor/cotizacion.py (el servidor se instala solo
con su copia). Un cambio en uno se copia al otro; pruebas/test_215_issue171_mercado.py lo comprueba. Solo usa la
biblioteca de serie y vale para Python 3.8. No tiene textos para el jugador: los dice quien lo usa.

El precio de cada cosa en venta (un «activo») sale de

    precio = base x distrito x estado x indice, entre base x min_pct y base x max_pct

donde el índice es el de su categoría en su distrito, y se mueve así:

    objetivo = (1 + demanda - oferta) x ruido x sucesos x barrio de moda x demanda de los negocios del servidor

y cada día el índice va hacia el objetivo sin pasar de cambio_max_pct sobre el de la mañana. La demanda, la oferta y el
ruido vuelven poco a poco a lo normal y reciben cada día un empujón al azar (su volatilidad), que sale de una semilla: con
la misma semilla, los mismos días y las mismas señales, los mismos precios en cualquier máquina. Las señales (fiesta,
lluvia, temporal, combustible caro, mano dura, turistas, rebajas, escasez, el barrio de moda y el que decae) las pone quien
lleva el mercado: el juego con su mundo, el servidor con el suyo.

El estado que se guarda: {"dia": día de la última cuenta, "n": versión (sube con cada cambio), "ev": [sucesos activos],
"i": {"categoría|distrito": [índice, índice de la mañana, demanda, oferta, ruido, [índices de los últimos días]]}}.
"""
import random

CATEGORIAS = ("casa", "negocio", "arma", "vehiculo")
SENALES = ("fiesta", "lluvia", "tormenta", "combustible", "redada", "turistas", "rebajas", "escasez")
HISTORIA = 8                       # los índices de los últimos días que se recuerdan (para la tendencia de la semana)

# Lo de serie, y entre qué límites se acepta lo que digan los datos.
NUMEROS = {
    "cambio_max_pct": (4.0, 0.1, 50.0), "min_pct": (60.0, 1.0, 100.0), "max_pct": (160.0, 100.0, 1000.0), "vuelta_pct": (25.0, 0.0, 100.0),
    "demanda_max_pct": (30.0, 0.0, 90.0), "oferta_max_pct": (30.0, 0.0, 90.0), "dias_max": (30.0, 1.0, 365.0),
    "vol_casa": (0.6, 0.0, 20.0), "vol_negocio": (0.9, 0.0, 20.0), "vol_arma": (1.5, 0.0, 20.0), "vol_vehiculo": (1.0, 0.0, 20.0),
    "moda_pct": (6.0, -50.0, 50.0), "decae_pct": (-6.0, -50.0, 50.0),
}
MAX_EVENTOS, MAX_DISTRITOS, MAX_CATALOGO = 40, 200, 5000


def _num(v, serie, minimo, maximo):
    try:
        n = float(v)
    except (TypeError, ValueError):
        return serie
    if n != n:                                             # NaN
        return serie
    return max(minimo, min(maximo, n))


def parametros(numeros=None, eventos=None, distritos=None):
    """Los números, los sucesos y los distritos, comprobados. numeros: {clave: valor}; eventos: [{"id", "senal", "casa",
    "negocio", "arma", "vehiculo" (por ciento que suma o resta), "distritos": [...]}]; distritos: [{"id", "pct"}]."""
    numeros = numeros if isinstance(numeros, dict) else {}
    prm = {k: _num(numeros.get(k), s, a, b) for k, (s, a, b) in NUMEROS.items()}
    evs = []
    for e in (eventos if isinstance(eventos, list) else [])[:MAX_EVENTOS]:
        if not isinstance(e, dict) or not isinstance(e.get("id"), str) or e.get("senal") not in SENALES:
            continue
        evs.append({"id": e["id"][:40], "senal": e["senal"], "distritos": [str(x)[:40] for x in (e.get("distritos") or [])[:MAX_DISTRITOS]
                                                                         if isinstance(e.get("distritos"), list)],
                    "pct": {c: _num(e.get(c), 0.0, -80.0, 300.0) for c in CATEGORIAS}})
    prm["eventos"] = evs
    dist = {}
    for d in (distritos if isinstance(distritos, list) else [])[:MAX_DISTRITOS]:
        if isinstance(d, dict) and isinstance(d.get("id"), str):
            dist[d["id"][:40]] = _num(d.get("pct"), 100.0, 10.0, 1000.0)
    prm["distritos"] = dist
    return prm


def clave(cat, dist):
    return "%s|%s" % (cat, dist)


def activos_validos(lista):
    """Un catálogo que viene de fuera (el mundo que manda un juego al servidor): [[id, categoría, distrito, base], ...]."""
    out = []
    for a in (lista if isinstance(lista, list) else [])[:MAX_CATALOGO]:
        try:
            ident, cat, dist, base = str(a[0])[:80], str(a[1]), str(a[2])[:40], int(a[3])
        except (TypeError, ValueError, IndexError, KeyError):
            continue
        if cat in CATEGORIAS and 0 < base < 10 ** 9 and ident:
            out.append([ident, cat, dist, base])
    return out


def eventos_activos(prm, senales):
    return [e for e in prm["eventos"] if senales.get(e["senal"])]


def _objetivo(prm, cat, dist, ind, activos, senales):
    f = (1.0 + ind[2] - ind[3]) * ind[4]
    for e in activos:
        if not e["distritos"] or dist in e["distritos"]:
            f *= 1.0 + e["pct"][cat] / 100.0
    if cat in ("casa", "negocio"):
        if dist and senales.get("moda") == dist:
            f *= 1.0 + prm["moda_pct"] / 100.0
        elif dist and senales.get("decae") == dist:
            f *= 1.0 + prm["decae_pct"] / 100.0
    if cat == "negocio":
        f *= _num(senales.get("demanda_negocios"), 1.0, 0.5, 1.5)
    return max(0.05, f)


def _acotar(prm, objetivo, manana):
    c = prm["cambio_max_pct"] / 100.0
    return round(max(manana * (1 - c), min(manana * (1 + c), objetivo)), 5)


def _indice(est, k):
    ind = est["i"].get(k)
    if not isinstance(ind, list) or len(ind) < 6:
        ind = est["i"][k] = [1.0, 1.0, 0.0, 0.0, 1.0, []]
    return ind


def nuevo():
    return {"dia": None, "n": 0, "ev": [], "i": {}}


def comprobar(est):
    """Un estado guardado, en buen estado (uno de una partida vieja, o vacío, es uno nuevo)."""
    if not isinstance(est, dict) or not isinstance(est.get("i"), dict):
        return nuevo()
    est.setdefault("dia", None)
    est.setdefault("n", 0)
    est.setdefault("ev", [])
    return est


def _un_dia(est, dia, semilla, prm, senales, claves, presion):
    v = prm["vuelta_pct"] / 100.0
    dmax, omax = prm["demanda_max_pct"] / 100.0, prm["oferta_max_pct"] / 100.0
    activos = eventos_activos(prm, senales)
    for k in claves:
        cat, _, dist = k.partition("|")
        ind = _indice(est, k)
        vol = prm.get("vol_" + cat, 1.0) / 100.0
        rng = random.Random("%s-mercado-%s-%s" % (semilla, dia, k))
        ind[2] = max(-dmax, min(dmax, ind[2] * (1 - v) + rng.gauss(0.0, vol)))
        ind[3] = max(-omax, min(omax, ind[3] * (1 - v) + rng.gauss(0.0, vol) + float(presion.get(k, 0.0) or 0.0)))
        ind[4] = max(0.7, min(1.3, 1.0 + (ind[4] - 1.0) * (1 - v) + rng.gauss(0.0, vol)))
        ind[5] = (list(ind[5]) + [round(ind[0], 5)])[-HISTORIA:]
        ind[1] = ind[0]
        ind[0] = _acotar(prm, _objetivo(prm, cat, dist, ind, activos, senales), ind[1])
    est["dia"] = dia


def avanzar(est, dia, semilla, prm, senales, claves, presion=None):
    """Pone el mercado al día hasta `dia` (como mucho dias_max de golpe). Un estado nuevo empieza hoy, sin días atrás.
    Devuelve True si algo ha cambiado (y entonces sube la versión)."""
    est = comprobar(est)
    presion = presion or {}
    if est["dia"] is None:
        est["dia"] = dia
        return refrescar(est, prm, senales, claves) or True
    if dia <= est["dia"]:
        return refrescar(est, prm, senales, claves)
    desde = max(est["dia"] + 1, dia - int(prm["dias_max"]) + 1)
    for d in range(desde, dia + 1):
        _un_dia(est, d, semilla, prm, senales, claves, presion if d == dia else {})
    est["ev"] = [e["id"] for e in eventos_activos(prm, senales)]
    est["n"] = int(est.get("n", 0)) + 1
    return True


def refrescar(est, prm, senales, claves):
    """Durante el día: las señales han podido cambiar (empieza a llover, acaba una fiesta). Cada índice va hacia su objetivo
    de ahora sin salirse de lo que puede cambiar desde la mañana. Devuelve True si algo ha cambiado."""
    activos = eventos_activos(prm, senales)
    cambio = [e["id"] for e in activos] != list(est.get("ev") or [])
    for k in claves:
        cat, _, dist = k.partition("|")
        ind = _indice(est, k)
        nuevo_f = _acotar(prm, _objetivo(prm, cat, dist, ind, activos, senales), ind[1])
        if abs(nuevo_f - ind[0]) > 1e-6:
            ind[0] = nuevo_f
            cambio = True
    if cambio:
        est["ev"] = [e["id"] for e in activos]
        est["n"] = int(est.get("n", 0)) + 1
    return cambio


def factor(est, k):
    ind = est["i"].get(k)
    return float(ind[0]) if isinstance(ind, list) and ind else 1.0


def redondear(n, base):
    return int(round(n)) if base < 1000 else int(round(n / 10.0)) * 10


def precio(prm, est, ident_cat_dist_base, estado=1.0):
    """El precio de hoy de un activo [id, categoría, distrito, base]."""
    _, cat, dist, base = ident_cat_dist_base[:4]
    f = factor(est, clave(cat, dist)) * prm["distritos"].get(dist, 100.0) / 100.0 * max(0.05, float(estado))
    n = max(base * prm["min_pct"] / 100.0, min(base * prm["max_pct"] / 100.0, base * f))
    return max(1, redondear(n, base))


def cotizar(prm, est, catalogo):
    """{id: precio} de todo el catálogo."""
    return {a[0]: precio(prm, est, a) for a in catalogo}


def tendencia(est, k, dias=1):
    """Cuánto ha cambiado el índice, por ciento: desde ayer (dias=1) o desde hace una semana (dias=7)."""
    ind = est["i"].get(k)
    if not isinstance(ind, list) or len(ind) < 6:
        return 0.0
    hist = list(ind[5])
    antes = hist[-dias] if len(hist) >= dias else (hist[0] if hist else ind[1])
    return round((float(ind[0]) / max(0.01, float(antes)) - 1.0) * 100.0, 1)


def publico(est, claves):
    """Lo que se cuenta de los índices: {clave: [índice, tendencia del día, tendencia de la semana, demanda, oferta]}."""
    out = {}
    for k in claves:
        ind = est["i"].get(k)
        if isinstance(ind, list) and len(ind) >= 6:
            out[k] = [round(float(ind[0]), 4), tendencia(est, k, 1), tendencia(est, k, 7), round(float(ind[2]), 3), round(float(ind[3]), 3)]
    return out
