"""Vigilantes de Monteferro. El combate usa los disparos normales del juego."""
from . import equipo_especial, espiritu_estado, justicia_npc, nucleo_estado, retransmisiones, trucos_robo


def equipar(p, q, registro):
    """Entrega única, también para guardias de partidas antiguas sin equipo asignado."""
    if registro.get("equipo_entregado"):
        return
    registro["equipo_entregado"] = True
    if not q.arma and "pistola" in p.armas_d and not trucos_robo.tomado(q):
        q.arma = "pistola"
        registro["arma"] = q.arma


def calmar(q):
    q.tipo, q.estado = "civil", "quieto"
    q.hostil = q.agresor = q.provocado = q.prision_aislamiento = False
    q.amartillado = False
    q._tr_conflictos_objetivo = None


def perseguir(s, q, dt):
    """Rodea la pared hasta ver al jugador. Con tiro libre sigue la IA normal."""
    p = s.p
    if (not s.disponible(q) or q is s.control.host or not q.activo or getattr(q, "inofensivo", False)
            or nucleo_estado.miembro(p, q) or espiritu_estado.en_espiritu(p) or retransmisiones.fuera_de_vista(p)
            or not equipo_especial.vision(p, q, p.j)):
        return True
    if justicia_npc.linea_visible(p, q, p.j):
        return False
    # El destino del plano se guarda por nodo, incluso cuando el jugador se mueve.
    plano = s.mundo.plano
    nx, ny = plano._nodo(*p.pos())
    tx, ty = plano.destino((q.x, q.y), {"x": nx, "y": ny})
    p._andar_hacia(q, tx, ty, 3.3, dt)
    q.t_paso -= dt
    if q.t_paso <= 0:
        q.t_paso = .33
        p.son("paso_npc", xy=(q.x, q.y), ref=3, maxd=30, vol=.9, tono=.85)
    return True
