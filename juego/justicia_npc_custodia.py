"""Entrega voluntaria, escolta física y cumplimiento: nunca una amnistía instantánea."""
import math
import random

from . import justicia_npc as J, necesidades_npc as N, equipo_especial as E
from . import trucos_armas as A
from .entidades import Persona
from .i18n import tr
from . import denuncias_npc as D
from . import justicia_npc_disciplina as S
from . import justicia_entrega, policia_personal
from . import trucos_policia
from . import justicia_npc_disciplina

FASES = ('entrega', 'escolta', 'custodia', 'retenido')


def _custodia(q):
    c = J._estado(q).get('custodia')
    return c if isinstance(c, dict) else {}


def sometido(p, q):
    return J.local(p) and _custodia(q).get('fase') in FASES


def _quieto(q):
    q.hostil, q.estado = False, 'quieto'
    q._tr_conflictos_objetivo = None
    q.avisado = False


def _disponible(p, q):
    from .trucos_robo import portador
    return (J.local(p) and isinstance(q, Persona) and J._actual(p, q)
            and J._despierto(p, q) and portador(p, q) is None
            and not getattr(q, 'deportivo', False) and not getattr(q, '_cuidados_compartidos', False))


def confesar(p, q):
    """La propia admisión comunica hechos conocidos; no transforma rumores en hechos."""
    if not _disponible(p, q) or sometido(p, q):
        return False
    r = J._estado(q)
    memorias = [m for m in r.get('confesables', []) if isinstance(m, dict) and not m.get('cumplido')]
    if not J.denunciado(p, q) and not memorias:
        return False
    # La decisión es deliberada: aquí sí comunica su propia autoría, aunque no
    # existiera testigo antes. No se aplica a acusaciones de otros personajes.
    for m in memorias:
        if not m.get('denunciado'):
            r['puntos'] = min(J.limite_puntos(), J._numero(r.get('puntos')) + J._numero(m.get('puntos')))
            m['denunciado'] = True
            eventos = r.setdefault('eventos', [])
            if m.get('clave') not in eventos:
                eventos.append(m.get('clave'))
                del eventos[:-64]
    r['custodia'] = dict(fase='entrega', esposas=0., agente=None, motivo='confesion_voluntaria',
                         puntos=J._numero(r.get('puntos')), claves=[m['clave'] for m in memorias if isinstance(m.get('clave'), str)])
    N.interrumpir(p, q)
    _quieto(q)
    p.decir(tr('{nombre} reconoce sus actos y pide entregarse a un agente.').format(nombre=q.nombre))
    return True


def detener_conductor(p, q, agente):
    """El agente ha identificado al autor al sacarlo. Se mantiene la espera física de las esposas."""
    if (not _leal(p, agente) or not _disponible(p, q) or sometido(p, q) or not J.denunciado(p, q)
            or not _cerca(p, agente, q, 6) or not any(l.tipo == 'comisaria' for l in p.mundo.lugares.values())):
        return False
    r = J._estado(q)
    claves = [m['clave'] for m in r.get('confesables', ()) if isinstance(m, dict) and m.get('denunciado')
              and not m.get('cumplido') and isinstance(m.get('clave'), str)]
    r['custodia'] = dict(fase='entrega', modo='conductor', esposas=0., agente=E.fuente_id(agente),
                         motivo='conductor_denunciado', puntos=J._numero(r.get('puntos')), claves=claves)
    N.interrumpir(p, q)
    _quieto(q)
    return True


def retener_por_denuncia(p, acusado, agente, caso_id):
    c = D.caso(p, caso_id)
    if (not isinstance(c, dict) or c.get('estado') != 'investigando' or not _leal(p, agente)
            or not _disponible(p, acusado) or sometido(p, acusado)
            or c.get('acusado') != E.fuente_id(acusado) or not _cerca(p, agente, acusado, 3)):
        return False
    sitios = [l for l in p.mundo.lugares.values() if l.tipo == 'comisaria']
    l = min(sitios, key=lambda l: acusado.dist(l.x, l.y), default=None)
    if l is None or not D.registrar_detencion(p, caso_id, agente, acusado):
        return False
    r = J._estado(acusado, True)
    r['custodia'] = dict(fase='escolta', modo='denuncia', caso=caso_id,
                         agente=E.fuente_id(agente), mapa=p.mundo.id, comisaria=l.id,
                         ruta=_ruta(p, acusado, l), tiempo=0., puntos=0., incautada=acusado.arma,
                         motivo='investigacion_pendiente')
    acusado.arma = None
    N.interrumpir(p, acusado)
    _quieto(acusado)
    p.son('esposas', xy=(acusado.x, acusado.y), ref=6)
    p.decir(tr('{agente} retiene a {nombre} por una denuncia aún sin resolver. La detención queda identificada para su revisión.').format(agente=agente.nombre, nombre=acusado.nombre))
    return True


def considerar_detencion(p, acusado, agente, caso_id, dt):
    """Decisión imprudente individual, una sola vez por agente y expediente."""
    c = D.caso(p, caso_id)
    if (not isinstance(c, dict) or c.get('estado') != 'investigando' or dt <= 0
            or not J._actual(p, agente)):
        return False
    token = E.fuente_id(agente)
    decisiones = c.setdefault('decisiones_detencion', {})
    if not isinstance(decisiones, dict):
        return False
    decision = decisiones.get(token)
    valido = (J._despierto(p, acusado) if acusado is p.j else _disponible(p, acusado))
    if (not _leal(p, agente) or not valido or D._id(p, acusado) != c.get('acusado')
            or not _cerca(p, agente, acusado, 3)):
        if isinstance(decision, dict):
            decision['esposas'] = 0.
        return False
    if decision is None:
        if len(decisiones) >= 32:
            return False
        ficha = getattr(agente, 'ficha', {})
        desconfia = agente.hostil or isinstance(ficha, dict) and (ficha.get('caracter') == 'chulo' or ficha.get('confianza', 0) < 0)
        decision = decisiones[token] = dict(imprudente=bool(desconfia and random.random() < .1), esposas=0., hecha=False)
    if not isinstance(decision, dict) or not decision.get('imprudente') or decision.get('hecha'):
        return False
    decision['esposas'] = J._numero(decision.get('esposas')) + min(float(dt), .25)
    if decision['esposas'] <= 1.2:
        return True
    decision['hecha'] = True
    if acusado is p.j:
        return justicia_entrega.retener_por_denuncia(p, agente, caso_id)
    return retener_por_denuncia(p, acusado, agente, caso_id)


def _liberar_investigado(r, cuerpo):
    c = r.get('custodia', {})
    if c.get('modo') != 'denuncia' or c.get('fase') not in FASES:
        return None
    c.update(fase='libre', motivo='investigacion_cerrada_sin_condena', rehabilitado=False)
    cuerpo['necesidades_lugar'] = cuerpo['necesidades_mapa'] = None
    return c.pop('incautada', None)


def revisar_detencion(p, caso_id, injusta=False):
    caso = D.caso(p, caso_id)
    if not J.local(p) or not isinstance(caso, dict):
        return False
    if injusta and caso.get('estado') != 'falsa_demostrada':
        return False
    if caso.get('estado') not in ('falsa_demostrada', 'sin_pruebas'):
        return False
    detencion = caso.get('detencion')
    if not isinstance(detencion, dict):
        return False
    ident = detencion.get('acusado')
    liberado = False
    for q in N.actores(p):
        if E.fuente_id(q) != ident or _custodia(q).get('caso') != caso_id:
            continue
        cuerpo = {}
        arma = _liberar_investigado(J._estado(q), cuerpo)
        if arma is not None and q.arma is None:
            q.arma = arma
        for k, v in cuerpo.items():
            setattr(q, k, v)
        _quieto(q)
        liberado |= bool(cuerpo)
    # La resolución se conserva en el expediente; un actor de otro mapa se
    # libera al procesar su ficha o al volver, nunca se crea un doble.
    if injusta:
        S.sancionar(p, caso)
    if liberado:
        p.decir(tr('La persona retenida queda libre sin condena por esta denuncia. Los delitos ajenos al expediente se mantienen.'))
    return True


def _leal(p, q):
    return (_disponible(p, q) and policia_personal.en_servicio(p, q) and not trucos_policia.rebelde(p, q)
            and not J.denunciado(p, q) and not sometido(p, q))


def _distancia(p, a, b):
    return math.dist(A.posicion(p, a), A.posicion(p, b))


def _centro(p, c):
    m = p.mapas.get(c.get('mapa'))
    l = m.lugares.get(c.get('comisaria')) if m else None
    return l if l is not None and l.tipo == 'comisaria' else None


def _ruta(p, q, l):
    ruta = [] if q.dist(l.x, l.y) <= 1. else p.mundo.ruta(q.x, q.y, l.x, l.y)
    return [list(v) for v in (ruta or [(l.x, l.y)])]


def _cerca(p, agente, q, radio=45):
    return _distancia(p, agente, q) < radio and J.linea_visible(p, agente, q)


def atendido(p, q):
    """El cuerpo recibe cuidados de este centro durante su estancia real."""
    c = _custodia(q)
    return (c.get('fase') in ('custodia', 'retenido') and J.local(p) and J._actual(p, q)
            and _centro(p, c) is not None and N.dentro(p, q) is _centro(p, c)
            and not E.incapacitado(p, q) and not getattr(q, 't_gas', 0)
            and not getattr(q, 'dormido', False) and not getattr(q, 'inconsciente', False))


def _cuidar(cuerpo, minutos):
    for campo, ritmo in (('hambre', 100/60), ('sed', 100/60), ('sueno', 100/480), ('suciedad', 100/60), ('ganas_bano', 100/5)):
        cuerpo[campo] = max(0., J._numero(cuerpo.get(campo)) - ritmo*minutos)


def _ingresar(p, q, agente, c, l):
    from .calle import aj
    from .justicia import AJ
    if q.dist(l.x, l.y) > 2.5 or _distancia(p, agente, q) >= 3 or abs(A.posicion(p, q)[2]) > 2.5:
        return False
    if c.get('modo') == 'denuncia':
        c.update(fase='retenido', tiempo=0.)
        q.necesidades_lugar, q.necesidades_mapa = l.id, c['mapa']
        _quieto(q)
        p.decir(tr('{nombre} queda retenido mientras se contrastan las declaraciones. La acusación aún no está probada.').format(nombre=q.nombre))
        return True
    nivel = J.nivel(p, q)
    horas = 8 if nivel < 3 else max(8., 8 + aj('rendicion_horas') * (nivel - 2))
    programa = max(1., AJ('taller_horas')) * 60.
    conductor = c.get('modo') == 'conductor'
    pena = horas * 60. if conductor else max(programa, horas * 60. * max(0., min(100., AJ('conformidad_pct'))) / 100.)
    c.update(fase='custodia', tiempo=0., programa=0., programa_requerido=programa,
             pena=pena, pena_sin_rebaja=horas*60., conducta=AJ('conducta_inicial'),
             rehabilitado=False, agente=E.fuente_id(agente))
    q.arma = None
    q.necesidades_lugar, q.necesidades_mapa = l.id, c['mapa']
    _quieto(q)
    if conductor:
        p.decir(tr('{nombre} ingresa en {centro} para cumplir la pena y completar el programa de reinserción.').format(nombre=q.nombre, centro=l.nombre))
    else:
        p.decir(tr('{nombre} ingresa en {centro}. Su confesión reduce el tiempo de custodia; debe cumplirlo y completar el programa de reinserción.').format(nombre=q.nombre, centro=l.nombre))
    return True


def agente(p, agente, dt):
    if dt <= 0 or not _leal(p, agente):
        return False
    candidatos = [q for q in N.actores(p) if q is not agente and _disponible(p, q)
                  and _custodia(q).get('fase') in ('entrega', 'escolta')
                  and _cerca(p, agente, q)]
    if not candidatos:
        return False
    ident = E.fuente_id(agente)
    candidatos = [q for q in candidatos if not _custodia(q).get('agente')
                  or _custodia(q)['agente'] == ident
                  or not any(_leal(p, a) and E.fuente_id(a) == _custodia(q)['agente'] for a in N.actores(p))]
    q = min(candidatos, key=lambda q: _distancia(p, agente, q), default=None)
    if q is None:
        return False
    c = _custodia(q)
    c['agente'] = ident
    distancia = _distancia(p, agente, q)
    if distancia >= 3:
        c['esposas'] = 0.
        p._andar_hacia(agente, q.x, q.y, 3.7, min(dt, distancia / 3.7))
        return True
    if c['fase'] == 'entrega':
        c['esposas'] = J._numero(c.get('esposas')) + dt
        if c['esposas'] <= 1.2:
            return True
        sitios = [l for l in p.mundo.lugares.values() if l.tipo == 'comisaria']
        l = min(sitios, key=lambda l: q.dist(l.x, l.y), default=None)
        if l is None:
            return True  # espera sin crear una instalación o transportar a otra isla
        c.update(fase='escolta', mapa=p.mundo.id, comisaria=l.id, ruta=_ruta(p, q, l))
        c['incautada'], q.arma = q.arma, None
        p.son('esposas', xy=(q.x, q.y), ref=6)
        p.decir(tr('{agente} esposa a {nombre} y le acompaña a comisaría.').format(agente=agente.nombre, nombre=q.nombre))
    l = _centro(p, c)
    if l is None or c.get('mapa') != p.mundo.id:
        return True
    if _ingresar(p, q, agente, c, l):
        return True
    ruta = c.get('ruta', [])
    if not isinstance(ruta, list) or not ruta:
        ruta = c['ruta'] = _ruta(p, q, l)
    tx, ty = ruta[0]
    d = q.dist(tx, ty)
    if d <= 1:
        ruta.pop(0)
    else:
        paso = min(dt, .25, d / 1.3)
        p._andar_hacia(q, tx, ty, 1.3, paso)
        p._andar_hacia(agente, q.x, q.y, 3.7, paso)
    _ingresar(p, q, agente, c, l)
    return True


def persona(p, q, dt):
    if not J.local(p) or dt <= 0 or not J._actual(p, q):
        return False
    if not J._despierto(p, q):
        return sometido(p, q)
    c = _custodia(q)
    if c.get('modo') == 'denuncia' and c.get('fase') in FASES:
        caso = D.caso(p, c.get('caso'))
        if caso and caso.get('estado') in ('falsa_demostrada', 'sin_pruebas'):
            revisar_detencion(p, caso['id'], injusta=caso['estado'] == 'falsa_demostrada')
    if sometido(p, q):
        _quieto(q)
        return True
    if justicia_npc_disciplina.persona(p, q, dt):
        return True
    return agente(p, q, dt) if q.tipo == 'policia' else False


def _cumplir(p, r, cuerpo, minutos, liberado):
    from .justicia import AJ
    c = r.get('custodia', {})
    if (c.get('fase') != 'custodia' or _centro(p, c) is None
            or J._numero(c.get('pena')) <= 0 or J._numero(c.get('programa_requerido')) <= 0):
        return 0.
    minutos = min(minutos, max(0., J._numero(c.get('pena'))-J._numero(c.get('tiempo')),
                              J._numero(c.get('programa_requerido'))-J._numero(c.get('programa'))))
    c['tiempo'] = min(J._numero(c.get('pena')), J._numero(c.get('tiempo')) + minutos)
    c['programa'] = min(J._numero(c.get('programa_requerido')), J._numero(c.get('programa')) + minutos)
    c['conducta'] = min(100., J._numero(c.get('conducta')) + AJ('conducta_dia')*minutos/1440.)
    # El comedor, el aseo y el descanso del centro atienden al cuerpo durante
    # tiempo realmente cumplido; no inventan dinero, objetos ni curación.
    _cuidar(cuerpo, minutos)
    if c['tiempo'] < J._numero(c.get('pena')) or c['programa'] < J._numero(c.get('programa_requerido')):
        return minutos
    c.update(fase='libre', rehabilitado=True, motivo='pena_y_programa_cumplido' if c.get('modo') == 'conductor' else 'confesion_y_programa_cumplido')
    r['puntos'] = max(0., J._numero(r.get('puntos')) - J._numero(c.get('puntos')))
    for m in r.get('confesables', []):
        if isinstance(m, dict) and m.get('clave') in c.get('claves', []):
            m['cumplido'] = True
    cuerpo['necesidades_lugar'] = cuerpo['necesidades_mapa'] = None
    for k in ('agresor', 'provocado', 'tr_atacante', 'plaga_denunciada'):
        cuerpo[k] = False
    liberado()
    return minutos


def avanzar(p, minutos, actores=None):
    if not J.local(p) or J._numero(minutos) <= 0:
        return
    minutos = J._numero(minutos)
    gente = list(N.actores(p) if actores is None else actores)
    for q in gente:
        if not J._actual(p, q):
            continue
        r = J._estado(q)
        c = _custodia(q)
        if c.get('modo') == 'denuncia' and c.get('fase') in FASES:
            cuidados = atendido(p, q)
            caso = D.caso(p, c.get('caso'))
            if caso and caso.get('estado') in ('falsa_demostrada', 'sin_pruebas'):
                revisar_detencion(p, caso['id'], injusta=caso['estado'] == 'falsa_demostrada')
                if cuidados:
                    N.avanzar_fisiologia(p, minutos, [q])
            elif c.get('fase') == 'retenido':
                servido = min(minutos, max(0., 8*60-J._numero(c.get('tiempo'))))
                cuerpo = {k: getattr(q, k, 0) for k in N.CAMPOS_NPC}
                if cuidados:
                    _cuidar(cuerpo, servido)
                c['tiempo'] = J._numero(c.get('tiempo')) + servido
                if c['tiempo'] >= 8*60:
                    arma = _liberar_investigado(r, cuerpo)
                    if arma is not None and q.arma is None:
                        q.arma = arma
                for k, v in cuerpo.items():
                    setattr(q, k, v)
                if c.get('fase') == 'libre' and cuidados:
                    N.avanzar_fisiologia(p, minutos-servido, [q])
            continue
        if c.get('fase') == 'custodia':
            if not atendido(p, q):
                continue
            cuerpo = {k: getattr(q, k, 0) for k in N.CAMPOS_NPC}
            servido = _cumplir(p, r, cuerpo, minutos, lambda q=q: p.decir(tr('{nombre} cumple su custodia y su programa de reinserción; queda en libertad.').format(nombre=q.nombre)))
            for k, v in cuerpo.items():
                setattr(q, k, v)
            _quieto(q)
            if c.get('fase') == 'libre':
                N.avanzar_fisiologia(p, minutos-servido, [q])
            continue
        if c.get('fase') in FASES or q.hostil or q.tag is not None or getattr(q, '_tr_conflicto', None):
            continue
        if not r or not _disponible(p, q) or getattr(q, '_tr_conflictos_objetivo', None) is not None:
            continue
        r['reflexion'] = max(0., J._numero(r.get('reflexion', 30)) - minutos)
        if r['reflexion'] <= 0:
            r['reflexion'] = 30.
            if random.random() < .15:
                confesar(p, q)
    if actores is not None:
        return
    # Los peatones ya guardados en otro mapa conservan su propia condena, sin
    # crear actores para simularla. Los módulos de misión mantienen su dueño.
    for mapa, filas in getattr(p, '_necesidades_npc', {}).get('mapas', {}).items():
        if mapa in (p.mundo.id, getattr(p, '_necesidades_mapa_exterior', p.mundo.id)):
            continue
        for fila in filas:
            if not isinstance(fila, dict) or fila.get('muerto') or J._numero(fila.get('salud')) <= 0:
                continue
            cuerpo = fila.get('cuerpo', {})
            if not isinstance(cuerpo, dict):
                continue
            if isinstance(cuerpo.get('ciclo_vida'), dict) and cuerpo['ciclo_vida'].get('muerto'):
                continue
            estado = cuerpo.get('equipo_especial', {})
            if not isinstance(estado, dict):
                continue
            r = estado.get('justicia_npc', {})
            if not isinstance(r, dict) or not isinstance(r.get('custodia'), dict):
                continue
            c = r['custodia']
            if c.get('modo') == 'denuncia' and c.get('fase') in FASES:
                caso = D.caso(p, c.get('caso'))
                resuelta = caso and caso.get('estado') in ('falsa_demostrada', 'sin_pruebas')
                if c.get('fase') == 'retenido':
                    c['tiempo'] = J._numero(c.get('tiempo')) + minutos
                if resuelta or J._numero(c.get('tiempo')) >= 8*60:
                    arma = _liberar_investigado(r, cuerpo)
                    if arma is not None and not fila.get('arma'):
                        fila['arma'] = arma
                    if caso and caso.get('estado') == 'falsa_demostrada':
                        S.sancionar(p, caso)
                continue
            if c.get('fase') != 'custodia':
                continue
            if any(J._numero(estado.get(k)) > 0 for k in ('aturdido', 'dormido')):
                continue
            c = r['custodia']
            if cuerpo.get('necesidades_mapa') != c.get('mapa') or cuerpo.get('necesidades_lugar') != c.get('comisaria'):
                continue
            _cumplir(p, r, cuerpo, minutos, lambda: None)
            fila['hostil'], fila['estado'] = False, 'quieto'
