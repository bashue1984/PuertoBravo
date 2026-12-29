"""Micrófonos ficticios locales, ligados a cuerpos y lugares reales del juego.

La información alimenta las rutas nativas; nunca prueba un delito por sí sola.
No se graba el micrófono del ordenador ni se usa ninguna conexión exterior.
"""
import math
import uuid

from . import traje_sigilo_estado as TS
from . import defensa_propia as D, equipo_especial as E, necesidades_npc as N
from . import trucos_armas as A
from .entidades import Persona, Vehiculo
from .i18n import tr
from . import justicia_npc as J
from . import misiones_seguimiento as S
from . import trucos_policia as P, policia_personal
from . import trucos_robo as T
from . import vehiculos_delincuentes as V
from . import vigilancia_limpieza as L, retransmisiones

MAX_DISPOSITIVOS = 128
MAX_NPC = 32
RADIO = 24.


def local(p):
    return D.local(p)


def _estado(p, crear=False):
    d = E.estado(p.j).get('vigilancia_bugs')
    if isinstance(d, dict) and d.get('v') == 1 and isinstance(d.get('dispositivos'), list):
        return d
    if not crear:
        return {}
    d = {'v': 1, 'reloj': 0., 'siguiente': 30., 'dispositivos': []}
    E.estado(p.j)['vigilancia_bugs'] = d
    return d


def _filas(p):
    return [r for r in _estado(p).get('dispositivos', ())[:MAX_DISPOSITIVOS]
            if isinstance(r, dict) and isinstance(r.get('id'), str)
            and r.get('estado') in ('activo', 'desactivado')
            and r.get('tipo') in ('persona', 'vehiculo', 'edificio', 'seguimiento', 'jugador')]


def fila(p, ident):
    return next((r for r in _filas(p) if r['id'] == ident), None) if local(p) else None


def activo(p, ident):
    r = fila(p, ident)
    return bool(r and r['estado'] == 'activo')


def _token(q):
    if isinstance(q, Persona):
        return E.fuente_id(q)
    e = E.estado(q)
    if not isinstance(e.get('bug_portador'), str):
        e['bug_portador'] = uuid.uuid4().hex
    return e['bug_portador']


def _escena(p):
    return E._escena(p)


def _lugares(p):
    from . import combate_interiores as C
    interior = getattr(p, '_combate_interior', None)
    if interior and interior._contexto is not None:
        return [interior.l]
    return [l for l in p.mundo.lugares.values() if C.es_edificio(l)]


def _valido(p, o):
    if not local(p) or o is None or getattr(o, 'muerto', False):
        return False
    if o is p.j:
        return p.j.salud > 0
    if isinstance(o, Persona):
        return N.humano(o) and any(o is q for q in N.actores(p)) and not N.oculto(p, o)
    if isinstance(o, Vehiculo):
        return (o in p.vehiculos and all(getattr(o, k, None) is None for k in ('po_id', 'sv_id', 'id_red')))
    return S.valido(p, o) or any(o is l for l in _lugares(p))


def _clave(p, o):
    if o is p.j:
        return 'jugador', 'jugador'
    if isinstance(o, Persona):
        return 'persona', _token(o)
    if isinstance(o, Vehiculo):
        return 'vehiculo', _token(o)
    if isinstance(o, S.Objetivo):
        return 'seguimiento', o.movil['seguimiento_id']
    return 'edificio', str(o.id)


def objetivos(p):
    if not local(p):
        return []
    return [o for o in list(N.actores(p)) + list(p.vehiculos) + _lugares(p) if _valido(p, o)]


def existente(p, o, propietario='jugador'):
    if not _valido(p, o):
        return None
    tipo, target = _clave(p, o)
    return next((r for r in _filas(p) if r['estado'] == 'activo'
                 and r.get('propietario') == propietario and r['tipo'] == tipo
                 and r.get('objetivo') == target
                 and (tipo != 'edificio' or r.get('escena') == _escena(p))), None)


def _plantar(p, o, propietario, servicio='npc'):
    if not _valido(p, o):
        return None
    L.limpiar(p, _estado(p))
    previa = existente(p, o, propietario)
    if previa is not None:
        return previa
    d = _estado(p, True)
    # Solo se reciclan fichas desactivadas; nunca se borra un dispositivo vivo.
    if len(d['dispositivos']) >= MAX_DISPOSITIVOS:
        vieja = next((r for r in d['dispositivos'] if r.get('estado') == 'desactivado'), None)
        if vieja is None:
            return None
        d['dispositivos'].remove(vieja)
    tipo, target = _clave(p, o)
    r = dict(id=uuid.uuid4().hex, tipo=tipo, objetivo=target, propietario=propietario,
             servicio=servicio, nombre=getattr(o, 'nombre', tr('Tu personaje')),
             mapa=str(p.mundo.id), escena=_escena(p), estado='activo', modo='normal',
             descubierto=propietario == 'jugador', informe=None, atendido=None)
    if tipo == 'edificio':
        interior = getattr(p, '_combate_interior', None)
        r['xy'] = list(p.pos() if interior and interior._contexto is not None else (o.x, o.y))
    d['dispositivos'].append(r)
    return r


def plantar_objetivo(p, o):
    """El arma administra su munición; esta operación solo crea el dispositivo."""
    return _plantar(p, o, 'jugador', 'jugador')


def registrar_seguimiento(p, o):
    return plantar_objetivo(p, o)


def resolver(p, ident):
    r = fila(p, ident)
    if not r or r['estado'] != 'activo':
        return None
    tipo, target = r['tipo'], r.get('objetivo')
    if tipo == 'jugador':
        return p.j if p.j.salud > 0 else None
    if tipo == 'persona':
        return next((q for q in N.actores(p) if E.estado(q).get('id_fuente') == target and _valido(p, q)), None)
    if tipo == 'vehiculo':
        return next((v for v in p.vehiculos if E.estado(v).get('bug_portador') == target and _valido(p, v)), None)
    if tipo == 'seguimiento':
        o = S.objetivo_remoto(p)
        return o if o and o.movil['seguimiento_id'] == target else None
    if r.get('escena') != _escena(p):
        return None
    return next((l for l in _lugares(p) if str(l.id) == target), None)


def _oculto(p, o):
    return o is not None and (TS.activo(p, o) or o is p.j.veh and TS.activo(p))


def posicion(p, ident):
    r, o = fila(p, ident), resolver(p, ident)
    if not r or o is None or _oculto(p, o):
        return None
    if r['tipo'] == 'seguimiento':
        return float(o.x), float(o.y), 0., 0.
    if r['tipo'] == 'edificio':
        x, y = r['xy']
        return float(x), float(y), 0., 0.
    # Los cuerpos que realmente cruzan de escena llevan su dispositivo consigo.
    xyz = A.posicion(p, o)
    if not all(math.isfinite(v) for v in xyz):
        return None
    r['mapa'], r['escena'] = str(p.mundo.id), _escena(p)
    return (*xyz, float(getattr(o, 'rumbo', 0.) or 0.))


def dispositivos(p):
    if local(p):
        L.limpiar(p, _estado(p))
    return [r for r in _filas(p) if r.get('propietario') == 'jugador' or r.get('descubierto')] if local(p) else []


def conservar(p, o):
    """Como máximo 128 dispositivos conservan cuerpos existentes, no sus dobles."""
    if not local(p) or getattr(o, 'muerto', False):
        return False
    e = getattr(o, 'equipo_especial', {}) or {}
    tokens = {e.get('id_fuente'), e.get('bug_portador')} - {None}
    if isinstance(o, Vehiculo):
        tokens.update((getattr(q, 'equipo_especial', {}) or {}).get('id_fuente')
                      for q in getattr(o, 'pasajeros', ()) if not getattr(q, 'muerto', False))
        tokens.discard(None)
    return bool(tokens) and any(r['estado'] == 'activo' and
        (r.get('objetivo') in tokens or r.get('propietario') in tokens) for r in _filas(p))


def descubrir(p):
    if not local(p):
        return 0
    cuantos = 0
    for r in _filas(p):
        xyz = posicion(p, r['id'])
        if (r.get('propietario') != 'jugador' and not r.get('descubierto')
                and xyz and math.dist(A.posicion(p), xyz[:3]) <= 8.):
            r['descubierto'] = True
            cuantos += 1
    return cuantos


def _acceso(p, autor, xyz):
    a = A.posicion(p, autor)
    if math.dist(a, xyz[:3]) > 8.:
        return False
    pasos = max(1, math.ceil(math.dist(a[:2], xyz[:2]) / .5))
    return all(p.mundo.superficie(a[0] + (xyz[0]-a[0])*i/pasos,
                                  a[1] + (xyz[1]-a[1])*i/pasos) not in ('pared', 'fuera')
               for i in range(pasos + 1))


def desactivar(p, ident, autor=None):
    r = fila(p, ident)
    if not r or r['estado'] != 'activo':
        return False
    if r.get('propietario') == 'jugador' and p.truco('bugs_protegidos'):
        return False
    if autor is not None:
        xyz = posicion(p, ident)
        if not _valido(p, autor) or not xyz or not _acceso(p, autor, xyz):
            return False
    r.update(estado='desactivado', informe=None)
    return True


def contramedida(p, ident, modo):
    r = fila(p, ident)
    if (not r or r.get('propietario') == 'jugador' or not r.get('descubierto')
            or r['estado'] != 'activo' or modo not in ('desactivar', 'falso', 'musica', 'normal')):
        return False
    # Un aparato descubierto se controla por su enlace; perder la escena lo pausa.
    if posicion(p, ident) is None:
        return False
    if modo == 'desactivar':
        return desactivar(p, ident)
    informe = r.get('informe') or {}
    sujeto = informe.get('objetivo') or r.get('falso_sujeto')
    if not sujeto and r['tipo'] in ('persona', 'vehiculo', 'jugador'):
        sujeto = [r['tipo'], r.get('objetivo')]
    r.update(modo=modo, informe=None, revision=uuid.uuid4().hex)
    if modo == 'falso':
        r['falso_sujeto'] = sujeto
        # Una pista falsa elegida en un lugar real; no es una acusación ni una víctima.
        xy = posicion(p, ident)
        sitios = list(p.mundo.lugares.values())
        l = max(sitios, key=lambda l: math.hypot(l.x-xy[0], l.y-xy[1])) if sitios else None
        r['falso_xy'] = [l.x, l.y] if l else [0., 0.]
    return True


def _servicio(p, q):
    if isinstance(q, Persona):
        if q.tipo == 'policia':
            return 'npc' if P.rebelde(p, q) or policia_personal.leal(p, q) else 'policia'
        return {'medico': 'medico', 'sanitario': 'medico', 'bombero': 'bomberos'}.get(q.tipo, 'npc')
    modelo = q.modelo
    if p.es_patrulla(q) or getattr(q, 'ia', None) == 'heli_policia':
        return 'policia'
    trabajo = modelo.get('trabajo')
    if trabajo == 'ambulancia' or modelo['id'] in ('ambulancia', 'helicoptero_medico'):
        return 'medico'
    if modelo['id'] == 'bomberos' or trabajo == 'bomberos':
        return 'bomberos'
    return 'npc'


def _despierto(p, q):
    if not _valido(p, q) or E.incapacitado(p, q) or getattr(q, 'dormido', False) or getattr(q, 't_gas', 0):
        return False
    if isinstance(q, Vehiculo):
        return q is not p.j.veh and bool(q.ocupado or getattr(q, 'pasajeros', ())) and not E.electronica(p, q)
    return not J.sometido(p, q)


def plantar_npc(p, autor, o):
    if autor is p.j or not _despierto(p, autor) or not _valido(p, o) or autor is o:
        return None
    if _oculto(p, o) or (o is p.j or o is p.j.veh) and retransmisiones.bajo_techo(p):
        return None
    if not _acceso(p, autor, A.posicion(p, o)):
        return None
    if sum(r['estado'] == 'activo' and r.get('propietario') != 'jugador' for r in _filas(p)) >= MAX_NPC:
        return None
    return _plantar(p, o, _token(autor), _servicio(p, autor))


def _buscado(p, o):
    return p.j.estrellas > 0 if o is p.j else J.nivel(p, o) > 0


def _herido(p, o):
    return not getattr(o, 'muerto', False) and 0 < o.salud < N.salud_referencia(p, o)


def _automaticos(p):
    """Una pasada acotada; hacen falta un actor presente y una oportunidad física."""
    actores = list(N.actores(p)) + [v for v in p.vehiculos if _valido(p, v) and (v.ocupado or getattr(v, 'pasajeros', ()))]
    if not actores:
        return
    d = _estado(p, True)
    inicio = int(d.get('cursor', 0)) % len(actores)
    d['cursor'] = (inicio + 16) % len(actores)
    for q in (actores[(inicio+i) % len(actores)] for i in range(min(16, len(actores)))):
        if not _despierto(p, q) or q is p.j.veh:
            continue
        servicio = _servicio(p, q)
        # Solo retiran aparatos ajenos que han encontrado físicamente.
        for r in _filas(p):
            if r.get('propietario') != 'jugador':
                continue
            xyz = posicion(p, r['id'])
            if xyz and math.dist(A.posicion(p, q), xyz[:3]) <= 2.:
                if desactivar(p, r['id'], q):
                    p.decir(tr('Han desactivado tu micrófono en {nombre}.').format(nombre=r['nombre']))
                    break
        owner = _token(q)
        if sum(r.get('propietario') == owner and r['estado'] == 'activo' for r in _filas(p)) >= 2:
            continue
        candidatos = []
        if servicio == 'policia':
            candidatos = [o for o in [p.j] + actores if o is not q and _buscado(p, o)]
            if p.j.veh and p.j.estrellas:
                candidatos.insert(0, p.j.veh)
        elif servicio == 'medico':
            candidatos = [o for o in [p.j] + list(N.actores(p)) if _herido(p, o)]
        elif servicio == 'npc':
            if q.hostil or getattr(q, 'provocado', False):
                candidatos = [p.j.veh or p.j]
            if isinstance(q, Persona) and q.tipo == 'banda':
                candidatos += [o for o in N.actores(p) if o.tipo == 'banda' and getattr(o, 'banda', None) != getattr(q, 'banda', None)]
        if servicio != 'npc':
            candidatos += sorted(_lugares(p), key=lambda l: math.hypot(l.x-q.x, l.y-q.y))[:2]
        for o in candidatos:
            if plantar_npc(p, q, o):
                break


def _cercanos(p, xyz, portador=None):
    actores = list(N.actores(p))
    # Un rastreador que ya llevas encima sigue contigo aunque entres en un local.
    if (not retransmisiones.bajo_techo(p) or portador is p.j
            or portador is not None and portador is p.j.veh):
        actores.insert(0, p.j)
    return [q for q in actores if math.dist(A.posicion(p, q), xyz[:3]) <= RADIO and not _oculto(p, q)]


def _informe(p, r, reloj):
    xyz = posicion(p, r['id'])
    if xyz is None or r.get('modo') == 'musica':
        r['informe'] = None
        return
    o = resolver(p, r['id'])
    if isinstance(o, Vehiculo) and E.electronica(p, o):
        r['informe'] = None
        return
    if r.get('modo') == 'falso':
        r['informe'] = dict(tipo='pista', xy=list(r.get('falso_xy', xyz[:2])), escena=_escena(p),
                            reloj=reloj, falso=True, sujeto=r.get('falso_sujeto'))
        return
    servicio = r.get('servicio')
    cerca = _cercanos(p, xyz, portador=o)
    elegido = None
    if servicio == 'policia':
        elegido = next((q for q in cerca if _buscado(p, q)), None)
    elif servicio == 'medico':
        elegido = next((q for q in cerca if _herido(p, q)), None)
    elif servicio == 'npc' and r['tipo'] in ('persona', 'vehiculo', 'jugador'):
        elegido = o
    if elegido is not None:
        r['informe'] = dict(tipo='persona', objetivo=_clave(p, elegido), xy=list(A.posicion(p, elegido)[:2]),
                            escena=_escena(p), reloj=reloj, falso=False)
    elif servicio == 'bomberos':
        f = next((f for f in getattr(p, 'vc_fuegos', ()) if math.dist((f['x'], f['y'], float(f.get('z', 0))), xyz[:3]) <= RADIO), None)
        r['informe'] = dict(tipo='fuego', xy=[f['x'], f['y']], escena=_escena(p), reloj=reloj, falso=False) if f else None
    else:
        r['informe'] = None


def _vigente(p, r):
    i = r.get('informe')
    return bool(r['estado'] == 'activo' and r.get('modo') != 'musica' and isinstance(i, dict)
                and not (i.get('objetivo') and _oculto(p, _resolver_identidad(p, i['objetivo'])))
                and i.get('escena') == _escena(p) and posicion(p, r['id']) is not None
                and 0 <= _estado(p).get('reloj', 0) - i.get('reloj', -100) <= 3.)


RANGOS = (tr('en prácticas'), tr('de servicio'), tr('veterano'), tr('supervisor'), tr('jefe de unidad'))


def carrera(p, q):
    if not local(p):
        return {}
    d = E.estado(q).get('carrera_servicio')
    return d if isinstance(d, dict) else {}


def _premiar(p, q, caso, falso=False):
    """Un aviso comprobado, una recompensa; nunca por simplemente desobedecer."""
    if not _despierto(p, q) or _servicio(p, q) not in ('policia', 'medico', 'bomberos'):
        return False
    d = E.estado(q).setdefault('carrera_servicio', dict(rango=0, progreso=0, comprobaciones=0,
        falsos=0, vistos=[], dia=p.dia, hoy=0, fondos=0))
    if caso in d['vistos']:
        return False
    if d['dia'] != p.dia:
        d['dia'], d['hoy'] = p.dia, 0
    if d['hoy'] >= 3 or len(d['vistos']) >= 512:
        return False
    d['vistos'].append(caso)
    d['hoy'] += 1
    d['comprobaciones'] += 1
    d['falsos'] += int(falso)
    d['progreso'] += 2 if falso else 1
    previo = d['rango']
    d['rango'] = min(len(RANGOS)-1, d['progreso']//4)
    premio = (200 if falso else 100) + (250 if d['rango'] > previo else 0)
    if isinstance(q, Persona):
        bolsillo = T._bolsillo(p, q)
        bolsillo['dinero'] = T._entero(bolsillo.get('dinero')) + premio
        q.dinero = bolsillo['dinero']
    else:
        # Tripulación abstracta nativa: fondo de su unidad, sin inventar personas.
        d['fondos'] += premio
    # El expediente sobrevive aunque una unidad ambiental vuelva a su base.
    registros = _estado(p, True).setdefault('carreras', {})
    registros[_token(q)] = dict(nombre=q.nombre, servicio=_servicio(p, q), rango=d['rango'],
        progreso=d['progreso'], comprobaciones=d['comprobaciones'], falsos=d['falsos'],
        fondos=d['fondos'])
    return True


def descripcion(p, q):
    d = carrera(p, q)
    return (tr(' Servicio: {rango}. Comprobaciones: {numero}; avisos falsos rechazados: {falsos}.')
            .format(rango=RANGOS[min(len(RANGOS)-1, max(0, int(d.get('rango', 0))))],
                    numero=d.get('comprobaciones', 0), falsos=d.get('falsos', 0))) if d else ''


def servicio_completado(p, q, clase, caso):
    if local(p) and q is not None and _servicio(p, q) == clase:
        return _premiar(p, q, clase + ':' + str(caso))
    return False


def _rechazar(p, q, r):
    i = r.get('informe') or {}
    if not _vigente(p, r) or not i.get('falso'):
        return False
    owner = _token(q)
    if owner in r.get('rechazado_por', ()):
        return True
    objetivo = _resolver_identidad(p, i.get('sujeto'))
    visto = (objetivo is not None
             and math.dist(A.posicion(p, q), A.posicion(p, objetivo)) <= 35.
             and E.observa(p, q, objetivo) and J.linea_visible(p, q, objetivo)
             and math.dist(A.posicion(p, objetivo)[:2], i['xy']) > RADIO)
    inspeccion = _acceso(p, q, (*i['xy'], 0.)) and not _indicios(p, r, objetivo)
    if not visto and not inspeccion:
        return False
    rechazados = r.setdefault('rechazado_por', [])
    if len(rechazados) < 128:
        rechazados.append(owner)
    _premiar(p, q, 'bug:' + r['id'], falso=True)
    return True


def _resolver_identidad(p, target):
    if not isinstance(target, (list, tuple)) or len(target) != 2:
        return None
    if target[0] == 'jugador':
        return p.j if p.j.salud > 0 else None
    if target[0] == 'persona':
        return next((a for a in N.actores(p) if E.estado(a).get('id_fuente') == target[1]), None)
    if target[0] == 'vehiculo':
        return next((a for a in p.vehiculos if _valido(p, a)
                     and E.estado(a).get('bug_portador') == target[1]), None)
    return None


def _indicios(p, r, objetivo):
    """No se premia una negación si el sitio contiene lo que afirma el aviso."""
    xy = r['informe']['xy']
    if objetivo is not None and math.dist(A.posicion(p, objetivo)[:2], xy) <= RADIO:
        return True
    servicio = r.get('servicio')
    cerca = _cercanos(p, (*xy, 0.))
    if servicio == 'policia':
        return any(_buscado(p, o) for o in cerca)
    if servicio == 'medico':
        return any(_herido(p, o) for o in cerca)
    if servicio == 'bomberos':
        return any(math.hypot(f['x']-xy[0], f['y']-xy[1]) <= RADIO for f in getattr(p, 'vc_fuegos', ()))
    return False


def _comprobar_real(p, q, r):
    i = r.get('informe') or {}
    target = i.get('objetivo')
    if i.get('falso') or i.get('tipo') != 'persona' or not target:
        return False
    o = _resolver_identidad(p, target)
    if (o is not None and _buscado(p, o) and math.dist(A.posicion(p, q), A.posicion(p, o)) <= 25.
            and E.observa(p, q, o) and J.linea_visible(p, q, o)):
        return _premiar(p, q, 'bug:' + r['id'])
    return False


def mando_vehiculo(p, v, dt):
    """Una pista reemplaza el mando, nunca añade un segundo movimiento."""
    if (dt <= 0 or not local(p) or not _despierto(p, v) or v is p.j.veh
            or v.ardiendo >= 0 or v.modelo.get('vuela') or v.modelo.get('ferroviario')):
        return None
    servicio = _servicio(p, v)
    if servicio not in ('policia', 'medico', 'bomberos'):
        return None
    for r in _filas(p):
        if r.get('servicio') != servicio or not _vigente(p, r):
            continue
        i = r['informe']
        if i.get('falso') and _rechazar(p, v, r):
            continue
        if not i.get('falso'):
            # Los otros servicios reciben el aviso por sus despachos nativos.
            if servicio != 'policia' or i['tipo'] != 'persona':
                continue
            if i.get('objetivo') in (('jugador', 'jugador'), ['jugador', 'jugador']) and not p.j.estrellas:
                continue
        elif servicio == 'policia' and p.j.estrellas and v.dist(*p.pos()) < 35.:
            continue  # no ignora a quien ve delante por un aviso falso
        if i.get('falso'):
            k = r['id'] + ':' + r.get('revision', '')
            e = E.estado(v).setdefault('bug_pistas', {})
            ahora = _estado(p)['reloj']
            if k not in e:
                if len(e) >= 16:
                    e.pop(next(iter(e)))
                e[k] = ahora + 20.
            if ahora >= e[k]:
                continue
        x, y = i['xy']
        if v.dist(x, y) <= (8. if i.get('falso') else 25.):
            if not i.get('falso'):
                _comprobar_real(p, v, r)
                continue
            E.estado(v)['bug_pistas'][k] = _estado(p)['reloj']
            continue
        if p._obstaculo(v, 11):
            return 0., p._decidir_trafico
        from types import SimpleNamespace
        return V.seguir(p, v, SimpleNamespace(x=x, y=y, alt=0., muerto=False), dt,
                       distancia_parar=6. if i.get('falso') else 18.)
    return None


def contacto_policia(p):
    if not local(p) or p.j.estrellas <= 0 or TS.activo(p):
        return False
    return any(r.get('servicio') == 'policia' and _vigente(p, r) and not r['informe'].get('falso')
               and r['informe'].get('objetivo') in (('jugador', 'jugador'), ['jugador', 'jugador']) for r in _filas(p))


def _responder_servicio(p, r):
    if not _vigente(p, r) or r.get('modo') != 'normal':
        return
    i, servicio = r['informe'], r.get('servicio')
    if servicio == 'medico' and i['tipo'] == 'persona':
        p.aviso_ambulancia(*i['xy'])
        a = getattr(p, 'ambulancia', None)
        if a and a.get('estado') == 'espera' and math.dist((a['x'], a['y']), i['xy']) < 4.:
            a['t'] = min(a['t'], 2.)
    elif servicio == 'bomberos' and i['tipo'] == 'fuego':
        f = next((f for f in p.vc_fuegos if [f['x'], f['y']] == i['xy']), None)
        if f is not None:
            p._vc_avisar_bomberos(f)
            b = p.vc_bomberos
            if b and b['fuego'] is f and b['estado'] == 'espera':
                b['t'] = min(b['t'], 2.)


def seguir_pista(p, q, dt):
    """Consume un turno de marcha lejano; el combate cercano sigue siendo nativo."""
    if dt <= 0 or not local(p) or not isinstance(q, Persona) or not _despierto(p, q) or q.tag is not None:
        return False
    from .trucos_robo import portador
    if portador(p, q) is not None:
        return False
    owner = E.estado(q).get('id_fuente')
    servicio = _servicio(p, q)
    filas = [r for r in _filas(p) if _vigente(p, r)
             and ((servicio == 'policia' and r.get('servicio') == 'policia') or r.get('propietario') == owner)]
    for r in filas:
        i = r['informe']
        if i.get('falso') and _rechazar(p, q, r):
            continue
        if servicio == 'policia' and i.get('objetivo') in (('jugador', 'jugador'), ['jugador', 'jugador']) and not p.j.estrellas:
            continue
        x, y = i['xy']
        if q.dist(x, y) <= 25.:
            if not i.get('falso'):
                _comprobar_real(p, q, r)
            continue
        # No desvía un enfrentamiento visible que está ocurriendo al lado.
        if q.hostil and q.dist(*p.pos()) < 25.:
            continue
        p._andar_hacia(q, x, y, 3.7, dt)
        return True
    return False


def paso(p, dt):
    if local(p):
        L.limpiar(p, _estado(p))
    if dt <= 0 or not local(p) or p.transicion:
        return
    if (not any(r['estado'] == 'activo' for r in _filas(p))
            and not any(N.actores(p))
            and not any(_valido(p, v) and (v.ocupado or getattr(v, 'pasajeros', ())) for v in p.vehiculos)):
        return                            # sin aparatos ni actores no hay trabajo ni un reloj que guardar
    d = _estado(p, True)
    d['reloj'] = float(d.get('reloj', 0)) + dt
    if d['reloj'] >= d.get('siguiente', 30.):
        d['siguiente'] = d['reloj'] + 30.
        _automaticos(p)
    if d['reloj'] < d.get('pulso', 0):
        return
    d['pulso'] = d['reloj'] + 1.
    for r in _filas(p):
        if r['estado'] != 'activo' or r.get('propietario') == 'jugador':
            continue
        _informe(p, r, d['reloj'])
        _responder_servicio(p, r)
