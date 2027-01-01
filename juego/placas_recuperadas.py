"""Devolución local de las placas encontradas, sin borrar delitos ni iniciar una persecución."""
import math
from . import necesidades_npc, espiritu_estado as espiritu, posesion_estado
from . import acceso_vehiculo, noqueo, retransmisiones, traje_sigilo_estado
from . import justicia_entrega, nucleo_estado as NE
from . import trucos_armas as A
from .menus import Menu, Opcion
from . import gente as G, justicia_npc
from .entidades import Persona
from .i18n import tr


def _cantidad(pl):
    n = pl.get("cantidad", 1) if isinstance(pl, dict) else 0
    return n if type(n) is int and n > 0 else 0


def encontrada(pl):
    # Las partidas antiguas no distinguían una placa robada de una encontrada.
    return bool(_cantidad(pl) and pl.get("hallada") is True and not pl.get("descubierta") and not pl.get("culpa"))


def libre(p, pl, local=None):
    if not encontrada(pl) or not p.sup_tiene_placa() or p.sup()["placa"] is not pl:
        return False
    return (necesidades_npc.local(p) and p.app.partida is p and p.j.salud > 0
            and not p.j.estrellas and p.j.puntos_busqueda <= 0
            and not p.sup_caza_activa() and not p.jus_buscado() and not p.jus_preso()
            and not p.rendido and not p.transicion and not getattr(p, "_directo_portatil", False)
            and not getattr(p, "_combate_interior", None) and getattr(p, "_local", None) is local
            and not espiritu.en_espiritu(p) and not posesion_estado.activa(p))


def disponible(p, q, *, ofrece=False):
    return (q is not None and not q.hostil and q.activo and not getattr(q, "prision_id", None)
            and not getattr(q, "tag", None) and not traje_sigilo_estado.activo(p, q)
            and justicia_entrega.agente(p, q, ofrece=ofrece))


def cerca(p, q):
    # Con sigilo el jugador aún puede acercarse a un agente visible y hablarle.
    return (disponible(p, q, ofrece=traje_sigilo_estado.activo(p))
            and math.dist(A.posicion(p, q), A.posicion(p)) <= 3.0)


def _anotar(datos, n):
    antes = datos.get("confianza_policia", 0)
    antes = min(100, max(0, antes)) if type(antes) is int else 0
    datos["confianza_policia"] = min(100, antes + n)
    datos["placas_devueltas"] = datos.get("placas_devueltas", 0) + n
    return datos["confianza_policia"] - antes


def responsable(p):
    """El núcleo puede tramitar una devolución incluso desde otro mapa."""
    miembros = NE.miembros(p)
    if (not miembros or not NE.local(p) or p.transicion or p.j.salud <= 0
            or posesion_estado.activa(p) or p.truco("conservar_placas")):
        return None
    # En partidas anteriores, la profesión de los agentes solo se ve en su actor.
    # Guarda el dato al reconocer su cuerpo, nunca por el nombre o el uniforme.
    for q in necesidades_npc.actores(p):
        if q.tipo == "policia" or getattr(q, "prision_guardia", False):
            miembro = NE.ficha(p, q)
            if miembro:
                miembro["recoge_placas"] = True
    for clave, r in miembros.items():
        if not isinstance(r, dict) or r.get("id") != clave:
            continue
        if not (r.get("recoge_placas") or r.get("prision_id") in ("guardia_galeria", "guardia_patio")):
            continue
        cuerpo = r.get("vida") or {}
        if (cuerpo.get("id") == r.get("cuerpo") and not cuerpo.get("muerto")
                and not cuerpo.get("desaparecido") and r.get("nombre")):
            return r["nombre"]
    return None


def devolver_nucleo(p, pl):
    if (not encontrada(pl) or p.sup().get("placa") is not pl or not p.sup_tiene_placa()
            or p.sup().get("caza")):
        return False
    nombre = responsable(p)
    return bool(nombre and _entrega(p, pl, nombre))


def reservado(p, o):
    """Objetivo de Q, Tab, B, el GPS o un encargo. No retirar lo elegido a mano."""
    gps = p.gps or {}
    destino = getattr(getattr(p, "_combate_interior", None), "destino", None) or {}
    return (getattr(o, "no_auto", False) or getattr(o, "tr_obstaculo", None) is not None
            or o is p.objetivo or o is (getattr(p, "_seleccion_explicita", None) or {}).get("objetivo")
            or o is gps.get("sigue") or o is gps.get("cosa") or o is (p.mision or {}).get("objeto")
            or isinstance(destino, dict) and o is destino.get("placa"))


def sueltas(p):
    """Si el jugador recoge placas, sus callbacks tienen prioridad sobre el núcleo."""
    if p.truco("conservar_placas") or (p.truco("recoger_todo") and not p.truco("excluir_placas")):
        return []
    return [o for o in p.objetos if o.tipo == "placa_policia" and not getattr(o, "recogido", False)
            and not getattr(o, "_placa_recogida", False) and not getattr(o, "_recogido_por_vecino", False)
            and not reservado(p, o)]


def recoger_en_modulo(p, sala):
    """El guardia custodia lo que queda en el suelo. No pasa por el inventario del jugador."""
    if (p.objetos is not sala.objetos or getattr(p, "_combate_interior", None) is not sala
            or not NE.miembros(p) or not NE.local(p) or p.transicion or p.j.salud <= 0
            or espiritu.observador(p) or posesion_estado.activa(p)):
        return
    placas = sueltas(p)
    if not placas or not p.sup_placa_activa():
        return
    guardia = next((q for q in sala.gente if getattr(q, "prision_guardia", False)
                    and not q.hostil and sala.disponible(q) and NE.miembro(p, q)), None)
    if guardia is None:
        return
    custodiar(p, placas, guardia.nombre)


def custodiar(p, placas, nombre):
    """Una sola retirada, sin atribuir al protagonista el hallazgo, la culpa ni la recompensa."""
    placas = {id(o): o for o in placas}
    for o in placas.values():
        o.recogido = o._placa_recogida = o._recogido_por_vecino = True
    p.objetos[:] = [o for o in p.objetos if id(o) not in placas]
    for o in placas.values():
        canal, o.canal = o.canal, None
        if canal is not None:
            canal.parar()
    p.son("recoger", cat="interfaz")
    texto = (tr("{nombre} recoge una placa del suelo.") if len(placas) == 1
             else tr("{nombre} recoge {n} placas del suelo."))
    p.decir(texto.format(nombre=nombre, n=len(placas)), True)


def _entrega(p, pl, nombre=None):
    # Retirar el lote antes del primer sonido o aviso. Un segundo Intro, o una
    # conversación pendiente con otro agente, ya no puede cobrarlo de nuevo.
    p.sup()["placa"] = None
    p._sup_rt().pop("agente_placas", None)
    return anotar_entrega(p, _cantidad(pl), nombre)


def anotar_entrega(p, n, nombre=None):
    subida = _anotar(p.j.stats, n)
    if subida:
        p.cambiar_ciudadania(subida)
    p.son("recoger", cat="interfaz")
    texto = (tr("{nombre} devuelve las placas que encontraste. Placas entregadas: {n}.").format(nombre=nombre, n=n)
             if nombre else tr("Gracias por devolver las placas. No hay cargos por recogerlas. Placas entregadas: {n}.").format(n=n))
    p.decir(texto + " " + _confianza(p), True)
    return True


def entregar(p, q, pl):
    return libre(p, pl) and cerca(p, q) and _entrega(p, pl)


def _confianza(p):
    return tr("Confianza de la policía: {n} de 100.").format(n=p.j.stats["confianza_policia"])


def _mostrador(p, l):
    if (l.tipo != "comisaria" or getattr(p, "_local", None) is not l or l.mapa != p.mundo.id
            or p.mundo.lugares.get(l.id) is not l or not p.sis.interiores_fisicos.abierto(l)):
        return False
    v = p.j.veh
    if v and (not p.truco_en_vehiculo_al_sitio() or v.muerto or abs(v.vel) > 3):
        return False
    radio = acceso_vehiculo.radio(p, l, 16) if v else 7
    return math.dist(p.pos(), (l.x, l.y)) <= radio


def opciones_comisaria(p, l, menu):
    """El mostrador real no se ofrece en la consulta remota de edificios."""
    if not necesidades_npc.local(p) or not p.sup_placa_activa() or not _mostrador(p, l):
        return []
    j, pl = p.j, p.sup().get("placa")
    ayuda = tr("Devuelve las placas sin esperar a un agente. Cada placa encontrada aumenta en un punto la confianza de la policía, hasta cien. No se anulan delitos.")
    if not libre(p, pl, l):
        return [Opcion(_confianza(p), ayuda=ayuda)] if j.stats.get("confianza_policia") else []

    def dejar():
        m = menu()
        if (p.j is not j or not p.app.pila or p.app.pila[-1] is not m
                or not libre(p, pl, l) or not _mostrador(p, l)):
            return False
        _entrega(p, pl)
        m.refrescar(False)
        return True

    return [Opcion(tr("Dejar las placas encontradas en el mostrador ({n})").format(n=_cantidad(pl)), dejar, ayuda=ayuda)]


def _portador(p, q):
    return (necesidades_npc.local(p) and p.app.partida is p and not p.transicion and p.sup_placa_activa()
            and necesidades_npc.humano(q) and q in p.personas and not getattr(q, "prision_id", None)
            and not getattr(q, "rehen", False) and not noqueo.indefenso(q)
            and not justicia_npc.sometido(p, q) and not justicia_npc.denunciado(p, q)
            and justicia_npc._despierto(p, q) and not necesidades_npc._ocupado(p, q)
            and not getattr(q, "veh", None))


def recoger_npc(p, q, o, bolsillo):
    """La placa recogida físicamente no es la credencial de servicio de un agente."""
    if (not _portador(p, q) or bolsillo is not getattr(q, "tr_bolsillo", None)
            or o.tipo != "placa_policia" or o not in p.objetos or o.dist(q.x, q.y) >= 3
            or getattr(o, "recogido", False) or getattr(o, "_placa_recogida", False)
            or not isinstance(o.tag, dict) or o.tag.get("culpa") is not False
            or getattr(o, "_autor_baja_agente", None) == q.id):
        return False
    anterior = bolsillo.get("placas_halladas")
    if anterior is not None and not encontrada(anterior):
        return False
    o._placa_recogida = True
    bolsillo["placas_halladas"] = {"hallada": True, "cantidad": _cantidad(anterior) + 1}
    p.decir(tr("{nombre} recoge una placa. Pulsa Intro en una comisaría para dejarla en el mostrador.").format(nombre=q.nombre), True)
    return True


def _en_comisaria(p, q):
    s = getattr(p, "_combate_interior", None)
    if s is not None and s.mundo is p.mundo:
        return not s.terminada and s.l.tipo == "comisaria"
    if abs(A.posicion(p, q)[2]) >= 1.5:
        return False
    return any(l.tipo == "comisaria" and l.mapa == p.mundo.id and q.dist(l.x, l.y) <= 3
               and p.sis.interiores_fisicos.abierto(l) for l in p.mundo.lugares.values())


def devolver_npc(p, q):
    b = getattr(q, "tr_bolsillo", None)
    pl = b.get("placas_halladas") if isinstance(b, dict) else None
    if not encontrada(pl) or not _portador(p, q) or not _en_comisaria(p, q):
        return False
    del b["placas_halladas"]
    n = _cantidad(pl)
    _anotar(b, n)
    if posesion_estado.controlado(p, q) or q.dist(*p.pos()) <= 20 and not getattr(p, "_local", None):
        p.son("recoger", xy=(q.x, q.y), ref=3, maxd=20)
        p.decir(tr("{nombre} deja las placas en el mostrador. Placas entregadas: {n}. Confianza de la policía: {valor} de 100.").format(
            nombre=q.nombre, n=n, valor=b["confianza_policia"]))
    return True


def mostrador_npc(p, dt):
    if dt <= 0 or not necesidades_npc.local(p):
        return
    rt = p._sup_rt()
    rt["mostrador"] = rt.get("mostrador", 0.) - dt
    if rt["mostrador"] > 0:
        return
    rt["mostrador"] = 1.
    for q in p.personas:
        if (getattr(q, "tr_bolsillo", None) and not posesion_estado.dirigido(p, q)
                and not traje_sigilo_estado.activo(p, q)):
            devolver_npc(p, q)


def opcion(p, q, pl, cerrar):
    def devolver():
        cerrar()
        entregar(p, q, pl)
    return Opcion(tr("Entregar las placas encontradas ({n})").format(n=pl.get("cantidad", 1)), devolver,
                  ayuda=tr("Devuelves todas las placas sin que se inicie una búsqueda."))


def solicitar(p, q, pl):
    def cerrar():
        p.app.cerrar(m)
    # Escape y «Más tarde» aplazan la conversación. Intro permite devolverlas antes.
    p._sup_rt()["otra_entrega"] = p.t + 60
    m = Menu(p.app, tr("Policía. ¿Me entregas las placas que has encontrado?"),
             [opcion(p, q, pl, cerrar), Opcion(tr("Devolverlas más tarde"), cerrar)])
    p.app.abrir(m)


def preparando(p, pl):
    if not (p.app.pila and p.app.pila[-1] is p and not retransmisiones.fuera_de_vista(p)
            and p.t >= p._sup_rt().get("otra_entrega", 0)
            and libre(p, pl) and not p.nadando and not (p.j.veh and abs(p.j.veh.vel) > .5)):
        return False
    return abs(A.posicion(p)[2]) < 1.5


def buscar(p, pl, dt):
    """Si no hay agentes de a pie, envía uno sin marcar al jugador como buscado."""
    if not preparando(p, pl) or p.mundo.tipo == "mar" or not p.mundo.policia:
        return
    rt = p._sup_rt()
    rt["espera_placas"] = rt.get("espera_placas", 8.) - dt
    if rt["espera_placas"] > 0:
        return
    rt["espera_placas"] = 8.
    x, y = p.pos()
    if any(q.tipo == "policia" and not q.muerto and q.dist(x, y) < 70
           and (getattr(q, "_devolucion_placas", False) or disponible(p, q)) for q in p.personas):
        return
    for dx, dy in ((10, 0), (-10, 0), (0, 10), (0, -10)):
        a, b = p.mundo.punto_libre(x + dx, y + dy)
        if not (4 <= abs(a - x) + abs(b - y) <= 20) or not p.mundo.transitable(a, b):
            continue
        f = G.agentes_nivel(1)
        q = G.vestir(Persona("policia", a, b, f["nombre"]), f)
        q.hostil, q.estado, q._devolucion_placas = False, "quieto", True
        p.personas.append(q)
        if justicia_npc.linea_visible(p, q, p.j):
            p.decir(tr("Se acerca un agente para recoger las placas encontradas."))
            return
        p.personas.remove(q)


def agente(p, q, dt):
    """Solo un agente libre, después de los auxilios, se acerca y pregunta."""
    if q.hostil or not getattr(p, "_sup_tmp", None):
        return False
    pl = p.sup().get("placa")
    if not encontrada(pl) or not preparando(p, pl) or not disponible(p, q):
        return False
    rt = p._sup_rt()
    otro = rt.get("agente_placas")
    if otro is not q and disponible(p, otro) and otro.dist(*p.pos()) <= q.dist(*p.pos()):
        return False
    rt["agente_placas"] = q
    if cerca(p, q):
        solicitar(p, q, pl)
    else:
        p._andar_hacia(q, *p.pos(), 3.2, dt)
    return True
