"""La Asamblea Aurora emite desde la partida local, sin inventar noticias ni tocar la radio musical."""
import math

import pygame

from . import espiritu_estado, nave_alienigena, posesion_estado, retransmisiones, traje_sigilo_estado
from .i18n import tr
from .menus import Opcion


def _datos(d):
    return d if isinstance(d, dict) else {}


def _cantidad(n):
    return max(0, int(n)) if type(n) in (int, float) and math.isfinite(n) else 0


def _total(filas):
    return len({i for i in filas if isinstance(i, str) and i}) if isinstance(filas, (dict, list, tuple)) else 0


def _sector(a):
    sector = a.get("sector")
    if not isinstance(sector, str):
        return ""
    return {"salud": tr("La última jornada se dedicó a la salud."),
            "taller": tr("La última jornada se dedicó al taller."),
            "archivo": tr("La última jornada se dedicó al archivo.")}.get(sector, "")


def _visible(p, actor):
    return (not actor.muerto and getattr(actor, "mapa", p.mundo.id) == p.mundo.id
            and not traje_sigilo_estado.activo(p, actor))


def _flota(p):
    for v in p.vehiculos:
        if v.modelo.get("id") not in nave_alienigena.FLOTA or not _visible(p, v):
            continue
        piloto = p.j if v is p.j.veh else getattr(v, "conductor", None)
        if piloto is None or not traje_sigilo_estado.activo(p, piloto):
            yield v


def programa(p, television, indice):
    """Cada lectura toma una instantánea nueva. Ni siquiera abre una ficha de alianza."""
    a = _datos(_datos(p.j.comunidad.nucleo).get("alianza_alienigena"))
    asamblea = _datos(a.get("asamblea"))
    if indice == 0:
        if television:
            naves = list(_flota(p))
            return tr("Desde el cielo de {lugar}, a las {hora}. Naves de la Asamblea en la zona, {total}. En vuelo, {vuelo}.").format(
                lugar=p.mundo.nombre, hora=p.hora_txt(), total=len(naves),
                vuelo=sum(getattr(v, "alt", 0) > 0 for v in naves))
        guardias = sum(1 for q in p.personas if q.tag == "guardia_alienigena" and q.activo and q.salud > 0
                       and _visible(p, q) and not q.necesidades_lugar and getattr(q, "_visita_local", None) != "dentro")
        return tr("Boletín de {lugar}. Día {dia}, {hora}. Efectivos de la guardia de la Aurora en la calle, {n}.").format(
            lugar=p.mundo.nombre, dia=p.dia, hora=p.hora_txt(), n=guardias)
    if indice == 1:
        if television:
            return tr("En la sala de la Asamblea de la Aurora. Confianza en ti, {confianza}. Tripulantes en tu núcleo leal, {miembros}. De escolta, {escoltas}.").format(
                confianza=_cantidad(a.get("confianza")), miembros=_total(a.get("miembros")), escoltas=_total(a.get("escoltas")))
        return tr("Frecuencia de rescate. Rescates, {rescates}. Entregas al laboratorio, {entregas}. Confianza en ti, {confianza}.").format(
            rescates=_total(a.get("rescatados")), entregas=_total(a.get("entregados")), confianza=_cantidad(a.get("confianza")))
    jornadas = _cantidad(asamblea.get("jornadas"))
    if television:
        texto = tr("Crónica de la tripulación. Rescates registrados, {rescates}. Jornadas de apoyo, {n}.").format(
            rescates=_total(a.get("rescatados")), n=jornadas)
    else:
        texto = tr("Voces de la Asamblea de la Aurora. Jornadas que has dedicado a la comunidad, {n}.").format(n=jornadas)
    parte = p.sis.socorro.ultimo()
    return " ".join(filter(None, (texto, _sector(asamblea) if jornadas else "", parte)))


def _disponible(p, aparato, casa):
    if not espiritu_estado.local(p) or p.transicion or p.j.salud <= 0 or not p.cfg.v.get("emisoras_locales", True):
        return False
    if aparato == "salon":
        return casa is not None and p.mundo.lugares.get(casa.id) is casa and getattr(p, "_local", None) is casa
    return p.sis.emisoras_locales.disponible(aparato)


def _contexto(p):
    return p.sis.emisoras_locales._contexto(), posesion_estado.actor(p)


def _nombre(television):
    return tr("Televisión Aurora") if television else tr("Radio Aurora")


def _ayuda():
    return tr("Emisión de la Asamblea de la Aurora. Las flechas izquierda y derecha cambian de programa. Intro o punto actualizan el informe. El mundo sigue su curso. Escape o retroceso apagan el receptor.")


def opciones(p, aparato="movil", casa=None):
    if not _disponible(p, aparato, casa):
        return []
    contexto = _contexto(p)

    def opcion(television):
        def abrir():
            if (p.app.pila and op in getattr(p.app.pila[-1], "opciones", ()) and _disponible(p, aparato, casa)
                    and _contexto(p) == contexto):
                p.app.abrir(Receptor(p, aparato, casa, contexto, television))
        op = Opcion(_nombre(television), abrir, callado=True, ayuda=_ayuda())
        return op

    if aparato in ("radio", "televisor"):
        return [opcion(aparato == "televisor")]
    return [opcion(False), opcion(True)]


class Receptor:
    pausa_mundo = False

    def __init__(self, p, aparato, casa, contexto, television):
        self.p, self.app = p, p.app
        self.aparato, self.casa, self.contexto = aparato, casa, contexto
        self.television = television
        self.cerrada, self.indice, self.espera, self.ultimo = False, 0, 0., ""

    def valido(self):
        return (not self.cerrada and _disponible(self.p, self.aparato, self.casa)
                and _contexto(self.p) == self.contexto)

    def al_entrar(self):
        if not self.valido():
            self.cerrar()
            return
        self.app.son("tele_encender" if self.television else "radio_cambio", vol=.6)
        self.leer()

    def leer(self, manual=True):
        texto = programa(self.p, self.television, self.indice)
        if manual or texto != self.ultimo:
            self.app.decir(_nombre(self.television) + ". " + texto, manual)
        self.ultimo, self.espera = texto, 15.

    def cerrar(self):
        if not self.cerrada:
            self.app.cerrar(self)

    def cerrado(self):
        self.cerrada = True
        self.app.teclas.clear()

    def tecla(self, ev):
        if not self.valido() or ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self.cerrar()
        elif ev.key == pygame.K_F1:
            self.app.decir(_ayuda(), True)
        elif ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.indice = (self.indice + (1 if ev.key == pygame.K_RIGHT else -1)) % 3
            self.leer()
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_PERIOD):
            self.leer()

    def actualizar(self, dt):
        if not self.valido():
            self.cerrar()
            return
        retransmisiones.avanzar_mundo(self.p, dt)
        if not self.valido() or not self.app.pila or self.app.pila[-1] is not self:
            self.cerrar()
            return
        if retransmisiones._corre(self.p):
            self.espera -= dt
            if self.espera <= 0:
                self.leer(manual=False)
