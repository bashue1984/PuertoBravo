"""Llamadas entre conocidos y juego por turnos con la persona presente."""
from contextlib import nullcontext
from random import random

import pygame

from . import charla, citas_entorno, ciclo_vida, contactos_vivos, familia_cuidados, nucleo_estado, trato_privado
from . import entrenamiento_nucleo, mensajes_pareja
from .i18n import tr
from .menus import Menu, Opcion


def numero(p, q):
    f = getattr(q, "ficha", None) or {}
    pid = getattr(q, "_vida_social_id", None) or f.get("contacto_id")
    if pid and pid in p.j.relaciones and contactos_vivos.social(p, pid):
        return p.j.relaciones[pid]
    contacto = contactos_vivos.de_persona(p, q)
    if contacto is not None:
        return contacto
    miembro = nucleo_estado.ficha(p, q) or contactos_vivos.miembro_nucleo(p, pid)
    return miembro if contactos_vivos.disponible_nucleo(p, miembro) else None


def pariente(p, q):
    """Solo el parentesco. La protección de menores y de otras personas no da permiso para jugar."""
    datos = (getattr(q, "conocido", None) or {}).get("datos") or {}
    f = getattr(q, "ficha", None) or {}
    miembro = nucleo_estado.ficha(p, q) or {}
    contacto = contactos_vivos.de_persona(p, q) or {}
    pid = getattr(q, "_vida_social_id", None) or f.get("contacto_id") or contacto.get("social_id")
    registros = (datos, f, miembro, contacto, p.j.relaciones.get(pid) or {}, miembro.get("perfil_boda") or {})
    ident = getattr(q, "_familia_id", None) or miembro.get("familia")
    return bool((ident and not str(ident).startswith("cuidador:"))
                or any(r.get("familia_id") or r.get("parentesco") for r in registros))


def _familia(p, q):
    return familia_cuidados.protegido(p, q) or q in getattr(p, "_familia_actores", {}) or pariente(p, q)


def _cita(p, q):
    if _familia(p, q):
        return False
    f = q.ficha
    modo = p.cfg["cosquillas_amor"]
    genero = p.cfg["mi_genero"]
    if genero == "x":
        genero = p.j.genero
    return (modo != "amistad" and (modo == "atraccion" or genero != f.get("genero"))
            and citas_entorno.permite(p) and trato_privado._mutuo(p, q))


def _telefono(p):
    if p.sis.movil.sin_bateria():
        return p.sis.movil.sin_bateria_txt()
    if not p.sis.movil.cobertura():
        return tr("Aquí no hay cobertura.")
    return ""


def llamar(p, q, contacto, vigente):
    if not vigente() or contacto is None or numero(p, q) is not contacto:
        return p.decir(tr("Esa persona ya no está disponible para hablar."), True)
    from . import listin_papel
    motivo = listin_papel.impedimento(p, contacto, "movil") or _telefono(p)
    if motivo:
        return p.decir(motivo, True)
    p.app.abrir(Broma(p, q, contacto))


def palmada(p, q):
    s = p.sis.cosquillas
    if not s.para_broma(q, palmada=True, solo_propuesta=True):
        if (q in p.personas and q.dist(*p.pos()) <= 2 and not _familia(p, q)
                and p.modo_adulto() and p.cfg["cosquillas"]):
            return p.decir(tr("{n} prefiere no jugar. Respetas su decisión.").format(n=q.nombre), True)
        return p.decir(tr("Para jugar, ambos debéis ser adultos de confianza, estar a pie y a menos de dos metros. Activa las bromas y el modo adulto."), True)
    if p._t_audio < p.sis.cosquillas.hasta:
        return p.decir(tr("Dale un respiro antes de otra broma."), True)
    if not pariente(p, q) or not getattr(q, "ficha", None):
        charla.ficha(q)
    if not s.para_broma(q, palmada=True):
        s._pausa()
        if s.para_broma(q, palmada=True, solo_propuesta=True) and random() < .5:
            return p.decir(tr("{n} propone jugar sin tocarse. Fingís pasaros el turno y os reís.").format(n=q.nombre), True)
        return p.decir(tr("{n} prefiere no jugar. Respetas su decisión.").format(n=q.nombre), True)
    p.app.abrir(Broma(p, q))


class Broma(Menu):
    """La llamada se puede cancelar. Cada turno exige otra aceptación explícita."""

    def __init__(self, p, q, contacto=None):
        self.p, self.q, self.contacto = p, q, contacto
        self.familiar = pariente(p, q)
        self.jugador, self.cuerpo = p.j, ciclo_vida.cuerpo(p)
        self.identidad, self.ficha = ciclo_vida.cuerpo(p, q), q.ficha
        self.escena = getattr(p, "_combate_interior", None)
        self.mundo = self.escena.mundo if self.escena else p.mundo
        self.fase = "tono" if contacto is not None else "dar"
        self.espera = .9
        self.turno = 0
        if contacto is not None:
            p.son("movil", cat="interfaz", vol=.6)
            titulo = tr("Llamando a {n}").format(n=q.nombre)
        elif self.familiar:
            titulo = tr("{n} acepta jugar en familia. ¿Jugamos a pillarnos por turnos?").format(n=q.nombre)
        else:
            titulo = tr("{n} acepta jugar. ¿Quieres darle una palmada de broma en el trasero?").format(n=q.nombre)
        super().__init__(p.app, titulo, self.filas)

    def vigente(self):
        p, q, escena = self.p, self.q, self.escena
        return (p.app.pila and p.app.pila[-1] is self and p.app.partida is p and p.j is self.jugador
                and not p.transicion and p.j.salud > 0 and ciclo_vida.cuerpo(p) is self.cuerpo
                and getattr(p, "_combate_interior", None) is escena
                and (p.mundo is self.mundo if not escena else escena in p.app.pila and not escena.terminada
                     and escena.control_valido() and escena.mundo is self.mundo and q in escena.posiciones)
                and not q.muerto and not q.hostil and q.estado not in ("huye", "ataca")
                and q.ficha is self.ficha and q.ciclo_vida is self.identidad
                and (self.contacto is None or numero(p, q) is self.contacto))

    def terminar(self, motivo=""):
        self.app.cerrar(self)
        if motivo:
            self.p.decir(motivo, True)

    def actualizar(self, dt):
        super().actualizar(dt)
        if self.fase not in ("tono", "hola", "risa"):
            return
        self.espera -= dt
        if self.espera > 0 or not getattr(self.app, "con_foco", True):
            return
        p, q = self.p, self.q
        if not self.vigente() or _telefono(p):
            return self.terminar(tr("Llamada interrumpida."))
        if self.fase == "tono":
            respuesta = mensajes_pareja.responder(p, mensajes_pareja.identidad(p, q))
            if respuesta:
                return self.terminar(respuesta)
            self.fase, self.espera = "hola", 1.8
            return p.decir(tr("{n} contesta. «¡Hola!»").format(n=q.nombre), True)
        if self.fase == "hola":
            self.fase, self.espera = "risa", 1.2
            p.son("risa", vol=.65)
            return p.decir(tr("Te echas a reír."), True)
        texto = tr("{n} cuelga.").format(n=q.nombre)
        with self.escena.contexto() if self.escena else nullcontext():
            if not p.sis.cosquillas.para_broma(q) or p._t_audio < p.sis.cosquillas.hasta:
                return self.terminar(texto)
            self.fase = "oferta"
            self._titulo = texto + " " + tr("¿Te apetece jugar?")
            self.al_entrar()

    def filas(self):
        if self.fase in ("tono", "hola", "risa"):
            return [Opcion(tr("Colgar"), self.terminar)]
        turno = self.turno
        opciones = []

        def agregar(texto, accion, ayuda):
            opciones.append(Opcion(texto, lambda: self.aceptar(accion, turno), ayuda=ayuda))

        if self.fase == "oferta":
            agregar(tr("Aceptar cosquillas"), "cosquillas", tr("Aceptas que te haga cosquillas una vez."))
        if self.fase == "dar":
            agregar(tr("Dar una palmada de broma"), "dar", tr("Una sola palmada en el trasero, con permiso."))
        elif self.p.modo_adulto():
            agregar(tr("Aceptar una palmada de broma"), "recibir", tr("Aceptas una sola palmada en el trasero."))
        if self.familiar and self.fase in ("dar", "recibir"):
            if entrenamiento_nucleo.puede_iniciar(self.p, self.q):
                agregar(tr("Empezar un combate amistoso"), "entrenar",
                        tr("Entrenáis en familia. Solo bajan los puntos de entrenamiento, nunca la salud."))
        elif self.fase in ("dar", "recibir") and self.turno and _cita(self.p, self.q):
            agregar(tr("Proponer pasar un rato juntos aquí"), "cita",
                    tr("Es una invitación aparte. Puede decir que no y cualquiera puede parar."))
        return opciones + [Opcion(tr("Dejarlo"), self.terminar)]

    def tecla(self, ev):
        if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) and not getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False)):
            return
        if ev.key == pygame.K_QUOTE and not ev.mod & (pygame.KMOD_CTRL | pygame.KMOD_ALT | pygame.KMOD_SHIFT):
            if self.fase in ("dar", "recibir") and getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False)):
                self.aceptar(self.fase, self.turno)
            return
        super().tecla(ev)

    def aceptar(self, accion, turno):
        if turno != self.turno or not self.vigente():
            return
        p, q = self.p, self.q
        with self.escena.contexto() if self.escena else nullcontext():
            if not p.sis.cosquillas.para_broma(q, palmada=accion != "cosquillas"):
                return self.terminar(tr("La invitación ya no está disponible."))
            if self.familiar != pariente(p, q):
                return self.terminar(tr("La invitación ya no está disponible."))
            if accion == "entrenar":
                self.terminar()
                if not self.familiar or not entrenamiento_nucleo.iniciar(p, q):
                    return p.decir(tr("La invitación ya no está disponible."), True)
                p.sis.cosquillas.propuesta = None
                p.sis.cosquillas._pausa()
                return
            if accion == "cita":
                if self.familiar or not _cita(p, q):
                    return self.terminar(tr("La invitación ya no está disponible."))
                self.terminar()
                return p.proponer_aventura(q, aqui=True)
            p.sis.cosquillas.propuesta = None
            p.sis.cosquillas._pausa()
            self.turno += 1
            if accion == "cosquillas":
                p.son("risa", vol=.65)
                return self.terminar(tr("{n} te hace cosquillas y os reís juntos.").format(n=q.nombre))
            if accion == "dar":
                self.fase = "recibir"
                p.son("risa", xy=(q.x, q.y), tono=q.tono, vol=.65)
                texto = tr("Le das una palmada de broma a {n}. Se ríe y pregunta si puede devolvértela.")
            else:
                self.fase = "dar"
                p.son("risa", vol=.65)
                texto = tr("{n} te da una palmada de broma. Te ríes. «¡Te toca!»")
            self._titulo = texto.format(n=q.nombre)
            self.i = 0
            self.al_entrar()
