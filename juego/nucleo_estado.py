"""Consultas del núcleo leal, sin importar controladores ni crear identidades."""
import math

from .i18n import tr

COMPARTIDOS = frozenset((
    "invencible", "inmortal", "inmunidad_enfermedades", "inmunidad_equipo_especial", "traje_sigilo_inagotable",
    "sin_necesidades", "sin_suciedad", "reservas_fisicas", "municion_infinita",
    "armas_limpias", "herramientas_indestructibles", "sin_bano", "bano_recarga_auto",
    "explosivos_infinitos", "espiritu_letal", "sin_estres_peligro", "sin_estres_salud",
    "sin_estres_delitos", "sin_estres_policia", "sin_estres_relaciones", "sin_estres_crianza",
    "sin_estres_facturas", "sin_estres_misiones", "sin_estres_pensamientos", "devolver_disparos", "robar_agresores",
    "eliminar_al_contacto", "alcance_mapa", "vehiculo_indestructible", "barcos_en_tierra", "combustible_infinito", "chaff_permanente",
))
_ILIMITADOS = frozenset(("invencible", "sin_necesidades", "sin_suciedad", "reservas_fisicas"))


def local(p):
    return (getattr(p.app, "partida", None) is p and not getattr(p, "en_servidor", False)
            and getattr(p.app, "enlace", None) is None and not p.online_activo() and not p.es_anfitrion())


def miembros(p):
    d = getattr(getattr(p.j, "comunidad", None), "nucleo", None)
    return d.get("miembros", {}) if isinstance(d, dict) and isinstance(d.get("miembros"), dict) else {}


def identidad(p, q):
    if isinstance(q, str):
        actores = list(getattr(p, "personas", ())) + [a for v in getattr(p, "vehiculos", ())
                   for a in getattr(v, "pasajeros", ())]
        actor = next((a for a in actores if isinstance(getattr(a, "equipo_especial", None), dict)
                      and a.equipo_especial.get("id_fuente") == q), None)
        return identidad(p, actor) if actor is not None else q
    if q is p.j:
        c = getattr(p.j, "ciclo_vida", {}).get("jugador", {})
    elif isinstance(q, dict):
        c = q.get("cuerpo", q)
    else:
        c = getattr(q, "ciclo_vida", {})
    return c.get("id") if isinstance(c, dict) and isinstance(c.get("id"), str) else None


def ficha(p, q):
    if not local(p):
        return None
    return por_cuerpo(p, identidad(p, q))


def por_cuerpo(p, ident):
    """Consulta por clave también durante la reconstrucción del teléfono al cargar."""
    if not ident:
        return None
    return next((r for k, r in miembros(p).items() if isinstance(r, dict) and r.get("id") == k
                 and r.get("cuerpo", k) == ident), None)


def miembro(p, q):
    return ficha(p, q) is not None


def interlocutor(p, q):
    """Una conversación puede abrirse antes de enlazar el cuerpo de un contacto."""
    if q is None or not local(p):
        return False
    ident = identidad(p, q)
    if ident and por_cuerpo(p, ident):
        return True
    f = getattr(q, "ficha", None)
    pid = getattr(q, "_vida_social_id", None) or (f.get("contacto_id") if isinstance(f, dict) else None)
    return bool(pid and contacto(p, pid))


def recuerda_bucle(p, q):
    """Solo el núcleo local recuerda lo ocurrido al repetir el día."""
    return p.truco("dia_marmota") and interlocutor(p, q)


def anonimo(nombre):
    return not nombre or nombre in ("Peatón", "Pedestrian", tr("Peatón"))


def reconocer(p, q, m=None):
    """Actualiza los rótulos genéricos sin sortear otra identidad ni reemplazar un alias."""
    f = getattr(q, "ficha", None)
    if not isinstance(f, dict):
        return
    if m is None:
        m = ficha(p, q) or contacto(p, getattr(q, "_vida_social_id", None) or f.get("contacto_id"))
    if m is not None:
        nombre = next((n for n in (f.get("nombre"), q.nombre, m.get("nombre")) if not anonimo(n)), None)
        if not nombre:
            return
        if anonimo(m.get("nombre")):
            m["nombre"] = nombre
        if anonimo(q.nombre):
            q.nombre = nombre
        if anonimo(f.get("nombre")):
            f["nombre"] = nombre


def contacto(p, pid):
    if not local(p) or not isinstance(pid, str):
        return None
    return next((r for k, r in miembros(p).items() if isinstance(r, dict)
                 and r.get("id") == k and r.get("social") == pid), None)


def ilimitado(p, q):
    r = ficha(p, q)
    permiso = getattr(p, "trucos_permiso", None)
    return bool(r and r.get("ilimitado") is True and callable(permiso) and not permiso())


def espiritual(p, q):
    r = ficha(p, q)
    e = r.get("espiritual", {}) if r else {}
    return bool(e.get("forma") == "espiritu" and e.get("cuerpo") == r.get("cuerpo", r.get("id")))


def retorno(p, q):
    """Cada miembro conserva sus dones al volver a un cuerpo físico."""
    return recuerda(ficha(p, q))


def recuerda(r):
    e = r.get("espiritual", {}) if isinstance(r, dict) else {}
    return bool(isinstance(e, dict) and e.get("recibo") and e.get("forma") in ("espiritu", "fisica")
                and e.get("cuerpo") == r.get("cuerpo", r.get("id")))


def compartido(p, q, ident):
    if ident not in COMPARTIDOS or not miembro(p, q):
        return False
    if ident in _ILIMITADOS | {"inmunidad_enfermedades", "inmunidad_equipo_especial"} and retorno(p, q):
        return True
    if ident in _ILIMITADOS and ilimitado(p, q):
        return True
    fuente = getattr(p, "truco_fuente", None)
    return bool(callable(fuente) and fuente(ident))


def pareja_penal(p, q):
    if not getattr(q, "prision_id", None) or not local(p):
        return False
    r = p.j.relaciones.get("prision:" + str(q.prision_id))
    return isinstance(r, dict) and r.get("vinculo_penal") == "amor"


def unidos(p, a, b):
    """Protege al núcleo y respeta el compromiso con una pareja de Monteferro."""
    pareja = b if a is p.j else a if b is p.j else None
    if pareja_penal(p, pareja):
        return True
    return bool(local(p) and (a is p.j or identidad(p, a) == identidad(p, p.j) and identidad(p, p.j) or miembro(p, a))
                and (b is p.j or identidad(p, b) == identidad(p, p.j) and identidad(p, p.j) or miembro(p, b))
                and (miembro(p, a) or miembro(p, b)))


def protegido_en_prision(p, q):
    """Solo el cuerpo de un interno presente, nunca una visita, un guardia ni su contacto fuera."""
    if not getattr(q, "prision_id", None) or getattr(q, "prision_guardia", True) or q.hostil:
        return False
    s = getattr(p, "_combate_interior", None)
    return (s is not None and p.mundo is s.mundo and not s.terminada and s.l.id == "mf_prision"
            and q in s.gente and q in p.personas and local(p) and p.truco("proteger_presos"))


def limitar_dano(p, q, dano, autor=None):
    if protegido_en_prision(p, q) or unidos(p, autor, q) or compartido(p, q, "invencible"):
        return 0.0
    if compartido(p, q, "inmortal") and isinstance(dano, (int, float)) and dano > 0:
        salud = getattr(q, "salud", 0)
        salud = float(salud) if isinstance(salud, (int, float)) and math.isfinite(salud) else 0.0
        return min(dano, max(0.0, salud - 1.0))
    return dano


def inmune(p, q):
    return compartido(p, q, "inmortal") or compartido(p, q, "inmunidad_enfermedades")


def necesidades(p, q):
    """Solo los depósitos corporales existentes; no inventa dinero ni posesiones."""
    if compartido(p, q, "sin_necesidades"):
        q.hambre = q.sed = q.sueno = 0.0
    if compartido(p, q, "sin_bano"):
        q.ganas_bano = 0.0
    if compartido(p, q, "sin_suciedad"):
        q.suciedad = 0.0
    control = getattr(q, "control_actor", None)
    if isinstance(control, dict) and compartido(p, q, "reservas_fisicas"):
        control["aliento"] = 100.0


def estate(p, q):
    """Protege también un cuerpo anterior del mismo miembro, no un homónimo."""
    return interlocutor(p, q) or historica(p, q) is not None


def historica(p, q):
    if not local(p):
        return None
    ident = identidad(p, q)
    return next((r for k, r in miembros(p).items() if isinstance(r, dict)
                 and r.get("id") == k and ident in r.get("cuerpos", ())), None)


def vivos(p):
    return [r for r in miembros(p).values() if isinstance(r, dict) and r.get("cuerpo", r.get("id"))]


def punteria(p, q, normal):
    return 1.0 if ilimitado(p, q) else normal


def banda(p, f):
    """Alias probado de una ficha real; un bid reutilizado no es una persona."""
    if not local(p) or not isinstance(f, dict) or not any(x is f for x in (getattr(p.j, "banda_gente", None) or ())):
        return None
    ident = f.get("nucleo_persona")
    r = miembros(p).get(ident) if isinstance(ident, str) else None
    if (not isinstance(r, dict) or r.get("id") != ident or str(f.get("id")) != r.get("banda")
            or not f.get("nucleo_cuerpo_inicial") or f["nucleo_cuerpo_inicial"] != r.get("banda_cuerpo_inicial")
            or f["nucleo_cuerpo_inicial"] not in [r.get("cuerpo")] + r.get("cuerpos", [])):
        return None
    return r
