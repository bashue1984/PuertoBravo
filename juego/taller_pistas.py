"""Qué herramienta pide cada reparación (issue 133, versión 1.8.6).

En el turno de mecánico (menus_taller.py) cada trabajo se hace con una herramienta, y desde el trabajo («cambio de
pastillas de freno») no siempre se sabe cuál: se cogía una al azar y se perdía tiempo y nota. Ahora el juego lo dice,
según la opción «En el taller, decir la herramienta de cada paso» (taller_pista):

- siempre: al empezar el trabajo, en cada paso (lo que dice Tab), al equivocarte de herramienta y en la estantería, que
  marca la que hace falta;
- mientras aprendes (lo de serie): igual mientras tu mano con la mecánica esté por debajo de «pista_aprendiz»; después,
  hasta «pista_oficial», solo una pista corta, para qué sirve la herramienta, sin decir cuál es; y desde ahí, nada, como
  un mecánico que ya se sabe el oficio;
- nunca: como antes.

Los dos números están en talleres.json, con los demás del oficio, y se cambian en el editor.
"""
from .i18n import tr
from . import talleres as T

ENTERA, CORTA, NADA = 2, 1, 0


def nivel(t):
    """Cuánto se dice en el turno `t`: ENTERA (la herramienta por su nombre), CORTA (para qué sirve) o NADA."""
    modo = t.p.cfg["taller_pista"]
    if modo == "nunca":
        return NADA
    if modo == "siempre":
        return ENTERA
    mano = t.p.tal_mecanica()
    if mano < T.AJ("pista_aprendiz"):
        return ENTERA
    if mano < T.AJ("pista_oficial"):
        return CORTA
    return NADA


def necesaria(t):
    """La herramienta que pide el trabajo de ahora, o None si no hay trabajo en marcha."""
    c = t.coche
    if not c or c.get("fase") not in ("presupuesto", "desmontar", "montar"):
        return None
    return T.herramienta(c["averia"]["herramienta"])


def _dicha(t, entera, corta):
    h = necesaria(t)
    n = nivel(t) if h else NADA
    if n == ENTERA:
        return entera.format(h=h["nombre"].lower(), para=h["para"])
    if n == CORTA and h["para"]:
        return corta.format(h=h["nombre"].lower(), para=h["para"])
    return ""


def al_empezar(t):
    """Lo que se añade a «Manos a la obra»: con qué se hace el trabajo."""
    texto = _dicha(t, tr("Este trabajo se hace con {h}."), tr("Este trabajo pide la herramienta para {para}."))
    return " " + texto if texto else ""


def en_paso(t):
    """Lo que se añade al paso de ahora (Tab, y lo que se dice al pedir dónde vas)."""
    if t.mano == (necesaria(t) or {}).get("id"):
        return ""                                        # ya la llevas: no hace falta decir nada
    texto = _dicha(t, tr("Para este paso, {h}: búscala en la estantería, tecla H."), tr("Para este paso, la herramienta para {para}."))
    return " " + texto if texto else ""


def al_fallar(t):
    """Lo que se añade al equivocarte de herramienta: cuál es la buena, o una pista."""
    texto = _dicha(t, tr("Este trabajo pide {h}."), tr("Piensa en la herramienta para {para}."))
    return " " + texto if texto else ""


def marca(t, h):
    """Lo que se añade en la estantería a la herramienta que hace falta ahora, si se dice entera."""
    buena = necesaria(t)
    if buena and h["id"] == buena["id"] and t.mano != h["id"] and nivel(t) == ENTERA:
        return tr(": la que necesitas ahora")
    return ""
