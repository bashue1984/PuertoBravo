"""La plaza pertenece al vehículo o al billete, nunca a una apertura de la cubierta."""
from . import necesidades_npc as N, nucleo_estado as NE, posesion_estado, espiritu_estado, equipo_especial, justicia_npc
from . import plazas_pasaje as plazas
from .i18n import tr
from .menus import Menu, Opcion


def a_bordo(p):
    """Incluye el pasaje aunque se haya vuelto al billete o al volante con F."""
    vistos = set()
    salas = getattr(p, "_salas_transporte", {})
    for v in p.vehiculos:
        if v.muerto:
            continue
        for q in (getattr(v, "conductor", None), *getattr(v, "pasajeros", ()), *plazas.viajeros(salas.get(v, {}))):
            if N.humano(q) and q not in vistos:
                vistos.add(q)
                yield q
    for q in plazas.en_trayecto(p):
        if N.humano(q) and q not in vistos:
            vistos.add(q)
            yield q


def _calle(p, gente, xy, *, anunciar=True):
    """Colocar a quienes llegan junto al punto real de bajada, una sola vez."""
    presentes = list(N.actores(p))
    cuerpos = {NE.identidad(p, q) for q in presentes}
    bajan = []
    for q in dict.fromkeys(gente):
        cuerpo = NE.identidad(p, q)
        if (not N.humano(q) or q in presentes or cuerpo and cuerpo in cuerpos
                or (getattr(q, "ciclo_vida", {}) or {}).get("muerto")
                or (getattr(q, "ciclo_vida", {}) or {}).get("desaparecido")):
            continue
        i = len(bajan)
        q.x, q.y = p.mundo.punto_libre(xy[0] + 1 + i % 3, xy[1] + 1 + i // 3)
        q.mapa, q.bloque, q.veh = p.mundo.id, None, None
        if q.estado == "pasea":
            q.estado = "quieto"
        N._preparar(p, q)
        p.personas.append(q)
        cuerpos.add(cuerpo)
        bajan.append(q.nombre)
    if anunciar and bajan:
        p.decir(tr("{nombre} baja aquí.").format(nombre=bajan[0]) if len(bajan) == 1 else
                tr("Bajan aquí {nombres}.").format(nombres=", ".join(bajan)))


def llegada(viaje):
    """Llamar después del destino nativo, que puede cambiar de mapa y guardar el de origen."""
    p = viaje.app.partida
    titular = viaje.__dict__.pop("_titular_pasaje", None)
    if titular is None or p is None or p.j is not titular or not NE.local(p):
        return
    estado = p._salas_transporte.pop(viaje, {})
    _calle(p, plazas.viajeros(estado), p.pos())


def _bajar(v, q, estado):
    if q in getattr(v, "_pasaje_invitados", ()):
        v._pasaje_invitados.remove(q)
    if q in getattr(v, "pasajeros", ()):
        v.pasajeros.remove(q)
    if getattr(q, "veh", None) is v:
        q.veh = None
    for puesto, otro in tuple(estado.get("equipo", {}).items()):
        if otro is q:
            del estado["equipo"][puesto]
            estado.setdefault("bajados", set()).add(puesto)
    estado.get("sitios", {}).pop(q, None)


def _pasaje(v, estado):
    """El relevo del conductor y el personal de servicio tienen su propia salida."""
    yield from getattr(v, "_pasaje_invitados", ())
    for puesto, q in estado.get("equipo", {}).items():
        if puesto in ("pasaje", "viajero"):
            yield q


def desembarcar(p, v):
    estado = getattr(p, "_salas_transporte", {}).get(v, {})
    gente = list(_pasaje(v, estado))
    if not gente or not NE.local(p):
        return
    for q in gente:
        _bajar(v, q, estado)
    _calle(p, gente, (v.x, v.y))


def _disponible(p, q):
    return (N.humano(q) and q.activo and not q.hostil and not q.tag and not getattr(q, "veh", None)
            and q.dist(*p.pos()) <= 10 and getattr(q, "mapa", p.mundo.id) == p.mundo.id
            and (q.tipo in ("civil", "aliado", "banda", "policia") or q.tipo == "enemigo" and NE.miembro(p, q))
            and q.estado not in ("ataca", "huye", "detenido")
            and not any(getattr(q, k, None) for k in ("rehen", "reducido", "dormido", "inconsciente", "prision_id"))
            and not N.oculto(p, q) and not equipo_especial.incapacitado(p, q)
            and not p.sis.rutinas_vehiculos.conserva(q)
            and (N.disponible_para_servicio(p, q) or q.tipo == "aliado" and not getattr(q, "puesto", None)
                 and not posesion_estado.dirigido(p, q) and not justicia_npc.sometido(p, q)))


def opciones(p, v, padre, s=None):
    """El menú se abre fuera del contexto temporal. La calle aporta a las personas cercanas."""
    app, j, mundo = p.app, p.j, p.mundo
    viaje = s.viaje if s is not None else None
    if v is None and viaje is None:
        return []

    def vigente():
        if (p.j is not j or p.mundo is not mundo or not NE.local(p) or p.transicion or j.salud <= 0
                or posesion_estado.activa(p) or espiritu_estado.en_espiritu(p)
                or getattr(p, "_combate_interior", None) is not s):
            return False
        if s is not None and (s not in app.pila or not s.control_valido() or s._contexto is not None):
            return False
        if viaje is not None:
            return viaje in app.pila and viaje._titular_pasaje is j
        return ((s is not None or j.veh is v) and v in p.vehiculos and not v.muerto and v.salud > 0
                and not v.vel and v.ardiendo < 0 and not getattr(v, "alt", 0) and not getattr(v, "profundidad", 0))

    def candidatos(subir):
        if not subir:
            estado = getattr(p, "_salas_transporte", {}).get(v, {})
            personas = list(_pasaje(v, estado))
            # El conductor de la cabina solo deja el puesto por petición expresa, en una parada.
            guia = estado.get("equipo", {}).get("guia")
            if guia is not None and s is not None and s.conductor is guia and not s._en_trafico:
                personas.append(guia)
            return [q for q in personas if N.humano(q) and (s is None or q in s.gente)]
        if v is not None and v.modelo.get("plazas") and len(getattr(v, "pasajeros", ())) + 1 >= v.modelo["plazas"]:
            return []
        dentro = set(a_bordo(p))
        gente = [q for q in p.personas if q not in dentro and _disponible(p, q)]
        return sorted(gente, key=lambda q: (not NE.miembro(p, q), q.dist(*p.pos())))

    def abrir(subir, titulo, ayuda):
        anterior = padre()
        if not app.pila or app.pila[-1] is not anterior or not vigente():
            return p.decir(tr("Esa plaza ya no está disponible."), True)
        gente = candidatos(subir)
        if not gente:
            return p.decir(tr("No hay pasajeros disponibles."), True)

        def elegir(q):
            if app.pila[-2:] != [anterior, lista]:
                return
            if not vigente() or q not in candidatos(subir):
                return p.decir(tr("Esa plaza ya no está disponible."), True)
            if subir:
                N._preparar(p, q)
                p.personas.remove(q)
                if viaje is not None:
                    s.estado.setdefault("invitados", []).append(q)
                else:
                    plazas.ocupar(v, q)
                if s is not None:
                    s.gente.append(q)
                    s.posiciones[q] = s.zonas["asientos"][1:]
            else:
                _bajar(v, q, getattr(p, "_salas_transporte", {}).get(v, {}))
                if s is not None:
                    s.gente.remove(q)
                    s.rondas.pop(q, None)
                    if s.conductor is q:
                        s.conductor = None
                    if s.objetivo is q or s.paseo.baliza is q or s.paseo.seguir is q:
                        s.elegir_punto(None)
                        s.objetivo = s._eleccion = None
                _calle(p, [q], (v.x, v.y), anunciar=False)
            app.cerrar(lista)
            if s is not None and app.pila and app.pila[-1] is anterior:
                app.cerrar(anterior)
            if v is not None:
                p.pas_puertas(v)
            else:
                p.son("puerta_coche", cat="interfaz")
            frase = tr("{nombre} sube contigo.") if subir else tr("{nombre} baja aquí.")
            p.decir(frase.format(nombre=q.nombre), True)

        lista = Menu(app, titulo, [Opcion(q.nombre, lambda q=q: elegir(q), ayuda=ayuda) for q in gente])
        app.abrir(lista)

    def opcion(subir, titulo, ayuda):
        return Opcion(titulo, lambda: abrir(subir, titulo, ayuda), ayuda=ayuda)

    ops = [opcion(True, tr("Invitar a subir"), tr("Elige a alguien cercano. Los pasajeros bajan contigo al llegar."))]
    if v is not None:
        ops.append(opcion(False, tr("Pedir que baje"), tr("Con el vehículo parado, elige quién baja aquí.")))
    return ops
