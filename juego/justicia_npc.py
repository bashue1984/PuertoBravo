"""Búsqueda individual por actos reales denunciados, solo en partidas locales."""
from . import traje_sigilo_estado as TS
from . import estres_personas as EP, karma_vidas, telepatia_nucleo
from contextlib import contextmanager
import math

from .entidades import Persona, Vehiculo
from .i18n import tr


def local(p):
    from .defensa_propia import local as privada
    return privada(p)


def _numero(value):
    try:
        value = float(value)
        return value if math.isfinite(value) and value >= 0 else 0.
    except (TypeError, ValueError, OverflowError):
        return 0.


def limite_puntos():
    from .combate import UMBRAL
    return max(UMBRAL, default=0)


def nivel_por_puntos(puntos):
    from .combate import UMBRAL
    return sum(_numero(puntos) >= u for u in UMBRAL)


def _personas(p):
    vistos = set()
    for q in list(p.personas) + [q for v in p.vehiculos if not v.muerto for q in getattr(v, 'pasajeros', ())]:
        if isinstance(q, Persona) and id(q) not in vistos:
            vistos.add(id(q))
            yield q


def _actual(p, q, muerto=False):
    if q is p.j:
        return muerto or not getattr(q, 'muerto', False) and q.salud > 0
    if isinstance(q, Vehiculo):
        return q in p.vehiculos and (muerto or not q.muerto)
    return (isinstance(q, Persona) and q.tipo not in ('jugador', 'perro', 'perro_policia')
            and all(getattr(q, k, None) is None for k in ('po_id', 'pe_id', 'id_red'))
            and any(q is e for e in _personas(p)) and (muerto or not q.muerto and q.salud > 0))


def _estado(q, crear=False):
    from . import equipo_especial as E
    equipo = getattr(q, 'equipo_especial', None)
    actual = equipo.get('justicia_npc') if isinstance(equipo, dict) else None
    if isinstance(actual, dict) and actual.get('v') == 1:
        return actual
    if not crear:
        return {}
    actual = dict(v=1, puntos=0., eventos=[], agresores={})
    E.estado(q)['justicia_npc'] = actual
    return actual


def nivel(p, q):
    if not local(p):
        return 0
    if isinstance(q, Vehiculo):
        from . import vehiculos_delincuentes_policia as V
        return V.nivel(p, q)
    return nivel_por_puntos(_estado(q).get('puntos', 0)) if isinstance(q, Persona) else 0


def denunciado(p, q):
    return nivel(p, q) > 0


def descripcion(p, q):
    if not local(p) or not isinstance(q, (Persona, Vehiculo)) or not _actual(p, q):
        return ''
    texto = ' ' + tr('Nivel de búsqueda: {nivel} de {maximo}.').format(nivel=nivel(p, q), maximo=nivel_por_puntos(limite_puntos()))
    c = _estado(q).get('custodia', {})
    if isinstance(c, dict):
        fase = c.get('fase')
        if fase == 'entrega' and c.get('modo') != 'conductor':
            texto += ' ' + tr('Se ha entregado voluntariamente y espera a un agente.')
        elif fase == 'escolta':
            texto += ' ' + tr('Va esposado y acompañado a comisaría.')
        elif fase == 'custodia':
            texto += ' ' + tr('Cumple custodia y un programa de reinserción.')
        elif fase == 'retenido':
            texto += ' ' + tr('Está retenido por una denuncia aún sin probar; no ha sido condenado por ella.')
        elif c.get('rehabilitado'):
            texto += ' ' + tr('Ha cumplido la custodia y completado la reinserción.')
    if isinstance(q, Persona):
        from . import justicia_npc_disciplina as S
        d = S._ficha(p, q)
        if d.get('destituido'):
            texto += ' ' + tr('Ha sido destituido por detenciones injustas demostradas.')
        if S.rebelde(p, q):
            texto += ' ' + tr('Se ha vuelto contra la ley tras su sanción.')
    from . import vigilancia_bugs
    return texto + vigilancia_bugs.descripcion(p, q)


def _identidad(p, q):
    if q is p.j:
        return 'jugador'
    from .equipo_especial import fuente_id
    if isinstance(q, Persona):
        return fuente_id(q)
    # Vehicle crimes use their actual driver or an explicit shared event token.
    return 'vehiculo:' + str(getattr(q, 'id', ''))


def _tiempo(p):
    return p.dia * 1440. + p.reloj


def legal(p, autor, victima):
    """La profesión no excusa una agresión: se comprueba a quién responde."""
    if not local(p) or not _actual(p, autor) or not _actual(p, victima, muerto=True):
        return False
    if getattr(autor, 'deportivo', False) or getattr(victima, 'deportivo', False):
        return True
    if victima is p.j and getattr(autor, 'provocado', False):
        return True
    from . import trucos_policia
    leal = isinstance(autor, Persona) and autor.tipo == 'policia' and not trucos_policia.rebelde(p, autor)
    if isinstance(autor, Vehiculo):
        leal = p.es_patrulla(autor) and not getattr(autor, '_vd_rebelde', False)
    if leal and ((victima is p.j and p.j.estrellas > 0)
                 or (victima is not p.j and (denunciado(p, victima)
                     or getattr(victima, 'plaga_denunciada', False)
                     or (getattr(victima, 'agresor', False) and not getattr(victima, 'provocado', False))))):
        return True
    historia = _estado(autor).get('agresores', {})
    fila = historia.get(_identidad(p, victima)) if isinstance(historia, dict) else None
    return bool(isinstance(fila, dict) and fila.get('mapa') == _escena(p)
                and _numero(fila.get('desde')) <= _tiempo(p) <= _numero(fila.get('hasta')))


def _escena(p):
    from .equipo_especial import _escena as escena
    return escena(p)


def _despierto(p, q):
    from . import equipo_especial as E, necesidades_npc as N
    return (_actual(p, q) and not getattr(q, 'dormido', False)
            and not getattr(q, 'inconsciente', False) and not getattr(q, 't_gas', 0)
            and not E.incapacitado(p, q)
            and not (isinstance(q, Persona) and N.oculto(p, q)))


def _ve(p, testigo, autor):
    from . import equipo_especial as E, trucos_armas as A
    if not _despierto(p, testigo) or not E.observa(p, testigo, autor):
        return False
    if isinstance(testigo, Vehiculo):
        if not p.es_patrulla(testigo) or not (testigo.ocupado or getattr(testigo, 'pasajeros', ())):
            return False
        radio = 80.
    else:
        radio = 80. if getattr(testigo, 'tipo', None) == 'policia' else 35.
    return math.dist(A.posicion(p, testigo), A.posicion(p, autor)) <= radio and linea_visible(p, testigo, autor)


def linea_visible(p, origen, destino):
    """Visión física; ninguna opción de alcance elimina muros ni altura."""
    from . import equipo_especial as E, trucos_armas as A
    if not local(p) or not _actual(p, origen) or not _actual(p, destino, muerto=True) or not E.observa(p, origen, destino):
        return False
    a, b = A.posicion(p, origen), A.posicion(p, destino)
    pasos = max(1, math.ceil(math.dist(a[:2], b[:2]) / .5))
    return all(p.mundo.superficie(a[0] + (b[0]-a[0])*i/pasos,
                                  a[1] + (b[1]-a[1])*i/pasos) not in ('pared', 'fuera')
               for i in range(pasos + 1))


def evento_actual(p):
    return getattr(p, '_justicia_npc_evento', None)


def testigo_actual(p):
    return getattr(p, '_justicia_npc_testigo', None)


def observado(p, autor, victima):
    if not local(p) or not _actual(p, autor) or getattr(p, '_riesgo_sin_testigo', False):
        return False
    from . import necesidades_npc as N
    if isinstance(autor, Persona) and N.oculto(p, autor):
        return False
    from .trucos_robo import portador
    propio = portador(p, autor) if isinstance(autor, Persona) else autor
    for testigo in [victima, p.j] + list(_personas(p)) + list(p.vehiculos):
        if testigo is None or testigo is autor or testigo is propio or testigo is p.j.veh:
            continue
        if _ve(p, testigo, autor):
            return True
    return False


@contextmanager
def con_evento(p, evento, *, testigo=None):
    previo = getattr(p, '_justicia_npc_evento', None)
    previo_testigo = getattr(p, '_justicia_npc_testigo', None)
    p._justicia_npc_evento = evento
    if testigo is not None:
        p._justicia_npc_testigo = testigo is True
    try:
        yield
    finally:
        if previo is None:
            p.__dict__.pop('_justicia_npc_evento', None)
        else:
            p._justicia_npc_evento = previo
        if previo_testigo is None:
            p.__dict__.pop('_justicia_npc_testigo', None)
        else:
            p._justicia_npc_testigo = previo_testigo


def contexto(p, evento, funcion, *args, **kwargs):
    with con_evento(p, evento):
        return funcion(*args, **kwargs)


def registrar(p, autor, victima, puntos=1., tipo='agresion', testigo=None, evento=None, *, justificable=True):
    """Registra una agresión observada, sin tocar dinero, búsqueda ni méritos del jugador."""
    if (not local(p) or not isinstance(autor, Persona) or autor is p.j or not _actual(p, autor)
            or not _actual(p, victima, muerto=True) or autor is victima):
        return False
    puntos = min(limite_puntos(), _numero(puntos))
    if puntos <= 0:
        return False
    if tipo in ("ataque", "agresion") and not getattr(victima, "muerto", False):
        telepatia_nucleo.ataque(p, autor, victima)
    if justificable and legal(p, autor, victima):
        return False
    # A real victim may defend itself even if nobody can report the crime.
    if isinstance(victima, Persona) and _actual(p, victima):
        defensa = _estado(victima, True)
        enemigos = defensa.setdefault('agresores', {})
        if not isinstance(enemigos, dict):
            enemigos = defensa['agresores'] = {}
        enemigos[_identidad(p, autor)] = dict(mapa=_escena(p), desde=_tiempo(p), hasta=_tiempo(p) + 30.)
        while len(enemigos) > 16:
            del enemigos[next(iter(enemigos))]
    record = _estado(autor, True)
    token = evento if evento is not None else getattr(p, '_justicia_npc_evento', None)
    if token is None:
        token = _escena(p) + ':' + str(p.dia) + ':' + str(p.t)
    require_token = isinstance(token, (str, int)) and not isinstance(token, bool)
    if not require_token or len(str(token)) > 256:
        return False
    clave = str(token) + ':' + str(_identidad(p, victima))
    memoria = record.get('confesables', [])
    if not isinstance(memoria, list):
        memoria = []
    recuerdo = next((m for m in memoria if isinstance(m, dict) and m.get('clave') == clave), None)
    if recuerdo is None:
        karma_vidas.violencia(p, autor, victima, "robo" if tipo in ("robo_vehiculo", "hurto") else "agresion")
        EP.delito(p, autor, victima)
        recuerdo = dict(clave=clave, puntos=puntos, tipo=str(tipo)[:80], denunciado=False)
        record['confesables'] = [m for m in memoria if isinstance(m, dict)][-31:] + [recuerdo]
        if isinstance(record.get('custodia'), dict) and record['custodia'].get('fase') == 'libre':
            record['custodia']['rehabilitado'] = False
    if testigo is None:
        testigo = testigo_actual(p)
    from . import denuncias_npc
    denuncias_npc.observar(p, autor, victima, puntos, tipo, evento=token, testigo=testigo)
    if (getattr(p, '_riesgo_sin_testigo', False) or testigo is False or TS.activo(p, autor)
            or (testigo is not True and not (_ve(p, testigo, autor) if testigo is not None else observado(p, autor, victima)))):
        return False
    eventos = record.get('eventos', [])
    if not isinstance(eventos, list):
        eventos = []
    if clave in eventos:
        return False
    record['eventos'] = [s for s in eventos if isinstance(s, str)][-63:] + [clave]
    recuerdo['denunciado'] = True
    record['puntos'] = min(limite_puntos(), _numero(record.get('puntos')) + puntos)
    record['ultimo'] = dict(tipo=str(tipo)[:80], mapa=_escena(p), dia=p.dia)
    return True


def confesar(p, q):
    from .justicia_npc_custodia import confesar as f
    return f(p, q)


def aplicar_hecho(p, autor, puntos, tipo, evento, victima_id):
    """Comunica un hecho propio ya conservado, sin recrear a su víctima."""
    if (not local(p) or not isinstance(autor, Persona) or autor is p.j
            or not _actual(p, autor) or not isinstance(evento, (str, int))
            or isinstance(evento, bool) or len(str(evento)) > 256
            or not isinstance(victima_id, str) or not victima_id):
        return False
    r = _estado(autor)
    memoria = r.get('confesables', [])
    if not isinstance(memoria, list):
        return False
    clave = str(evento) + ':' + victima_id
    m = next((m for m in memoria if isinstance(m, dict) and m.get('clave') == clave), None)
    if m is None or m.get('tipo') != str(tipo)[:80]:
        return False
    if m.get('denunciado') is True:
        return True
    puntos = min(limite_puntos(), _numero(m.get('puntos')))
    if puntos <= 0:
        return False
    eventos = r.get('eventos', [])
    eventos = [s for s in eventos if isinstance(s, str)] if isinstance(eventos, list) else []
    if clave not in eventos:
        r['eventos'] = eventos[-63:] + [clave]
        r['puntos'] = min(limite_puntos(), _numero(r.get('puntos')) + puntos)
        r['ultimo'] = dict(tipo=m['tipo'], mapa=_escena(p), dia=p.dia)
    m['denunciado'] = True
    return True


def infraccion(p, autor, puntos, tipo, evento):
    """Una infracción ya acreditada que no es una agresión física."""
    if not local(p) or not isinstance(autor, Persona) or not _actual(p, autor):
        return False
    if not isinstance(evento, str) or not evento or len(evento) > 256:
        return False
    puntos = min(limite_puntos(), _numero(puntos))
    if puntos <= 0:
        return False
    r = _estado(autor, True)
    clave = 'infraccion:' + evento
    eventos = r.get('eventos', [])
    eventos = [s for s in eventos if isinstance(s, str)] if isinstance(eventos, list) else []
    if clave in eventos:
        return False
    r['eventos'] = eventos[-63:] + [clave]
    r['puntos'] = min(limite_puntos(), _numero(r.get('puntos')) + puntos)
    m = r.get('confesables', [])
    m = [v for v in m if isinstance(v, dict)] if isinstance(m, list) else []
    r['confesables'] = m[-31:] + [dict(clave=clave, puntos=puntos, tipo=str(tipo)[:80], denunciado=True)]
    if isinstance(r.get('custodia'), dict) and r['custodia'].get('fase') == 'libre':
        r['custodia']['rehabilitado'] = False
    r['ultimo'] = dict(tipo=str(tipo)[:80], mapa=_escena(p), dia=p.dia)
    return True


def sometido(p, q):
    from .justicia_npc_custodia import sometido as f
    return f(p, q)


def reformado(p, q):
    c = _estado(q).get('custodia', {})
    return local(p) and isinstance(c, dict) and c.get('rehabilitado') is True and c.get('fase') == 'libre'


def persona(p, q, dt):
    from .justicia_npc_custodia import persona as f
    return f(p, q, dt)


def agente_rendicion(p, q, dt):
    from .justicia_npc_custodia import agente as f
    return f(p, q, dt)


def avanzar(p, minutos, actores=None):
    from .justicia_npc_custodia import avanzar as f
    return f(p, minutos, actores)
