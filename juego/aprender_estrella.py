"""Preferencias de apoyo y oraciones compartidas. No dependen del credo ni del diagnóstico."""
import heapq
import math
import random
from collections import Counter

from . import ciclo_vida as C, discernimiento, estres_personas as EP, nucleo_estado as NE
from . import armonia_espiritus as A, auxilio_nucleo, crisis_cotidianas as CC
from . import contactos_vivos, invitaciones_nucleo, justicia_npc, karma_vidas, necesidades_npc as N, posesion_estado
from . import identidad_ensenanza
from .i18n import tr
from .menus import Opcion


AZAR = random.Random()
CLAVE = "oracion_estrella"


def decision(p, q, m=None):
    c = (q if isinstance(q, dict) else getattr(q, "ciclo_vida", None)) or {}
    if not m and not c.get(CLAVE):
        return ""
    m = m or NE.ficha(p, c)
    if m:
        return "aprendida" if "aprendida" in (m.get(CLAVE), m["vida"].get(CLAVE)) else ""
    return c.get(CLAVE, "")


def _miembro(p, q):
    pid = getattr(q, "_vida_social_id", "") or (getattr(q, "ficha", None) or {}).get("contacto_id")
    return NE.ficha(p, q) or (NE.contacto(p, pid) if pid else None)


def _aprender(p, c, m, docente, q=None):
    # La decisión persiste por persona. Al incorporarse al núcleo se puede volver a elegir.
    if decision(p, c, m):
        return ""
    if m:
        discernimiento.alinear(p, q if q is not None else c)
        m[CLAVE] = c[CLAVE] = "aprendida"
    elif discernimiento.adepto(p, q):
        if not discernimiento.escuchar(p, q, testimonio=False):
            identidad_ensenanza.recordar(p, q, c)
            return "ahora_no"
    else:
        c[CLAVE] = AZAR.choice(("aprendida", "practica", "ninguna"))
        identidad_ensenanza.recordar(p, q, c)
    if c[CLAVE] == "aprendida":
        karma_vidas.registrar(p, docente, "ensenanza")
    return c[CLAVE]


def ensenar_todos(p):
    """Una lección por identidad vigente, incluso a distancia y sin adelantar el reloj."""
    if not NE.local(p) or p.transicion:
        return 0
    vistos = {NE.identidad(p, p.j)}
    total = 0
    for m in NE.vivos(p):
        if not contactos_vivos.disponible_nucleo(p, m) or m["cuerpo"] in vistos:
            continue
        vistos.add(m["cuerpo"])
        if _aprender(p, m["vida"], m, p.j) == "aprendida":
            total += 1
    return total


def opcion_todos(p, vigente):
    def compartir():
        if not vigente():
            return
        total = ensenar_todos(p)
        if not total:
            return p.decir(tr("Nadie disponible en el núcleo tiene pendiente esta lección."), True)
        p.son("mision_ok", cat="interfaz", vol=.5)
        p.decir(tr("Miembros que han aprendido las oraciones de la Estrella: {n}.").format(n=total), True)

    return Opcion(tr("Enseñar las oraciones de la Estrella a todo el núcleo"), compartir,
        ayuda=tr("Enséñalas a distancia a quienes aún no las conocen. Quienes las aprendan podrán enseñarlas y ganar karma."))


def _disponible(p, q, cuerpos):
    ident = NE.identidad(p, q)
    return (q is not p.j and (not ident or cuerpos[ident] == 1 and ident != NE.identidad(p, p.j))
            and not getattr(q, "deportivo", False) and not posesion_estado.controlado(p, q)
            and invitaciones_nucleo._libre(p, q)
            and not NE.espiritual(p, q))


def paso(p, minutos):
    """Una conversación cada cuarto de hora como máximo, solo entre vecinos que pueden hablar."""
    if (minutos <= 0 or not math.isfinite(minutos) or not NE.local(p)
            or p.transicion or p.explosiones or p.vc_fuegos):
        return ""
    # El turno de charla es local a la sesión. Solo se guardan las decisiones y el karma.
    nucleo = p.sis.nucleo
    total = getattr(nucleo, "_minutos_estrella", 0.) + minutos
    nucleo._minutos_estrella = total % 15
    if total < 15:
        return ""
    docentes = [q for q in p.personas if decision(p, q) == "aprendida"]
    if not docentes:
        return ""
    cuerpos = Counter(NE.identidad(p, q) for q in N.actores(p))
    disponibles = [q for q in docentes if _disponible(p, q, cuerpos)]
    if not disponibles:
        return ""
    turno = getattr(nucleo, "_turno_estrella", 0) % len(disponibles)
    nucleo._turno_estrella = turno + 1
    a = disponibles[turno]
    vecinos = ((a.dist(q.x, q.y), q) for q in p.personas if q is not a and N.humano(q))
    cerca = ((d, q) for d, q in vecinos if d <= 3 and not decision(p, q) and _disponible(p, q, cuerpos))
    for _, b in heapq.nsmallest(8, cerca, key=lambda par: par[0]):
        if not justicia_npc.linea_visible(p, a, b) or not justicia_npc.linea_visible(p, b, a):
            continue
        m = _miembro(p, b)
        c = m["vida"] if m else C.cuerpo(p, b)
        if c.get("id") in (NE.identidad(p, p.j), NE.identidad(p, a)):
            continue
        if _aprender(p, c, m, a, b) == "aprendida":
            return tr("{a} enseña las oraciones de la Estrella a {b}.").format(a=a.nombre, b=b.nombre)
        return ""
    return ""


def ensenar(p, q, m=None):
    if not NE.local(p) or not (q or m) or q is p.j:
        return ""
    m = m or _miembro(p, q)
    c = m["vida"] if m else C.cuerpo(p, q)
    respuesta = _aprender(p, c, m, p.j, q)
    if not respuesta:
        return ""
    nombre = m["nombre"] if m else q.nombre
    if respuesta == "ahora_no":
        return tr("{n} dice: «Gracias por contármelo. Prefiero no aprenderlas ahora».").format(n=nombre)
    if respuesta == "aprendida" and c.get("camino_estrella"):
        return tr("{n} aprende las oraciones de la Estrella y dice: «Dejo las enseñanzas de mi grupo. Quiero seguir el camino de Madre/Padre Dios».").format(n=nombre)
    if c[CLAVE] == "practica":
        return tr("{n} dice: «No creo en eso. Confío en la ciencia y en lo que puedo comprobar. Respeto tu forma de pensar. Si quieres ayudarme de otra manera, te lo agradeceré».").format(n=nombre)
    if c[CLAVE] == "ninguna":
        return tr("{n} dice: «No creo en esa mierda. No quiero que me ayudes de ninguna manera».").format(n=nombre)
    return tr("{n} aprende las oraciones de la Estrella y ya puede rezar sin ayuda.").format(n=nombre)


def _calma(p, q, c, compartida):
    crisis = getattr(q, "crisis_cotidiana", None) or {}
    resuelta = False
    if CC.tipo(p, q) in ("grito", "fragmentos", "espiritu"):
        if crisis.get("enlace") and crisis.get("origen") == A.activa(p):
            resuelta = bool(A.armonizar(p, crisis["origen"]) if compartida else A.devolver(p, crisis["origen"]))
        elif not CC.en_silencio(p, q):
            resuelta = CC.resolver(p, q, "estrella", aliviar=False)
    estado = EP.estado(p, c)
    sufria = resuelta or estado["estres"] > 0
    if sufria:
        estado["estres"] = 0.
        estado["animo"] = max(80., estado.get("animo", 50))
    return sufria


def juntos(p, q, m=None):
    if not NE.local(p) or not (q or m) or q is p.j:
        return ""
    m = m or _miembro(p, q)
    if decision(p, q, m) != "aprendida":
        return ""
    c = m["vida"] if m else C.cuerpo(p, q)
    nombre = m["nombre"] if m else q.nombre
    apoyado = False
    if q is None:
        destino = auxilio_nucleo._destino(p, m)
        if destino:
            q, fila = destino
            if q is None:
                apoyado = CC.apoyar_a_distancia(None, (fila or {}).get("cuerpo") or {})
    reciente = c.pop("consuelo_estrella", 0.) > 0
    atendido = _calma(p, q, c, True) or apoyado
    if atendido and m:
        karma_vidas.socorro(p)
    if atendido or reciente:
        EP.estado(p, c)["animo"] = 100.
        return tr("Al rezar juntos, la luz del Poder Soberano de la Luz brilla con más intensidad. {n} se llena de alegría.").format(n=nombre)
    return tr("Tú y {n} compartís un momento de paz.").format(n=nombre)


def por_su_cuenta(p, q, tiempo, episodio=False):
    """La primera respuesta ocurre antes de que una presencia tome el control."""
    if tiempo <= 0:
        return False
    c = getattr(q, "ciclo_vida", None) or {}
    if c.get(CLAVE) != "aprendida":
        return False
    if c.get("consuelo_estrella"):
        c["consuelo_estrella"] = max(0., c["consuelo_estrella"] - tiempo)
    if not episodio and (c.get("estres_social") or {}).get("estres", 0) < 50:
        return False
    if (getattr(q, "muerto", False) or getattr(q, "inconsciente", False) or getattr(q, "dormido", False)
            or not NE.local(p) or not _calma(p, q, c, False)):
        return False
    c["consuelo_estrella"] = 60.
    CC._avisar(p, q, tr("{n} reza las oraciones de la Estrella por su cuenta y recupera la calma."))
    return True


def opciones(p, obtener_menu, disponible, q=None, m=None):
    if not NE.local(p) or not (q or m) or q is p.j:
        return []
    m = m or _miembro(p, q)
    estado = decision(p, q, m)
    if estado in ("practica", "ninguna"):
        return []
    cuerpo = p.j
    nombre = m["nombre"] if m else q.nombre
    texto = tr("Rezar las oraciones de la Estrella con {n}") if estado else tr("Enseñar las oraciones de la Estrella a {n}")

    def pedir():
        menu = obtener_menu()
        if (not p.app.pila or p.app.pila[-1] is not menu or p.j is not cuerpo or not disponible()
                or m and NE.miembros(p).get(m["id"]) is not m or estado != decision(p, q, m)):
            return
        mensaje = juntos(p, q, m) if estado else ensenar(p, q, m)
        menu.refrescar(False)
        if mensaje:
            p.decir(mensaje, True)

    return [Opcion(texto.format(n=nombre), pedir, ayuda=tr("La decisión de cada persona se respeta. El núcleo siempre acepta aprender y puede compartir la oración a distancia."))]
