"""Invitación, asistencia y despedida de los invitados del núcleo leal."""
import random

from . import cita_nucleo, contactos_vivos, encuentros, identidad_prision, nucleo_estado as NE
from .i18n import tr
from .menus import Menu, Opcion


def _activa(p):
    return NE.local(p) and p.sis.nucleo.estado().get("invitar_bodas") is True


def opcion(p, padre):
    jugador = p.j

    def texto():
        valor = tr("Sí") if _activa(p) else tr("No")
        return tr("Invitar a todo el núcleo a las bodas") + ": " + valor

    def cambiar():
        menu = padre()
        if not (NE.local(p) and p.j is jugador and p.app.pila and p.app.pila[-1] is menu):
            return
        p.sis.nucleo.estado()["invitar_bodas"] = not _activa(p)
        menu.refrescar()

    return Opcion(texto, cambiar, ayuda=tr("Se aplica también a las próximas bodas. Cada invitado decide qué hacer después."))


def _despedida(accion):
    if accion == "turno":
        return tr("Vuelve a su turno.")
    if accion == "familia":
        return tr("Asiste con la familia.")
    if accion == "quedarse":
        return tr("Se queda contigo.")
    if accion == "pasear":
        return tr("Sale a pasear.")
    return tr("Vuelve a lo que hacía.")


def lista(p, padre):
    invitados = p.sis.nucleo.estado().get("ultima_boda")
    if not isinstance(invitados, list) or not invitados:
        return []
    j = p.j
    titulo = tr("Invitados de la última boda")

    def mostrar():
        if p.j is j and NE.local(p) and p.app.pila and p.app.pila[-1] is padre():
            filas = [Opcion(f["nombre"] + ". " + _despedida(f["salida"])) for f in invitados]
            p.app.abrir(Menu(p.app, titulo, filas))

    return [Opcion(titulo, mostrar)]


def _de_turno(p, m, actor):
    ident = m.get("prision_id")
    if ident and identidad_prision.guardia_de_turno(p, ident):
        ficha = identidad_prision.expediente(p, ident)
        return not ficha.get("jubilado") and ficha.get("decision_guardia") not in ("sale", "fuera")
    if actor is not None and (actor.tipo == "policia" or getattr(actor, "puesto", None) is not None
                              or (getattr(actor, "ficha", None) or {}).get("empleo")):
        return True
    perfil = p.persona_social(m["social"]) if m.get("social") and not ident else None
    return bool(perfil and encuentros.modo(p) != "apagado" and encuentros.presente(p, perfil))


def _elegir_salida():
    return random.choice(("quedarse", "volver", "pasear"))


def _despues(p, m, sala, actor, local):
    # La ceremonia es instantánea. No mover al guardia ni perder una tarea, una cita o una plaza de viaje.
    if _de_turno(p, m, actor):
        return "turno"
    if not local:
        return "volver"
    guardia = m.get("prision_id") and identidad_prision.turno_guardia(p, m["prision_id"]) is not None
    if not guardia and not cita_nucleo._valido(p, m):
        return "volver"
    decision = _elegir_salida()
    if decision == "volver":
        return decision
    if guardia:
        q = p.sis.nucleo.visita_tras_boda(m, sala, decision == "pasear")
    else:
        q = cita_nucleo._reunir(p, m, sala, seleccionar=False)
    if q is None:
        return "volver"
    if decision == "pasear":
        if sala is not None:
            p.sis.interiores_fisicos.visitas.pasear_tras_cita(sala, q)
        else:
            q.estado = "pasea"
    return decision


def celebrar(p, pers, r, *, pareja=()):
    """Una ficha por cuerpo. Los invitados que vuelven al trabajo no dejan copias en la sala."""
    if not _activa(p):
        return ""
    familia = getattr(p.j, "ciclo_vida", {}).get("familia", {})
    asistentes = {(familia.get(fid, {}).get("cuerpo") or {}).get("id") for fid in r.get("asistentes_boda", ())}
    vistos = {NE.identidad(p, p.j), *pareja}
    conyuge = NE.contacto(p, pers["id"]) if pers else None
    if conyuge:
        vistos.add(conyuge["cuerpo"])
    sala = getattr(p, "_combate_interior", None)
    local = not pareja and cita_nucleo._lugar(p, sala)
    actores = {NE.identidad(p, q): q for q in p.personas}
    invitados = []
    for m in list(NE.miembros(p).values()):
        if not contactos_vivos.disponible_nucleo(p, m) or m["cuerpo"] in vistos:
            continue
        cuerpo = m["cuerpo"]
        vistos.add(cuerpo)
        salida = "familia" if cuerpo in asistentes else _despues(p, m, sala, actores.get(cuerpo), local)
        invitados.append(dict(id=m["id"], cuerpo=cuerpo, nombre=m["nombre"], salida=salida))
    p.sis.nucleo.estado()["ultima_boda"] = invitados
    r["invitados_nucleo"] = [f["id"] for f in invitados]
    if not invitados:
        return ""
    return " " + tr("Asisten {n} miembros del núcleo. Consulta los invitados en el móvil, en Núcleo leal.").format(n=len(invitados))
