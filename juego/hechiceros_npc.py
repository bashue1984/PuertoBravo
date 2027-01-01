"""Decisiones guardadas en la identidad de una persona, sin crear cuerpos al consultar."""
from . import espiritu_estado as E, nucleo_estado as NE


def decision(p, q=None, cuerpo=None):
    if not E.local(p) or q is p.j:
        return {}
    c = cuerpo if cuerpo is not None else q if isinstance(q, dict) else getattr(q, "ciclo_vida", None)
    if isinstance(c, dict):
        c = c.get("cuerpo", c)
    if isinstance(c, dict):
        c = c.get("ciclo_vida", c)
    if not isinstance(c, dict) or not c.get("id") or NE.miembro(p, c):
        return {}
    d = c.get("maldad_voluntaria")
    return d if (isinstance(d, dict) and d.get("v") == 1 and d.get("cuerpo") == c["id"]
                 and d.get("intencion") == "causar_dano") else {}


def maldad_voluntaria(p, q=None, cuerpo=None):
    return bool(decision(p, q, cuerpo))


def es_hechicero(p, q=None, cuerpo=None):
    d = decision(p, q, cuerpo)
    clave = d.get("contacto")
    if d.get("hechizo") != "magia_guardia" or not isinstance(clave, str) or not clave:
        return False
    alma = E.datos(p).get("ultratumba", {}).get("almas", {}).get(clave)
    return (isinstance(alma, dict) and alma.get("acepta_pacto") is True and alma.get("rebelde") is True
            and alma.get("reino") == "infierno" and alma.get("paso") == 0
            and not any(alma.get(k) for k in ("sellada", "reformada", "prefiere_paz")))


def elegir_maldad(p, q, *, hechicero=None):
    """La elección se hace una vez, al decidir atacar en la calle."""
    return p.sis.hechiceros_npc.elegir(q, hechicero)
