"""Botín nativo compartido por bajas del jugador y combates entre NPC."""
import random

from .entidades import Objeto
from .i18n import tr
from . import defensa_propia, trucos_robo, inventario_npc, posesion_estado


def animal(q):
    return q.tipo in ("perro_policia", "perro", "animal", "bestia")


def soltar(p, q, *, atropello=False):
    """La misma baja física genera su botín una vez; no concede crédito de combate."""
    if (not q.muerto or getattr(q, "_botin_caida_soltado", False)
            or q.tipo == "aliado" or animal(q) or getattr(q, "inofensivo", False)
            or getattr(q, "deportivo", False)):
        return False
    if p.sis.nucleo.conservar_bienes(q):
        return False
    q._botin_caida_soltado = True
    if inventario_npc.soltar(p, q):
        return True
    if atropello and p.cfg["atropello_escena"]:
        if not trucos_robo.tomado(q):
            p.vc_botin_atropello(q)
        p.soltar_botin(q)
        return True
    if not trucos_robo.tomado(q) and (q.tipo != "civil" and random.random() < .6 or random.random() < .2):
        o = Objeto("dinero", tr("Dinero en el suelo"), q.x, q.y)
        o.valor = random.randint(20, 120) if q.tipo != "civil" else random.randint(5, 50)
        p.objetos.append(o)
    p.soltar_botin(q)
    if not trucos_robo.tomado(q) and q.tipo not in ("aliado", "perro", "policia"):
        p.moc_botin("caido", q.x, q.y)
    return True


def ajeno(p, q, autor):
    """Solo violencia local de otro actor; la muerte natural ya entrega sus bienes."""
    if (autor is None and not inventario_npc.finito(q)) or not defensa_propia.local(p) or not soltar(p, q):
        return False
    if q.tipo == "policia" and not getattr(q, "po_id", None):
        # El cuerpo que causó la baja no puede devolver su propia prueba.
        # Si lo dirigía el jugador tampoco es un hallazgo inocente para él.
        placa = p.sup_policia_muerto(q, culpa=True if posesion_estado.dirigido(p, autor) else None)
        if placa is not None and autor is not None:
            placa._autor_baja_agente = getattr(autor, "id", None)
    return True
