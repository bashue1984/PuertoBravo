"""El interés y la invitación van antes de la acción. El acoso nunca genera una cita."""
import random
import uuid

from . import charla, higiene_citas, delitos_peatones, equipo_especial, estres_personas, justicia_npc, noches, nucleo_estado
from .i18n import tr
from .menus import Opcion


def _libre(p, q):
    return (q in p.personas and q.salud > 0 and not q.muerto and not q.hostil
            and not delitos_peatones.por_edad_o_familia(p, q) and not equipo_especial.incapacitado(p, q)
            and (nucleo_estado.interlocutor(p, q) or not nucleo_estado.historica(p, q))
            and not any(getattr(q, k, None) for k in ("rehen", "reducido", "dormido", "provocado", "desaparecido"))
            and q.estado not in ("huye", "ataca"))


def _perfil(f):
    return (isinstance(f, dict) and all(k in f for k in ("edad", "disponible", "genero", "le_atraen", "confianza", "nombre"))
            and isinstance(f["edad"], (int, float)) and f["edad"] >= 18 and isinstance(f["confianza"], (int, float))
            and isinstance(f["le_atraen"], str) and f["genero"] in ("h", "m", "x"))


def contacto_disponible(p, q, f):
    """El número guardado y la persona presente comparten los mismos límites."""
    pid = getattr(q, "_vida_social_id", None) or f.get("contacto_id")
    if not pid:
        return True
    if f.get("contacto_id") and f["contacto_id"] != pid:
        return False
    return (not p.sis.amistades.solo_amigos(pid) and not p.sis.agresion_social.le_teme(pid)
            and p.fp_retenido("pareja", pid) is None and p.persona_social(pid) is not None)


def _mutuo(p, q):
    return (p.vida_sentimental() and noches.activo(p) and _libre(p, q)
            and _perfil(getattr(q, "ficha", None)) and p._interes_mutuo(q.ficha)
            and p.puede_proponer(q) and contacto_disponible(p, q, q.ficha) and noches.presencia_actual(p, q=q))


def aplazamiento(nombre):
    return tr('{n} dice: «Ahora no. Primero despistamos a la policía y luego jugamos». Os dais un beso y un abrazo. Una breve caricia en la espalda deja la promesa de algo más.').format(n=nombre)


def buscados(p, q):
    return bool(p.j.estrellas or justicia_npc.denunciado(p, q)) and not nucleo_estado.interlocutor(p, q)


def aplazar(p, q):
    """Un aplazamiento no reserva hotel ni acepta un encuentro futuro."""
    if not _mutuo(p, q) or not justicia_npc.linea_visible(p, p.j, q):
        p.decir(tr("Con la policía detrás no es momento."), True)
        return
    q._cita_aplazada = (id(p.j), id(p.mundo))
    p.decir(aplazamiento(q.ficha["nombre"]), True)


def pendiente_de_retomar(p, q):
    return getattr(q, "_cita_aplazada", None) == (id(p.j), id(p.mundo))


def iniciativa_npc(p, q, otro):
    """No interrumpe el reloj con un diálogo. Para responder hay que seguir cara a cara."""
    if not noches.activo(p) or not p.vida_sentimental() or not _libre(p, q):
        return False
    if otro is p.j:
        if p.truco("sin_bano") or not _mutuo(p, q):
            return False
        q.ganas_bano = 0.
        q._invitacion_calle = (id(p.j), id(p.mundo), p.dia, p.reloj)
        p.decir(tr("{n} te propone una cita en privado. Abre Baños en el inventario para responder si quieres.").format(n=q.ficha["nombre"]))
        return True
    if not _libre(p, otro) or otro is q:
        return False
    a, b = charla.ficha(q), charla.ficha(otro)
    if not _perfil(a) or not _perfil(b):
        return False
    if not all(f["disponible"] and g["genero"] in f["le_atraen"]
               and not f.get("ofendido") and not f.get("calabazas") for f, g in ((a, b), (b, a))):
        return False
    # Cada cual decide. Si hay una propuesta, un rechazo también termina la interacción.
    if random.random() >= .5:
        return False
    q.ganas_bano = 0.
    if random.random() < .5:
        if ((justicia_npc.denunciado(p, q) or justicia_npc.denunciado(p, otro))
                and not (nucleo_estado.interlocutor(p, q) and nucleo_estado.interlocutor(p, otro))):
            if justicia_npc._ve(p, p.j, q) and justicia_npc._ve(p, p.j, otro):
                p.decir(tr("{a} y {b} se dan un beso, se abrazan y se acarician la espalda. Quedan en volver a verse cuando despisten a la policía.").format(a=q.nombre, b=otro.nombre))
            return True
        higiene_citas.entre_vecinos(p, q, otro)
        for persona in (q, otro):
            estres_personas.aliviar_actividad(p, estres_personas.preparar_alivio(p, persona))
        if justicia_npc._ve(p, p.j, q):
            p.decir(tr("{a} y {b} acuerdan pasar una noche juntos en privado.").format(a=q.nombre, b=otro.nombre))
    return True


def _vigente(p, q):
    invitacion = getattr(q, "_invitacion_calle", None)
    return (invitacion and invitacion[0] == id(p.j) and invitacion[1] == id(p.mundo) and invitacion[2] == p.dia
            and 0 <= p.reloj - invitacion[3] < 30 and _mutuo(p, q) and justicia_npc.linea_visible(p, p.j, q))


def opciones(p, elegido, actual, terminar, visita):
    def responder(q, pendiente, aceptar):
        if not actual() or not visita.vigente() or not (_vigente(p, q) if pendiente else elegido() is q and _mutuo(p, q)):
            return
        if not pendiente and not pendiente_de_retomar(p, q) and p.j.bano.ganas < 1:
            return
        visita.atender()
        q.__dict__.pop("_invitacion_calle", None)
        if not aceptar:
            q.__dict__.pop("_cita_aplazada", None)
            p.app.pila[-1].refrescar(False)
            p.decir(tr("Declinas la invitación. Cada cual sigue su camino."), True)
            return
        terminar()
        def aceptar_cita():
            if not q.ficha.get("apuro_id"):
                q.ficha["apuro_id"] = uuid.uuid4().hex

        p.proponer_aventura(q, al_aceptar=aceptar_cita, cita_bano=visita)

    lista = []
    for q in p.personas:
        if _vigente(p, q):
            lista.append(Opcion(tr("Aceptar la invitación de {n}").format(n=q.ficha["nombre"]),
                                lambda q=q: responder(q, True, True), ayuda=_ayuda()))
            lista.append(Opcion(tr("Rechazar la invitación de {n}").format(n=q.ficha["nombre"]),
                                lambda q=q: responder(q, True, False), ayuda=tr("Sin coste ni consecuencias.")))
    q = elegido()
    if q is not None and _mutuo(p, q) and not _vigente(p, q) and (p.j.bano.ganas >= 1 or pendiente_de_retomar(p, q)):
        texto = (tr("Retomar la invitación a {n}") if pendiente_de_retomar(p, q)
                 else tr("Proponer una cita en privado a {n}"))
        lista.append(Opcion(texto.format(n=q.ficha["nombre"]),
                            lambda: responder(q, False, True), ayuda=_ayuda()))
    return lista


def _ayuda():
    return tr("Solo si ambos queréis. Se aplican las condiciones de las citas, incluido el coste del hotel si no tienes casa. No hay acoso.")
