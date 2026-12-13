"""Reloj y propiedad de las pantallas de una jornada manual."""
import math
from contextvars import ContextVar

import pygame

from . import ciclo_vida, epocas, posesion_estado, trucos_tiempo
from .compra import MenuCesta
from .menus import Menu

_LIQUIDANDO = ContextVar("turno_liquidando", default=None)


def cuerpo(p):
    return (getattr(p.j, "ciclo_vida", {}) or {}).get("jugador", {}).get("id")


class Contexto:
    def __init__(self, p):
        self.p, self.j, self.mundo = p, p.j, p.mundo
        self.cuerpo, self.epoca = ciclo_vida.cuerpo(p)["id"], epocas.actual(p)
        self.controlador = posesion_estado.firma(p)

    def vigente(self):
        p = self.p
        vida = getattr(p.j, "ciclo_vida", {}) or {}
        return (p.app.partida is p and p.j is self.j and p.mundo is self.mundo
                and cuerpo(p) == self.cuerpo and epocas.actual(p) == self.epoca
                and posesion_estado.firma(p) == self.controlador
                and p.j.salud > 0 and not vida.get("muerte_pendiente")
                and not vida.get("jugador", {}).get("muerto"))


def abrir_reloj(raiz):
    if not raiz.vigente():
        return None
    menu = trucos_tiempo.abrir(raiz.p)
    if menu is not None:
        menu._turno_manual = raiz
        vigente = menu.vigente
        menu.vigente = lambda: raiz.vigente() and vigente()
    return menu


def actualizar_turno(app, dt):
    """Un solo reloj, solo bajo pantallas de trabajo; nunca ejecuta mandos de calle."""
    if not app.pila:
        return
    cima = app.pila[-1]
    raiz = getattr(cima, "_turno_manual", None)
    if raiz is None or not raiz.vigente():
        return
    try:
        dt = float(dt)
    except (TypeError, ValueError, OverflowError):
        return
    if not math.isfinite(dt) or dt <= 0:
        return
    p, t = raiz.p, raiz.turno
    mundo = p._paso_lento(dt)
    if not math.isfinite(mundo) or mundo <= 0:
        return
    if not p.en_servidor:
        antes = p.reloj
        p._tiempo(mundo)
        if not raiz.vigente():
            return
        t.minutos_servidos += (p.reloj - antes) % 1440
    cliente = t.cliente
    frase = t.esperar(mundo)
    if frase:
        app.decir(frase)
    if cliente is not t.cliente:
        if isinstance(cima, MenuTrabajo):
            cima.refrescar(False)
        if cima is raiz and t.cliente is None and t.quedan():
            raiz._siguiente()


def pasar_horas(turno, horas):
    """Los minutos elegidos siguen perteneciendo a esta jornada al liquidarla."""
    token = _LIQUIDANDO.set(turno)
    try:
        turno.p.pasar_horas(horas)
    finally:
        _LIQUIDANDO.reset(token)


def atendiendo(p, lugar):
    turno = _LIQUIDANDO.get()
    if turno is not None and turno.p is p and turno.l is lugar and turno.contexto.vigente():
        return True
    return any(getattr(pantalla, "_turno_manual", None) is pantalla
               and pantalla.turno.l is lugar and pantalla.vigente() for pantalla in p.app.pila)


class MenuTrabajo(Menu):
    """Cada acción pertenece a una pantalla abierta, un pedido y su generación."""
    def __init__(self, raiz, *args, **kwargs):
        self._turno_manual = raiz
        self.generacion = 0
        super().__init__(raiz.app, *args, **kwargs)

    def refrescar(self, hablar=True):
        self.generacion += 1
        super().refrescar(hablar)

    def _proteger(self, opcion):
        for nombre in ("accion", "ajuste", "varios"):
            funcion = getattr(opcion, nombre, None)
            if getattr(funcion, "_turno_menu", None) is self:
                setattr(opcion, nombre, funcion._turno_original)
        super()._proteger(opcion)
        for nombre in ("accion", "ajuste", "varios"):
            funcion = getattr(opcion, nombre, None)
            if funcion is not None:
                setattr(opcion, nombre, self._accion(funcion))

    def _accion(self, funcion):
        raiz = self._turno_manual
        cliente, generacion = raiz.turno.cliente, self.generacion
        usado = False

        def actuar(*args, **kwargs):
            nonlocal usado
            if (usado or not raiz.vigente() or not self.app.pila or self.app.pila[-1] is not self
                    or self.generacion != generacion or raiz.turno.cliente is not cliente):
                return None
            usado = True
            resultado = funcion(*args, **kwargs)
            if raiz.vigente() and self.app.pila and self.app.pila[-1] is self:
                self.refrescar(False)
            return resultado

        actuar._turno_menu = self
        actuar._turno_original = funcion
        return actuar

    def tecla(self, ev):
        if not self._turno_manual.vigente():
            return
        if ev.key == pygame.K_BACKSPACE:
            abrir_reloj(self._turno_manual)
        else:
            super().tecla(ev)


class CestaTrabajo(MenuTrabajo, MenuCesta):
    pass
