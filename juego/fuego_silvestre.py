"""Incendios del monte. El origen queda fijado al prender, nunca al acercarse un testigo."""
import math

from . import conservacion_urbana as CU, estado_redes as ER, entorno_activo
from . import emergencias_edificios as EE, riesgo_exterior as RE
from .i18n import tr


def habilitado(p):
    return (CU.activo(p) and CU.opcion(p, "incendios_campo") and entorno_activo.fenomenos(p) and CU.opcion(p, "danos_urbanos")
            and CU.opcion(p, "emergencias_edificios") and not CU.protegida(p)
            and p.mundo.tipo not in ("interior", "recinto", "mar"))


def suelo(p, x, y):
    return habilitado(p) and p.mundo.superficie(x, y) not in ("agua", "pared", "fuera")


def campo(p, x, y):
    if not suelo(p, x, y):
        return False
    return (p.mundo.tipo in ("pueblo", "campo", "rural", "bosque") or
            p.mundo.superficie(x, y) in ("hierba", "tierra", "bosque", "arena") or
            any(math.dist((x, y), ER.punto(p, k)) <= 24 for k in ("selva", "reserva_natural", "montana", "poblado")))


def _prender(p, x, y, nombre, origen, testigo, paso, intensidad=1):
    d = CU.datos(p)
    n = d.get("id_monte", 0) + 1
    clave = "monte:" + str(n)
    if not EE.incendio(p, clave, x, y, nombre):
        return False
    d["id_monte"] = n
    f = next(f for f in p.vc_fuegos if f.get("averia_urbana") == clave)
    f.update(fuente=origen, testigo=testigo, silvestre=paso, intensidad=intensidad,
             fuerza=f["fuerza"] * intensidad, t=max(45, f["t"]))
    EE.guardar_foco(p, f)
    return True


def colilla(p, x, y, actor, tipo="puro"):
    terreno = suelo if tipo in ("material", "mixto") and actor is p.j else campo
    if not terreno(p, x, y) or actor is None:
        return False
    yo = actor is p.j
    if not yo and (actor not in p.personas or actor.muerto):
        return False
    if math.dist(p.pos() if yo else (actor.x, actor.y), (x, y)) > 3:
        return False
    from . import riesgos_persistentes as RP
    src = RP.fuente(p, "player" if yo else actor)
    testigo = RP.mine_observed(p, x, y, 0.) if yo else True
    intensidad = 1
    if tipo in ("alcohol", "sustancia", "material", "mixto"):
        intensidad = 3 if tipo == "mixto" else 2
        nombre = tr("Incendio por restos inflamables abandonados")
    elif tipo in ("puro", "cigarrillo", "tabaco"):
        nombre = tr("Incendio por una colilla encendida")
    else:
        return False
    if not _prender(p, x, y, nombre, src, testigo, 6., intensidad):
        return False
    p.po_noticia(nombre)
    p.decir(nombre)
    return True


def natural(p, clave, seguro=False):
    if not habilitado(p):
        return False
    bosque = clave == "forestal"
    nombre = tr("Incendio forestal") if bosque else tr("Incendio de matorral")
    lugar = "selva" if bosque else "montana"
    x, y = ER.punto(p, lugar)
    # Ninguna causa, ni siquiera la de un arma o un accidente simultáneo.
    fuente = {"jugador": False, "autor": None, "proteger": False, "alcance": False}
    return _prender(p, x, y, nombre, fuente, False, 18. if seguro else 6.)


def _combustible(p, f, focos, usados):
    """Busca terreno seco junto al frente y evita volver sobre lugares ya quemados."""
    for i in range(12):
        a = (i + len(usados)) * math.pi / 6
        x, y = f["x"] + 11 * math.cos(a), f["y"] + 11 * math.sin(a)
        if p.mundo.superficie(x, y) in ("agua", "fuera", "pared"):
            continue
        if any(math.hypot(x - g["x"], y - g["y"]) < 8 for g in focos):
            continue
        if any(math.dist((x, y), xy) < 8 for xy in usados):
            continue
        return x, y


def paso(p, dt):
    fuegos = [f for f in p.vc_fuegos if "silvestre" in f]
    if not fuegos:
        CU._leer(p).pop("quemados", None)
        return
    if not habilitado(p):
        for f in fuegos:
            p.vc_apagar(f)
        return
    d = CU.datos(p)
    usados = d.setdefault("quemados", [])
    for f in fuegos:
        if f["silvestre"] < 0:
            continue
        f["silvestre"] = max(0, f["silvestre"] - dt)
        if f["silvestre"] or len(fuegos) >= 12:
            EE.guardar_foco(p, f)
            continue
        # Cada llama alimenta una sucesora. Todas se pueden apagar con los medios del juego.
        f["silvestre"] = -1
        EE.guardar_foco(p, f)
        xy = _combustible(p, f, fuegos, usados)
        if not xy or not _prender(p, *xy, f["nombre"], f["fuente"], f["testigo"], 6., f.get("intensidad", 1)):
            continue
        usados.append([f["x"], f["y"]])
        del usados[:-120]
        eco = ER.zona(p).get("ecologia")
        if eco and "bosque" in eco:
            eco["bosque"] = max(0, eco["bosque"] - 1)
        # Los inmuebles se evacúan al llegar el fuego. El daño a la red sigue la trayectoria.
        afectados = {}
        for k in CU.redes(p):
            if math.dist(xy, ER.punto(p, k)) <= 12:
                dano = CU.desgaste(p, k, 40 * f.get("intensidad", 1), "incendio")
                if dano:
                    afectados[k] = dano
        RE.aviso(p, "incendio", afectados)
        break
