"""Pintadas en fachadas, postes y carrocerías. Solo se rocía a quien se elige."""
import math

from . import caos, defensa_propia, edificios, equipo_especial, estado_redes as ER
from . import implementos_montados, mundo as M, productos_limpieza, seleccion_robo
from . import trucos_armas, venta_lugares
from .entidades import Persona, Vehiculo
from .grafiti_vehiculos import marca as _marca
from .i18n import tr


def _dibujo(n):
    return (tr("una estrella azul"), tr("un rayo amarillo"), tr("una calavera roja"),
            tr("un ancla verde"))[n - 1]


def carroceria(v):
    n = _marca(getattr(v, "grafiti", None))
    return tr(" Hay un grafiti en la carrocería, {dibujo}.").format(dibujo=_dibujo(n)) if n else ""


def _calle(p, alcance):
    """Las señales están en los cruces reales, la pared en el borde de la manzana."""
    m = p.mundo
    if m.tipo in ("mar", "recinto", "interior") or not hasattr(m, "bloque"):
        return
    x, y = p.pos()
    cruce = m.cruce(x, y, M.ACERA + alcance)
    if cruce:
        i, j = cruce
        dx, dy = abs(i * M.B - x), abs(j * M.B - y)
        d = min(math.hypot(dx, dy), math.hypot(dx - M.CALZADA, dy - M.CALZADA))
        if d <= alcance:
            nombre = tr("señal de {calle} con {avenida}").format(calle=m.calles[j], avenida=m.avenidas[i])
            yield d, f"poste:{i}:{j}", nombre
    i, j = m.bloque(x, y)
    if m.bloques.get((i, j), "pared") != "pared":
        return
    centro = M.B / 2
    borde = centro - M.ACERA
    dx = abs(x - (i * M.B + centro)) - borde
    dy = abs(y - (j * M.B + centro)) - borde
    d = math.hypot(max(0, dx), max(0, dy))
    if d <= alcance:
        cara = ("oeste" if x < i * M.B + centro else "este") if dx > dy else (
            "sur" if y < j * M.B + centro else "norte")
        yield d, f"pared:{i}:{j}:{cara}", tr("pared de la manzana")


def alrededor(p, lugar=None, *, calle=True):
    if not ER.disponible(p) or p.mundo.tipo in ("mar", "interior", "recinto"):
        return ""
    pintadas = ER.zona(p, crear=False).get("grafiti")
    if not isinstance(pintadas, dict) or not pintadas:
        return ""
    texto = ""
    if lugar and (n := _marca(pintadas.get("puerta:" + lugar.id))):
        texto = tr(" Hay un grafiti en la fachada, {dibujo}.").format(dibujo=_dibujo(n))
    if calle:
        for _, k, nombre in _calle(p, 4):
            if n := _marca(pintadas.get(k)):
                texto += tr(" En la {nombre} hay un grafiti, {dibujo}.").format(nombre=nombre, dibujo=_dibujo(n))
    return texto


def _alcanzable(p, a, q, *, elegido=False):
    if not seleccion_robo.registrada(p, q) or not equipo_especial.vision(p, p.j, q):
        return False
    if isinstance(q, Persona):
        if (q not in p.personas or getattr(q, "veh", None) or getattr(q, "rehen", False)
                or getattr(q, "inofensivo", False) or getattr(q, "ko", 0) > 0 or getattr(q, "reducido", False)
                or any(q in getattr(v, "pasajeros", ()) or q is getattr(v, "conductor", None) for v in p.vehiculos)):
            return False
    mapa = elegido and trucos_armas.activo(p, "alcance_mapa")
    return implementos_montados.blanco(p, a, mapa, elegido=q) is q


def _superficies(p, a):
    x, y = p.pos()
    limite = a["alcance"]
    if p.mundo.tipo not in ("mar", "recinto", "interior"):
        for l in p.mundo.lugares.values():
            d = math.hypot(l.x - x, l.y - y)
            if d <= limite and edificios.es_edificio(l):
                yield d, "puerta:" + l.id, l.nombre, venta_lugares.es_tuyo(p, l)
        for d, k, nombre in _calle(p, limite):
            yield d, k, nombre, False
    for v in p.vehiculos:
        d = v.dist(x, y)
        if d <= limite and _alcanzable(p, a, v):
            yield d, v, v.nombre, p.es_mio(v) or getattr(v, "propio", False)


def _destino(p, a):
    elegido, q = seleccion_robo.estado(p)
    if elegido:
        seleccion = p._seleccion_explicita
        liberado = seleccion.get("origen") == "q" and p.objetivo is None
        if seleccion.get("mapa") is p.mundo and not liberado:
            if isinstance(q, (Persona, Vehiculo)):
                if not _alcanzable(p, a, q, elegido=True):
                    return None
                return q, q.nombre, isinstance(q, Vehiculo) and (p.es_mio(q) or getattr(q, "propio", False))
            if (q is None or p.mundo.tipo in ("mar", "recinto", "interior")
                    or p.mundo.lugares.get(getattr(q, "id", None)) is not q or not edificios.es_edificio(q)
                    or math.dist(p.pos(), (q.x, q.y)) > a["alcance"]):
                return None
            return "puerta:" + q.id, q.nombre, venta_lugares.es_tuyo(p, q)
    superficie = min(_superficies(p, a), key=lambda fila: fila[0], default=None)
    return superficie[1:] if superficie else None


def _rociar(p, a, q):
    legitima = defensa_propia.iniciar(p, q)
    if not legitima:
        p.delito(3 if q.tipo == "policia" else 2, tr("rociar a alguien con pintura"), victima=q)
    p.son("tos", xy=(q.x, q.y), ref=4, maxd=35, vol=.8, tono=q.tono)
    # No se renueva la parálisis del gas pimienta. Puede defenderse mientras tose.
    antes, veces = getattr(q, "_pintura", (-1e9, 0))
    veces = veces + 1 if 0 <= p.t - antes <= a["cadencia"] + 1 else 1
    q._pintura = p.t, veces
    if veces >= 3 and not q.hostil and q.tipo not in ("aliado", "perro", "familiar") and not p._va_contigo(q):
        if q.tipo == "civil" and p.cfg["caos_reacciones"] == "huyen":
            p.asustar(q, 12, callar=True)
        else:
            caos._atacar_tu(q, q.arma)
            if legitima:
                q.provocado = False
            return tr("{nombre} tose y se lanza a por ti.").format(nombre=q.nombre)
    return tr("{nombre} tose por la pintura.").format(nombre=q.nombre)


def _pintar(p, blanco, nombre, propio):
    if isinstance(blanco, Vehiculo):
        n = _marca(getattr(blanco, "grafiti", None)) % 4 + 1
        blanco.grafiti = n
    else:
        zona = ER.zona(p)
        if not isinstance(zona.get("grafiti"), dict):
            zona["grafiti"] = {}
        n = _marca(zona["grafiti"].get(blanco)) % 4 + 1
        zona["grafiti"][blanco] = n
    if not propio:
        p.delito(1, tr("hacer pintadas en propiedad ajena"))
    return tr("Pintas {dibujo} en {nombre}.").format(dibujo=_dibujo(n), nombre=nombre)


def usar(p, a):
    destino = _destino(p, a)
    if not destino:
        p.decir(tr("Sin blanco a tu alcance. Acércate a una fachada, una señal o un vehículo. Con Q eliges a quién rociar."), True)
        return False
    if not productos_limpieza.gastar(p, "aerosol", "arma"):
        return False
    p.j.t_ataque = a["cadencia"]
    p.son("pistola_pintura", vol=.8)
    blanco, nombre, propio = destino
    texto = _rociar(p, a, blanco) if isinstance(blanco, Persona) else _pintar(p, blanco, nombre, propio)
    if a["usos"] == 1:
        p.j.arma = "punos"
        texto += tr(" Se acabó la pintura. Vuelves a los puños.")
    p.decir(texto, True)
    return True
