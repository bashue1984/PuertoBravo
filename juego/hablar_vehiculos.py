"""J conversa con el conductor o un pasajero sin bajar a nadie de su vehículo."""
from . import agua_libre, equipo_especial, espiritu_estado, foro_183c, necesidades_npc, posesion_estado, policia_personal
from . import seleccion_robo, traje_sigilo_estado, trucos_armas, trucos_trabajos, ventanillas, nucleo_estado
from .charla import AL_LADO_HABLAR, conversable
from .entidades import Persona, Vehiculo
from .i18n import tr
from .menus import Menu, Opcion


def _ocupantes(v):
    conductor = getattr(v, "conductor", None)
    if isinstance(conductor, Persona):
        yield conductor
    for q in getattr(v, "pasajeros", ()):
        if q is not conductor and isinstance(q, Persona):
            yield q


def _disponible(p, q, v):
    return (necesidades_npc.humano(q) and conversable(p, q) and not q.hostil and q.estado != "ataca"
            and getattr(q, "veh", None) in (None, v) and getattr(q, "mapa", p.mundo.id) == p.mundo.id
            and not posesion_estado.controlado(p, q) and not necesidades_npc.oculto(p, q)
            and not traje_sigilo_estado.activo(p, q) and not equipo_especial.incapacitado(p, q))


def _trafico(p, v):
    # El tráfico ambiental solo trae la marca ocupado. No inventar pasajeros de una misión,
    # patrulla, vehículo vacío o vehículo cuyo conductor esté muerto o no pueda responder.
    return (v is not p.j.veh and v.ocupado and v.ia in ("trafico", "barco") and not v.tag
            and not v.desplegado and not getattr(v, "conductor_npc", None)
            and not getattr(v, "pasajeros", ()) and not getattr(v, "conductor", None)
            and not p.es_patrulla(v))


def _seguro(v, mundo):
    return (not v.muerto and not v.hostil and v.salud > 0 and v.ardiendo < 0
            and getattr(v, "mapa", mundo.id) == mundo.id
            and all(getattr(v, k, None) is None for k in ("id_red", "sv_id", "po_id")))


def _alcance(p, v):
    if not _seguro(v, p.mundo):
        return None
    if v is p.j.veh:
        return 0
    limite = ventanillas.AJ("hablar_kmh")
    if ventanillas._kmh(v) > limite or (p.j.veh and ventanillas._kmh(p.j.veh) > limite):
        return None
    d = trucos_armas.distancia(p, v)
    return d if d < AL_LADO_HABLAR + (1.5 if p.j.veh else 0) else None


def _cerrada(p, v):
    return v is not p.j.veh and ventanillas.tiene(p) and not ventanillas.bajadas(p.j.veh)


def vehiculo(p, q):
    return next((v for v in p.vehiculos if q in _ocupantes(v)), None)


def _en_cabina(p, s, v, q):
    if (s.terminada or s not in p.app.pila or not s.control_valido() or s.vehiculo is not v
            or q not in s.gente or q not in s.posiciones or s.viaje and s.viaje not in p.app.pila):
        return False
    if v and (not _seguro(v, s.control.mundo) or q not in s.estado["equipo"].values() and q not in _ocupantes(v)):
        return False
    # En J el mapa y las coordenadas son los de la cubierta. Los menús se leen
    # en el mapa exterior, donde el diario de 1912 también valida su propio barco.
    if s._contexto is None:
        if p.mundo is not s.control.mundo:
            return False
        if v and v not in p.vehiculos and not (s.travesia_vigente and s.travesia_vigente()):
            return False
    with s.contexto():
        return _disponible(p, q, v) and q.dist(*p.pos()) < AL_LADO_HABLAR


def contexto(p, q):
    """Devuelve una comprobación ligada a la plaza original, o None si no viaja."""
    s = getattr(p, "_combate_interior", None)
    if s is not None:
        if not getattr(s, "a_bordo", False) or s.terminal:
            return None
        v = s.vehiculo
    else:
        v = vehiculo(p, q)
        if not v:
            return None
    j, mio, mundo = p.j, p.j.veh, p.mundo
    cuerpo = j.comunidad.ciclo_vida.get("jugador", {}).get("id")
    firma = posesion_estado.firma(p)
    identidad = getattr(q, "ciclo_vida", None)

    def vigente():
        if (not espiritu_estado.local(p) or p.transicion or p.j is not j or j.salud <= 0
                or getattr(p, "_combate_interior", None) is not s or posesion_estado.firma(p) != firma
                or cuerpo and j.comunidad.ciclo_vida.get("jugador", {}).get("id") != cuerpo
                or identidad is not None and getattr(q, "ciclo_vida", None) is not identidad):
            return False
        if s:
            return _en_cabina(p, s, v, q)
        return (p.mundo is mundo and j.veh is mio and v in p.vehiculos and q in _ocupantes(v)
                and _disponible(p, q, v) and _alcance(p, v) is not None and not _cerrada(p, v)
                and (mio is None or mio in p.vehiculos and _seguro(mio, mundo)))

    return vigente


def _elegir(p, v, personas, trabajo):
    app, mio, mapa = p.app, p.j.veh, p.mundo

    def vigente():
        return espiritu_estado.local(p) and p.j.veh is mio and p.mundo is mapa and p.j.salud > 0

    def conversar(q, disponible):
        if not app.pila or app.pila[-1] is not menu:
            return
        app.cerrar(menu)
        if disponible and disponible():
            p.hablar_con(q)
        else:
            p.decir(tr("Esa persona ya no está disponible para hablar."), True)

    def trabajar():
        app.cerrar(menu)
        if vigente() and not trucos_trabajos.menu_j(p):
            p.alternar_trabajo()

    ops = []
    for puesto, q in enumerate(_ocupantes(v), 1):
        if q not in personas:
            continue
        if getattr(v, "conductor", None) is q:
            texto = tr("Hablar con {n}, al volante").format(n=policia_personal.nombre(q, q.nombre))
        else:
            texto = tr("Hablar con {n}, asiento {puesto}").format(n=policia_personal.nombre(q, q.nombre), puesto=puesto)
        ops.append(Opcion(texto, lambda q=q, disponible=contexto(p, q): conversar(q, disponible),
                          ayuda=tr("Habla con esta persona sin que tenga que bajarse.")))
    if trabajo:
        ops.append(Opcion(tr("Trabajo del vehículo"), trabajar,
                          ayuda=tr("Usa la función habitual de J para el trabajo de tu vehículo.")))
    menu = Menu(app, v.nombre, ops + [Opcion(tr("Volver"), lambda: app.cerrar(menu))])
    app.abrir(menu)


def desde_barco(p, q):
    """Una persona en la superficie no necesita una ventanilla para hablar con la cubierta."""
    v = p.j.veh
    return bool(v and agua_libre.en_agua(p, v) and not agua_libre.profundidad(v)
                and not ventanillas.tiene(p) and _seguro(v, p.mundo) and ventanillas._kmh(v) <= ventanillas.AJ("hablar_kmh")
                and q in p.personas and getattr(q, "nadando", False) and not getattr(q, "buceando", False)
                and _disponible(p, q, None) and q.dist(*p.pos()) < AL_LADO_HABLAR + 1.5)


def hablar(p, peaton, trabajo):
    """Devuelve False para que sigan disponibles los demás usos de J."""
    if not espiritu_estado.local(p):
        return False
    s = getattr(p, "_combate_interior", None)
    if s is not None:
        # En la cabina un ocupante real conserva q.veh. La búsqueda de peatones lo excluye.
        if not getattr(s, "a_bordo", False) or s.terminal or s._contexto is None or not s.control_valido():
            return False
        xy = p.pos()
        marcada, persona = s.objetivo_radar()
        cerca = [q for q in s.gente if (not marcada or q is persona) and q in p.personas
                 and q.dist(*xy) < AL_LADO_HABLAR and _disponible(p, q, s.vehiculo)]
        if cerca:
            p.hablar_con(p.objetivo if p.objetivo in cerca else min(cerca, key=lambda q: q.dist(*xy)))
            return True
        if peaton is not None:
            p.decir(tr("Esa persona ya no está disponible para hablar."), True)
            return True
        return False
    objetivo = seleccion_robo.obtener_seleccion(p)
    if (isinstance(objetivo, Persona) and nucleo_estado.miembro(p, objetivo) and not trabajo
            and objetivo is not peaton and objetivo.dist(*p.pos()) >= AL_LADO_HABLAR + (1.5 if p.j.veh else 0)
            and vehiculo(p, objetivo) is None):
        # Al alejarse quien está marcado, la J no debe acabar hablando con un desconocido.
        from . import menus_charla
        menus_charla.llamar_nucleo(p, objetivo)
        return True
    elegido = objetivo if isinstance(objetivo, Vehiculo) else None
    if p.j.veh and (isinstance(objetivo, Persona) or objetivo is None and not trabajo and not any(_ocupantes(p.j.veh))):
        nadador = objetivo or (p.persona_para_hablar() if agua_libre.en_agua(p) else None)
        if nadador is not None and desde_barco(p, nadador):
            p.hablar_con(nadador)
            return True
    if isinstance(objetivo, Persona):
        elegido = vehiculo(p, objetivo)
        if elegido is None:
            return False
    mio = p.j.veh
    trabajo = bool(mio and not p.chofer_conduce()
                   and (trabajo or p.vuelo_trabajo or mio.modelo.get("vuela") or trucos_trabajos.activo(p)))
    if trabajo and elegido is None:
        # J sigue dando acceso al trabajo, también cuando hay alguien sentado al lado.
        elegido = mio
    distancia = peaton.dist(*p.pos()) if peaton and elegido is None else float("inf")
    destino = None
    for v in ([elegido] if elegido else p.vehiculos):
        d = _alcance(p, v)
        if d is None or d >= distancia:
            continue
        personas = [q for q in _ocupantes(v) if _disponible(p, q, v)
                    and (not isinstance(objetivo, Persona) or q is objetivo)]
        if personas or _trafico(p, v):
            destino, distancia = (v, personas), d
    if destino is None:
        if elegido and not trabajo:
            p.decir(tr("No hay nadie disponible en ese vehículo. Para hablar, acercaos y reducid la velocidad."), True)
            return True
        if mio and not elegido and not peaton and foro_183c._con_quien(p)[0]:
            foro_183c.menu_viaje(p)
            return True
        return False
    v, personas = destino
    if _cerrada(p, v):
        p.decir(tr("Baja la ventanilla con Mayúsculas P para hablar con otro vehículo."), True)
        return True
    if not personas:
        q = Persona("civil", v.x, v.y, tr("Conductor"))
        v.conductor, v.pasajeros, q.veh = q, [q], v
        personas = [q]
    if len(personas) == 1 and not trabajo:
        p.hablar_con(personas[0])
    else:
        _elegir(p, v, personas, trabajo)
    return True
