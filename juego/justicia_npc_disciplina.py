"""Responsabilidad del agente identificado tras una detención injusta probada."""
import math
import random

from . import justicia_npc as J, equipo_especial as E
from .i18n import tr


def _estado(p, crear=False):
    d = p.j.honra.get('disciplina_npc')
    if not isinstance(d, dict):
        if not crear:
            return {}
        d = p.j.honra['disciplina_npc'] = {}
    return d


def _ficha(p, q):
    equipo = getattr(q, 'equipo_especial', {})
    token = equipo.get('id_fuente') if isinstance(equipo, dict) else None
    d = _estado(p).get(token, {})
    return d if isinstance(d, dict) else {}


def rebelde(p, q):
    return J.local(p) and _ficha(p, q).get('estado') == 'rebelde' and not J.reformado(p, q)


def sancionar(p, caso):
    from . import denuncias_npc as D
    if (not J.local(p) or not isinstance(caso, dict) or caso.get('estado') != 'falsa_demostrada'
            or D.caso(p, caso.get('id')) is not caso or caso.get('disciplina_aplicada')):
        return False
    d = caso.get('detencion', {})
    token = d.get('agente') if isinstance(d, dict) else None
    if (not isinstance(token, str) or not token or d.get('acusado') != caso.get('acusado')
            or d.get('mapa') != caso.get('mapa')):
        return False
    registros = _estado(p, True)
    r = registros.setdefault(token, dict(casos=[], estado='amonestado', faltas=0))
    if caso['id'] in r['casos']:
        return False
    caso['disciplina_aplicada'] = True
    r['casos'].append(caso['id'])
    del r['casos'][:-64]
    r['faltas'] += 1
    r['objetivo'] = caso.get('denunciante')
    q = next((q for q in J._personas(p) if J._actual(p, q)
              and isinstance(getattr(q, 'equipo_especial', None), dict)
              and q.equipo_especial.get('id_fuente') == token), None)
    if r['faltas'] >= 2:
        r['destituido'] = True
        r['estado'] = 'destituido'
    ficha = getattr(q, 'ficha', None) if q is not None else None
    vengativo = q is not None and (q.hostil or isinstance(ficha, dict) and ficha.get('confianza', 0) < 0)
    if vengativo and random.random() < .15:
        r['estado'] = 'rebelde'
    r.setdefault('pendientes', []).append(caso['id'])
    if q is not None:
        aplicar(p, q)
    p.decir(tr('La revisión acredita una detención injusta. Queda registrada la responsabilidad del agente que la practicó.'))
    return True


def aplicar(p, q):
    if not J.local(p) or not J._actual(p, q):
        return False
    r = _ficha(p, q)
    if not r:
        return False
    for caso in r.get('pendientes', []):
        J.infraccion(p, q, 2, 'detencion_injusta', 'agente:' + caso)
    r['pendientes'] = []
    if r.get('destituido') or r.get('estado') == 'destituido':
        q.tipo = 'civil'
        if not r.get('cese_aplicado'):
            q.hostil, q.estado = False, 'quieto'
            q._tr_conflictos_objetivo = None
            if q.arma is not None:
                r['arma_retirada'], q.arma = q.arma, None
            r['cese_aplicado'] = True
    return True


def persona(p, q, dt):
    if dt <= 0 or not aplicar(p, q) or not rebelde(p, q) or J.sometido(p, q):
        return False
    from . import denuncias_npc as D, trucos_conflictos as C
    objetivo = D._resolver(p, _ficha(p, q).get('objetivo'))
    if objetivo is None or objetivo is q or not J._despierto(p, objetivo) or not J.linea_visible(p, q, objetivo):
        return True
    q.hostil = True
    if objetivo is p.j:
        from . import trucos_armas as A, trucos_robo as R
        distancia = math.dist(A.posicion(p, q), A.posicion(p))
        arma = p.armas_d.get(q.arma or 'punos', p.armas_d['punos'])
        alcance = min(30., arma['alcance'])
        if distancia > alcance:
            return True
        q.tr_atacante = True
        if E.turno_npc(p, q, dt):
            return True
        q.t_disparo -= dt
        if q.t_disparo > 0:
            return True
        q.t_disparo = max(.9, arma.get('cadencia', 1))
        R.al_atacar(p, q)
        if q.muerto:
            return True
        desgaste = p.sis.desgaste.disparo(arma.get("id"), q)
        p.son(arma['sonido'], xy=(q.x, q.y), ref=8)
        if arma['tipo'] != 'cuerpo' and p.truco_devolver(q, arma):
            return True
        if random.random() < .65 + desgaste:
            if p.j.veh is not None:
                p.danar_vehiculo(p.j.veh, arma['dano']*.5, responsable=False, autor=q)
            else:
                p.danar_jugador(arma['dano']*.5, (q.x, q.y), atacante=q)
        return True
    C.combatir(p, q, objetivo, dt)
    return True
