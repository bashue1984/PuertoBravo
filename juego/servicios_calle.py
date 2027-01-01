"""Servicios en edificios y vehículos y baños de la vía pública. Las cabinas están fuera de los locales y no dependen del horario."""
import math

from . import aspersores, bano, bano_reaccion, espiritu_estado, estado_infancia, nucleo_estado as NE, pacifismo, seleccion_robo
from . import identidad_prision, justicia_npc, sanitarios_vehiculos
from .edificios import es_edificio
from .partida_local import local
from .i18n import tr
from .menus import Menu, Opcion

_RADIO = 5
_PUESTOS = frozenset(("materiales", "obra_ajena", "estacion", "feria", "plaza", "parque", "estadio",
                      "puerto", "embarcadero", "mercado"))


def cabina(l):
    return l.tipo in _PUESTOS


def publico(l):
    return cabina(l) or (l.tipo not in ("casa", "casa_pareja") and l.id != "mf_prision"
                         and (es_edificio(l) or l.tipo in bano.AJ.lista("tipos_gratis") or l.tipo in bano.AJ.lista("tipos_pago")))


def activo_npc(p, q):
    return p.vida_realista() and bano.modo(p) != "no" and not NE.compartido(p, q, "sin_bano")


def umbral_busqueda(p):
    # Si se ha elegido actuar al llegar la urgencia, no salir antes de camino al baño.
    if bano.modo(p) == "realista" and bano_reaccion.modo(p) in ("aqui", "dirigir"):
        return bano.AJ("urge")
    return bano.AJ("aviso")


def _sumar(p, q, suma, duerme=False, decide=False):
    antes, limite = getattr(q, "ganas_bano", 0.), bano.AJ("urge")
    ganas = antes + suma
    realista = bano.modo(p) == "realista"
    if not duerme and realista and limite < ganas < 100 and not NE.miembro(p, q):
        # Solo el tramo tras el aviso. Un salto de reloj equivale a varios pasos cortos.
        exceso = ganas - max(limite, antes)
        ganas += exceso * (p.sis.apoyos_movilidad.urgencia(q) - 1.)
    q.ganas_bano = min(limite if duerme else 100., ganas)
    if duerme or not realista:
        return
    reaccion = bano_reaccion.modo(p)
    # De serie se conserva el azar al cruzar los avisos. Solo se decide estando libre.
    aviso = antes < bano.AJ("aviso") <= ganas
    urgente = ganas >= limite
    if urgente and reaccion == "buscar" and getattr(q, "veh", None):
        q.ganas_bano = 0.
        return
    normal = reaccion == "normal" and (aviso or antes < limite <= ganas)
    if reaccion == "normal" and ganas >= 100 and aspersores.recarga_automatica_npc(p, q):
        return
    if decide and (normal or urgente and reaccion in ("aqui", "dirigir")):
        from . import incivismo_npc, juego_bano
        if NE.miembro(p, q):
            if ganas < 100 and (normal and aviso or reaccion == "dirigir" and antes < limite):
                juego_bano.invitar(p, q)
        elif incivismo_npc.decidir(p, q, al_buscar=aviso, reaccion=reaccion):
            return
    if ganas < 100 or (reaccion != "normal" and aspersores.recarga_automatica_npc(p, q)):
        return
    q.ganas_bano = 0.
    if NE.compartido(p, q, "sin_suciedad"):
        return
    q.suciedad = 100.
    if (q in p.personas and not p.interior and not getattr(q, "veh", None)
            and not getattr(q, "muerto", False) and q.salud > 0 and getattr(q, "mapa", p.mundo.id) == p.mundo.id
            and math.dist(p.pos(), (q.x, q.y)) <= 10 and justicia_npc._ve(p, p.j, q)):
        p.sis.avisos_voz.entorno(tr("{n} no ha llegado al baño a tiempo.").format(n=q.nombre), q.x, q.y)


def avanzar_npc(p, q, minutos, duerme, accion):
    if accion != "bano" and activo_npc(p, q):
        subida = minutos * 100. / (max(1., bano.AJ("horas")) * 60)
        _sumar(p, q, subida * (bano.AJ("durmiendo") if duerme else 1.), duerme, not accion)


def beber_npc(p, q, cantidad):
    if cantidad > 0 and activo_npc(p, q):
        _sumar(p, q, cantidad * bano.AJ("beber_suma") / 100.)


def cerca(p):
    xy = p.pos()
    return min((l for l in p.mundo.lugares.values() if cabina(l)),
               key=lambda l: math.dist(xy, (l.x, l.y)), default=None)


def menu_disponible(p):
    """Los avisos y el consumo son opcionales. El menú y la agenda son independientes."""
    return (local(p) and not p.transicion and p.j.salud > 0
            and not espiritu_estado.en_espiritu(p) and not estado_infancia.activa(p))


def _disponible(p):
    return menu_disponible(p) and bano.activo(p)


def local_de_visita(p):
    """Una habitación de casa o una visita de ocio pueden abrirse sin fijar el comercio activo."""
    for pantalla in reversed(p.app.pila):
        if pantalla is p:
            break
        lugar = getattr(pantalla, "_hogar_compartido", None) or getattr(pantalla, "_visita_ocio", None)
        if lugar is not None and getattr(pantalla, "p", p) is p and p.mundo.lugares.get(lugar.id) is lugar:
            return lugar
    return getattr(p, "_local", None)


def instalacion(p):
    """Tipo, objeto que acredita la presencia y, solo en un local, lugar para la tarifa."""
    preso = identidad_prision.actividad(p)
    if preso is not None:
        return "prision", preso, None
    for pantalla in reversed(p.app.pila):
        if pantalla is p:
            break
        if getattr(pantalla, "_sanitario_tienda", None) is p:
            return "tienda", pantalla, None
        veh = getattr(pantalla, "sanitario_a_bordo", None)
        if veh is not None and pantalla.p is p:
            return "vehiculo", veh, None
    veh = p.j.veh
    if veh is not None and not getattr(veh, "muerto", False):
        return "vehiculo", veh, None
    escena = getattr(p, "_combate_interior", None)
    l = escena.l if escena and escena in p.app.pila else local_de_visita(p)
    if l is not None and p.sis.bano.tiene(l):
        if l.id == "mf_prision":
            return "prision", l, None
        return "local", l, l
    return None


def _usar(p, lugar=None):
    if bano.activo(p):
        return p.sis.bano._ir_desde_menu(lugar)
    p.decir(bano.AJ.frase("frases_sin_ganas"), True)


def _opciones_instalacion(p, sitio, vigente):
    tipo, objeto, lugar = sitio
    servicio = p.sis.bano
    euros = servicio.precio(lugar)
    if tipo == "vehiculo":
        texto = sanitarios_vehiculos.nombre(p, objeto)
    elif tipo == "prision":
        texto = tr("Usar el baño de la prisión")
    else:
        texto = tr("Ir al baño: {euros} euros").format(euros=euros) if euros else tr("Ir al baño")

    def presente():
        actual = instalacion(p) if vigente() else None
        return (actual is not None and actual[0] == tipo and actual[1] is objeto
                and servicio.precio(lugar) == euros)

    def usar():
        if presente():
            _usar(p, lugar)

    return [Opcion(texto, usar)] + servicio.opciones_recarga(lugar, vigente=presente)


def _alcance(p, l):
    return (l is not None and p.mundo.lugares.get(l.id) is l and cabina(l) and not p.interior and p.vuelo_alt() <= 2
            and math.dist(p.pos(), (l.x, l.y)) <= _RADIO)


def _elegido(p, *, amistoso=False):
    from . import delitos_peatones, justicia_npc, necesidades_npc as N, trucos_armas
    q = seleccion_robo.obtener_seleccion(p)
    if (not N.humano(q) or q not in p.personas or N.oculto(p, q)
            or delitos_peatones.protegido(p, q) and not (amistoso and NE.interlocutor(p, q))
            or math.dist(trucos_armas.posicion(p), trucos_armas.posicion(p, q)) > 3
            or not justicia_npc.linea_visible(p, p.j, q)):
        return None
    return q


def _publico(p):
    escena = getattr(p, "_combate_interior", None)
    l = escena.l if escena and escena in p.app.pila else getattr(p, "_local", None)
    if l and l.tipo in ("casa", "casa_pareja") and l.id in p.j.propiedades:
        return False
    x, y = p.pos()
    return (any(q.tipo in ("civil", "policia") and p.tm_ve(q, x, y, 80 if q.tipo == "policia" else 35) for q in p.personas)
            or any(p.es_patrulla(v) and p.tm_ve(v, x, y, 80) for v in p.vehiculos) or p.vg_te_ve(x, y))


def _aqui(p, q, *, automatico=False):
    if not bano.activo(p) or p.j.bano.ganas < 1:
        p.decir(bano.AJ.frase("frases_sin_ganas"), True)
        return
    if q is not None:
        if pacifismo.activo(p) or q is not _elegido(p):
            p.decir(tr("Esa persona ya no está disponible."), True)
            return
        q.suciedad = min(100., getattr(q, "suciedad", 0.) + 20)
        q.provocado = True
        p.delito(2, tr("acoso"), victima=q)
        texto = tr("Has ensuciado a {n} a propósito.").format(n=q.nombre)
    else:
        if _publico(p):
            p.delito(1, tr("hacer tus necesidades en público"), tope=10)
        texto = tr("Has hecho tus necesidades aquí.")
    p.j.bano.ganas = 0.
    p.j.stats["banos"] = p.j.stats.get("banos", 0) + 1
    bano_reaccion.fin_busqueda(p)
    if not automatico:
        p.pasar_horas(bano.AJ("minutos") / 60.)
        p.j.bano.ganas = 0.
    p.decir(texto, True)
    return True


def _abrir(p, cerrar_inventario):
    inventario = p.app.pila[-1]
    from . import trato_privado, encuentros_bano, contactos_bano, ayuda_bano, juego_bano
    j, mapa = p.j, p.mundo
    escena, vehiculo = getattr(p, "_combate_interior", None), p.j.veh
    visita = encuentros_bano.Visita(p)

    def vigente():
        return (p.j is j and p.mundo is mapa and menu_disponible(p) and p.app.pila and p.app.pila[-1] is m
                and escena is getattr(p, "_combate_interior", None) and p.j.veh is vehiculo
                and (escena is None or escena in p.app.pila and not escena.terminada and escena.control_valido()))

    def usar(l):
        if vigente() and not instalacion(p) and _alcance(p, l):
            _usar(p)

    def dirigir(q=None):
        if vigente():
            _aqui(p, q)
            if vigente():
                m.refrescar(False)

    def marcar(l):
        if not vigente() or instalacion(p) or mapa.lugares.get(l.id) is not l or not cabina(l):
            return
        p.app.cerrar(m)
        if cerrar_inventario and p.app.pila and p.app.pila[-1] is inventario:
            cerrar_inventario()
        if p.j is j and p.mundo is mapa and menu_disponible(p):
            g = p.fijar_gps(l.x, l.y, tr("Baño portátil junto a {n}").format(n=l.nombre), radio=_RADIO)
            if g is not None and g is p.gps:
                g["cabina"] = l.id

    def lista():
        sitio = instalacion(p)
        l = None if sitio or p.interior else cerca(p)
        ops = _opciones_instalacion(p, sitio, vigente) if sitio else []
        if _alcance(p, l):
            ops.append(Opcion(tr("Usar el baño portátil junto a {n}").format(n=l.nombre), lambda: usar(l),
                              ayuda=tr("Gratis para todos a cualquier hora. No es una infracción.")))
            ops.extend(p.sis.bano.opciones_recarga(None, vigente=lambda: vigente() and not instalacion(p) and _alcance(p, l)))
        elif l:
            ops.append(Opcion(tr("Marcar baño portátil junto a {n}, a {m} metros").format(n=l.nombre, m=round(math.dist(p.pos(), (l.x, l.y)))),
                              lambda: marcar(l), ayuda=tr("El GPS te guía a la cabina gratuita más cercana. Úsala a cinco metros o menos.")))
        ops.append(Opcion(tr("Hacer tus necesidades aquí"), dirigir,
                          ayuda=tr("Si alguien te ve en público es una falta leve. Un accidente nunca es delito.")))
        def calle_actual():
            return (bano.activo(p) and not escena and not instalacion(p)
                    and not p.interior and not getattr(p, "_local", None))

        en_calle = calle_actual()
        if not p.j.veh:
            ops.extend(juego_bano.opciones(p, lambda: _elegido(p, amistoso=True), vigente, visita, lambda: p.app.cerrar(m)))
        if en_calle:
            ops.extend(trato_privado.opciones(p, lambda: _elegido(p, amistoso=True), lambda: vigente() and calle_actual(),
                                              lambda: p.app.cerrar(m), visita))
        ops.extend(encuentros_bano.opciones(p, vigente, visita))
        ops.append(ayuda_bano.opcion(p, vigente))
        ops.extend(contactos_bano.opciones(p, vigente))
        q = _elegido(p) if en_calle else None
        if q is not None and not pacifismo.activo(p):
            ops.append(Opcion(tr("Dirigir la acción hacia {n} (acoso)").format(n=q.nombre), lambda: dirigir(q),
                              ayuda=tr("Ensuciar a alguien sin permiso se considera acoso. Elige con Q, Tab o B a tres metros o menos.")))
        return ops

    m = Menu(p.app, tr("Baños"), lista)
    p.app.abrir(m)


def opciones(p, cerrar_inventario=None):
    if not menu_disponible(p):
        return []

    def ayuda():
        texto = tr("Hay baños en todos los edificios, incluida la prisión. En los vehículos hay un baño o un kit portátil. En la calle puedes marcar una cabina en el GPS.")
        if not bano.activo(p):
            return texto + " " + tr("La necesidad está desactivada. Puedes usar el menú sin volver a activarla.")
        recarga = tr("Ganas de ir al baño, {actual} de 100. A partir de {minimo}, elige Recargar en el baño o en tu vehículo. En la calle, acércate a cinco metros o menos de una cabina. "
                     "Necesitas el esparcidor o el pulverizador, espacio en el depósito y la maquinaria de campo activa. Con munición infinita no hace falta recargar. "
                     "También puedes recargar en la cooperativa o con comida caducada para el esparcidor y bebidas caducadas para el pulverizador.")
        return texto + " " + recarga.format(actual=int(p.j.bano.ganas), minimo=max(1, bano.AJ("muestra")))

    return [Opcion(tr("Baños"), lambda: _abrir(p, cerrar_inventario), ayuda=ayuda)]
