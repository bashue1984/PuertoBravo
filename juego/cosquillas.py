"""Bromas de confianza, a pie y solo entre adultos de la misma escena."""
import pygame

from . import ciclo_vida, espiritu_estado, estado_infancia, movilidad_personal, necesidades_npc, nucleo_estado
from . import pacifismo, posesion_estado, reacciones_derrota, risa_personaje, seleccion_robo
from . import bromas_contactos, estres_personas, identidad_prision, reaccion_cosquillas, traje_sigilo_estado
from .i18n import tr
from .subsistemas import Subsistema, registrar


def _disponible(p, en_menu=False):
    return (nucleo_estado.local(p) and (en_menu or risa_personaje._actor(p)) and not p.j.veh
            and not p.caida and not movilidad_personal.altura(p) and not estado_infancia.activa(p) and not posesion_estado.activa(p)
            and not espiritu_estado.en_espiritu(p) and not traje_sigilo_estado.activo(p)
            and ciclo_vida.adulto(p))


def _persona(p, q):
    if (not necesidades_npc.humano(q) or not q.activo or q.dist(*p.pos()) > 2
            or getattr(q, "mapa", p.mundo.id) != p.mundo.id or necesidades_npc.oculto(p, q)
            or any(q in getattr(v, "pasajeros", ()) for v in p.vehiculos)
            or reacciones_derrota.incapacitado(q) or traje_sigilo_estado.activo(p, q)
            or any(getattr(q, k, None) for k in ("veh", "dormido", "rehen", "inconsciente",
                                                "ko", "reducido", "deportivo", "menor"))):
        return False
    # El alta de un nuevo transeúnte en el ciclo de vida presupone mayoría de edad.
    ficha = getattr(q, "ficha", None) or {}
    for edad in (getattr(q, "edad", 18), ficha.get("edad", 18)):
        if not isinstance(edad, (int, float)) or not edad >= 18:
            return False
    return ciclo_vida.adulto(p, q)


def _confianza(p, q, rechazo=0):
    if q.hostil or q.estado in ("ataca", "huye") or reacciones_derrota.enemigo(p, q):
        return rechazo
    ficha = getattr(q, "ficha", None) or {}
    conocido = getattr(q, "conocido", None) or {}
    if (ficha.get("ofendido") or getattr(q, "atracado", False) or conocido.get("agredido") is not None
            or getattr(q, "agredido", False)):
        return rechazo
    datos = conocido.get("datos", {})
    contacto = reaccion_cosquillas._contacto(p, q, None) or {}
    interno = getattr(q, "prision_id", None)
    pid = (getattr(q, "_vida_social_id", None) or ficha.get("contacto_id")
           or (datos.get("id") if conocido.get("tipo") == "social" else datos.get("social_id"))
           or contacto.get("social_id") or (identidad_prision.clave(interno) if interno else None))
    familia = (getattr(p, "_familia_actores", {}).get(q)
               or p.j.ciclo_vida.get("familia", {}).get(getattr(q, "_familia_id", None), {}))
    fuentes = (ficha, datos, contacto, q.ciclo_vida, familia, p.j.relaciones.get(pid, {}))
    if ((pid and (p.sis.agresion_social.le_teme(pid) or pid in p.j.agresion_social.muertos))
            or any(f.get("agredido") or f.get("ofendido") or f.get("miedo") for f in fuentes)):
        return rechazo
    if nucleo_estado.miembro(p, q):
        return 100
    valores = [v for f in fuentes for k in ("confianza", "amistad", "afecto", "afinidad")
               if isinstance(v := f.get(k), (int, float))]
    return max([p.jus_confianza(interno) if interno else 0] + valores)


def _eleccion(p):
    escena = getattr(p, "_combate_interior", None)
    if escena:
        elegido, q = escena.objetivo_radar()
        if elegido:
            return elegido, q
    return seleccion_robo.estado(p)


def _cerca(p):
    x, y = p.pos()
    return sorted((q for q in p.personas if _persona(p, q)), key=lambda q: q.dist(x, y))


@registrar
class Cosquillas(Subsistema):
    nombre = "cosquillas"

    def __init__(self, p):
        super().__init__(p)
        self.propuesta = None
        self.devolver = False
        self.espera = 90
        self.hasta = 0

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self.tiempo)

    def _permitir(self, en_menu=False):
        p = self.p
        return (p.cfg["cosquillas"] and getattr(p.app, "con_foco", True)
                and not p.mision and _disponible(p, en_menu)
                and not any(q.hostil and not q.muerto and q.dist(*p.pos()) < 10 for q in p.personas))

    def _sin_persecucion(self, q):
        return not self.p.j.estrellas or nucleo_estado.interlocutor(self.p, q)

    def tiempo(self, minutos=0, dt=0.):
        if dt <= 0:
            return
        p = self.p
        if self.propuesta and (p._t_audio > self.hasta_oferta or not p.cfg["cosquillas"]):
            self.propuesta = None
        self.espera -= dt
        if self.espera > 0 or self.propuesta:
            return
        self.espera = 15
        if not self._permitir():
            return
        elegido, q = _eleccion(p)
        if not elegido:
            q = next((a for a in _cerca(p) if self._sin_persecucion(a) and _confianza(p, a) >= 60), None)
        elif q not in p.personas or not self._sin_persecucion(q) or not _persona(p, q) or _confianza(p, q) < 60:
            return
        if q is not None:
            self.espera = 90
            self.devolver = False
            self.hasta_oferta = p._t_audio + 12
            self.propuesta = (p.mundo, p.j, ciclo_vida.cuerpo(p), q, q.ciclo_vida)
            p.decir(tr("{n} te pregunta si te puede hacer cosquillas. Pulsa punto y coma en doce segundos para aceptar.").format(n=q.nombre),
                    prioridad="secundario")

    def para_broma(self, q, palmada=False, solo_propuesta=False):
        p = self.p
        if (q not in p.personas or not self._permitir(en_menu=True) or not self._sin_persecucion(q) or not _persona(p, q)
                or (bromas_contactos._familia(p, q) and not (palmada and bromas_contactos.pariente(p, q)))
                or (palmada and (getattr(q, "ficha", None) or {}).get("acepta_palmada", True) is not True)
                or p.transicion or p.j.salud <= 0 or reacciones_derrota.incapacitado(p.j)
                or p.nivel_deterioro() >= 3 or _confianza(p, q, rechazo=-1) < (0 if solo_propuesta else 30)
                or (getattr(q, "ficha", None) or {}).get("calabazas")
                or (palmada and not p.modo_adulto())):
            return False
        return not any(getattr(q, k, False) for k in ("provocado", "desaparecido", "t_gas"))

    def tecla(self, ev):
        if (ev.key not in (pygame.K_SEMICOLON, ord("ñ"), pygame.K_QUOTE)
                or ev.mod & (pygame.KMOD_SHIFT | pygame.KMOD_CTRL | pygame.KMOD_ALT)):
            return False
        if getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False)):
            if ev.key == pygame.K_QUOTE:
                p = self.p
                elegido, q = _eleccion(p)
                if not elegido:
                    q = next(iter(_cerca(p)), None)
                if q in p.personas and _disponible(p) and _persona(p, q) and not bromas_contactos._familia(p, q):
                    if q.hostil or q.estado == "ataca" or reacciones_derrota.enemigo(p, q):
                        if nucleo_estado.interlocutor(p, q) or nucleo_estado.miembro(p, q):
                            p.decir(tr("{n} prefiere no jugar. Respetas su decisión.").format(n=q.nombre), True)
                        elif p._t_audio >= self.hasta:
                            self._pausa()
                            p.decir(tr("Le gritas a {n}: «¡A que no me pillas!»").format(n=q.nombre), True)
                        return True
                bromas_contactos.palmada(p, q)
            else:
                self.usar()
        return True

    def usar(self):
        p = self.p
        propuesta, self.propuesta = self.propuesta, None
        if not _disponible(p):
            return p.decir(tr("Las cosquillas solo están disponibles a pie y en persona."), True)
        if p._t_audio < self.hasta and not propuesta:
            return p.decir(tr("Dale un respiro antes de otra broma."), True)
        elegido, q = _eleccion(p)
        if propuesta:
            mapa, j, cuerpo, invitante, identidad = propuesta
            if (p._t_audio > self.hasta_oferta or not self._permitir() or not self._sin_persecucion(invitante)
                    or p.mundo is not mapa or p.j is not j or ciclo_vida.cuerpo(p) is not cuerpo
                    or (elegido and q is not invitante) or invitante not in p.personas
                    or not _persona(p, invitante) or invitante.ciclo_vida is not identidad
                    or _confianza(p, invitante) < 60):
                return p.decir(tr("La invitación a las cosquillas ya no está disponible."), True)
            if not self.devolver:
                self._pausa()
                reaccion_cosquillas.responder(p, invitante)
                if getattr(invitante, "_turno_cosquillas", None) is p.j:
                    del invitante._turno_cosquillas
                    self.propuesta, self.devolver = propuesta, True
                    self.hasta_oferta = p._t_audio + 12
                return
            q = invitante
        elif not elegido:
            q = next(iter(_cerca(p)), None)
        if q not in p.personas or not _persona(p, q):
            return p.decir(tr("Para las cosquillas, acércate a un adulto disponible a menos de dos metros."), True)
        self._pausa()
        if (q.hostil and reacciones_derrota.enemigo(p, q) and not q.tag
                and not nucleo_estado.miembro(p, q) and not pacifismo.activo(p)):
            p.son("grito", xy=(q.x, q.y), tono=q.tono, vol=.5)
            return p.decir(tr("¡Ni se te ocurra! A {n} le enfada tu propuesta.").format(n=q.nombre), True)
        if _confianza(p, q) < 25:
            return p.decir(tr("{n} prefiere que no le hagas cosquillas. Respetas su decisión.").format(n=q.nombre), True)
        self._reir(q)

    def proponer_en_menu(self, q):
        """Usa el interlocutor de este menú, aunque TAB apunte a otra persona."""
        if not self.para_broma(q):
            return self.p.decir(tr("{n} prefiere que no le hagas cosquillas. Respetas su decisión.").format(n=q.nombre), True)
        if self.p._t_audio < self.hasta:
            return self.p.decir(tr("Dale un respiro antes de otra broma."), True)
        self._pausa()
        self._reir(q)

    def _reir(self, q):
        p = self.p
        recibo = estres_personas.preparar_alivio(p, q)
        p.son("risa", xy=(q.x, q.y), tono=q.tono, vol=.65)
        estres_personas.aliviar_actividad(p, recibo)
        p.decir(tr("{n} acepta la broma y se ríe con las cosquillas.").format(n=q.nombre), True)

    def _pausa(self):
        self.hasta = self.p._t_audio + 5
        self.espera = 90
