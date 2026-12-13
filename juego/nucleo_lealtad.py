"""Lealtad del núcleo en las fichas nativas, sin alterar el consentimiento."""
from . import nucleo_estado as NE, ciclo_vida as C


def leal(p, f):
    return NE.banda(p, f) is not None


def poner(p, f, valor):
    f["lealtad"] = 100 if leal(p, f) else valor
    return f["lealtad"]


def mutuos(p, a, b):
    return leal(p, a) and leal(p, b)


def vincular(p, q):
    """Solo durante la incorporación de ese actor y su ficha ya asignada."""
    r = NE.ficha(p, q)
    if r is None or not getattr(q, "de_banda", False):
        return False
    f = p.banda_ficha(getattr(q, "bid", None))
    if (f is None or not any(x is f for x in p.j.banda_gente)
            or f.get("nucleo_persona") not in (None, r["id"])
            or (r.get("banda") not in (None, str(f["id"]))
                and any(NE.banda(p, otro) is r for otro in p.j.banda_gente))):
        return False
    r.pop("retiro_banda", None)
    r["banda"], r["banda_cuerpo_inicial"] = str(f["id"]), r["cuerpo"]
    f["nucleo_persona"], f["nucleo_cuerpo_inicial"] = r["id"], r["cuerpo"]
    poner(p, f, 100)
    return True


def romance_permitido(p, f):
    r = NE.banda(p, f)
    if r is None:
        return True
    return not r.get("familia") and C.adulto(p, r["vida"])


def corresponde(p, q, f):
    """No reasigna un cuerpo conocido a un bid reciclado ni a un homónimo."""
    r = NE.ficha(p, q)
    ligado = NE.banda(p, f)
    return r is ligado if ligado is not None else r is None


def actor_del_nucleo(p, q):
    return NE.miembro(p, q)


def protegido(p, f, mortal=False):
    """El daño abstracto consulta la misma protección del cuerpo real."""
    r = NE.banda(p, f)
    return bool(r and (NE.compartido(p, r["vida"], "invencible")
                or mortal and NE.compartido(p, r["vida"], "inmortal")))
