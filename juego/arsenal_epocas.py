"""Catálogo de reliquias ficticias. El identificador vincula cada una con su relato."""
from .i18n import tr


EPOCAS = {
    -4400000: "eco_origen", -300000: "eco_lago", -1200: "eco_bronce", 410: "eco_jano",
    1250: "eco_dragon", 1521: "eco_espejo", 1914: "eco_coro", 1939: "eco_aurora",
    1929: "eco_prisma", None: "eco_puerto",
}
IDS = tuple(EPOCAS.values())
LIMITES = {"alcance": 100, "radio": 30, "dano": 500, "maximo": 30, "cadencia": 60,
           "precio": 1000000, "cargas": 100, "precio_cargas": 1000000}


def ident(anio):
    if type(anio) is int:
        if 1914 <= anio <= 1918:
            return EPOCAS[1914]
        if 1939 <= anio <= 1945:
            return EPOCAS[1939]
    elif anio is not None:
        return None
    return EPOCAS.get(anio)


def fichas(p):
    filas = p.datos.get("arsenal_epocas")
    if not isinstance(filas, list):
        return
    for f in filas:
        if (not isinstance(f, dict) or f.get("id") not in IDS
                or not isinstance(f.get("nombre"), str) or not f["nombre"].strip()
                or not all(type(f.get(k)) is int and 1 <= f[k] <= tope for k, tope in LIMITES.items())):
            continue
        desc = tr("Reliquia ficticia. A pie, fija con Q a un enemigo visible. Al disparar con Espacio alcanza hasta {n} enemigos en un radio de {r} metros.").format(
            n=f["maximo"], r=f["radio"])
        yield dict(id=f["id"], nombre=tr(f["nombre"]), desc=desc, unidad=tr("carga de reliquia|cargas de reliquia"),
                   tipo="fuego", especial="historica", reliquia=True, proyectil_historico=True,
                   balas=f["cargas"], precio_balas=f["precio_cargas"], cargador=1,
                   sonido="trueno", sonido_recarga="amartillar", precision=1., ruido=2,
                   sin_silenciador=True, epoca="siempre", **{k: f[k] for k in LIMITES})
