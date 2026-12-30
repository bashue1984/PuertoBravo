"""Encuentros breves según el lugar real. Las escenas solo se eligen tras el acuerdo."""
from . import iglesias, noches
from .i18n import tr


def sede(l):
    if l is None:
        return None
    if l.get("sanatorio"):
        return "sanatorio"
    if (l.get("sede_comunitaria") in ("cristiana", "musulmana", "judia", "hindu", "budista")
            or iglesias.templo(l) or iglesias.congregacion(l)
            or l.get("sonido") == "lugar_iglesia" or l.tipo in ("iglesia", "templo", "mezquita", "sinagoga")):
        return "patio"


def actual(p):
    escena = getattr(p, "_combate_interior", None)
    if escena and escena in p.app.pila and not escena.terminada:
        return sede(escena.l)
    local = getattr(p, "_local", None)
    if local is not None:
        return sede(local)
    if p.j.veh:
        return None
    if p.nadando:
        return "agua" if not p.buceando else None
    return sede(p.lugar_cercano(7))


def permite(p, entorno=None):
    return p.cfg["citas_culto"] or (entorno or actual(p)) != "patio"


def juntos(p, q, entorno):
    return (entorno and permite(p, entorno) and noches.activo(p)
            and (entorno != "agua" or getattr(q, "nadando", False) and not getattr(q, "buceando", False)))


def relato(p, clave, nombre):
    if clave == "agua":
        frases = [
            tr("Dejáis de nadar y flotáis de la mano. {n} te pide un beso. Decís que sí al mismo tiempo y os echáis a reír."),
            tr("Una ola os separa un instante. Al volver a abrazaros, {n} te susurra que esta vez la carrera hasta la orilla puede esperar."),
            tr("A flote, {n} dibuja un círculo sobre el agua. Juntáis las manos en el centro y os dais un beso antes de que se borre.")]
    elif clave == "patio":
        frases = [
            tr("En un rincón tranquilo del patio, {n} te ofrece la mano. Compartís un beso y dejáis que la conversación siga en voz baja."),
            tr("Bajo el alero del patio, {n} empieza a despedirse. Un abrazo se convierte en un beso y la despedida queda para más tarde."),
            tr("En el patio, a solas, {n} te cuenta cómo imaginaba vuestra primera cita. Decidís improvisar el final y os besáis.")]
    elif clave == "sanatorio":
        frases = [
            tr("Lejos de las consultas, {n} te enseña su banco favorito del jardín. Os besáis mientras las hojas crujen bajo vuestros pies."),
            tr("En el jardín del sanatorio, {n} te invita a bailar. Marcáis el ritmo con los pies y acabáis la última vuelta en un abrazo."),
            tr("Al final del paseo por el jardín, {n} te pregunta si te apetece otra vuelta. Os dais un beso y volvéis por el camino largo.")]
    elif clave == "barco":
        frases = [
            tr("El barco se mece suavemente. {n} te rodea con los brazos y os besáis al compás del agua contra el casco."),
            tr("En cubierta, {n} te pide un baile. El primer balanceo os hace perder el paso. El segundo os encuentra en un abrazo.")]
    else:
        return ""
    return noches.frase_de(p, "cita_entorno:" + clave, frases, nombre)


def propuesta(clave):
    if clave == "agua":
        return tr("Proponer una cita en el agua")
    if clave == "patio":
        return tr("Proponer una cita en el patio")
    return tr("Proponer una cita en el jardín del sanatorio")


def ayuda():
    return tr("Un momento a solas en este lugar si ambos queréis. No se paga hotel ni se adelanta el reloj.")
