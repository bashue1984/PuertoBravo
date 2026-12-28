"""Micrófono local sobre el móvil real de una misión de seguimiento.

El adaptador solo expone la ruta que ya simula Misiones: no es una Persona,
no tiene salud ni entra en las listas de actores, delitos o botín.
"""
import copy
import json
import math
import uuid

from .i18n import tr
from . import retransmisiones


def local(p):
    return (not p.en_servidor and not p.online_activo() and not p.es_anfitrion()
            and getattr(p.app, 'enlace', None) is None)


def _actual(p):
    ms = getattr(p, 'mision', None)
    if not local(p) or not isinstance(ms, dict):
        return None
    pasos, k = ms.get('def', {}).get('pasos', []), ms.get('paso', -1)
    if not isinstance(k, int) or not 0 <= k < len(pasos) or pasos[k].get('tipo') != 'seguir':
        return None
    o = ms.get('movil')
    if not isinstance(o, dict) or not o.get('seguimiento_id') or not o.get('seguimiento_mapa'):
        return None
    return ms, o


def preparar(p, ms):
    """Se llama una vez al materializar el móvil nativo, nunca al pulsar Q."""
    if local(p) and p.mision is ms and isinstance(ms.get('movil'), dict):
        ms['movil']['seguimiento_id'] = str(uuid.uuid4())
        ms['movil']['seguimiento_mapa'] = p.mundo.id
        ms.pop('seguimiento_microfono', None)


class Objetivo:
    tipo = 'seguimiento'
    tag = 'mision_seguir'
    alt = 0.
    hostil = False

    def __init__(self, p, ms, movil):
        self.p, self.ms, self.movil = p, ms, movil

    @property
    def x(self):
        return self.movil['x']

    @property
    def y(self):
        return self.movil['y']

    @property
    def nombre(self):
        return self.movil['nombre']

    @property
    def mapa(self):
        return self.movil['seguimiento_mapa']

    @property
    def muerto(self):
        return not valido_remoto(self.p, self)

    def dist(self, x, y):
        return math.hypot(self.x - x, self.y - y)


def valido_remoto(p, o):
    a = _actual(p)
    return bool(isinstance(o, Objetivo) and o.p is p and a and a[0] is o.ms
                and a[1] is o.movil and o.mapa in p.mapas)


def objetivo_remoto(p):
    a = _actual(p)
    if not a:
        return None
    o = getattr(p, '_seguimiento_objetivo', None)
    if not valido_remoto(p, o):
        o = p._seguimiento_objetivo = Objetivo(p, *a)
    return o


def en_escena(p):
    a = _actual(p)
    return bool(a and a[1]['seguimiento_mapa'] == p.mundo.id
                and getattr(p, '_combate_interior', None) is None and not retransmisiones.bajo_techo(p))


def sonar_paso(p, o):
    if en_escena(p):
        p.son("paso_npc", xy=(o["x"], o["y"]), ref=5, maxd=75, vol=1.0)
        return
    escucha = getattr(p, '_escucha_seguimiento', None)
    r = registro(p)
    if (r and escucha is not None and not escucha.cerrada and escucha.ident == r['bug']
            and p.app.pila and p.app.pila[-1] is escucha):
        p.app.son("paso_npc")  # transmitted step, never a second simulation of the route


def desde_interior(p, dt):
    if dt > 0 and estado(p) and not p.transicion:
        p.actualizar_mision(dt)


def valido(p, o):
    a = _actual(p)
    return bool(isinstance(o, Objetivo) and o.p is p and a and a[0] is o.ms
                and a[1] is o.movil and o.mapa == p.mundo.id)


def objetivo(p):
    a = _actual(p)
    if not a or a[1]['seguimiento_mapa'] != p.mundo.id:
        return None
    o = getattr(p, '_seguimiento_objetivo', None)
    if not valido(p, o):
        o = p._seguimiento_objetivo = Objetivo(p, *a)
    return o


def registro(p):
    a = _actual(p)
    if not a:
        return None
    ms, o = a
    r = ms.get('seguimiento_microfono')
    if (isinstance(r, dict) and r.get('v') == 1 and r.get('mision') == ms['def']['id']
            and r.get('paso') == ms['paso'] and r.get('mapa') == o['seguimiento_mapa']
            and r.get('movil') == o['seguimiento_id'] and isinstance(r.get('bug'), str)):
        return r
    return None


def estado(p):
    r = registro(p)
    if r:
        from . import vigilancia_bugs
        if vigilancia_bugs.activo(p, r['bug']):
            return r
    return None


def posicion(p):
    o = objetivo(p)
    return (o.x, o.y) if o is not None and estado(p) else None


def atacar(p, o=None):
    """Consume la intención de atacar solo este adaptador, a cualquier distancia.

    También absorbe una referencia caducada: nunca se redirige un disparo a otra
    persona cuando la misión acaba o cambia mientras el jugador pulsa Control.
    """
    o = p.objetivo if o is None else o
    if not isinstance(o, Objetivo):
        return False
    if p.app.partida is not p or p.j.salud <= 0 or not valido(p, o):
        return True
    p.j.t_ataque = max(p.j.t_ataque, .5)
    if estado(p):
        return True
    from . import vigilancia_bugs
    dispositivo = vigilancia_bugs.registrar_seguimiento(p, o)
    if not dispositivo:
        return True
    ms, movil = o.ms, o.movil
    ms['seguimiento_microfono'] = {'v': 1, 'mision': ms['def']['id'], 'paso': ms['paso'],
                                  'mapa': o.mapa, 'movil': movil['seguimiento_id'], 'bug': dispositivo['id']}
    # El contacto remoto descubre al móvil real; conserva su espera y su ruta.
    movil['visto'], movil['lejos'] = True, 0.
    p.quitar_gps_auto()
    p.app.son('notificacion')
    p.decir(tr('Micrófono y localizador colocados en {nombre}. Abre el móvil para escuchar el seguimiento. No le has hecho daño.').format(nombre=o.nombre), True)
    return True


def fuera_de_mapa(p):
    r = registro(p)
    return bool(r and r['mapa'] != p.mundo.id)


def guardar(p, d):
    r = registro(p)
    if not r:
        return
    ms = p.mision
    s = {k: copy.deepcopy(ms[k]) for k in ('def', 'paso', 'copia', 'reloj', 'dia',
          'limite', 'movil', 'seguimiento_microfono')}
    s['repeticion'] = bool(ms.get('repeticion'))
    if ms.get('control'):
        s['control'] = copy.deepcopy(ms['control'])
    # No pantallas, referencias vivas, callbacks ni adaptadores en el guardado.
    try:
        d['mision_seguimiento'] = json.loads(json.dumps(s, allow_nan=False))
    except (TypeError, ValueError):
        return


def cargar(p, d):
    anterior = getattr(p, '_seguimiento_objetivo', None)
    if p.objetivo is anterior:
        p.objetivo = None
    p._seguimiento_objetivo = None
    if isinstance(getattr(p, 'mision', None), dict) and p.mision.get('seguimiento_microfono'):
        p._limpiar_mision()
    p._seguimiento_pendiente = copy.deepcopy(d.get('mision_seguimiento')) if local(p) else None


def _validar(p, s):
    if not isinstance(s, dict):
        return False
    try:
        m, k, o, r = s['def'], s['paso'], s['movil'], s['seguimiento_microfono']
        uuid.UUID(o['seguimiento_id'])
        paso = m['pasos'][k]
        lugar = p.lugares.get(paso.get('lugar'))
        nums = ('x', 'y', 't_paso', 'cerca', 'lejos', 't_aviso', 'vel', 'espera', 'aguante')
        return (type(k) is int and 0 <= k < len(m['pasos']) and paso['tipo'] == 'seguir'
                and isinstance(m['id'], str) and isinstance(s['copia'], dict)
                and lugar is not None and lugar.mapa == o['seguimiento_mapa']
                and o['seguimiento_mapa'] in p.mapas
                and isinstance(r.get('bug'), str) and bool(r['bug'])
                and r == {'v': 1, 'mision': m['id'], 'paso': k, 'mapa': lugar.mapa, 'movil': o['seguimiento_id'], 'bug': r['bug']}
                and isinstance(o['nombre'], str) and type(o['i']) is int
                and isinstance(o['ruta'], list) and len(o['ruta']) <= 100000
                and 0 <= o['i'] <= len(o['ruta'])
                and all(type(o[n]) in (int, float) and math.isfinite(o[n]) for n in nums)
                and o['vel'] >= 0 and all(len(xy) == 2 and all(type(v) in (int, float) and math.isfinite(v) for v in xy) for xy in o['ruta'])
                and all(type(s[n]) in (int, float) and math.isfinite(s[n]) for n in ('reloj', 'dia'))
                and (s['limite'] is None or type(s['limite']) in (int, float) and math.isfinite(s['limite'])))
    except (KeyError, TypeError, ValueError, IndexError, AttributeError):
        return False


def entrando(p):
    s = getattr(p, '_seguimiento_pendiente', None)
    p._seguimiento_pendiente = None
    if not local(p) or p.mision is not None or not _validar(p, s):
        return
    if not s.get('repeticion') and not s['def'].get('repetible') and s['def']['id'] in p.completadas:
        return
    ms = copy.deepcopy(s)
    ms.update(veh=None, enemigos=[], objeto=None, generado=False, recogido=False,
              restos=None, avisos=set(), quedan=None, pendiente=False)
    p.mision = ms
