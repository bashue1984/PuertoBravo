"""La comunidad civil de la Aurora comparte el historial de la tripulación, sin duplicar actores."""
from . import espiritu_estado as E, posesion_estado
from .estado_infancia import en_curso
from .i18n import tr
from .menus import Menu, Opcion


SECTORES = ("salud", "taller", "archivo")


def _alianza(p):
    n = getattr(getattr(p.j, "comunidad", None), "nucleo", None)
    a = n.get("alianza_alienigena") if isinstance(n, dict) else None
    return a if isinstance(a, dict) and a.get("v") == 1 else {}


def _disponible(p):
    return (E.local(p) and E.puede_actuar(p) and not en_curso(p) and not p.transicion and p.j.salud > 0
            and not posesion_estado.activa(p) and not p.sis.posesion.vista_remota())


def _n(d, k):
    n = d.get(k) if isinstance(d, dict) else None
    return n if type(n) is int and n > 0 else 0


def _fichas():
    return {
        "salud": (tr("Clínica de Vela"), tr("Semilla de luz"),
                  tr("Vela dice que allí las camas se abren como flores. Ayuda a preparar una para los recién llegados."),
                  tr("Recupera hasta 40 puntos de salud.")),
        "taller": (tr("Taller de Tob"), tr("Parche de casco"),
                   tr("Tob enseña a los aprendices a escuchar los motores. Ayuda a reparar los transbordadores del barrio."),
                   tr("Repara hasta la mitad de la resistencia máxima de tu vehículo. No apaga incendios.")),
        "archivo": (tr("Archivo de Umi"), tr("Prisma de recuerdos"),
                    tr("Umi conserva la voz de cada familia que cruzó el vacío. Ayuda a traducir sus historias."),
                    tr("Alivia hasta 25 puntos de estrés y sube el ánimo hasta 10 puntos.")),
    }


def prioridad(d):
    # Cada delegado propone su sector. Decide el que menos turnos ha recibido.
    # La presidencia rota para desempatar sin favorecer siempre a la clínica.
    i = _n(d, "jornadas") % len(SECTORES)
    return min(SECTORES[i:] + SECTORES[:i], key=lambda k: _n(d.get("turnos"), k))


def _libre(p):
    return (_disponible(p) and not p.jus_preso() and not p.j.veh and not p.caida and not p.nadando
            and not p.vuelo_alt() and not p.mision and not p.trabajo and not p.guerra and not p.j.estrellas
            and not getattr(p, "_combate_interior", None))


def trabajar(p, sector):
    a = _alianza(p)
    if not _libre(p) or not a.get("rescatados") or sector not in SECTORES:
        return tr("Para colaborar necesitas un rescate, tiempo libre y estar a pie, a salvo y sin búsqueda.")
    j = p.j
    p.pasar_horas(1)
    if (p.j is not j or not _disponible(p) or _alianza(p) is not a
            or p.j.comunidad.ciclo_vida.get("muerte_pendiente")):
        return ""
    d = a.setdefault("asamblea", {})
    unidades = 2 if prioridad(d) == sector else 1
    turnos = d.setdefault("turnos", {})
    turnos[sector] = _n(turnos, sector) + 1
    bienes = d.setdefault("bienes", {})
    bienes[sector] = _n(bienes, sector) + unidades
    d.update(jornadas=_n(d, "jornadas") + 1, sector=sector)
    a["confianza"] = _n(a, "confianza") + 10
    p.son("recoger", cat="interfaz")
    return tr("Turno terminado. {objeto}, unidades recibidas: {n}. Confianza alienígena: {valor}.").format(
        objeto=_fichas()[sector][1], n=unidades, valor=a["confianza"])


def _invitaciones(d):
    return min(_n(d.get("turnos"), k) for k in SECTORES) - _n(d, "cenas")


def cenar(p):
    d = _alianza(p).get("asamblea", {})
    if not _libre(p) or _invitaciones(d) < 1:
        return ""
    indice = _n(d, "cenas")
    d["cenas"] = indice + 1
    p.j.hambre = max(0., p.j.hambre - 40)
    p.j.sed = max(0., p.j.sed - 40)
    p.mv_estres(-15, callar=True)
    if p.j.animo < 100:
        p.cambiar_animo(8)
    return (
        tr("Vela parte un pan de luna en cuatro. Aquí el primer trozo es para la última persona que llegó. Hoy es tuyo."),
        tr("Tob golpea el borde de su cuenco. Las mesas responden por turno hasta que toda la plaza retumba."),
        tr("Umi recoge las voces de la cena en un prisma. Entre las risas reconoces la tuya."),
    )[indice % 3]


def usar(p, k):
    d = _alianza(p).get("asamblea", {})
    bienes = d.get("bienes", {})
    if not _disponible(p) or k not in SECTORES or not _n(bienes, k):
        return ""
    j, v = p.j, p.j.veh
    usado = False
    if k == "salud" and j.salud < j.salud_max:
        j.salud = min(j.salud_max, j.salud + 40)
        usado = True
    elif k == "taller" and (v is not None and v in p.vehiculos and not v.muerto and 0 < v.salud < v.salud_max
                            and v.ardiendo < 0 and not getattr(v, "fuego", None)):
        v.salud = min(v.salud_max, v.salud + v.salud_max * .5)
        usado = True
    elif k == "archivo":
        antes = (p.mv()["estres"], j.animo)
        p.mv_estres(-25, callar=True)
        if j.animo < 100:
            p.cambiar_animo(10)
        usado = antes != (p.mv()["estres"], j.animo)
    if not usado:
        return tr("Ahora no tendría efecto. Conservas el objeto.")
    bienes[k] -= 1
    p.son("menu_ok", cat="interfaz")
    return tr("Has usado un objeto de la Aurora. {objeto}. Quedan {n}.").format(objeto=_fichas()[k][1], n=bienes[k])


def suministros(p):
    d = _alianza(p).get("asamblea", {})
    if not _disponible(p) or not any(_n(d.get("bienes"), k) for k in SECTORES):
        return []
    return [Opcion(tr("Suministros de la Aurora"), lambda: abrir(p, inventario=True),
                   ayuda=tr("Usa una semilla, un parche o un prisma. Solo se gasta si surte efecto."))]


def abrir(p, inventario=False, al_colaborar=None, valido=None):
    if not _disponible(p):
        return
    j, mapa = p.j, p.mundo

    def vigente():
        return (_disponible(p) and p.j is j and p.mundo is mapa and (valido is None or valido())
                and p.app.pila and p.app.pila[-1] is menu)

    def accion(k, turno=False):
        if not vigente():
            return
        anterior = _n(_alianza(p).get("asamblea"), "jornadas")
        if turno:
            mensaje = trabajar(p, k)
        else:
            mensaje = cenar(p) if k == "cena" else usar(p, k)
        if not vigente():
            return
        if turno and al_colaborar is not None and _n(_alianza(p).get("asamblea"), "jornadas") > anterior:
            mensaje += al_colaborar()
        if not turno:
            # Al gastar la última unidad no dejes otro objeto bajo Intro.
            d = _alianza(p).get("asamblea", {})
            if k == "cena" or not _n(d.get("bienes"), k):
                menu.i = len(menu.opciones) if inventario else 0
        menu.refrescar(False)
        if mensaje:
            p.decir(mensaje, True)

    def opciones():
        a = _alianza(p)
        d = a.get("asamblea", {})
        fichas = _fichas()
        ops = []
        if not inventario:
            if not a.get("rescatados"):
                t = tr("La Asamblea de la Aurora reúne a tres barrios. Sigue una señal de auxilio y libera a alguien para colaborar.")
                return [Opcion(t, lambda: p.decir(t, True), ayuda=t)]
            t = tr("La asamblea da prioridad a {nombre}. Turnos completados: {n}. Tripulantes rescatados: {r}.").format(
                nombre=fichas[prioridad(d)][0], n=_n(d, "jornadas"), r=len(a["rescatados"]))
            ops.append(Opcion(t, lambda: p.decir(t, True),
                              ayuda=tr("El barrio con menos ayuda recibe prioridad. Los delegados se turnan para desempatar.")))
            for k, (nombre, objeto, tarea, efecto) in fichas.items():
                titulo = tr("{nombre}. Colaborar una hora. {objeto}, unidades: {n}.").format(
                    nombre=nombre, objeto=objeto, n=2 if k == prioridad(d) else 1)
                ops.append(Opcion(titulo, lambda k=k: accion(k, True), ayuda=tarea + " " + efecto))
            if _invitaciones(d) > 0 and _libre(p):
                ops.append(Opcion(tr("Cenar con los tres barrios. Invitaciones: {n}.").format(n=_invitaciones(d)),
                                  lambda: accion("cena"),
                                  ayuda=tr("Completa un turno en cada barrio para compartir una cena que alivia el hambre, la sed y el estrés.")))
        for k, (_, objeto, _, efecto) in fichas.items():
            n = _n(d.get("bienes"), k)
            if n:
                ops.append(Opcion(tr("Usar: {objeto}. Quedan {n}.").format(objeto=objeto, n=n),
                                  lambda k=k: accion(k, False), ayuda=efecto))
        return ops

    titulo = tr("Suministros de la Aurora") if inventario else tr("Asamblea de la Aurora")
    menu = Menu(p.app, titulo, opciones)
    p.app.abrir(menu)


def opcion(p, al_colaborar, valido):
    return Opcion(tr("Asamblea de la Aurora"), lambda: abrir(p, al_colaborar=al_colaborar, valido=valido),
                  ayuda=tr("Tras un rescate, ayuda a un barrio durante una hora para ganar suministros y diez puntos de confianza."))
