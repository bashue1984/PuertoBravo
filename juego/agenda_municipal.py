"""Turnos del salón municipal. Una petición del presente y una pregunta de campaña."""
from . import espiritu_estado as E, reloj_epocas as RE
from .i18n import tr


SALON = "turnos_del_salon"
ENTREVISTA = "debate_del_salon"


def _presente(p):
    return E.local(p) and RE.epoca(p) == "presente" and p.cfg["politica_municipal"] == "efectos"


def disponible(p, mid, asunto):
    if asunto.get("id") != SALON:
        return True
    return (_presente(p) and p.cfg["alcaldia"] == "todo"
            and mid in p.alc_localidades() and p.alc_gobiernas(mid))


def decidible(p, mid, a):
    if a.get("id") != SALON:
        return True
    return (disponible(p, mid, a) and E.puede_actuar(p) and not p.transicion
            and int(a.get("plazo", 0)) >= p.dia)


def pregunta(p, q, mid=None):
    """La entrevista aprovecha los apoyos de campaña, sin adjudicar ni gastar nada."""
    if q.get("id") != ENTREVISTA:
        return True
    if not _presente(p) or not E.puede_actuar(p) or p.cfg["alcaldia"] not in ("todo", "candidatura"):
        return False
    c = p.alc_cand(mid)
    return bool(c and c.get("loc") in p.alc_localidades() and p.alc_en_campana(c["loc"]))


def vale(p, mid, x, localidad):
    """Los asuntos y crisis pueden requerir un grupo o un tipo de lugar en la localidad."""
    if not disponible(p, mid, x):
        return False
    if x.get("id") == SALON and any(r.get("mapa") == mid and r.get("que") == SALON
                                    for r in p.pe_registro(p.dia, "asunto_municipal")):
        return False
    pesos = (localidad or {}).get("grupos", {})
    if x.get("grupo") and pesos.get(x["grupo"], 0) <= 0:
        return False
    req = x.get("requiere")
    if isinstance(req, list) and req:
        return any(l.tipo in req for l in p.lugares.values() if l.mapa == mid)
    return True


def aplicar(p, mid, d, i, vencido=False):
    """La petición ya ha salido de la agenda. El anuncio y los efectos ocurren una sola vez."""
    op = d["opciones"][i]
    p._alc_aplicar(mid, op)
    resultado = str(op.get("resultado") or tr("Hecho: {t}.").format(t=op["texto"]))
    if d["id"] == SALON:
        loc = p.alc_nombre_loc(mid)
        frase = (tr("En {loc}, venció el plazo. {resultado}") if vencido
                 else tr("El pleno de {loc} ha decidido. {resultado}"))
        titular = frase.format(loc=loc, resultado=resultado)
        p.po_noticia(titular)
        # El móvil permite decidir desde otra localidad. La noticia pertenece al pleno.
        p.pe_apuntar("asunto_municipal", texto=titular, mapa=mid, donde=loc, barrio="", que=SALON)
    return resultado
