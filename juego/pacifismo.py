"""Elecciones de conducta de la partida local. No alteran al resto del mundo."""
import time
from . import necesidades_npc
from .i18n import tr

MOTIVO = "El modo pacifista solo permite actividades honradas y sin violencia contra las personas."


def activo(p):
    cfg = getattr(p, "cfg", None)
    if not getattr(cfg, "v", cfg or {}).get("pacifismo"):
        return False
    return necesidades_npc.local(p)


def avisar(p):
    """Una tecla sostenida no debe repetir la locución cada fotograma."""
    if not activo(p):
        return False
    ahora = time.monotonic()
    if ahora >= getattr(p, "_pacifismo_aviso", 0):
        p._pacifismo_aviso = ahora + 1.5
        p.decir(tr(MOTIVO), True)
    return True


def mision(p, m):
    if not activo(p) or m.get("honrada"):
        return True
    return not (m.get("delito") or m.get("golpe") or any(
        paso.get("tipo") in {"eliminar", "robar", "perseguir", "policia", "destruir", "atraco", "asalto"}
        for paso in m.get("pasos", ())))


def dano_propio(p):
    return (activo(p) and getattr(p, "_cm_autor_npc", None) is None
            and getattr(p, "_dano_aliado", None) is None and not getattr(p, "_rn_lesion_en_curso", None))


def explosivo(p, e):
    return e.get("jugador", True) and not e.get("cm_autor_npc") and activo(p)


def opciones(app, si_no):
    def reiniciar():
        from . import antichauvinismo
        p = getattr(app, "partida", None)
        if p is not None:
            antichauvinismo.reiniciar(p)

    return [
        si_no("pacifismo", tr("Modo pacifista"),
              tr("Elige la vida honrada. Se bloquean los ataques a personas, los robos y las misiones violentas. Puedes cazar, pescar, trabajar en el campo, despiezar animales y apagar incendios. Solo sin conexión.")),
        si_no("antichauvinismo", tr("Modo antichovinista"),
              tr("Atacar sin provocación a tres hombres o a tres mujeres diferentes en dos minutos puede hacer que los testigos intervengan o avisen a la policía. La defensa propia no cuenta. Solo sin conexión."),
              al_cambiar=reiniciar),
    ]
