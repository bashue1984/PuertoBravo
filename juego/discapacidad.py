"""Apoyos en la vida realista y progreso de la misma persona entre sus cuerpos.

Los niveles son reglas ficticias. No cambian la capacidad de decidir, estudiar,
trabajar o relacionarse. Una lesión o una enfermedad se atienden por separado.
"""
import copy
import hashlib

from . import espiritu_estado as E, nucleo_estado as NE
from .ajustes import Ajustes
from .i18n import tr

AJ = Ajustes("salud_social", {"discapacidad_nacer_pct": 3, "discapacidad_anual_pct": .4,
                             "movilidad_nivel_pct": 12, "estres_nivel_pct": 5},
             cero=("discapacidad_nacer_pct", "discapacidad_anual_pct", "movilidad_nivel_pct", "estres_nivel_pct"))
_TIPOS = ("fisica", "mental")


def _activo(p):
    return p.vida_realista() and p.cfg["discapacidades"] and E.local(p)


def _cuerpo(p, q):
    # Consultar el movimiento o el estrés nunca crea un actor ni tira los dados.
    if q is None or q is p.j:
        return (getattr(p.j, "ciclo_vida", None) or {}).get("jugador", {})
    if isinstance(q, dict):
        return q["cuerpo"] if isinstance(q.get("cuerpo"), dict) else q
    return getattr(q, "ciclo_vida", None) or {}


def _protegido(p, c, tipo):
    jugador = c.get("id") == _cuerpo(p, None).get("id")
    if jugador and p.truco("sin_discapacidad_" + tipo):
        return True
    return tipo == "fisica" and (E.retorno(p) if jugador else NE.retorno(p, c))


def _sorteo(c, tipo, edad):
    # La identidad y el cumpleaños fijan el resultado aun al recargar o saltar años.
    clave = f"discapacidad:{c['id']}:{tipo}:{edad}".encode()
    valor = int.from_bytes(hashlib.sha256(clave).digest()[:4], "big")
    prob = AJ("discapacidad_nacer_pct" if edad == 0 else "discapacidad_anual_pct")
    return valor / 2**32 * 100 < prob


def _evaluar(p, c, edades):
    if not _activo(p) or c.get("muerto") or c.get("desaparecido"):
        return
    for tipo in _TIPOS:
        # Un nivel cero tras el retorno se conserva como progreso definitivo.
        if tipo in c.get("discapacidad", {}) or _protegido(p, c, tipo):
            continue
        for edad in edades:
            if _sorteo(c, tipo, edad):
                c.setdefault("discapacidad", {})[tipo] = {"nivel": 3, "edad": edad}
                break


def nacer(p, c):
    """Solo se llama al crear al recién nacido, nunca desde la carga de una partida."""
    _evaluar(p, c, (0,))


def cumplir(p, c, antes, ahora):
    if ahora > antes:
        # Los saltos del calendario pueden durar milenios. Nadie envejece más
        # allá de la vida de su cuerpo en el mismo salto.
        _evaluar(p, c, range(antes + 1, min(ahora, 120) + 1))


def entrar(c):
    """Una mejora por entrada real. Reabrir el menú o el guardado no la repite."""
    datos = c.get("discapacidad", {})
    if "fisica" in datos:
        datos["fisica"]["nivel"] = 0
    if "mental" in datos:
        datos["mental"]["nivel"] = max(0, datos["mental"]["nivel"] - 1)


def renovar(anterior, nuevo):
    """La reencarnación conserva el avance. El hospital tampoco reinicia el historial."""
    if "discapacidad" in anterior:
        nuevo["discapacidad"] = copy.deepcopy(anterior["discapacidad"])


def nivel(p, q, tipo):
    """Nivel efectivo, de 0 a 3. Los trucos suspenden el efecto sin borrar el historial."""
    c = _cuerpo(p, q)
    valor = c.get("discapacidad", {}).get(tipo, {}).get("nivel", 0)
    if valor not in (1, 2, 3) or c.get("muerto") or c.get("desaparecido"):
        return 0
    return 0 if not _activo(p) or _protegido(p, c, tipo) else valor


def _efecto(p, q, tipo):
    grado = nivel(p, q, tipo)
    if not grado:
        return 0.
    c = _cuerpo(p, q)
    espiritual = E.en_espiritu(p) if c is _cuerpo(p, None) else NE.espiritual(p, c)
    if espiritual:
        return 0.
    return grado * .5 if c.get("apoyo_comunitario_dia") == p.dia else grado


def movilidad(p, q):
    return max(.1, 1 - _efecto(p, q, "fisica") * AJ("movilidad_nivel_pct") / 100)


def factor_estres(p, q):
    return 1 + _efecto(p, q, "mental") * AJ("estres_nivel_pct") / 100


def descripcion(p, q=None):
    partes = []
    for tipo in _TIPOS:
        grado = nivel(p, q, tipo)
        if not grado:
            continue
        edad = _cuerpo(p, q)["discapacidad"][tipo]["edad"]
        origen = tr("de nacimiento") if edad == 0 else tr("adquirida a los {edad} años").format(edad=edad)
        texto = (tr("Discapacidad física {origen}. Apoyo de movilidad, nivel {n} de 3.")
                 if tipo == "fisica" else tr("Discapacidad mental {origen}. Apoyo para el estrés, nivel {n} de 3."))
        partes.append(texto.format(origen=origen, n=grado))
    return " ".join(partes)


def ayuda():
    return tr("El apoyo diario reduce a la mitad el efecto sobre la marcha o el estrés. "
              "Al volver al espíritu desaparece la discapacidad física y baja un nivel la mental. "
              "Al llegar a cero el cambio es permanente.")
