"""Propagación horizontal por las calles y las puertas del mapa.

Las tablas (grupos de la mezcla, ecos, lluvia, suelas, locales que se oyen desde la calle y el murmullo de la gente)
están en data/datos/acustica.json, en cuatro secciones: ajustes_acustica, grupos_sonido, ecos_lugares y
suelas_sonido. Las lee mundo.cargar_datos(), como las demás, con los mods encima (por id) y protegidas en el juego
compilado, y las pone aquí con configurar(). Se cambian con el editor de mods. Todos los sonidos que nombran son de
serie y vienen en todos los packs. Las señales de orientación (catalogo_sonidos.es_orientacion) y las de «protegidos»
no se tapan, no se apagan con el oído amortiguado y no bajan en la mezcla: de ellas depende orientarse sin ver."""
import math
import os

from . import rutas
from .mundo import ACERA, B

SECCIONES = ("ajustes_acustica", "grupos_sonido", "ecos_lugares", "suelas_sonido")
GRUPOS = ("combate", "vehiculos", "dialogo")          # los que tienen su volumen en Opciones, Sonido y música
_DATOS = {}

# Lo de serie, por si unos datos antiguos o un mod no traen algo
SERIE = {
    "protegidos": [], "lluvia_cabina": "lluvia_cabina", "lluvia_suelo_duro": "lluvia_suelo", "lluvia_suelo_blando": "lluvia_charco",
    "lluvia_bajo_techo": "lluvia_chapa", "suelos_duros": ["calzada", "acera", "plaza"], "locales_distancia": 24,
    "locales_musica_sonido": "musica_local", "locales_charla_sonido": "charla", "locales_con_musica": [], "lugares_con_musica": [],
    "locales_con_charla": [], "gente_murmullo": "murmullo", "gente_huida": "grito", "gente_risa": "risa", "gente_risa_pct": 20,
    "callar_dentro": ["sirena"],
}


def configurar(d):
    """Pone las tablas con lo que traen los datos y los mods (mundo.cargar_datos). Lo que falte vale lo de serie."""
    aj = next((x for x in d.get("ajustes_acustica", []) if isinstance(x, dict)), {})
    t = {}
    for k, serie in SERIE.items():
        v = aj.get(k, serie)
        if isinstance(serie, list):
            v = [str(x) for x in v if str(x).strip()] if isinstance(v, list) else list(serie)
        elif isinstance(serie, (int, float)):
            try:
                v = max(0.0, float(v))
            except (TypeError, ValueError):
                v = serie
        else:
            v = str(v or serie)
        t[k] = v
    grupos = {}
    for g in d.get("grupos_sonido", []):
        if isinstance(g, dict) and g.get("id") and isinstance(g.get("prefijos"), list):
            grupos[str(g["id"])] = [str(p) for p in g["prefijos"] if str(p).strip()]
    ecos = {}
    for e in d.get("ecos_lugares", []):
        try:
            ecos[str(e["id"])] = (max(0.0, min(1.0, float(e["demora"]))), max(0.0, min(1.0, float(e["nivel"]))))
        except (KeyError, TypeError, ValueError):
            continue
    suelas = {str(s["id"]): str(s["sonido"]) for s in d.get("suelas_sonido", []) if isinstance(s, dict) and s.get("id") and s.get("sonido")}
    _DATOS.clear()
    _DATOS.update({
        "protegidos": t["protegidos"], "grupos": grupos, "ecos": ecos, "suelas": suelas, "callar_dentro": tuple(t["callar_dentro"]),
        "lluvia": {"cabina": t["lluvia_cabina"], "suelo_duro": t["lluvia_suelo_duro"], "suelo_blando": t["lluvia_suelo_blando"],
                   "bajo_techo": t["lluvia_bajo_techo"], "suelos_duros": t["suelos_duros"]},
        "fuga_locales": {"musica": t["locales_con_musica"], "lugares_con_musica": t["lugares_con_musica"], "charla": t["locales_con_charla"],
                         "musica_sonido": t["locales_musica_sonido"], "charla_sonido": t["locales_charla_sonido"], "distancia": t["locales_distancia"]},
        "multitud": {"murmullo": t["gente_murmullo"], "huida": t["gente_huida"], "risa": t["gente_risa"], "prob_risa": t["gente_risa_pct"] / 100.0},
    })


def datos():
    """Las tablas, como las dejó configurar(). Si aún no se han cargado los datos (una prueba suelta), se leen de
    acustica.json, que en el juego compilado está protegido (mundo._leer_json lo sabe abrir)."""
    if not _DATOS:
        from .mundo import _leer_json
        try:
            configurar(_leer_json(os.path.join(rutas.DATOS, "acustica.json")))
        except (OSError, ValueError):
            configurar({})
    return _DATOS


def protegido(nombre):
    """Una señal de orientación: suena siempre igual, sin acústica ni mezcla que la cambie."""
    from .catalogo_sonidos import es_orientacion
    return es_orientacion(nombre) or nombre in datos().get("protegidos", ())


def grupo_sonoro(nombre, categoria):
    for grupo, prefijos in datos().get("grupos", {}).items():
        if nombre.startswith(tuple(prefijos)):
            return grupo
    return categoria


def callar_dentro(nombre):
    """¿Es un bucle de la calle que se calla mientras estás en un interior con el mundo en pausa? Desde dentro la calle se
    oye por la puerta, pero con un menú abierto nada se mueve: una sirena se quedaría sonando fija delante de la puerta."""
    return nombre.startswith(datos().get("callar_dentro", ()))


def eco(sala):
    """(demora en segundos, nivel) del eco de un disparo en ese tipo de sitio, o None."""
    e = datos().get("ecos", {}).get(sala)
    return tuple(e) if e else None


def lluvia(cabina, suelo, bajo_techo=False):
    t = datos().get("lluvia", {})
    if bajo_techo:
        return t.get("bajo_techo", "lluvia_chapa")
    if cabina:
        return t.get("cabina", "lluvia_cabina")
    return t.get("suelo_duro", "lluvia_suelo") if suelo in t.get("suelos_duros", ()) else t.get("suelo_blando", "lluvia_charco")


def suela(tipo):
    s = datos().get("suelas", {})
    return s.get(tipo or "blanda", s.get("blanda", "suela_blanda"))


def fuga_local(lugar):
    """El sonido que sale por la puerta de un local, o None si ese local no se oye desde la calle. Un lugar de los
    datos puede pedir música («musica»: true, como la discoteca) o quitársela («sin_musica»: true)."""
    t = datos().get("fuga_locales", {})
    musical = lugar.tipo in t.get("musica", ()) or lugar.id in t.get("lugares_con_musica", ()) or lugar.get("musica")
    if musical and not lugar.get("sin_musica"):
        return t.get("musica_sonido", "musica_local")
    if musical or lugar.tipo in t.get("charla", ()):
        return t.get("charla_sonido", "charla")
    return None


def pared(mundo, a, b):
    """Primer punto sólido del segmento. Las alturas se resuelven en el llamante."""
    distancia = math.dist(a, b)
    pasos = max(1, math.ceil(distancia / 2.5))
    for i in range(1, pasos):
        t = i / pasos
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        if mundo.superficie(x, y) == "pared":
            return x, y
    return None


def trayectoria(mundo, oyente, fuente, coches, altura_oyente=0., altura_fuente=0.):
    """Punto aparente, ganancia directa y cantidad de filtrado."""
    d = math.dist(oyente, fuente)
    if d < 1 or mundo.tipo == "mar":
        return fuente, 1., 0.
    obstaculo = pared(mundo, oyente, fuente)
    if obstaculo:
        i, j = mundo.bloque(*obstaculo)
        esquinas = [(x, y) for x in (i * B + ACERA, (i + 1) * B - ACERA)
                    for y in (j * B + ACERA, (j + 1) * B - ACERA)]
        for esquina in sorted(esquinas, key=lambda p: math.dist(oyente, p) + math.dist(p, fuente)):
            longitud = math.dist(oyente, esquina) + math.dist(esquina, fuente)
            if longitud < d + 55 and not pared(mundo, oyente, esquina) and not pared(mundo, esquina, fuente):
                return esquina, .62 * d / max(d, longitud), .55
        return fuente, .24, .82
    dx, dy = fuente[0] - oyente[0], fuente[1] - oyente[1]
    cobertura = 0.
    for x, y in coches:
        t = ((x - oyente[0]) * dx + (y - oyente[1]) * dy) / (d * d)
        if not 1.8 < t * d < d - 1.8 or altura_oyente + t * (altura_fuente - altura_oyente) > 1.5:
            continue
        lateral = math.hypot(x - oyente[0] - t * dx, y - oyente[1] - t * dy)
        # Aproximación conservadora de la carrocería: borde suave dentro de su anchura.
        cobertura = max(cobertura, min(1., (.95 - lateral) / .55))
    return fuente, 1. - .32 * cobertura, .5 * cobertura


def imagen_fachada(mundo, origen):
    """Fuente virtual reflejada por la fachada cercana al disparo."""
    x, y = origen
    for distancia in (3, 6, 10, 16, 24):
        for dx, dy in ((distancia, 0), (-distancia, 0), (0, distancia), (0, -distancia)):
            if mundo.superficie(x + dx, y + dy) == "pared":
                return x + 2 * dx, y + 2 * dy
    return origen
