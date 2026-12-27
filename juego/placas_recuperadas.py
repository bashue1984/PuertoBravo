"""Devolución local de las placas encontradas, sin borrar delitos ni iniciar una persecución."""
import math
from . import necesidades_npc, espiritu, posesion_estado
from . import justicia_entrega
from . import trucos_armas as A
from .menus import Menu, Opcion
from . import gente as G, justicia_npc
from .entidades import Persona
from .i18n import tr


def encontrada(pl):
    # Las partidas antiguas no distinguían una placa robada de una encontrada.
    return bool(pl and pl.get("hallada") and not pl.get("descubierta"))


def libre(p, pl):
    if not encontrada(pl) or not p.sup_tiene_placa() or p.sup()["placa"] is not pl:
        return False
    return (necesidades_npc.local(p) and not p.j.estrellas and p.j.puntos_busqueda <= 0
            and not p.sup_caza_activa() and not p.jus_buscado() and not p.jus_preso()
            and not p.rendido and not p.transicion and not getattr(p, "_directo_portatil", False)
            and not getattr(p, "_combate_interior", None) and not getattr(p, "_local", None)
            and not espiritu.en_espiritu(p) and not posesion_estado.activa(p))


def disponible(p, q):
    return (q is not None and not q.hostil and q.activo and not getattr(q, "prision_id", None)
            and not getattr(q, "tag", None) and justicia_entrega.agente(p, q))


def cerca(p, q):
    return disponible(p, q) and math.dist(A.posicion(p, q), A.posicion(p)) <= 3.0


def entregar(p, q, pl):
    if not libre(p, pl) or not cerca(p, q):
        return False
    p.sup()["placa"] = None
    n = pl.get("cantidad", 1)
    p.j.stats["placas_devueltas"] = p.j.stats.get("placas_devueltas", 0) + n
    p.son("recoger", cat="interfaz")
    p.decir(tr("Gracias por devolver las placas. No hay cargos por recogerlas. Placas entregadas: {n}.").format(n=n), True)
    return True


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
    if not (p.app.pila and p.app.pila[-1] is p and p.t >= p._sup_rt().get("otra_entrega", 0)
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
