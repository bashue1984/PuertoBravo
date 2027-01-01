"""Conversaciones breves del módulo. Nadie abandona su ruta ni abre un menú por hablar."""
from . import calle, espiritu_estado, estres_personas, identidad_prision, justicia_npc
from . import bodas_nucleo, nucleo_estado, romance_penal, telepatia_nucleo
from .i18n import tr


def _libre(s, q):
    ocupacion = getattr(q, "necesidades_npc", None)
    return (not q.hostil and q.estado in ("quieto", "pasea") and q is not s.control.host
            and not (isinstance(ocupacion, dict) and ocupacion.get("fase"))
            and s.disponible(q) and identidad_prision.disponible(s.p, q.prision_id))


def _reciente(registro, ahora):
    # La marca en minutos de calendario sobrevive a volver al módulo y a cargar la partida.
    anterior = registro.get("ronda_social")
    fecha = anterior.get("minuto") if isinstance(anterior, dict) else None
    return isinstance(fecha, (int, float)) and 0 <= ahora - fecha < 30


def _puede_oir(s, q, *, radio=False):
    p = s.p
    cada = calle.CHARLA.get(p.cfg["charla_peatones"])
    if not cada or p.t < getattr(s, "_ronda_voz", 0.) or s.destino or p.j.estrellas:
        return False
    return radio or q.dist(*p.pos()) <= 10 and justicia_npc.linea_visible(p, q, p.j)


def _decir(s, texto):
    p = s.p
    s._ronda_voz = p.t + max(15., calle.aj(calle.CHARLA[p.cfg["charla_peatones"]]))
    p.decir(texto, prioridad="secundario")


def _saludar(s, q):
    """Solo sugerir J si J permite hablar con quien ha saludado, sin quitar la selección."""
    p = s.p
    if q.dist(*p.pos()) > 3 or espiritu_estado.en_espiritu(p):
        return False
    objetivo = p.objetivo
    if objetivo not in s.gente or not s.disponible(objetivo):
        objetivo = min((a for a in s.gente if s.disponible(a)), key=lambda a: a.dist(*p.pos()), default=None)
    if objetivo is not q:
        return False
    if q.prision_guardia:
        if romance_penal.en_servicio(p, q.prision_id):
            frase = tr("{n} te saluda. «Estoy de ronda. Si necesitas algo, dímelo». Pulsa J para hablar.")
        else:
            frase = tr("{n} te saluda. «El cambio de turno es a las seis. Ahora tengo un momento». Pulsa J para hablar.")
    elif s.visita is not None:
        frase = tr("{n} se acerca. «¿Qué se cuenta ahí fuera?» Pulsa J para hablar.")
    else:
        frase = tr("{n} te hace una seña. «Si quieres compañía en el patio, cuenta conmigo». Pulsa J para hablar.")
    _decir(s, frase.format(n=q.nombre))
    return True


def _charlar(p, a, b):
    """Una conversación no da confianza ni paga favores al jugador."""
    guardia = a.prision_guardia or b.prision_guardia
    apoyo = False
    if estres_personas.activo(p):
        for q in (a, b):
            if q.prision_guardia:
                continue
            nivel = estres_personas.estado(p, q)["estres"]
            if nivel > 0:
                estres_personas.sumar_npc(p, q, -5 if guardia else -3)
                apoyo = True
    if a.prision_guardia:
        if b.prision_guardia:
            frase = tr("{a} y {b} repasan las novedades del turno y se reparten la ronda.")
        elif apoyo:
            frase = tr("{a} pregunta a {b} cómo lleva el encierro. «Me ayuda que alguien me escuche. Gracias».")
        else:
            frase = tr("{a} comprueba que {b} tenga ropa limpia. «Sí, gracias. Hoy toca lavandería».")
    elif b.prision_guardia:
        frase = tr("{a} pregunta a {b} si pueden hablar un momento. «Claro, te escucho».")
    elif apoyo:
        frase = tr("{a} y {b} hablan de lo mucho que echan de menos su casa. «Aquí nos tenemos el uno al otro».")
    else:
        frase = tr("{a} le recomienda un libro a {b}. «Cuando lo termines, lo comentamos en el patio».")
    return frase.format(a=a.nombre, b=b.nombre)


def _relevo(s, q, ahora):
    """Los puestos están separados. La radio permite hablar sin abandonar la ronda."""
    p = s.p
    a = nucleo_estado.ficha(p, q)
    if not a:
        return False
    for otro in s.gente:
        if otro is q or not otro.prision_guardia or not _libre(s, otro):
            continue
        texto = bodas_nucleo.trato_guardias(p, a, nucleo_estado.ficha(p, otro))
        if not texto:
            continue
        for uno, dos in ((q, otro), (otro, q)):
            identidad_prision.expediente(p, uno.prision_id)["ronda_social"] = {"minuto": ahora, "con": dos.prision_id}
        telepatia_nucleo.recordar(p, texto)
        if _puede_oir(s, q, radio=True):
            _decir(s, tr("Por radio. {texto}").format(texto=texto))
        return True
    return False


def fuera(p):
    """Los compañeros siguen en contacto incluso si solo uno decidió salir del módulo."""
    if (p.transicion or p.j.salud <= 0 or p.vc_fuegos or p.explosiones
            or getattr(p, "_combate_interior", None) or not p.app.pila or p.app.pila[-1] is not p):
        return
    guardias = [m for m in nucleo_estado.miembros(p).values() if m.get("prision_id") and bodas_nucleo._guardia(p, m)]
    for i, a in enumerate(guardias):
        for b in guardias[i + 1:]:
            texto = bodas_nucleo.trato_guardias(p, a, b)
            telepatia_nucleo.recordar(p, texto)
            if not texto or p.j.estrellas or not calle.CHARLA.get(p.cfg["charla_peatones"]):
                continue
            if any((q := bodas_nucleo._actor(p, m)) and q.dist(*p.pos()) <= 10
                   and justicia_npc.linea_visible(p, q, p.j) for m in (a, b)):
                p.decir(tr("Por radio. {texto}").format(texto=texto), prioridad="secundario")
                return


def paso(s, q, dt):
    """Dentro de Escena.contexto, antes del desplazamiento normal de cada persona."""
    p = s.p
    if (dt <= 0 or p.t < getattr(q, "_ronda_revisar", 0.) or p.mundo is not s.mundo
            or not s.ronda or s.parte or p.vc_fuegos or p.explosiones or not s.app.pila or s.app.pila[-1] is not s):
        return
    q._ronda_revisar = p.t + 2.
    if (not nucleo_estado.local(p) or not s.vigente_en(s) or not _libre(s, q)
            or any(a.hostil and not a.muerto for a in s.gente)):
        return
    ahora = p.dia * 1440 + p.reloj
    if q.prision_guardia and _relevo(s, q, ahora):
        return
    r = identidad_prision.expediente(p, q.prision_id)
    if not r or _reciente(r, ahora):
        return
    audible = _puede_oir(s, q)
    if audible and _saludar(s, q):
        r["ronda_social"] = {"minuto": ahora, "con": "jugador"}
        return
    for otro in sorted(s.gente, key=lambda a: q.dist(a.x, a.y)):
        if otro is q or q.dist(otro.x, otro.y) > 4 or not _libre(s, otro):
            continue
        if (q.prision_guardia and otro.prision_guardia
                and nucleo_estado.miembro(p, q) and nucleo_estado.miembro(p, otro)):
            continue
        b = identidad_prision.expediente(p, otro.prision_id)
        if not b or _reciente(b, ahora) or not justicia_npc.linea_visible(p, q, otro):
            continue
        r["ronda_social"] = {"minuto": ahora, "con": otro.prision_id}
        b["ronda_social"] = {"minuto": ahora, "con": q.prision_id}
        texto = _charlar(p, q, otro)
        if nucleo_estado.miembro(p, q) or nucleo_estado.miembro(p, otro):
            telepatia_nucleo.recordar(p, texto)
        if audible and otro.dist(*p.pos()) <= 10 and justicia_npc.linea_visible(p, otro, p.j):
            _decir(s, texto)
        return
