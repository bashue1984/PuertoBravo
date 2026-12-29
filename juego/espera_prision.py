"""Esperas de Monteferro. El reloj avanza solo con esta pantalla en primer plano."""
import pygame

from . import bano, bano_reaccion, identidad_prision, justicia, servicios_calle
from .i18n import tr
from .menus import Menu, Opcion


def disponible(p):
    return identidad_prision.actividad(p) is not None and servicios_calle._disponible(p)


def hora_hoy(p):
    """Minuto del juicio o la salida de hoy. Una visita no tiene plazo de condena."""
    preso = p.jus_preso()
    if not preso:
        return None
    causa = p.jus_causa()
    if preso.get("preventiva") and causa and p.dia == causa["juicio"]:
        return justicia.AJ.entero("juicio_hora") * 60
    if not preso.get("preventiva") and p.jus_salida_dia(preso) == p.dia:
        return justicia.AJ.entero("salida_hora") * 60
    return None


def tramo(p, minutos):
    """Acota el paso despierto a cinco puntos de urgencia, sin saltar la cita."""
    hora = hora_hoy(p)
    plazo = min(minutos, hora - p.reloj) if hora is not None else minutos
    paso = min(plazo, max(1., bano.AJ("horas") * 3 / p.ritmo_cuerpo()))
    if paso > 0:
        p.pasar_horas(paso / 60.)
    return paso


def atajo(p, pantalla, ev):
    if (ev.key == pygame.K_i and not getattr(ev, "mod", 0) & pygame.KMOD_SHIFT
            and p.app.pila and p.app.pila[-1] is pantalla and p.app.partida is p
            and identidad_prision.actividad(p) is not None and servicios_calle.menu_disponible(p)):
        servicios_calle._abrir(p, None)
        return True
    return False


class Espera(Menu):
    """Un tramo por fotograma. No se bombea la entrada dentro de pasar_horas."""

    def __init__(self, p, paso, al_terminar=None, *, al_cerrar=None, con_comidas=False):
        self.p, self.jugador = p, p.j
        self.ingreso = identidad_prision.actividad(p)
        self.paso, self.al_terminar = paso, al_terminar
        self.con_comidas = con_comidas
        self.pausa = self.sin_pausas = self.rutina = False
        super().__init__(p.app, self._aviso, self._opciones, al_cerrar=al_cerrar)

    def _aviso(self):
        if self.pausa and self._necesita():
            return tr("Espera en pausa. Pulsa I para ir al baño. Al volver, la espera continúa.")
        return tr("Esperando en prisión. I abre los baños. Escape interrumpe la espera.")

    def _opciones(self):
        ops = servicios_calle.opciones(self.p)
        ops.append(Opcion(tr("Usar el baño cuando haga falta durante esta espera"), lambda: self._seguir(True),
                          ayuda=tr("Solo durante esta espera. No cambia tus opciones de baño.")))
        ops.append(Opcion(tr("Seguir esperando sin más pausas"), lambda: self._seguir(False),
                          ayuda=tr("I sigue abriendo los baños. Si no vas a tiempo, puedes sufrir un accidente.")))
        return ops

    def _seguir(self, rutina):
        self.sin_pausas, self.rutina, self.pausa = True, rutina, False

    def _vigente(self):
        p = self.p
        return (self.app.partida is p and p.j is self.jugador and p.j.salud > 0 and not p.transicion
                and self.ingreso is not None and identidad_prision.actividad(p) is self.ingreso)

    def _necesita(self):
        p = self.p
        if not disponible(p) or p.j.bano.ganas < 1:
            return False
        # Al comer y beber en la rutina se sacia toda la sed, incluso antes de dormir.
        bebida = min(100., p.j.sed) * bano.AJ("beber_suma") / 100. if self.con_comidas else 0.
        return p.j.bano.ganas >= bano.AJ("urge") or p.j.bano.ganas + bebida >= 100

    def tecla(self, ev):
        if self.app.pila and self.app.pila[-1] is self and self._vigente() and not atajo(self.p, self, ev):
            super().tecla(ev)

    def actualizar(self, dt):
        if not self.app.pila or self.app.pila[-1] is not self:
            return
        p = self.p
        if not self._vigente() or p.jus_revisar():
            self.app.cerrar(self)
            return
        if self._necesita():
            if self.rutina:
                p.sis.bano.ir(automatico=True)  # Dentro del tramo, sin sumar minutos dos veces.
            elif not self.sin_pausas and bano_reaccion.modo(p) == "normal":
                if not self.pausa:
                    self.pausa = True
                    self.i = 0
                    self.al_entrar()
                return
        self.pausa = False
        if not self.paso() and self.app.pila and self.app.pila[-1] is self:
            self.app.cerrar(self)
            if self._vigente() and not p.jus_revisar() and self.al_terminar:
                self.al_terminar()


def hasta_apertura(p, que, minuto, dias, accion):
    """El tiempo de la visita al baño se descuenta de la espera, incluso a medianoche."""
    restante = dias * 1440 + minuto - p.reloj
    ultimo = p.reloj

    def avanzar():
        nonlocal restante, ultimo
        restante -= (p.reloj - ultimo) % 1440
        if restante <= 1e-6:
            return False
        restante -= tramo(p, restante)
        ultimo = p.reloj
        return restante > 1e-6

    def al_abrir():
        if p.jus_abierto(que) is None:
            accion(p)

    p.son("pasan_horas", cat="interfaz")
    p.app.abrir(Espera(p, avanzar, al_abrir))
