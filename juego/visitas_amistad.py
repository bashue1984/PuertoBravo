"""Una noche entre amistades. Las dos visitas terminan en el punto de partida."""
from . import amistades
from . import afecto_cotidiano as AC, ciclo_vida as C, contactos_vivos as CV, espiritu_estado as EE
from .i18n import tr
from .menus import Menu, Opcion


def _amistad(p, avance=None):
    d = p.j.infancia.datos
    if not d or not d.get("amistad_persona"):
        return None
    sistema = p.sis.amistad_infancia
    if not sistema.vigente() or p.jus_preso() or p.j.salud <= 0 or EE.en_espiritu(p):
        return None
    if p.j.estrellas and (d.get("fase") != "adulta" or not amistades.miembro_nucleo(p, d["amistad_persona"]["id"])):
        return None
    f = sistema.registro_actual()
    if (not CV.disponible(p, f) or f.get("mapa") != p.mundo.id or C.cuerpo(p).get("muerto")
            or f.get("protagonista") != C.cuerpo(p).get("id") or AC._amistad(p) is not f
            or not AC._actual(p)):
        return None
    if d.get("fase") == "infancia":
        if C.edad(p) < 6 or (p.sis.infancia.avanzando and avance is not d.get("avance")):
            return None
    elif (d.get("fase") != "adulta" or not d.get("amistad_liberada")
          or d["amistad_persona"]["id"] not in p.j.relaciones):
        return None
    return f


def _casa(p):
    d = p.j.infancia.datos
    if d.get("fase") == "infancia":
        return p.lugares.get(d.get("hogar"))
    for ident in p.j.propiedades:
        l = p.lugares.get(ident)
        if (l and l.tipo in ("casa", "casa_pareja") and l.mapa == p.mundo.id
                and p.lugar_abierto(l) and not p.alquilada(ident)):
            return l
    return None


def _dormir(p, infancia):
    if infancia:
        return p.sis.infancia._avanzar_reloj(480) >= 480 - 1e-7
    return AC.dormir_medido(p, 8)[1]


def visita_plan(p, avance, en_casa):
    s = p.sis.infancia
    if (not s.avanzando or s.datos["avance"] is not avance
            or avance.get("pausado") or p.reloj + 480 >= 1440 or en_casa and not _casa(p)):
        return False
    f = _amistad(p, avance)
    if f is None or s._avanzar_reloj(480, avance=avance) < 480 or _amistad(p, avance) is not f:
        return False
    p.j.sueno = 0.
    AC.premiar(p, personas=[f])
    return True


def opciones(p):
    f = _amistad(p)
    if f is None:
        return []
    app, j, mundo, c, otro = p.app, p.j, p.mundo, C.cuerpo(p), f["cuerpo"]
    infancia = j.infancia.datos["fase"] == "infancia"
    titulo = tr("Noche en casa con {nombre}").format(nombre=f["nombre"])

    def vigente():
        return (p.j is j and p.mundo is mundo and _amistad(p) is f and C.cuerpo(p) is c
                and f.get("cuerpo") is otro and infancia == (j.infancia.datos["fase"] == "infancia"))

    def abrir():
        if not vigente():
            return
        casa = _casa(p)

        def pasar(en_casa):
            if not app.pila or app.pila[-1] is not menu:
                return
            app.cerrar(menu)
            if not vigente() or (en_casa and (not casa or _casa(p) is not casa)):
                return
            origen = app.pila[-1] if app.pila else None
            completo = _dormir(p, infancia) and vigente()
            if completo:
                j.sueno = 0.
                AC.premiar(p, personas=[f])
            if (infancia and p.j is j and app.partida is p and app.pila and app.pila[-1] is origen
                    and isinstance(origen, Menu)):
                origen.refrescar(False)
            if not completo:
                return
            texto = (tr("{nombre} se queda en tu casa. Charláis hasta que os vence el sueño. A la mañana siguiente os despedís.")
                     if en_casa else tr("Pasas la noche en casa de {nombre}. Después de ocho horas de descanso vuelves a casa."))
            app.decir(texto.format(nombre=f["nombre"]), True)

        ops = []
        if casa:
            ops.append(Opcion(tr("Invitar a {nombre} a pasar la noche en tu casa").format(nombre=f["nombre"]),
                              lambda: pasar(True), ayuda=tr("Pasáis la noche en casa de tu amistad y descansáis juntos.")))
        ops.append(Opcion(tr("Pasar la noche en casa de {nombre}").format(nombre=f["nombre"]),
                          lambda: pasar(False), ayuda=tr("Pasáis la noche en tu casa y descansáis juntos.")))
        menu = Menu(app, titulo, ops)
        app.abrir(menu)

    return [Opcion(titulo, abrir, ayuda=tr("Elige en qué casa pasar ocho horas de descanso. Al terminar vuelves al mismo lugar."))]
