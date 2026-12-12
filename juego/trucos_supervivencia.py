"""Trucos locales de aire, almacenamiento y hallazgos, sin duplicar sus premios.

Los límites calculados son enteros finitos: ningún inventario ni partida guarda
infinito, ni se modifican los modelos compartidos de otros personajes.
"""
from . import recogida_automatica


def activo(p, ident):
    if (getattr(p, "en_servidor", False) or getattr(p.app, "enlace", None) is not None
            or p.online_activo()):
        return False
    return p.truco(ident)


def estres(p):
    """Solo las secuelas del sistema de estrés; no cura enfermedades ni lesiones."""
    if not activo(p, "estres_seguro"):
        return False
    secuelas = p.mv()["secuelas"]
    secuelas.pop("temblor", None)
    secuelas.pop("insomnio", None)
    return True


def higiene(p):
    """Solo el jugador queda limpio; las necesidades de los PNJ no cambian."""
    if not activo(p, "sin_suciedad"):
        return False
    p.j.suciedad = 0.0
    return True


def alimentacion_libre(p, comida=False, automatico=False):
    """Comer o beber saciado es normal en local; la red conserva sus reglas."""
    if not automatico and not (getattr(p, "en_servidor", False) or getattr(p.app, "enlace", None) is not None or p.online_activo()):
        return True
    return not p.vida_realista() or p.truco("sin_necesidades") or (comida and p.truco("comer_saciado"))


def necesidades(p):
    """Cada interruptor conserva su permiso y su efecto independiente."""
    higiene(p)
    if p.vida_realista() and p.truco("sin_necesidades"):
        p.j.hambre = p.j.sed = p.j.sueno = 0.0


def aire(p):
    if activo(p, "aire_infinito"):
        p.aire = 100.0
        p._avisos_agua = set()
        return True
    return False


def fisico(p):
    """Reservas del jugador en su escala nativa, sin curar ni recargar el aire."""
    if not activo(p, "reservas_fisicas"):
        return False
    p.aguante = 100.0
    p.aliento, p.al_agotado, p.al_avisado = 100.0, False, False
    p._aviso_fuerzas = False
    p.vp()["forma"] = 100.0
    return True


def capacidad(p, base, usado, cantidad=1):
    """Capacidad suficiente para la operación, sin un tope artificial nuevo."""
    if activo(p, "capacidad_ilimitada"):
        return max(base, usado + max(base, int(cantidad)))
    return base


def recoger_pecios(p):
    if not (activo(p, "recoger_hallazgos") or activo(p, "recoger_todo")):
        return
    from .pecios import PECIOS
    from .mochila import CATALOGO
    # Solo los objetos que ya existen en este mapa. Cada hallazgo usa su recibo
    # normal y no se marca como recogido hasta que haya entrado en la mochila.
    for pe in PECIOS:
        if pe["mapa"] != p.mundo.id:
            continue
        for c in list(p._pendientes(pe)):
            if c["objeto"]:
                item = CATALOGO.get(c["objeto"])
                if item is None or (not activo(p, "recoger_todo") and not activo(p, "capacidad_ilimitada")
                                   and p.moc_libre() < item["peso"]):
                    continue
            with recogida_automatica.capacidad(p):
                p._hallazgo(pe, c)


def paso(p, dt):
    necesidades(p)
    aire(p)
    fisico(p)
    if p.transicion:
        return
    p._t_recoger_hallazgos = getattr(p, "_t_recoger_hallazgos", 0.0) - dt
    if p._t_recoger_hallazgos <= 0:
        p._t_recoger_hallazgos = 0.5
        recoger_pecios(p)
