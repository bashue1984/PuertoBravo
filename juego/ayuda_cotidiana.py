"""Pedir ayuda, compartir una comida y organizar cuidados para alguien presente."""
from . import bano, caidas_cotidianas as caidas, contactos_vivos, crisis_cotidianas as CC, discapacidad
from . import estres_personas as EP, mente, necesidades_npc as N, nucleo_estado as NE, realismo
from .i18n import tr
from . import aprender_estrella, hechiceros_npc, karma_vidas


def _ritmos(p):
    return {
        "hambre": N.HAMBRE_POR_MINUTO,
        "sed": 100 / (max(1., realismo.aj("sed_horas")) * 60) * p.cl_sed(),
        "sueno": N.SUENO_POR_MINUTO,
        "suciedad": 100 / (max(1., realismo.aj("higiene_horas")) * 60),
        "ganas_bano": 100 / (max(1., bano.AJ("horas")) * 60)
    }


def _exento(p, q, campo):
    if campo == "ganas_bano":
        return bano.modo(p) == "no" or NE.compartido(p, q, "sin_bano")
    return NE.compartido(p, q, "sin_suciedad" if campo == "suciedad" else "sin_necesidades")


def pasar(p, fichas, reales, tiempo):
    """El actor y la ficha de una persona no consumen dos veces el mismo minuto."""
    ritmos = _ritmos(p)
    for clave, ficha in fichas.items():
        if not clave.startswith("social:") or not contactos_vivos.disponible(p, ficha):
            continue
        pid = clave[7:]
        cuerpo = ficha["cuerpo"]
        q = reales.get(pid)
        if q is None and pid not in p.j.relaciones:
            continue
        for campo, ritmo in ritmos.items():
            if campo == "ganas_bano" and bano.modo(p) == "no":
                continue
            if _exento(p, cuerpo, campo):
                cuerpo[campo] = 0.
            elif q is not None:
                cuerpo[campo] = N._num(getattr(q, campo, 0))
            else:
                # Entre visitas come, descansa y se asea por su cuenta al llegar al límite.
                cuerpo[campo] = (N._num(cuerpo.get(campo)) + tiempo * ritmo) % 100


def _nombre(k):
    if k in ("grito", "fragmentos"):
        return tr("pedir apoyo profesional")
    if k == "espiritu":
        return tr("interrumpir una posesión hostil")
    if k == "revision":
        return tr("impugnar una acusación falsa y pedir atención independiente")
    return {"hambre": tr("hambre"), "sed": tr("sed"), "sueno": tr("cansancio"),
            "suciedad": tr("higiene"), "ganas_bano": tr("baño"), "estres": tr("estrés"),
            "salud": tr("atención médica"), "caida": tr("lesión fuera de combate"),
            "movilidad": tr("ayuda para desplazarse"), "apoyo": tr("apoyo para organizar el día")}[k]


def texto(necesidades):
    return ", ".join(tr("{motivo} {n} de 100").format(motivo=_nombre(k), n=n) if n is not None else _nombre(k)
                     for k, n in necesidades)


def motivos(p, q, c, umbral):
    """Consultar una lista no crea cuerpos, diagnósticos ni perfiles de estrés."""
    condiciones = []
    if aprender_estrella.decision(p, c) == "ninguna" or hechiceros_npc.maldad_voluntaria(p, q, c):
        return ()
    if c.get("muerto") or c.get("desaparecido") or c.get("pendiente") or (c.get("agonia") or {}).get("causa") == "vejez":
        return ()
    persona = q if q is not None else c
    if NE.espiritual(p, persona):
        return ()
    if caso := CC.tipo(p, q):
        condiciones.append((caso, None))
    if q is not None and caidas.necesita(p, q):
        condiciones.append(("caida", None))
    afecciones = c.get("salud_social", {}).get("afecciones", {})
    if not NE.inmune(p, persona) and (c.get("enfermedad") or any(
            isinstance(a, dict) and N._num(a.get("medicada"), -1) < p.dia
            and p.sis.salud_social.definicion(k) for k, a in afecciones.items())):
        condiciones.append(("salud", None))
    for k in N.CAMPOS_NPC:
        n = N._num(getattr(q, k, 0) if q is not None else c.get(k))
        if n >= umbral and not _exento(p, persona, k):
            condiciones.append((k, min(100, int(n))))
    if c.get("estres_social") and EP.activo(p):
        estres = EP.estado(p, persona)["estres"]
        if estres >= umbral:
            condiciones.append(("estres", int(estres)))
    if c.get("id") and c.get("apoyo_comunitario_dia") != p.dia:
        if discapacidad.nivel(p, persona, "fisica"):
            condiciones.append(("movilidad", None))
        if discapacidad.nivel(p, persona, "mental"):
            condiciones.append(("apoyo", None))
    if CC.en_silencio(p, q) and q.crisis_cotidiana.get("ofrecido"):
        return tuple(m for m in condiciones if m[0] not in ("grito", "fragmentos", "estres", "apoyo"))
    return tuple(condiciones)


def atender(p, r, originales, *, autor=None, acreditar=True):
    """Actuar solo sobre las necesidades ofrecidas que siguen vigentes."""
    q = r.persona
    c = r.cuerpo if q is None else getattr(q, "ciclo_vida", None) or {}
    if aprender_estrella.decision(p, c) == "ninguna":
        return False
    persona = q if q is not None else c
    claves = {k for k, _ in r.motivos}.intersection(k for k, _ in originales)
    casos = claves.intersection(("espiritu", "grito", "fragmentos", "revision"))
    if casos and not CC.resolver(p, q, aliviar="estres" not in claves):
        claves.difference_update(casos)
    if "caida" in claves and not caidas.ayudar(p, q):
        claves.remove("caida")
    if "salud" in claves and not p.sis.salud_social.atender_afecciones(persona):
        claves.remove("salud")
    if "estres" in claves:
        d = EP.estado(p, persona)
        d["estres"] = max(0., d["estres"] - mente.AJE("terapia_alivio"))
    if claves.intersection(("movilidad", "apoyo")):
        c["apoyo_comunitario_dia"] = p.dia
    for k in claves.intersection(N.CAMPOS_NPC):
        if q is not None:
            setattr(q, k, 0.)
            a = q.necesidades_npc or {}
            if a.get("fase") == "camino" and a.get("necesidad") == k:
                N.interrumpir(p, q)
        if q is None or k in c:
            c[k] = 0.
    if claves and acreditar:
        if NE.miembro(p, persona) or NE.miembro(p, autor):
            karma_vidas.socorro(p, autor)
        else:
            karma_vidas.registrar(p, autor)
    return claves


def resultado(nombres, claves):
    if claves == {"ganas_bano"}:
        return (tr("Ayudas a {n} a encontrar un baño y le das privacidad.").format(n=nombres[0]) if len(nombres) == 1
                else tr("Ayudas a {n} personas. Se turnan para usar el baño en privado.").format(n=len(nombres)))
    partes = [tr("Ayudas a {n}.").format(n=nombres[0]) if len(nombres) == 1 else tr("Ayudas a {n} personas.").format(n=len(nombres))]
    for clave, mensaje in (
            ("grito", tr("El equipo de salud mental atiende la petición.")),
            ("fragmentos", tr("Una terapeuta escucha y ofrece apoyo.")),
            ("espiritu", tr("La intervención interrumpe el control del espíritu.")),
            ("revision", tr("Una revisión independiente retira la acusación y garantiza atención profesional.")),
            ("caida", tr("Llega ayuda para atender las lesiones.")),
            ("salud", tr("El equipo médico atiende a quienes están enfermos.")),
            ("hambre", tr("Compartís una comida.")), ("sed", tr("Repartes agua.")),
            ("sueno", tr("Encuentras un lugar tranquilo para descansar.")),
            ("suciedad", tr("Facilitas una ducha y ropa limpia.")),
            ("ganas_bano", tr("Indicas dónde está el baño y das privacidad.")),
            ("estres", tr("Escuchas sin prisas y baja el estrés.")),
            ("movilidad", tr("Acompañas a quien necesita ayuda para desplazarse.")),
            ("apoyo", tr("Preparáis juntos un plan para el resto del día."))):
        if clave in claves:
            partes.append(mensaje)
    return " ".join(partes)
