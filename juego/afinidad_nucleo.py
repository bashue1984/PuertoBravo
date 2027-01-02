"""Preferencias del núcleo frente al protagonista. Ninguna consulta crea un contacto."""
from . import contactos_vivos as CV, identidad_hablada as IH, identidad_prision as IP, nucleo_estado as NE
from .i18n import tr


def _numero(q):
    return getattr(q, "_vida_social_id", None) or (getattr(q, "ficha", None) or {}).get("contacto_id")


def miembro(p, q):
    return NE.ficha(p, q) or CV.miembro_nucleo(p, _numero(q))


def _fuentes(p, m, q=None, pid=None, perfil=None):
    """Una ficha abreviada nunca amplía las preferencias de su titular."""
    if perfil:
        yield perfil
    if q is not None and getattr(q, "ficha", None):
        yield q.ficha
    if m.get("perfil_boda"):
        yield m["perfil_boda"]
    if m.get("cuerpo_llamada") == m["cuerpo"] and m.get("perfil_llamada"):
        yield m["perfil_llamada"]
    if m.get("prision_id"):
        yield IP.expediente(p, m["prision_id"]).get("perfil_guardia") or {}
        pid = pid or IP.clave(m["prision_id"])
    if m.get("banda"):
        yield next((f for f in p.j.banda_gente if f.get("nucleo_persona") == m["id"]), {})
    for clave in dict.fromkeys((pid, m.get("social"))):
        if clave:
            r = p.j.relaciones.get(clave) or {}
            yield r
            yield r.get("contacto") or {}
            yield p.persona_social(clave) or {}


def compatible(p, q=None, *, pid=None, perfil=None, m=None, boda=False):
    """Se aplica además de las condiciones de cada actividad, nunca entre dos NPC."""
    pid = pid or _numero(q)
    directo = NE.ficha(p, q) if q is not None else None
    social = CV.miembro_nucleo(p, pid) if pid else None
    m = m or directo or social
    if not m:
        return True
    if ((directo and directo is not m) or (social and social is not m)
            or m.get("familia") or m.get("parentesco") or not CV.disponible_nucleo(p, m)):
        return False
    yo = p.cfg["mi_genero"]
    g = IH.del_nucleo(p, m)
    if g in ("h", "m") and not p.me_atrae(g):
        return False
    for f in _fuentes(p, m, q, pid, perfil):
        if (not isinstance(f, dict) or any(f.get(k) for k in ("parentesco", "solo_amigos", "ofendido", "calabazas", "sep"))
                or f.get("estado") == "ex" or f.get("disponible") is False):
            return False
        if boda and any(f.get(k) is False for k in ("quiere_casarse", "quiere_pareja")):
            return False
        genero = f.get("genero") or f.get("g")
        if genero in ("h", "m") and not p.me_atrae(genero):
            return False
        if "le_atraen" in f:
            gustos = f["le_atraen"]
            if not isinstance(gustos, (str, list, tuple)) or not gustos or yo != "x" and yo not in gustos:
                return False
    return True


def preferencia(p, m, q=None):
    """Solo se anuncian gustos conocidos. El silencio de una ficha no es una preferencia."""
    if not m or m.get("familia") or m.get("parentesco") or not (p.modo_adulto() or p.vida_sentimental()):
        return ""
    gustos = {"h", "m"}
    conocidos = False
    for f in _fuentes(p, m, q):
        if isinstance(f, dict) and isinstance(f.get("le_atraen"), (str, list, tuple)):
            gustos.intersection_update(f["le_atraen"])
            conocidos = True
    if conocidos and gustos == {"h", "m"}:
        return tr("Le atraen los hombres y las mujeres.")
    if gustos == {"m"}:
        return tr("No le atraen los hombres.")
    if gustos == {"h"}:
        return tr("No le atraen las mujeres.")
    return ""


def presentacion(p, q, intro=None):
    nota = preferencia(p, miembro(p, q), q)
    return IH.presentacion(q, " ".join(filter(None, (nota, intro))))


def amistad():
    return tr("Núcleo leal. Os conocéis bien.")


def ayuda():
    return tr("Conocéis vuestros gustos. La lealtad del núcleo se mantiene aunque solo haya amistad.")


def coquetear(p, q, f, adulto):
    """La complicidad evita el rechazo por insistencia. No concede una cita ni una boda."""
    m = miembro(p, q)
    if not m:
        return None
    if (not compatible(p, q, m=m) or not f.get("disponible") or f.get("edad", 0) < 18
            or not p.me_atrae(f.get("genero"))):
        return amistad()
    p.son("murmullo", xy=(q.x, q.y), vol=.5)
    f["coqueteos"] = f.get("coqueteos", 0) + 1
    f["interes"] = True
    p._trato(f, 6)
    recordar(p, q, m)
    p.cambiar_animo(3 if adulto else 2)
    if adulto:
        return tr("{n}: Me encanta cuando coqueteas conmigo.").format(n=f["nombre"])
    return tr("{n}: Me encantaría quedar contigo algún día.").format(n=f["nombre"])


def propuesta(p, pid, nombre):
    r = p.j.relaciones.get(pid) or {}
    if r.get("compromiso") == "prometidos" and CV.miembro_nucleo(p, pid):
        return tr("Celebrar la boda con {nombre}").format(nombre=nombre)
    return tr("Proponer matrimonio a {nombre}").format(nombre=nombre)


_TRATO = ("confianza", "interes", "ofendido", "calabazas", "coqueteos", "frases", "presentado")


def recordar(p, q, m):
    """Guardar las decisiones del trato por cuerpo sin convertir a un vecino en pasajero."""
    f = getattr(q, "ficha", None)
    if (not m or not f or not m.get("perfil_boda") or m.get("prision_id") or m.get("familia")
            or m.get("cuerpo") != NE.identidad(p, q) or _numero(q) not in (None, m.get("social"))):
        return
    m["trato_cuerpo"] = m["cuerpo"]
    m["trato"] = {k: f[k] for k in _TRATO if k in f}


def recuperar(p, q):
    """Completar una ficha parcial sin sustituir datos de la persona presente ni inventar interés."""
    m = NE.ficha(p, q)
    f = getattr(q, "ficha", None)
    if (not m or not isinstance(f, dict) or m.get("trato_cuerpo") != m.get("cuerpo")
            or m.get("prision_id") or m.get("familia") or _numero(q) not in (None, m.get("social"))):
        return
    for k, valor in m.get("trato", {}).items():
        if k in _TRATO:
            f.setdefault(k, valor)
