"""Invitación, asistencia y despedida de los invitados del núcleo leal."""
import random

from . import cita_nucleo, contactos_vivos, encuentros, identidad_prision, menus_iglesia, nucleo_estado as NE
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


def _modos():
    return {
        "presencia": tr("Que me traigan y me devuelvan"),
        "espiritu": tr("Asistir en espíritu"),
        "telefono": tr("Seguir la boda por teléfono"),
        "no": tr("No asistir"),
    }


def _modo(p):
    modo = p.sis.nucleo.estado().get("asistencia_bodas")
    return modo if modo in ("espiritu", "telefono", "no") else "presencia"


def asistencia(p, padre):
    j = p.j
    titulo = tr("Asistencia a las bodas del núcleo")

    def vigente():
        return NE.local(p) and p.j is j and padre() in p.app.pila

    def elegir(valor):
        if not vigente() or p.app.pila[-2:] != [padre(), modos]:
            return
        p.sis.nucleo.estado()["asistencia_bodas"] = valor
        p.app.cerrar(modos)
        padre().refrescar()

    def abrir():
        nonlocal modos
        if not vigente() or p.app.pila[-1] is not padre():
            return
        modos = Menu(p.app, titulo, [Opcion(t, lambda k=k: elegir(k)) for k, t in _modos().items()])
        modos.i = list(_modos()).index(_modo(p))
        p.app.abrir(modos)

    modos = None
    return Opcion(lambda: titulo + ": " + _modos()[_modo(p)], abrir,
                  ayuda=tr("Elige cómo asistir a las bodas entre miembros del núcleo. Tu actividad se reanuda al terminar."))


def _relato(p, boda):
    boda["asistencia"] = "no"
    return tr("Te han enviado un relato de la boda. Puedes escucharlo en el móvil, en Núcleo leal.")


def _titulo(boda):
    a, b = boda["nombres"]
    return tr("Día {dia}. La boda de {a} y {b}").format(dia=boda["dia"], a=a, b=b)


def _votos(a, b):
    return (tr("{a}: «Te elijo en esta vida y en todas las que vengan».").format(a=a),
            tr("{b}: «Y yo a ti. Siempre sabré cómo encontrarte».").format(b=b))


def _momentos(boda):
    a, b = boda["nombres"]
    yield tr("{a}: «Ojalá hubieras podido venir. Te contamos cómo fue. Al principio me temblaban las manos».").format(a=a)
    invitados = boda.get("asistentes_relato", ())
    if invitados:
        yield tr("Nos acompañaron {nombres}.").format(nombres=", ".join(n for n, _ in invitados))
    else:
        yield tr("Celebramos la boda en privado.")
    yield tr("{b}: «Le tomé la mano y nos echamos a reír. Entonces llegó el momento de los votos».").format(b=b)
    yield from _votos(a, b)
    yield tr("Intercambiamos los anillos. Nos dimos un abrazo y nos quedamos así un buen rato.")
    yield tr("Brindamos por ti antes de despedirnos.")
    if invitados:
        yield tr("Se despiden los invitados.")
        for nombre, salida in invitados:
            yield nombre + ". " + _despedida(salida)


def relatos(p, padre):
    j = p.j
    bodas = [r for r in reversed(p.sis.nucleo.estado().get("matrimonios", ()))
             if r.get("asistencia") == "no" and r.get("nombres")]
    if not bodas:
        return []
    titulo = tr("Relatos de bodas del núcleo")
    ayuda = tr("La pareja te cuenta cómo fue su boda, momento a momento.")

    def leer(boda):
        if NE.local(p) and p.j is j and p.app.pila and p.app.pila[-1] is lista:
            p.app.abrir(Menu(p.app, _titulo(boda), [Opcion(t) for t in _momentos(boda)]))

    def abrir():
        if NE.local(p) and p.j is j and p.app.pila and p.app.pila[-1] is padre():
            p.app.abrir(lista)

    lista = Menu(p.app, titulo, [Opcion(_titulo(r), lambda r=r: leer(r), ayuda=ayuda) for r in bodas])
    return [Opcion(titulo, abrir, ayuda=ayuda)]


def convocar(p, boda, a, b):
    """La invitación y sus testigos pertenecen al enlace, no al último menú de invitados."""
    modo = _modo(p)
    boda["nombres"] = [a, b]
    if boda.get("invitados_nucleo"):
        boda["asistentes_relato"] = [[f["nombre"], f["salida"]] for f in p.sis.nucleo.estado()["ultima_boda"]]
    if modo == "no":
        return " " + _relato(p, boda)
    boda["invitacion"] = modo
    p.sis.nucleo._boda_pendiente = True
    return ""


def paso(app):
    """Abrir entre fotogramas, no dentro del reloj de una misión, una sala o un turno."""
    p = getattr(app, "partida", None)
    sis = getattr(getattr(p, "sis", None), "nucleo", None)
    if (not getattr(sis, "_boda_pendiente", False) or not app.pila or p not in app.pila
            or p.transicion or p.j.salud <= 0 or not NE.local(p)):
        return
    cima = app.pila[-1]
    # Una pregunta, el guardado, una transición o un diálogo en curso tienen prioridad.
    if (cima is not p and cima is not getattr(p, "_combate_interior", None)
            and not getattr(cima, "_turno_manual", None) and not getattr(cima, "reloj_actividad", False)):
        return
    miembros = NE.miembros(p)
    pendientes = [r for r in sis.estado().get("matrimonios", ()) if r.get("invitacion")]
    sis._boda_pendiente = False
    for i, boda in enumerate(pendientes):
        a, b = miembros.get(boda.get("a")), miembros.get(boda.get("b"))
        modo = boda.pop("invitacion")
        if not a or not b or modo not in _modos() or _modo(p) == "no" or modo == "no":
            p.decir(_relato(p, boda), prioridad="secundario")
            continue
        sis._boda_pendiente = i + 1 < len(pendientes)
        boda["asistencia"] = modo
        _ceremonia(p, boda, a["nombre"], b["nombre"], modo)
        return


def _ceremonia(p, boda, a, b, modo):
    """La escena tiene su propio espacio de audio. No hay viaje de mapa, abandono de turno ni muerte aparente."""
    titulo = tr("La boda de {a} y {b}").format(a=a, b=b)
    entrada, salida, sonido = {
        "presencia": (tr("El núcleo te lleva a la ceremonia. Te hacen sitio junto a la pareja."),
                      tr("El núcleo te devuelve al lugar donde estabas."), "paso_npc"),
        "espiritu": (tr("Tu cuerpo queda a salvo. Tu espíritu se reúne con la pareja."),
                     tr("Vuelves a tu cuerpo."), "murmullo"),
        "telefono": (tr("Se abre la línea. Sigues la ceremonia en directo por teléfono."),
                     tr("La llamada de la boda ha terminado."), "movil"),
    }[modo]
    escena = menus_iglesia.Ceremonia(p, titulo, final=salida)

    def llegada():
        escena.son(sonido, vol=.55)
        escena.decir(entrada)

    def votos():
        escena.son("anillos", vol=.48 if modo == "telefono" else .8)
        escena.decir(tr("{a} y {b} intercambian sus votos. Se oye un aplauso.").format(a=a, b=b))
        boda["testigo"] = True

    def despedida():
        escena.son("boda_arroz", vol=.32 if modo == "telefono" else .6)
        escena.decir(tr("{a} y {b} se eligen mutuamente y celebran su boda.").format(a=a, b=b))

    escena.paso(.6, titulo, llegada)
    for linea in _votos(a, b):
        escena.paso(1., tr("los votos"), lambda linea=linea: escena.decir(linea))
    escena.paso(1., tr("los votos"), votos)
    escena.paso(1., tr("la salida"), despedida)
    p.app.abrir(escena)
