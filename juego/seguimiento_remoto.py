"""Escucha y gestión de micrófonos reales, sin mover al jugador.

Usa el mismo mezclador y los sonidos posicionales que ya emite el mundo.
No reproduce grabaciones de sucesos ni crea otro paso de simulación.
"""
import math

import pygame

from .i18n import tr
from .menus import Menu, Opcion
from . import vigilancia_bugs as B
from . import misiones_seguimiento as S

_AUDIO = ('oyente', 'altura', 'entorno', 'mapa_acustico', 'obstaculos', 'instante', 'puerta_interior')


def _audio(p):
    return {k: getattr(p.mez, k) for k in _AUDIO}


def _poner_audio(p, campos):
    for k, valor in campos.items():
        setattr(p.mez, k, valor)


def _en_sitio(p, escena, accion):
    if p.app.partida is not p or not B.local(p):
        return None
    if escena is None:
        return accion() if getattr(p, '_combate_interior', None) is None else None
    if (escena is not getattr(p, '_combate_interior', None) or escena.terminada
            or escena not in p.app.pila):
        return None
    despues = _audio(p)
    try:
        with escena.contexto():
            resultado = accion()
            despues = _audio(p)
            return resultado
    finally:
        # Una consulta de menú no cambia por sí sola el punto de escucha.
        if p.app.partida is p and not escena.terminada:
            _poner_audio(p, despues)


def _fila(p, ident):
    return next((r for r in B.dispositivos(p) if r['id'] == ident), None)


def _escuchable(r):
    return bool(r and r['propietario'] == 'jugador' and r['estado'] == 'activo'
                and r['modo'] == 'normal')


def oyente(p):
    """Punto de escucha solo mientras esta pantalla es la cima válida."""
    pantalla = getattr(p, '_escucha_seguimiento', None)
    if (not isinstance(pantalla, Escucha) or not p.app.pila
            or p.app.pila[-1] is not pantalla or p.mundo.id != pantalla.mapa
            or not pantalla._valido_local()):
        return None
    if isinstance(pantalla.objetivo, S.Objetivo) and not S.en_escena(p):
        return None
    return B.posicion(p, pantalla.ident)


def distancia_audio(p, x, y):
    """Solo emisión de sonidos: nunca percepción, alcance, IA ni colisiones."""
    punto = oyente(p)
    return math.dist((x, y), punto[:2] if punto is not None else p.pos())


def cerrar(p):
    """También sirve antes de vaciar la pila al cambiar de partida o silenciar."""
    pantalla = getattr(p, '_escucha_seguimiento', None)
    if isinstance(pantalla, Escucha):
        pantalla.cerrar(restaurar_ambiente=False)


class Escucha:
    pausa_mundo = False

    def __init__(self, p, ident):
        self.p, self.app = p, p.app
        self.escena = getattr(p, '_combate_interior', None)
        self.ident, self.objetivo = ident, B.resolver(p, ident)
        self.mapa = p.mundo.id
        self.cerrada, self.restaurar_ambiente = False, True

    def valido(self):
        return bool(_en_sitio(self.p, self.escena, self._valido_local))

    def _valido_local(self):
        return (not self.cerrada and self.app.partida is self.p
                and self.p.mundo.id == self.mapa and self.p.j.salud > 0
                and not self.p.transicion and B.local(self.p)
                and _escuchable(_fila(self.p, self.ident))
                and B.resolver(self.p, self.ident) is self.objetivo and self.objetivo is not None
                and B.posicion(self.p, self.ident) is not None)

    def ayuda(self):
        return tr('Escuchas el micrófono sin mover a tu personaje. Intro o punto repiten posición y estado; F1 repite estas teclas; Escape vuelve. El mundo sigue funcionando y un vehículo en marcha conserva su movimiento. Un objetivo de seguimiento transmite sus pasos y posición incluso desde otra localidad o desde fuera del edificio donde estás; solo se simula su ruta real, no todo el mapa remoto. Los demás dispositivos requieren la escena activa. Con velocidad del mundo a cero no avanzan los sucesos nuevos.')

    def texto(self):
        if not self.valido():
            return tr('Sin señal: este micrófono no está activo en la escena actual.')
        return _en_sitio(self.p, self.escena, self._texto_local)

    def _texto_local(self):
        from .retransmisiones import _corre
        r = _fila(self.p, self.ident)
        x, y, z, _ = B.posicion(self.p, self.ident)
        estado = tr('Mundo parado: sin nuevos sucesos en directo.') if not _corre(self.p) else tr('En directo.')
        return tr('Micrófono de {nombre}. Posición {x}, {y}; altura {altura}, en {barrio}. {estado}').format(
            nombre=r['nombre'], x=round(x), y=round(y), altura=round(z),
            barrio=(self.p.mapas[self.objetivo.mapa] if isinstance(self.objetivo, S.Objetivo) else self.p.mundo).barrio(x, y)['nombre'], estado=estado)

    def al_entrar(self):
        if not self.valido():
            self.cerrar()
            return
        self._sincronizar_audio(forzar=True)
        self.app.decir(self.ayuda() + ' ' + self.texto(), True)

    def _sincronizar_audio(self, forzar=False):
        def aplicar():
            self.p._situar_oyente(forzar=forzar)
            if self.escena is None and forzar and self.restaurar_ambiente:
                self.p._ambiente(0.)
            return _audio(self.p)
        campos = _en_sitio(self.p, self.escena, aplicar)
        if campos is not None:
            _poner_audio(self.p, campos)

    def tecla(self, ev):
        if not self.valido():
            self.cerrar()
        elif ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self.cerrar()
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_PERIOD):
            self.app.decir(self.texto(), True)
        elif ev.key == pygame.K_F1:
            self.app.decir(self.ayuda(), True)

    def actualizar(self, dt):
        if not self.valido() or not self.app.pila or self.app.pila[-1] is not self:
            self.cerrar()
            return
        teclas, anterior = self.app.teclas, getattr(self.p, '_directo_portatil', False)
        self.app.teclas = set()
        self.p._directo_portatil = True
        try:
            if self.escena is None:
                self.p.actualizar(dt)
            else:
                self.escena.actualizar(dt)
        finally:
            self.p._directo_portatil = anterior
            self.app.teclas = teclas
        if not self.valido() or not self.app.pila or self.app.pila[-1] is not self:
            # Una escena nativa de misión, detención o muerte conserva su sitio.
            self.cerrar()
        else:
            self._sincronizar_audio()

    def cerrar(self, restaurar_ambiente=True):
        self.restaurar_ambiente = restaurar_ambiente
        if self in self.app.pila:
            self.app.cerrar(self)
        else:
            self.cerrado()

    def cerrado(self):
        if self.cerrada:
            return
        self.cerrada = True
        if getattr(self.p, '_escucha_seguimiento', None) is self:
            self.p._escucha_seguimiento = None
        if self.app.partida is self.p:
            if self.p.j.salud <= 0 or self.p.transicion:
                self.restaurar_ambiente = False
            if _en_sitio(self.p, self.escena, lambda: True):
                self._sincronizar_audio(forzar=True)
            else:
                self.p._situar_oyente(forzar=True)
        self.app.teclas.clear()  # Estado del juego; nunca se toca la entrada de Windows.


def abrir(p, ident, escena=None):
    return _en_sitio(p, escena, lambda: _abrir_local(p, ident))


def _abrir_local(p, ident):
    if (p.app.partida is not p or not _escuchable(_fila(p, ident))
            or B.posicion(p, ident) is None or p.j.salud <= 0 or p.transicion):
        p.app.decir(tr('Sin señal: este micrófono no está activo en la escena actual.'), True)
        return
    anterior = getattr(p, '_escucha_seguimiento', None)
    if isinstance(anterior, Escucha) and not anterior.cerrada:
        return
    p._escucha_seguimiento = Escucha(p, ident)
    p.app.abrir(p._escucha_seguimiento)


def _ubicacion(r):
    if r['tipo'] == 'edificio':
        return tr('Interior del edificio') if str(r.get('escena', '')).startswith('interior:') else tr('Entrada exterior del edificio')
    return tr('Dispositivo sobre el objetivo móvil')


def _refrescar(p):
    if p.app.pila:
        cima = p.app.pila[-1]
        if isinstance(cima, Menu) and getattr(cima, '_vigilancia_p', None) is p:
            cima.refrescar(False)


def _modo(r):
    if r['estado'] == 'desactivado':
        return tr('Desactivado')
    if r['modo'] == 'falso':
        return tr('Transmite informes falsos')
    if r['modo'] == 'musica':
        return tr('Transmite música')
    return tr('Transmisión normal')


def _contramedida(p, ident, modo, escena):
    return _en_sitio(p, escena, lambda: _contramedida_local(p, ident, modo))


def _contramedida_local(p, ident, modo):
    if p.app.partida is not p or not B.local(p):
        return
    if B.contramedida(p, ident, modo):
        _refrescar(p)
        r = _fila(p, ident)
        if r:
            p.app.decir(tr('{nombre}: {estado}.').format(nombre=r['nombre'], estado=_modo(r)), True)
    else:
        p.app.decir(tr('El dispositivo ya no está disponible para esa acción.'), True)


def contramedidas(p, ident, escena):
    return _en_sitio(p, escena, lambda: _contramedidas_local(p, ident, escena))


def _contramedidas_local(p, ident, escena):
    r = _fila(p, ident)
    if (p.app.partida is not p or not B.local(p) or not r
            or r['propietario'] == 'jugador' or not r['descubierto']):
        return
    def opciones():
        actual = _fila(p, ident)
        if not actual:
            return []
        ayuda = tr('Actúa sobre este dispositivo descubierto. La acción vuelve a comprobar que siga disponible; no cambia de objetivo si desaparece.')
        return [Opcion(tr('Desactivar el dispositivo'), lambda: _contramedida(p, ident, 'desactivar', escena), ayuda=ayuda),
                Opcion(tr('Enviar informes falsos'), lambda: _contramedida(p, ident, 'falso', escena), ayuda=ayuda),
                Opcion(tr('Transmitir música'), lambda: _contramedida(p, ident, 'musica', escena), ayuda=ayuda),
                Opcion(tr('Restaurar la transmisión normal'), lambda: _contramedida(p, ident, 'normal', escena),
                       ayuda=tr('Vuelve a permitir la transmisión normal de este dispositivo a su propietario.'))]
    pantalla = Menu(p.app, r['nombre'], lambda: _en_sitio(p, escena, opciones) or [])
    pantalla._vigilancia_p = p
    p.app.abrir(pantalla)


def _buscar(p, escena):
    return _en_sitio(p, escena, lambda: _buscar_local(p))


def _buscar_local(p):
    if p.app.partida is p and B.local(p):
        cuantos = B.descubrir(p)
        _refrescar(p)
        p.app.decir(tr('Dispositivos descubiertos ahora: {n}.').format(n=cuantos), True)


def menu(p):
    if p.app.partida is not p or not B.local(p):
        return
    escena = getattr(p, '_combate_interior', None)
    def opciones():
        ops = [Opcion(tr('Buscar dispositivos cercanos'), lambda: _buscar(p, escena),
                      ayuda=tr('Revisa los dispositivos realmente presentes a ocho metros, incluidos los de la habitación actual. No revela otros mapas.'))]
        for r in B.dispositivos(p):
            ident = r['id']
            if r['propietario'] == 'jugador':
                ops.append(Opcion(tr('Tu micrófono: {nombre}. {ubicacion}. {estado}').format(nombre=r['nombre'], ubicacion=_ubicacion(r), estado=_modo(r)),
                    lambda ident=ident: abrir(p, ident, escena),
                    ayuda=tr('Escucha desde su posición real si está activo y transmite normalmente en la escena actual. Los informes falsos o la música no se presentan como sonidos reales de su entorno.')))
            elif r['descubierto']:
                ops.append(Opcion(tr('Dispositivo ajeno: {nombre}. {ubicacion}. {estado}').format(nombre=r['nombre'], ubicacion=_ubicacion(r), estado=_modo(r)),
                    lambda ident=ident: contramedidas(p, ident, escena),
                    ayuda=tr('Gestiona este dispositivo descubierto: desactivarlo, enviar informes falsos, transmitir música o restaurar la transmisión normal. No te da acceso a escuchar a su propietario.')))
        return ops
    pantalla = Menu(p.app, tr('Micrófonos y localizadores'), lambda: _en_sitio(p, escena, opciones) or [])
    pantalla._vigilancia_p = p
    p.app.abrir(pantalla)


def opciones_movil(p):
    if not B.local(p):
        return []
    return [Opcion(tr('Micrófonos y localizadores'), lambda: menu(p),
                   ayuda=tr('Escucha tus micrófonos activos y consulta su posición sin desplazarte. También puedes buscar dispositivos cercanos y actuar sobre los ajenos que hayas descubierto. Solo se escucha la escena que se está simulando.'))]
