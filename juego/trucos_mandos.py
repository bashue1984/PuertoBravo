"""Pulsaciones deliberadas y repetición a la cadencia del arma, solo en local."""


from . import armas_epocas, entrenamiento_nucleo, equipo_especial, implementos_montados, nucleo_estado
from . import puesto_fijo, trucos_armas
from .entidades import Persona
from .trucos_ajustes import AJ


def ataque(p, ev):
    """Una pulsación nueva puede saltarse la espera de un arma manual."""
    a = p.arma()
    nueva = getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False))
    if puesto_fijo.techo(p) or puesto_fijo.quieto(p):
        if nueva:
            p.atacar()
        return
    if nueva and not a.get("automatica") and p.truco("ataques_manuales_libres"):
        p.j.t_ataque = 0.0
        p._t_ensayo = 0.0
    if nueva:
        p.pulsar_disparo()
    elif not (p.cfg["disparo_alterno"] and a.get("automatica")):
        p.atacar()


def repetir(p):
    """Mantener nunca anula una espera; las automáticas conservan su ritmo."""
    return bool(p.arma().get("automatica") or p.truco("ataques_manuales_libres"))


def actualizar_cadencia(p, dt):
    """El tiempo del jugador rige tanto el arma real como el entrenamiento."""
    if p.j.t_ataque > 0:
        p.j.t_ataque -= dt
    if getattr(p, "_t_ensayo", 0) > 0:
        p._t_ensayo -= dt


def ensayar(p, puesto, herramienta):
    """Solo un ataque dirigido. Los daños de área, rebotes y atropellos no inician un asalto."""
    q = p.objetivo
    if (not p.cfg["entrenamiento_nucleo"] or getattr(p, "_t_ensayo", 0) > 0 or not isinstance(q, Persona)
            or not nucleo_estado.miembro(p, q) or not trucos_armas.valido(p, q)
            or not equipo_especial.vision(p, p.j, q)):
        return
    a = puesto or herramienta or implementos_montados.resolver(p, p.arma())
    if not a or a.get("tipo") not in ("cuerpo", "fuego", "explosivo") or a.get("dano", 0) <= 0:
        return
    if puesto is None and (trucos_armas.pendiente(p) or a.get("proyectil_historico") and not armas_epocas.disponible(p)):
        return
    arrojable = (a["tipo"] == "cuerpo" and a["id"] != "punos"
                 and not a.get("especial") and trucos_armas.activo(p, "armas_arrojadizas"))
    alcance = AJ("lanzamiento_metros") if arrojable else a["alcance"]
    if not trucos_armas.activo(p, "alcance_mapa") and trucos_armas.distancia(p, q) > alcance:
        return
    if p.j.veh and puesto is None:
        if a["tipo"] == "fuego" and not p.sis.ventanillas.antes_de_disparar():
            return
        if a["tipo"] == "cuerpo" and not (arrojable or a.get("especial") or p.truco_puede_arma_veh(a)):
            return
    # No se consume munición ni se crean proyectiles reales. La espera del ensayo
    # evita puntuar por fotograma sin bloquear la defensa frente a un enemigo.
    if entrenamiento_nucleo.golpe(p, p.j, q, a["dano"], a["id"]):
        p._t_ensayo = a["cadencia"]
