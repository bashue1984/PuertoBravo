"""Los cruces entre sistemas (1.8.6, issues 147 y 148): lo que un sistema le cuenta a otro.

Cada cruce es una función pequeña que lee un sistema y devuelve lo que otro necesita; los sistemas la llaman donde
deciden. Así el mundo es uno: el tiempo cuenta para los vuelos, las heridas para el trabajo, los antecedentes para el banco.
Todos van con la opción «Los sistemas se cruzan» (Opciones, Vida, reputación y consecuencias); con no, cada sistema va a su
aire, como antes.

- El tiempo y los vuelos: con temporal o niebla no sale ningún vuelo; con levante, salen con retraso y el billete vale más.
- Las heridas y el trabajo: con un brazo o una pierna herida no puedes hacer los oficios que piden estar en forma, y en los
  demás rindes menos (la paga baja).
- Los antecedentes y el banco: con antecedentes, el crédito sale más caro, y con alguno grave no te lo dan; los seguros
  cuestan más.
- La fama y tus negocios: con mucha fama en la calle, la gente de bien deja de ir a tus negocios con mostrador; con mucho
  prestigio, va más.
- La salud y el trabajo: estando malo, en una jornada de un oficio los casos salen peor.
- La contaminación y la salud: con el aire muy cargado, es más fácil ponerse malo.
- La catástrofe y el mar: el día del golpe no se puede salir con turistas ni comprar en la subasta.
- La pólvora y el maletero: si la ropa huele a pólvora, el registro del maletero también la encuentra.
- El directo y la fama: emitir en directo un golpe sube la fama en la calle.
- La huelga y los alquileres: con huelga de transporte, alquilar un coche cuesta el doble.

Los números están en los datos (evolucion.json, ajuste_cruces) y en el editor. Solo sin conexión.
"""
from . import contenido
from .i18n import tr
from .ajustes import Ajustes
from . import ciudad_mas

AJ = Ajustes("cruces", {
    "levante_precio": 1.3, "herida_paga": 0.7, "antecedente_interes": 5, "seguro_antecedentes": 1.5,
    "fama_alta": 70, "fama_resta": 0.1, "prestigio_alto": 70, "prestigio_suma": 0.1, "aire_enfermar": 1.5, "huelga_alquiler": 2.0,
}, {
    "frases_sin_vuelos": [tr("Con este tiempo no sale ningún vuelo. Prueba más tarde.")],
    "frases_retraso": [tr("Con el levante, los vuelos salen con retraso y los billetes suben.")],
    "frases_herida_oficio": [tr("Con {zona} herida no puedes trabajar de {oficio}.")],
    "frases_credito_no": [tr("Con antecedentes graves, el banco no te da crédito.")],
}, cero=("antecedente_interes", "fama_resta", "prestigio_suma"))
EN_FORMA = ("resistencia",)


def _cfg(p, k, serie=True):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


def activo(p):
    return _cfg(p, "cruces", True) is not False and contenido.permite(p, "cruces")


# ---------------------------------------------------------------------- el tiempo y los vuelos (menus_lugares.aeropuerto)
def vuelos(p):
    """("", factor de precio) si salen; (por qué no, 0) si no sale ninguno."""
    if not activo(p) or not hasattr(p, "cl_es"):
        return "", 1.0
    if p.cl_es("temporal") or p.cl_es("niebla"):
        return AJ.frase("frases_sin_vuelos"), 0.0
    if p.cl_es("levante"):
        return AJ.frase("frases_retraso"), AJ("levante_precio")
    return "", 1.0


# ---------------------------------------------------------------------- las heridas y el trabajo (oficios_jugados)
def herida_impide(p, o):
    """Lo que dice por qué no puedes trabajar de esto con una herida, o vacío."""
    if not activo(p):
        return ""
    zonas = getattr(getattr(p.j, "heridas", None), "zonas", {}) or {}
    if zonas and o.get("requisito_habilidad") in EN_FORMA:
        zona = tr("una pierna") if "pierna" in zonas else tr("un brazo")
        return AJ.frase("frases_herida_oficio", zona=zona, oficio=o.get("nombre", ""))
    return ""


def factor_paga(p):
    """Con una herida o estando malo, rindes menos."""
    if not activo(p):
        return 1.0
    f = 1.0
    if getattr(getattr(p.j, "heridas", None), "zonas", None):
        f *= AJ("herida_paga")
    try:
        if p.sis.salud.actual():
            f *= AJ("herida_paga")
    except AttributeError:
        pass
    return f


# ---------------------------------------------------------------------- los antecedentes y el banco (vida_mas)
def credito(p):
    """(por qué no, 0) o ("", interés de más por ciento)."""
    if not activo(p) or not hasattr(p, "hon_antecedentes"):
        return "", 0.0
    ant = p.hon_antecedentes()
    if any(a.get("g", 1) >= 3 for a in ant):
        return AJ.frase("frases_credito_no"), 0.0
    return "", AJ("antecedente_interes") * len(ant)


def factor_seguro(p):
    if not activo(p) or not hasattr(p, "hon_antecedentes"):
        return 1.0
    return AJ("seguro_antecedentes") if p.hon_antecedentes() else 1.0


# ---------------------------------------------------------------------- la fama, el prestigio y tus negocios (negocios_vivos)
def factor_negocio(p):
    if not activo(p):
        return 1.0
    f = 1.0
    if float(getattr(p.j, "reputacion", 0) or 0) >= AJ("fama_alta"):
        f *= 1 - AJ("fama_resta")
    if float(getattr(p.j, "ciudadania", 0) or 0) >= AJ("prestigio_alto"):
        f *= 1 + AJ("prestigio_suma")
    return f


# ---------------------------------------------------------------------- el aire y la salud (salud.py)
def factor_enfermar(p):
    if not activo(p):
        return 1.0
    try:
        aire = float(p.j.ciudad_mas.aire)
    except AttributeError:
        return 1.0
    return AJ("aire_enfermar") if aire >= ciudad_mas.AJ("contaminacion_mala") else 1.0


# ---------------------------------------------------------------------- la huelga y los alquileres (alquileres.py)
def factor_alquiler(p):
    if not activo(p):
        return 1.0
    try:
        return AJ("huelga_alquiler") if p.sis.mundo_vida.huelga_transporte() else 1.0
    except AttributeError:
        return 1.0


def opciones(si_no):
    return [si_no("cruces", tr("Los sistemas se cruzan"),
                  tr("Con sí, que es lo de serie, lo que pasa en un sistema cuenta en otro: el tiempo para los vuelos, las heridas para el trabajo, los antecedentes "
                     "para el crédito y los seguros, la fama y el prestigio para tus negocios, el aire para la salud, la huelga para los alquileres. Con no, cada uno va "
                     "a su aire, como antes."))]
