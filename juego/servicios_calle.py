"""Baños de la vía pública. Las cabinas están fuera de los locales y no dependen del horario."""
import math

from . import bano, espiritu_estado, estado_infancia, nucleo_estado as NE, pacifismo
from .partida_local import local
from .i18n import tr
from .menus import Menu, Opcion

_RADIO = 5
_PUESTOS = frozenset(("materiales", "obra_ajena", "estacion", "feria", "plaza", "parque", "estadio",
                      "puerto", "embarcadero", "mercado"))


def cabina(l):
    return l.tipo in _PUESTOS


def publico(l):
    return cabina(l) or (l.tipo not in ("casa", "casa_pareja") and
                         (l.tipo in bano.AJ.lista("tipos_gratis") or l.tipo in bano.AJ.lista("tipos_pago")))


def activo_npc(p, q):
    return p.vida_realista() and bano.modo(p) != "no" and not NE.compartido(p, q, "sin_bano")


def _sumar(p, q, suma, duerme=False, decide=False):
    antes = getattr(q, "ganas_bano", 0.)
    q.ganas_bano = min(bano.AJ("urge") if duerme else 100., antes + suma)
    if duerme or bano.modo(p) != "realista":
        return
    # Una persona libre puede decidir antes de que el planificador la mande a un local.
    # Si no encontró servicio hay otra oportunidad al llegar a la urgencia.
    aviso = antes < bano.AJ("aviso") <= q.ganas_bano
    if decide and (aviso or antes < bano.AJ("urge") <= q.ganas_bano):
        from . import incivismo_npc
        if incivismo_npc.decidir(p, q, al_buscar=aviso):
            return
    if q.ganas_bano >= 100:
        q.ganas_bano = 0.
        if not NE.compartido(p, q, "sin_suciedad"):
            q.suciedad = 100.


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


def _disponible(p):
    return (local(p) and bano.activo(p) and not p.transicion and p.j.salud > 0
            and not espiritu_estado.en_espiritu(p) and not estado_infancia.en_curso(p))


def _alcance(p, l):
    return (l is not None and not p.interior and p.vuelo_alt() <= 2
            and math.dist(p.pos(), (l.x, l.y)) <= _RADIO)


def _elegido(p):
    from . import delitos_peatones, justicia_npc, necesidades_npc as N, seleccion_robo, trucos_armas
    q = seleccion_robo.obtener_seleccion(p)
    if (not N.humano(q) or q not in p.personas or N.oculto(p, q) or delitos_peatones.protegido(p, q)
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


def _aqui(p, q):
    if p.j.bano.ganas < 1:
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
    p.pasar_horas(bano.AJ("minutos") / 60.)
    p.j.bano.ganas = 0.
    p.decir(texto, True)


def _abrir(p):
    from . import trato_privado
    j, mapa = p.j, p.mundo

    def vigente():
        return p.j is j and p.mundo is mapa and _disponible(p) and p.app.pila and p.app.pila[-1] is m

    def usar(l):
        if vigente() and _alcance(p, l):
            p.sis.bano._ir_desde_menu(None)

    def dirigir(q=None):
        if vigente():
            _aqui(p, q)
            if vigente():
                m.refrescar(False)

    def marcar(l):
        if vigente():
            p.fijar_gps(l.x, l.y, tr("Baño portátil junto a {n}").format(n=l.nombre), radio=_RADIO)

    def lista():
        l = cerca(p)
        ops = []
        if _alcance(p, l):
            ops.append(Opcion(tr("Usar el baño portátil junto a {n}").format(n=l.nombre), lambda: usar(l),
                              ayuda=tr("Gratis para todos a cualquier hora. No es una infracción.")))
            ops.extend(p.sis.bano.opciones_recarga(None, vigente=lambda: vigente() and _alcance(p, l)))
        elif l:
            ops.append(Opcion(tr("Marcar baño portátil junto a {n}, a {m} metros").format(n=l.nombre, m=round(math.dist(p.pos(), (l.x, l.y)))),
                              lambda: marcar(l), ayuda=tr("El GPS te guía a la cabina gratuita más cercana. Úsala a cinco metros o menos.")))
        ops.append(Opcion(tr("Hacer tus necesidades aquí"), dirigir,
                          ayuda=tr("Si alguien te ve en público es una falta leve. Un accidente nunca es delito.")))
        ops.extend(trato_privado.opciones(p, lambda: _elegido(p), vigente, lambda: p.app.cerrar(m)))
        q = _elegido(p)
        if q is not None and not pacifismo.activo(p):
            ops.append(Opcion(tr("Dirigir la acción hacia {n} (acoso)").format(n=q.nombre), lambda: dirigir(q),
                              ayuda=tr("Ensuciar a alguien sin permiso se considera acoso. Elige con Q, Tab o B a tres metros o menos.")))
        return ops

    m = Menu(p.app, tr("Baños"), lista)
    p.app.abrir(m)


def opciones(p):
    if not _disponible(p):
        return []
    return [Opcion(tr("Baños"), lambda: _abrir(p),
                   ayuda=tr("Busca un baño portátil, responde a una invitación o elige dónde hacer tus necesidades."))]
