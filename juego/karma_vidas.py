"""Memoria de decisiones, sin denuncias, reputación ni efectos sobre la salud mental."""
import copy
import math

from . import ciclo_vida as C, espiritu, espiritu_estado as E, posesion_estado as PE
from .entidades import Persona
from .i18n import tr


# Una jornada de violencia no equivale a años de conducta repetida.
_DANO = {"agresion": 1, "robo": 2, "conquista": 3, "muerte": 3}
_BIEN = {"ayuda", "perdon", "rescate"}
_HORIZONTE = 20
_MINIMO = 10


def _activo(p):
    return (getattr(getattr(p, "app", None), "partida", None) is p
            and getattr(p.j, "comunidad", None) is not None and E.local(p))


def _numero(n):
    return n if type(n) in (int, float) and math.isfinite(n) and n >= 0 else 0


def avanzar(p, dias):
    """Días realmente transcurridos. Cambiar de época o cargar una partida no suma años."""
    if _numero(dias) and _activo(p):
        alma = E.datos(p)
        if "dias_karma" in alma:
            alma["dias_karma"] = _numero(alma["dias_karma"]) + dias


def renovar(anterior, nuevo):
    """Un miembro del núcleo conserva su historia aunque cambie de identidad física."""
    if isinstance(anterior.get("karma_vidas"), dict):
        nuevo["karma_vidas"] = copy.deepcopy(anterior["karma_vidas"])


def _propietario(p, q, crear=False):
    # El protagonista tiene una sola memoria entre épocas. Los demás tienen la suya.
    if q is None or q is p.j:
        return E.datos(p) or (espiritu.estado(p) if crear else {})
    if isinstance(q, dict):
        c = q.get("cuerpo", q)
        if not isinstance(c, dict) or not c.get("id"):
            return {}
        if c["id"] == (getattr(p.j, "ciclo_vida", {}) or {}).get("jugador", {}).get("id"):
            return _propietario(p, None, crear)
        return C.canonico(p, c) if crear else c
    if not isinstance(q, Persona):
        return {}
    return C.cuerpo(p, q) if crear else getattr(q, "ciclo_vida", None) or {}


def _filas(d, ano):
    filas = d.get("anos")
    if not isinstance(filas, list):
        return []
    return [f for f in filas if isinstance(f, list) and len(f) == 3 and type(f[0]) is int
            and ano - _HORIZONTE < f[0] <= ano and type(f[1]) is int and type(f[2]) is int
            and f[1] >= 0 and f[2] >= 0][-_HORIZONTE:]


def registrar(p, q=None, acto="ayuda"):
    """Máximo daño del día, una ayuda ordinaria y cada rescate confirmado por su misión."""
    if not _activo(p) or acto not in _DANO and acto not in _BIEN:
        return False
    if isinstance(q, Persona) and PE.dirigido(p, q):
        q = p.j
    titular = _propietario(p, q, crear=True)
    if not titular:
        return False
    alma = E.datos(p) or espiritu.estado(p)
    dia = int(_numero(alma.setdefault("dias_karma", 0)))
    ano = int(dia // C.ANIO)
    d = titular.get("karma_vidas")
    if not isinstance(d, dict):
        d = titular["karma_vidas"] = {"inicio": dia}
    if d.get("dia") != dia:
        d.update(dia=dia, dano_hoy=0, ayuda_hoy=False)
    dano = _DANO.get(acto, 0)
    if dano:
        previo = _numero(d.get("dano_hoy"))
        if previo >= dano:
            return False
        d["dano_hoy"] = dano
        cambio = 0, int(dano - previo)
    elif acto == "rescate":
        cambio = 2, 0
    else:
        if d.get("ayuda_hoy"):
            return False
        d["ayuda_hoy"] = True
        cambio = 1, 0
    filas = _filas(d, ano)
    if not filas or filas[-1][0] != ano:
        filas.append([ano, 0, 0])
    filas[-1][1] += cambio[0]
    filas[-1][2] += cambio[1]
    d["anos"] = filas
    return True


def dano(p, victima, cantidad):
    if cantidad > 0 and victima.salud > cantidad:
        violencia(p, p.j, victima)


def violencia(p, autor, victima, acto="agresion"):
    """Solo el autor material. Una posesión forzosa no es decisión de la víctima."""
    if autor is p.j:
        autor = getattr(p, "_cm_autor_npc", None) or p.j
        if autor is p.j and (getattr(p, "_tr_area_contexto", None) or {}).get("jugador") is False:
            return False
    if (autor is None or autor is victima or not _activo(p)
            or any(getattr(q, "inofensivo", False) or getattr(q, "deportivo", False) for q in (autor, victima))
            or (getattr(autor, "crisis_cotidiana", None) or {}).get("tipo") == "espiritu"):
        return False
    if autor is not p.j and not isinstance(autor, Persona):
        autor = getattr(autor, "conductor", None)
    if (autor is None or autor is victima or getattr(autor, "tipo", "") in ("animal", "perro", "perro_policia")):
        return False
    return registrar(p, autor, acto)


def _resumen(p, q):
    if _activo(p):
        d = _propietario(p, q).get("karma_vidas")
        if isinstance(d, dict):
            dia = int(_numero(E.datos(p).get("dias_karma")))
            filas = _filas(d, int(dia // C.ANIO))
            bien = sum(f[1] for f in filas)
            mal = sum(f[2] for f in filas)
            tiempo = dia - _numero(d.get("inicio"))
            if tiempo >= _MINIMO * C.ANIO:
                return bien, mal, sum(f[1] > f[2] for f in filas), sum(f[2] > f[1] for f in filas)
            return bien, mal, 0, 0
    return 0, 0, 0, 0


def saldar(p):
    """Las deudas ya cumplidas dejan de atraer influencias. Se conserva el bien de cada año."""
    d = E.datos(p).get("karma_vidas")
    if not isinstance(d, dict):
        return 0
    ano = int(_numero(E.datos(p).get("dias_karma")) // C.ANIO)
    filas = _filas(d, ano)
    deuda = sum(f[2] for f in filas)
    d["anos"] = [[a, bien, 0] for a, bien, mal in filas]
    d["dano_hoy"] = 0
    d["saldado"] = int(_numero(d.get("saldado"))) + deuda
    return deuda


def balance(p, q=None):
    bien, mal, _, _ = _resumen(p, q)
    return bien - mal


def destino(p, q=None):
    bien, mal, positivos, negativos = _resumen(p, q)
    if positivos >= _MINIMO and bien > mal:
        return "cielo"
    if negativos >= _MINIMO and mal > bien:
        return "infierno"
    return "libre"


def riesgo(p, q=None):
    """Fracción de vulnerabilidad antes de aplicar las protecciones personales."""
    bien, mal, _, negativos = _resumen(p, q)
    if negativos < _MINIMO or bien >= mal:
        return 0.
    return (negativos - _MINIMO + 1) / (_HORIZONTE - _MINIMO + 1) * (mal - bien) / mal


def descripcion(p, q=None):
    bien, mal, _, _ = _resumen(p, q)
    texto = tr("Karma: {saldo}. Ayuda y rescates: {bien}. Daño: {mal}.").format(saldo=bien - mal, bien=bien, mal=mal)
    rumbo = destino(p, q)
    if rumbo == "cielo":
        return texto + " " + tr("La ayuda sostenida durante años acerca esta vida al cielo.")
    if rumbo == "infierno":
        return texto + " " + tr("El daño repetido durante años acerca esta vida al infierno. Aún es posible cambiar.")
    return texto + " " + tr("Sin rumbo determinado. Importan al menos diez años de decisiones en las últimas dos décadas.")
