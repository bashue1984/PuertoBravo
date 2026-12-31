"""Optional local news and medical flights, independent of police pursuit."""
import math
import random
from . import traje_sigilo_estado as TS
from . import mundo as M, flota_local
from . import necesidades_npc as N, recoleccion_cuerpos as R
from .i18n import tr
from .entidades import Vehiculo
NEWS = 'heli_noticias'
MEDICAL = 'heli_medico'
OPTIONS = {NEWS: 'helicopteros_prensa', MEDICAL: 'helicopteros_medicos'}
MODELS = {NEWS: 'helicoptero_noticias', MEDICAL: 'helicoptero_medico'}

def _networked(p):
    return getattr(p.app, 'enlace', None) is not None or getattr(p, 'en_servidor', False) or p.online_activo() or p.es_anfitrion()

def ensure_models(p):
    """Register stable local IDs without changing the network's model set."""
    registered = getattr(p, '_air_service_models', None)
    if registered is None:
        registered = p._air_service_models = {}
    if getattr(p.app, 'enlace', None) is not None or getattr(p, 'en_servidor', False):
        for ident, model in registered.items():
            if p.modelos.get(ident) is model:
                del p.modelos[ident]
        return False
    if p.online_activo() or p.es_anfitrion():
        return False
    base = p.modelos.get('helicoptero')
    if not base:
        return False
    for role, ident in MODELS.items():
        if ident in p.modelos:
            continue
        if ident in registered:
            p.modelos[ident] = registered[ident]
            continue
        model = dict(base)
        model.update(id=ident, servicio_aereo=role, valor=0)
        if role == MEDICAL:
            model.update(nombre=tr('Helicóptero médico'), trabajo='ambulancia', desc=tr('Emergencias y salvamento. J inicia el trabajo de ambulancia; aterriza para recoger y entregar heridos.'))
        else:
            model.pop('trabajo', None)
            model.update(nombre=tr('Helicóptero de noticias'), desc=tr('Una aeronave civil de prensa. Observa, no ataca ni localiza para la policía.'))
        p.modelos[ident] = model
        registered[ident] = model
    return True

def network_model_id(p, v):
    """Friends hear the ordinary helicopter; local ownership/role stays intact."""
    ident = v.modelo['id']
    if v.modelo.get('familia_local'):
        return flota_local.red(v.modelo)
    if getattr(p, '_air_service_models', {}).get(ident) is v.modelo:
        return 'helicoptero'
    return ident

def role(v):
    return getattr(v, 'air_service_role', None) or getattr(v, 'modelo', {}).get('servicio_aereo')

def _state(p):
    state = getattr(p, '_air_services', None)
    if not isinstance(state, dict):
        state = {'flights': {}, 'next': {}, 'medical_request': None}
        p._air_services = state
    return state

def _enabled(p, kind):
    return bool(p.truco(OPTIONS[kind])) and not _networked(p) and not getattr(p, 'transicion', False) and p.mundo.tipo != 'mar'

def _protected(p, v):
    return v is p.j.veh or bool(getattr(v, 'mio', False)) or bool(getattr(v, 'propio', False)) or (getattr(v, 'id_red', None) is not None) or bool(getattr(v, 'con_chofer', False))

def detach(p, v):
    """Release service ownership before a player takes over; never remove it."""
    state = _state(p)
    found = False
    for kind, flight in list(state['flights'].items()):
        if flight['veh'] is v:
            del state['flights'][kind]
            state['next'][kind] = p.t + 90.0
            found = True
            if kind == MEDICAL:
                state['medical_request'] = None
    if found or getattr(v, 'ia', None) in OPTIONS:
        if getattr(v, 'volando', False) or getattr(v, 'alt', 0) > 0:
            v.fase = 'vuelo'
            v.alt = max(1.0, float(getattr(v, 'alt', 35.0)))
        v.ia = None
        v.hostil = v.ocupado = v.volando = False
        v.tag = None
        v.cerrado = False
        v.callar()
        return True
    return False

def _remove(p, kind, cooldown=90.0):
    state = _state(p)
    flight = state['flights'].get(kind)
    state['next'][kind] = p.t + cooldown
    if not flight:
        return
    v = flight['veh']
    if _protected(p, v):
        detach(p, v)
    else:
        state['flights'].pop(kind, None)
        if v in p.vehiculos and (not v.muerto):
            p.quitar_vehiculo(v)
    if kind == NEWS:
        from . import trucos_mundo as TM
        TM.noticia(p, 'noticias_persecucion', barrio=p.mundo.barrio(v.x, v.y)['nombre'])

def reset(p):
    """Map-local dispatch never follows or deletes the player's aircraft."""
    state = _state(p)
    for kind in list(state['flights']):
        _remove(p, kind)
    p._air_services = {'flights': {}, 'next': {}, 'medical_request': None}
    p.tr_prensa = p.tr_medico = None
    ensure_models(p)
    job = getattr(p, 'trabajo', None)
    if _networked(p) and job and (job.get('tipo') == 'ambulancia') and (role(job.get('veh')) == MEDICAL):
        p.terminar_trabajo(tr('El servicio médico aéreo termina al conectarte; está disponible en partidas locales.'))

def _spawn(p, kind, x, y, airborne=False):
    if not ensure_models(p):
        return None
    model = p.modelos.get(MODELS[kind])
    if not model or model.get('servicio_aereo') != kind:
        return None
    if kind == NEWS and getattr(p, 'dia', 1) % 2 == 0 and not getattr(p.mundo, 'epoca', None):
        relevo = p.modelos.get('fl_mirlo')
        if relevo and relevo.get('familia_local') == 'fl_mirlo':
            model = relevo
    v = Vehiculo(model, x, y, 0, kind if airborne else 'aparcado')
    v.air_service_role = kind
    v.hostil = False
    v.ocupado = v.volando = bool(airborne)
    v.alt = 35.0 if airborne else 0.0
    v.fase = 'vuelo' if airborne else 'tierra'
    v.tag = kind
    v.cerrado = False
    p.vehiculos.append(v)
    flight = {'veh': v, 'phase': 'fly' if airborne else 'parked', 'age': 0.0, 'angle': 0.0}
    _state(p)['flights'][kind] = flight
    return flight


def _motor(p, flight, dt):
    from . import realismo_vehiculos as RV
    v = flight['veh']
    if RV.npc_motor(p, v, dt):
        _sound(p, v)
        return False
    return True

def _sound(p, v):
    if v.volando:
        if v.canal is None:
            v.canal = p.son('motor_helicoptero', bucle=True, xy=(v.x, v.y), ref=18, maxd=360, vol=0.5)
        v.canal.alto = v.alt
        v.canal.mover(v.x, v.y)
    elif v.canal is not None:
        v.canal.parar()
        v.canal = None

def _move(v, target, dt, speed=35.0):
    dx, dy = (target[0] - v.x, target[1] - v.y)
    distance = math.hypot(dx, dy)
    if distance > 0.01:
        step = min(distance, speed * dt)
        v.x += dx / distance * step
        v.y += dy / distance * step
        v.rumbo = M.rumbo_a(dx, dy)
    v.vel = speed if distance > 1 else 0.0
    return distance <= max(2.0, speed * dt)

def _hospital(p):
    hospitals = [l for l in p.mundo.lugares.values() if l.tipo == 'hospital']
    return min(hospitals, key=lambda l: math.hypot(l.x - p.pos()[0], l.y - p.pos()[1])) if hospitals else None

def _hospital_parking(p, hospital):
    x, y, _ = p.mundo.plaza_junto_a(hospital)
    for dx, dy in ((0, 0), (10, 0), (-10, 0), (0, 10), (0, -10)):
        px, py = p.mundo.punto_libre(x + dx, y + dy)
        if all((v.muerto or v.dist(px, py) >= 5 for v in p.vehiculos)):
            return (px, py)
    return None

def _retirado(p, q):
    return q is getattr(p, '_cosechando', None) or R.tomado(p, q)


def _paciente_vigente(p, aviso, retirado=None):
    """Las llamadas ambientales pueden no tener actor. Una baja física sí se puede retirar."""
    if 'casualty' in aviso:
        x, y = aviso['casualty']
    else:
        x, y = aviso['x'], aviso['y']
    if aviso.setdefault('escena_medica', id(p.mundo)) != id(p.mundo):
        return True  # La visita a un interior no cancela la atención de la calle.
    if 'paciente' not in aviso:
        q = getattr(p, '_cosechando', None)
        if q is None or q.dist(x, y) > .01:
            q = next((a for a in R.actores(p) if a.dist(x, y) <= .01 and
                      (a.muerto or _retirado(p, a) or getattr(a, 'caos_suelo', False) or R._incapacitado(p, a))), None)
        aviso['paciente'] = q
    q = aviso['paciente']
    if q is None:
        if retirado is None or retirado.dist(x, y) > .01:
            return True
    elif q is not retirado and not _retirado(p, q):
        return True
    # El radio coincide con el de recogida. No se abandona a otra víctima del mismo suceso.
    for otro in R.actores(p):
        if (otro is retirado or otro.tag or otro.dist(x, y) >= 30 or getattr(otro, 'desaparecido', False)
                or _retirado(p, otro) or N.oculto(p, otro)):
            continue
        if (otro.muerto or getattr(otro, 'caos_suelo', False) or R._incapacitado(p, otro)
                or 0 < otro.salud < N.salud_referencia(p, otro)):
            aviso['paciente'] = otro
            return True
    return False


def revisar_ambulancia(p, retirado=None):
    aviso = getattr(p, 'ambulancia', None)
    if not aviso or aviso['estado'] == 'se_va' or _paciente_vigente(p, aviso, retirado):
        return
    v = aviso.get('veh')
    if not v or v.muerto or _protected(p, v) or v.ia != 'ambulancia':
        p.ambulancia = None
        return
    if v.sirena:
        v.sirena.parar()
        v.sirena = None
    v.lat_obj, v.destino = 0., None
    aviso.update(estado='se_va', limite=45.)


def _salir(flight):
    v = flight['veh']
    flight.update(phase='leave', remaining=12.0, destination=(v.x + 400, v.y + 400))
    v.ocupado = v.volando = True
    v.alt, v.fase = (35.0, 'vuelo')


def _revisar_vuelo(p, state, retirado=None):
    aviso = state['medical_request']
    if aviso and not _paciente_vigente(p, aviso, retirado):
        state['medical_request'] = None
    vuelo = state['flights'].get(MEDICAL)
    if (vuelo and vuelo['phase'] in ('arrive', 'land', 'attend')
            and not _paciente_vigente(p, vuelo, retirado)):
        v = vuelo['veh']
        if _protected(p, v):
            detach(p, v)
        elif not v.muerto and v.ardiendo < 0:
            _salir(vuelo)


def retirar_paciente(p, q):
    """Interrumpe el aviso, la aproximación o la atención sin simular una cura."""
    revisar_ambulancia(p, q)
    state = getattr(p, '_air_services', None)
    if state:
        _revisar_vuelo(p, state, q)
        p.tr_medico = state['medical_request'] or state['flights'].get(MEDICAL)


def recoger_paciente(p, aviso):
    """La dotación se lleva solo a la persona atendida, no a las de incidentes cercanos."""
    q = aviso.get('paciente')
    if (q is None or not q.muerto or q.tag or _retirado(p, q) or N.oculto(p, q)
            or getattr(q, 'desaparecido', False) or aviso['escena_medica'] != id(p.mundo)):
        return
    if q in p.personas:
        p.personas.remove(q)
    p.sis.caidos.retirar(q)


def alert_medical(p, x, y):
    """Claim a casualty once; caller then skips the ground ambulance dispatch."""
    if not _enabled(p, MEDICAL) or _hospital(p) is None:
        return False
    if p.mision and p.mision['def'].get('tutorial'):
        return False
    if getattr(p, 'ambulancia', None):
        return False
    state = _state(p)
    if state['medical_request'] is not None:
        return True
    flight = state['flights'].get(MEDICAL)
    if flight and flight['phase'] != 'parked':
        return True
    if p.t < state['next'].get(MEDICAL, 0.0):
        return False
    ensure_models(p)
    if MODELS[MEDICAL] not in p.modelos:
        return False
    if p.modelos[MODELS[MEDICAL]].get('servicio_aereo') != MEDICAL:
        return False
    from .trucos import AJ
    aviso = {'x': float(x), 'y': float(y), 'wait': max(0., AJ('medico_espera')), 'remaining': 150.0}
    if not _paciente_vigente(p, aviso):
        return False
    state['medical_request'] = aviso
    return True

def _medical(p, dt):
    from . import necesidades_npc as NN
    from .trucos import AJ
    state = _state(p)
    _revisar_vuelo(p, state)
    flight = state['flights'].get(MEDICAL)
    request = state['medical_request']
    if request:
        request['remaining'] -= dt
        if request['remaining'] <= 0:
            state['medical_request'] = None
            return
        danger = p.j.estrellas >= 3 or any(((not npc.muerto and npc.hostil and npc.activo and not NN.oculto(p, npc)) and npc.dist(request['x'], request['y']) < 50 for npc in p.personas)) or any(((not car.muerto and car.hostil and role(car) is None) and car.dist(request['x'], request['y']) < 50 for car in p.vehiculos))
        if danger:
            return
        request['wait'] -= dt
        if request['wait'] > 0:
            return
        if not flight:
            hospital = _hospital(p)
            if hospital is None:
                state['medical_request'] = None
                return
            parking = _hospital_parking(p, hospital)
            if parking is None:
                return
            x, y = parking
            flight = _spawn(p, MEDICAL, x, y, airborne=True)
        if flight is None:
            return
        v = flight['veh']
        destination = p.mundo.punto_libre(request['x'], request['y'])
        flight.update(phase='arrive', destination=destination, casualty=(request['x'], request['y']),
                      paciente=request['paciente'], escena_medica=request['escena_medica'], attend=max(.1, AJ('medico_dura')))
        v.ocupado = v.volando = True
        v.ia = MEDICAL
        v.alt, v.fase = (35.0, 'vuelo')
        state['medical_request'] = None
        p.decir(tr('Llega un helicóptero médico para atender a los heridos.'))
    if not flight:
        if p.t < state['next'].get(MEDICAL, 0.0):
            return
        hospital = _hospital(p)
        if hospital and math.hypot(hospital.x - p.pos()[0], hospital.y - p.pos()[1]) <= 160:
            parking = _hospital_parking(p, hospital)
            if parking is not None:
                x, y = parking
                _spawn(p, MEDICAL, x, y)
        return
    v = flight['veh']
    if flight['phase'] != 'parked' and not _motor(p, flight, dt):
        return
    if flight['phase'] == 'return':
        if _move(v, flight['destination'], dt):
            v.vel = 0.0
            v.alt = max(0., v.alt - 8 * dt)
            if v.alt == 0:
                v.fase, v.volando, v.ocupado = 'tierra', False, False
                v.ia = 'aparcado'
                flight['phase'] = 'parked'
        _sound(p, v)
        return
    if flight['phase'] == 'arrive':
        if _move(v, flight['destination'], dt):
            flight['phase'] = 'land'
    elif flight['phase'] == 'land':
        v.vel = 0.0
        v.alt = max(0.0, v.alt - 8.0 * dt)
        if v.alt == 0:
            v.volando = False
            v.fase = 'tierra'
            flight['phase'] = 'attend'
            p.decir(tr('El helicóptero médico aterriza. Los sanitarios atienden a los heridos.'))
    elif flight['phase'] == 'attend':
        flight['attend'] -= dt
        if flight['attend'] <= 0:
            x, y = flight['casualty']
            recoger_paciente(p, flight)
            p.son('curar', xy=(v.x, v.y), ref=8, maxd=60)
            _salir(flight)
            p.decir(tr('Los sanitarios terminan y el helicóptero médico se retira.'))
            from . import trucos_mundo as TM
            TM.noticia(p, 'noticias_medico', barrio=p.mundo.barrio(x, y)['nombre'])
    elif flight['phase'] == 'leave':
        _move(v, flight['destination'], dt)
        flight['remaining'] -= dt
        if flight['remaining'] <= 0:
            _remove(p, MEDICAL, 60.0)
            return
    _sound(p, v)

def _news(p, dt):
    state = _state(p)
    flight = state['flights'].get(NEWS)
    from .trucos import AJ
    event = p.j.estrellas >= AJ('prensa_estrellas') and not TS.activo(p)
    if not event:
        if flight:
            _remove(p, NEWS)
        return
    if not flight:
        if p.t < state['next'].get(NEWS, 0.0):
            return
        x, y = p.pos()
        flight = _spawn(p, NEWS, x + 250, y + 180, airborne=True)
        if not flight:
            return
        p.decir(tr('Un helicóptero de noticias observa desde el aire. No es un enemigo.'))
    if not _motor(p, flight, dt):
        return
    flight['angle'] += dt * 0.25
    x, y = p.pos()
    target = (x + math.sin(flight['angle']) * AJ('prensa_metros'), y + math.cos(flight['angle']) * AJ('prensa_metros'))
    _move(flight['veh'], target, dt)
    _sound(p, flight['veh'])
    flight['report'] = flight.get('report', 25.) - dt
    if flight['report'] <= 0:
        flight['report'] = random.uniform(25, 40)
        p.decir(AJ.frase('frases_prensa_directo', barrio=p.mundo.barrio(x, y)['nombre'],
                        rumbo=M.cardinal(p.j.veh.rumbo if p.j.veh else p.j.rumbo)))

def step(p, dt):
    if not isinstance(dt, (int, float)) or not math.isfinite(dt) or dt <= 0:
        return
    if getattr(p, '_combate_interior', None) is not None:
        return  # La escena exterior no se sustituye por las personas del recinto.
    ensure_models(p)
    state = _state(p)
    # Los vehículos reales restaurados por el estado físico conservan su identidad.
    for v in p.vehiculos:
        kind = role(v)
        if kind in OPTIONS and v.ia == kind and not v.muerto and not _protected(p, v) and kind not in state['flights']:
            restored = {'veh': v, 'phase': 'parked' if kind == MEDICAL else 'fly', 'age': 0., 'angle': 0.}
            if kind == MEDICAL and getattr(v, 'alt', 0) > 0:
                hospital = _hospital(p)
                restored.update(phase='return', destination=p.mundo.punto_libre(hospital.x, hospital.y) if hospital else (v.x, v.y))
            state['flights'][kind] = restored
    for kind, flight in list(state['flights'].items()):
        v = flight['veh']
        v.hostil = False
        parked = kind == MEDICAL and flight['phase'] == 'parked' and v.ia == 'aparcado'
        if _protected(p, v) or (v.ia != kind and not parked):
            detach(p, v)
        elif v.ardiendo >= 0:
            # El daño, incendio, explosión y causa son los nativos; no lo repara ni retira el despacho.
            state['flights'].pop(kind, None)
            state['next'][kind] = p.t + 90.0
            v.ia, v.vel = None, 0.0
            if kind == MEDICAL:
                state['medical_request'] = None
        elif v.muerto or v not in p.vehiculos:
            state['flights'].pop(kind, None)
            state['next'][kind] = p.t + 90.0
            if kind == MEDICAL:
                state['medical_request'] = None
        elif not _enabled(p, kind):
            _remove(p, kind)
    if not _enabled(p, MEDICAL):
        state['medical_request'] = None
    else:
        _medical(p, dt)
    if _enabled(p, NEWS):
        _news(p, dt)
    p.tr_prensa = state['flights'].get(NEWS)
    p.tr_medico = state['medical_request'] or state['flights'].get(MEDICAL)


def stop_news(p):
    _remove(p, NEWS)
    p.tr_prensa = None
