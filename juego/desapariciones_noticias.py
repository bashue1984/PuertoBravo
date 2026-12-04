"""Desapariciones efectivas: rumores, testimonios y una asociación voluntaria.

La noticia no certifica una muerte ni la existencia de alienígenas. La evidencia
se toma antes de la retirada; ninguna audiencia posterior se inventa un testigo.
"""
import copy
import math
import random
import uuid

from .i18n import tr
from .menus import Menu, Opcion
from .entidades import Persona, Objeto, Vehiculo
from . import equipo_especial as E, justicia_npc as J, necesidades_npc as N, trucos_armas as A

MAX_EVENTOS = 80
MAX_RECIBOS = 4096
MAX_SOCIOS = 40
UMBRAL_GRUPO = 3


def local(p):
    return J.local(p) and p.app.partida is p


def _estado(p, crear=False):
    actual = E.estado(p.j).get('desapariciones_noticias')
    if isinstance(actual, dict) and actual.get('v') == 1:
        return actual
    if not crear:
        return {}
    actual = {'v': 1, 'eventos': [], 'recibos': [], 'total': 0, 'con_testigos': 0,
              'grupo': None, 'invitaciones': {}}
    E.estado(p.j)['desapariciones_noticias'] = actual
    return actual


def _presente(p, o):
    if isinstance(o, Persona):
        presentes = list(p.personas) + [q for v in p.vehiculos if not v.muerto for q in getattr(v, 'pasajeros', ())]
        return (any(o is q for q in presentes) and not o.muerto and o.salud > 0
                and all(getattr(o, k, None) is None for k in ('po_id', 'pe_id', 'id_red'))
                and not N.oculto(p, o))
    if isinstance(o, Objeto):
        return any(o is q for q in p.objetos) and not getattr(o, 'recogido', False)
    from . import misiones_seguimiento as S
    return S.valido(p, o)


def _id(o):
    if isinstance(o, Persona):
        return E.fuente_id(o)
    from . import misiones_seguimiento as S
    if isinstance(o, S.Objetivo):
        return 'seguimiento:' + o.movil['seguimiento_id']
    if not isinstance(getattr(o, '_desaparicion_id', None), str):
        o._desaparicion_id = uuid.uuid4().hex
    return o._desaparicion_id


def _ve_objetivo(p, q, o):
    if not E.observa(p, q, o):
        return False
    a, b = A.posicion(p, q), A.posicion(p, o)
    radio = 80. if isinstance(q, Vehiculo) or getattr(q, 'tipo', '') == 'policia' else 35.
    if math.dist(a, b) > radio:
        return False
    pasos = max(1, math.ceil(math.dist(a[:2], b[:2]) / .5))
    return all(p.mundo.superficie(a[0] + (b[0]-a[0])*i/pasos,
                                 a[1] + (b[1]-a[1])*i/pasos) not in ('pared', 'fuera')
               for i in range(pasos + 1))


def capturar(p, objetivo):
    """Prueba previa de ambas líneas de visión; devuelve solo datos guardables."""
    if not local(p) or not _presente(p, objetivo):
        return None
    testigos = []
    for q in list(N.actores(p)) + list(p.vehiculos):
        if q is objetivo or q is p.j or q is p.j.veh or not isinstance(q, (Persona, Vehiculo)):
            continue
        if J._ve(p, q, p.j) and _ve_objetivo(p, q, objetivo):
            ident = E.fuente_id(q) if isinstance(q, Persona) else E.estado(q).setdefault('testigo_desaparicion', uuid.uuid4().hex)
            if not any(t['id'] == ident for t in testigos):
                testigos.append({'id': ident, 'nombre': q.nombre})
    evidencia = {'id': uuid.uuid4().hex, 'objetivo': _id(objetivo), 'nombre': objetivo.nombre,
                 'tipo': ('persona' if N.humano(objetivo) else 'animal') if isinstance(objetivo, Persona) else 'objeto' if isinstance(objetivo, Objeto) else 'seguimiento',
                 'mapa': str(p.mundo.id), 'escena': E._escena(p), 'lugar': p.mundo.nombre,
                 'dia': p.dia, 'hora': p.reloj, 'testigos': testigos,
                 'jugador': p.j.nombre}
    # Solo una operación síncrona pendiente; no referencias de cuerpos en el guardado.
    p._desaparicion_captura = (objetivo, copy.deepcopy(evidencia), p.j)
    return evidencia


def registrar(p, objetivo, *, evidencia, recibo):
    """El conversor llama después de su retirada y pago confirmados, nunca al seleccionar."""
    pendiente = getattr(p, '_desaparicion_captura', None)
    if (not local(p) or not isinstance(recibo, str) or not recibo or len(recibo) > 160
            or not isinstance(evidencia, dict) or not pendiente
            or pendiente[0] is not objetivo or pendiente[1] != evidencia or pendiente[2] is not p.j
            or evidencia.get('escena') != E._escena(p) or evidencia.get('mapa') != str(p.mundo.id)
            or _presente(p, objetivo) or not getattr(objetivo, 'desaparecido', False)):
        return False
    p._desaparicion_captura = None
    d = _estado(p, True)
    if recibo in d['recibos'] or len(d['recibos']) >= MAX_RECIBOS:
        return False
    e = copy.deepcopy(evidencia)
    e.update(id=recibo, estado='terminado', prueba=bool(e['testigos']))
    if e['prueba']:
        e['texto'] = tr('Desaparece {nombre} en {lugar}. Testigos señalan a {jugador}; los vecinos empiezan a preguntarse si viene de otro planeta.').format(**e)
    else:
        e['texto'] = tr('Misterio en {lugar}: desaparece {nombre}. La columna de conspiraciones habla de abducciones; por ahora, nadie sabe quién está detrás.').format(**e)
    d['recibos'].append(recibo)
    d['eventos'] = (d['eventos'] + [e])[-MAX_EVENTOS:]
    d['total'] += 1
    d['con_testigos'] += int(e['prueba'])
    from . import retransmisiones
    retransmisiones.emitir(p, e['texto'])
    return True


def eventos(p):
    return copy.deepcopy(_estado(p).get('eventos', [])) if local(p) else []


def titulares(p, dias=3):
    return [e['texto'] for e in reversed(eventos(p)) if 0 <= p.dia - e['dia'] <= dias]


def resumen(p):
    d = _estado(p)
    texto = tr('El expediente OVNI reúne {n} desapariciones. En {pruebas} casos, los testigos te relacionan con el misterio.').format(n=d.get('total', 0), pruebas=d.get('con_testigos', 0))
    grupo = d.get('grupo')
    if grupo:
        texto += ' ' + tr('Círculo OVNI fundado el {fecha}. Registro de miembros: {n}, contando a quien lo fundó.').format(fecha=p.fecha_txt(grupo['dia']), n=1 + len(grupo['miembros']))
    return texto


def _disponible(p):
    return (local(p) and p.j.salud > 0 and not p.transicion and not E.incapacitado(p, p.j)
            and not getattr(p.j, 'ciclo_vida', {}).get('muerte_pendiente'))


def _fundar(p, escena, pantalla):
    from .seguimiento_remoto import _en_sitio
    def hacer():
        d = _estado(p)
        if (p.app.pila[-1] is not pantalla or d.get('total', 0) < UMBRAL_GRUPO
                or d.get('grupo') or not _disponible(p)):
            return
        d['grupo'] = {'id': uuid.uuid4().hex, 'dia': p.dia, 'fundador': p.j.nombre, 'miembros': []}
        p.app.cerrar(pantalla)
        p.decir(tr('Has fundado el Círculo OVNI. Ya puedes invitar a personas adultas cercanas y consultar quién se apunta.'), True)
    return _en_sitio(p, escena, hacer)


def confirmar_fundacion(p, escena):
    from .seguimiento_remoto import _en_sitio
    def abrir():
        d = _estado(p)
        if not _disponible(p) or d.get('total', 0) < UMBRAL_GRUPO or d.get('grupo'):
            return
        m = Menu(p.app, tr('¿Fundar el Círculo OVNI a partir de estos rumores?'), [
            Opcion(tr('Sí'), lambda: _fundar(p, escena, m), ayuda=tr('Funda tu grupo y guarda su registro de miembros. Después podrás invitar a personas cercanas.')),
            Opcion(tr('No'), lambda: p.app.cerrar(m), ayuda=tr('Conserva las noticias sin fundar ningún grupo.'))])
        p.app.abrir(m)
    return _en_sitio(p, escena, abrir)


def _invitables(p):
    from . import ciclo_vida as C
    return [q for q in N.actores(p) if isinstance(q, Persona) and N.humano(q)
            and not q.muerto and not getattr(q, 'desaparecido', False) and not N.oculto(p, q)
            and not q.hostil and J._despierto(p, q) and not J.sometido(p, q)
            and not (isinstance(getattr(q, 'edad', None), (int, float)) and q.edad < 18)
            and C.adulto(p, q) and A.distancia(p, q) <= 3.]


def _invitar(p, q, escena, pantalla):
    from .seguimiento_remoto import _en_sitio
    def hacer():
        d = _estado(p)
        grupo = d.get('grupo')
        if (not grupo or p.app.pila[-1] is not pantalla or q not in _invitables(p)
                or not _disponible(p)):
            return
        ident = E.fuente_id(q)
        if ident in d['invitaciones'] or len(d['invitaciones']) >= 256 or len(grupo['miembros']) >= MAX_SOCIOS:
            return
        acepta = random.random() < .5
        d['invitaciones'][ident] = acepta
        if acepta:
            grupo['miembros'].append({'id': ident, 'nombre': q.nombre, 'dia': p.dia})
            texto = tr('{nombre} acepta unirse al Círculo OVNI. Su trabajo, familia y decisiones siguen siendo propios.')
        else:
            texto = tr('{nombre} prefiere no unirse al Círculo OVNI. Su decisión queda registrada.')
        pantalla.refrescar(False)
        p.decir(texto.format(nombre=q.nombre), True)
    return _en_sitio(p, escena, hacer)


def invitar(p, escena):
    from .seguimiento_remoto import _en_sitio
    if not _en_sitio(p, escena, lambda: _disponible(p) and bool(_estado(p).get('grupo'))):
        return
    def opciones():
        d = _estado(p)
        return [Opcion(tr('Invitar a {nombre}').format(nombre=q.nombre),
                       lambda q=q: _invitar(p, q, escena, m),
                       ayuda=tr('Invita a esta persona adulta que está a tres metros. Puede aceptar o rechazar; su decisión queda guardada.'))
                for q in _invitables(p) if E.fuente_id(q) not in d.get('invitaciones', {})]
    m = Menu(p.app, tr('Invitar al Círculo OVNI'), lambda: _en_sitio(p, escena, opciones) or [])
    p.app.abrir(m)


def _miembros(p):
    grupo = _estado(p).get('grupo')
    if not local(p) or not grupo:
        return
    nombres = [grupo['fundador']] + [f['nombre'] for f in grupo['miembros']]
    p.decir(tr('Registro de miembros, sin afirmar que estén presentes: {nombres}.').format(nombres=', '.join(nombres)), True)


def menu(p):
    if not local(p):
        return
    from .seguimiento_remoto import _en_sitio
    escena = getattr(p, '_combate_interior', None)
    def opciones():
        d = _estado(p)
        ops = [Opcion(tr('Rumores y testimonios'), lambda: p.decir(resumen(p) + ' ' + ' '.join(titulares(p, 36500)), True),
                      ayuda=tr('Lee las noticias del misterio y los testimonios. Una desaparición no cuenta como muerte; las teorías de la columna de conspiraciones no alteran las pruebas.'))]
        if d.get('total', 0) >= UMBRAL_GRUPO and not d.get('grupo'):
            ops.append(Opcion(tr('Fundar el Círculo OVNI'), lambda: confirmar_fundacion(p, escena), ayuda=tr('Tras tres desapariciones reales puedes crear voluntariamente una asociación ficticia inspirada en los rumores. Requiere confirmación.')))
        if d.get('grupo'):
            ops += [Opcion(tr('Invitar a personas presentes'), lambda: invitar(p, escena), ayuda=tr('Ofrece participar a personas adultas cercanas. La aceptación y el rechazo se guardan; no se crean seguidores.')),
                    Opcion(tr('Registro del Círculo OVNI'), lambda: _miembros(p), ayuda=tr('Lee los nombres de quienes aceptaron y de quien fundó el grupo, aunque ahora no estén presentes.'))]
        return ops
    p.app.abrir(Menu(p.app, tr('Desapariciones y Círculo OVNI'), lambda: _en_sitio(p, escena, opciones) or []))


def opciones_movil(p):
    if not local(p) or not _estado(p).get('total'):
        return []
    return [Opcion(tr('Desapariciones y Círculo OVNI'), lambda: menu(p),
                   ayuda=tr('Consulta los rumores y los testimonios reales. Después de tres desapariciones puedes fundar voluntariamente un grupo y mantener su registro de miembros.'))]
