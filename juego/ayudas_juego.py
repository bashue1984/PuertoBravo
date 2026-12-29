"""Ayudas al volante y en el combate (1.8.3): sin mantener teclas y sabiendo cómo va el enemigo.

- Velocidad fija al volante, en la conducción asistida (Opciones, Movimiento y conducción, «Mantener la velocidad con una
  tecla»): Fin deja el coche a la velocidad que llevas, y otra pulsación la suelta; Mayúsculas Fin la fija al límite de la
  ciudad; con la velocidad fija, Mayúsculas flecha arriba y Mayúsculas flecha abajo la suben y la bajan de diez en diez.
  Frenar (flecha abajo o Espacio) la suelta. Acelerar con la flecha arriba no la quita: al soltarla, se queda fija la nueva.
  La frenada automática sigue frenando por el que va delante, y luego el coche vuelve a su velocidad.
- Disparo automático con una sola pulsación (Opciones, Combate y dificultad): con un arma automática, una pulsación de
  Espacio (o de Control al volante) empieza la ráfaga y otra la para; también se para al soltar si se mantenía, al cambiar de
  arma, al subir o bajar del vehículo y al acabarse la munición.
- El enemigo fijado: Inicio dice cómo va (entero, tocado, malherido, a punto de caer, huyendo) y a cuántos metros está.
  Opciones, Combate y dificultad: «Decir cómo va el enemigo fijado» (al fijarlo y cuando cambia, solo al fijarlo, o solo
  con Inicio), y «El acierto suena según la vida que le queda» (más agudo cuanto menos le queda).

Los números y las frases están en data/datos/agenda_ayudas.json (sección ayudas_juego).
"""
import pygame

from .i18n import tr
from .ajustes import Ajustes
from . import mundo as M

AJ = Ajustes("ayudas_juego", {
    "crucero_paso_kmh": 10, "crucero_min_kmh": 10, "crucero_freno": 0.45,
    "tocado_pct": 80, "malherido_pct": 50, "a_punto_pct": 20, "tono_lleno": 1.5, "tono_vacio": 3.2,
}, {
    "frases_crucero_puesto": [tr("Velocidad fija: {kmh} kilómetros por hora. Fin la suelta.")],
    "frases_crucero_quitado": [tr("Velocidad libre.")],
    "frases_rafaga_empieza": [tr("Ráfaga.")],
    "frases_rafaga_para": [tr("Alto el fuego.")],
    "frases_entero": [tr("entero")],
    "frases_tocado": [tr("tocado")],
    "frases_malherido": [tr("malherido")],
    "frases_a_punto": [tr("a punto de caer")],
    "frases_huyendo": [tr("huyendo")],
})

GRADOS = ("entero", "tocado", "malherido", "a_punto")


def salud_ref(o):
    """La salud entera de alguien: la de los vehículos la saben; la de la gente, la mayor que se le ha visto."""
    m = getattr(o, "salud_max", None)
    if m:
        return float(m)
    ref = getattr(o, "_salud_ref", None)
    if ref is None or o.salud > ref:
        try:
            o._salud_ref = ref = max(1.0, float(o.salud))
        except (AttributeError, TypeError):
            return 1.0
    return float(ref)


def grado(o, salud=None):
    pct = 100.0 * max(0.0, o.salud if salud is None else salud) / salud_ref(o)
    if pct <= AJ("a_punto_pct"):
        return "a_punto"
    if pct <= AJ("malherido_pct"):
        return "malherido"
    if pct <= AJ("tocado_pct"):
        return "tocado"
    return "entero"


class AyudasJuego:
    """Mixin de Partida."""

    def ayudas_iniciar(self):
        self._crucero = None             # la velocidad fija, en metros por segundo, o None
        self._crucero_subiendo = False
        self._rafaga = None              # la ráfaga con una pulsación: {"arma", "veh"} o None
        self._fijado_grado = None        # (id del fijado, grado, huyendo) de lo último que se dijo

    # ------------------------------------------------------------------ la velocidad fija
    def crucero_activo(self):
        return getattr(self, "_crucero", None) is not None

    def _crucero_puede(self, hablar=True):
        j = self.j
        motivo = None
        if not j.veh:
            motivo = tr("La velocidad fija es al volante.")
        elif not self.cfg["crucero"]:
            motivo = tr("Mantener la velocidad con una tecla está apagado. Se enciende en Opciones, Movimiento y conducción.")
        elif not self.modo_asistido():
            motivo = tr("La velocidad fija va con la conducción asistida. F2 la cambia.")
        elif self.piloto_completo() or self.chofer_conduce():
            motivo = tr("Ahora conduce el piloto: él lleva la velocidad.")
        if motivo and hablar:
            self.app.son("error")
            self.decir(motivo, True)
        return motivo is None

    def crucero_quitar(self, hablar=True):
        if self._crucero is None:
            return
        self._crucero = None
        self._crucero_subiendo = False
        if hablar:
            self.app.son("crucero_soltar", cat="interfaz")
            self.decir(AJ.frase("frases_crucero_quitado"))

    def _crucero_poner(self, vel):
        v = self.j.veh
        vel = max(AJ("crucero_min_kmh") / 3.6, min(float(vel), self.velocidad_maxima(v)))
        self._crucero = vel
        self._crucero_subiendo = False
        self.app.son("crucero_fijar", cat="interfaz")
        self.decir(AJ.frase("frases_crucero_puesto", kmh=int(round(vel * 3.6))), True)

    def crucero_tecla_fin(self, mayus):
        """Fin: fija la velocidad que llevas, o la suelta. Mayúsculas Fin: al límite de la ciudad."""
        if not self._crucero_puede():
            return
        if self.crucero_activo() and not mayus:
            self.crucero_quitar()
            return
        v = self.j.veh
        if mayus:
            from .realismo import aj
            self._crucero_poner(aj("limite_ciudad") / 3.6)
            return
        if v.vel * 3.6 < AJ("crucero_min_kmh"):
            self.app.son("error")
            self.decir(tr("Coge algo de velocidad antes de fijarla: al menos {n} kilómetros por hora. O Mayúsculas Fin la fija al límite de la ciudad.").format(n=AJ.entero("crucero_min_kmh")), True)
            return
        self._crucero_poner(v.vel)

    def crucero_tecla(self, k, mayus):
        """Mayúsculas flecha arriba y abajo, con la velocidad fija: más o menos, de diez en diez. True si era suya."""
        if not (mayus and k in (pygame.K_UP, pygame.K_DOWN) and self.crucero_activo()):
            return False
        paso = AJ("crucero_paso_kmh") / 3.6 * (1 if k == pygame.K_UP else -1)
        self._crucero_poner(self._crucero + paso)
        return True

    def crucero_teclas(self, t):
        """Con la velocidad fija, las flechas con Mayúsculas la cambian: no aceleran ni frenan."""
        if self.crucero_activo() and (pygame.K_LSHIFT in t or pygame.K_RSHIFT in t) and (pygame.K_UP in t or pygame.K_DOWN in t):
            return frozenset(x for x in t if x not in (pygame.K_UP, pygame.K_DOWN))
        return t

    def crucero_vigilar(self, v, t):
        """Lo que suelta la velocidad fija: frenar, quedarse sin motor, dejar la asistida o que conduzca el piloto."""
        if not self.crucero_activo():
            return
        if not self.cfg["crucero"] or not self.modo_asistido() or self.piloto_completo() or self.chofer_conduce() \
                or getattr(v, "motor_apagado", False) or v.ardiendo >= 0:
            self.crucero_quitar()
            return
        if pygame.K_DOWN in t or pygame.K_SPACE in t:
            self.crucero_quitar()
            return
        if pygame.K_UP in t:
            self._crucero_subiendo = True
        elif self._crucero_subiendo:
            self._crucero_poner(max(self._crucero, v.vel))       # has acelerado: se queda fija la nueva

    def crucero_paso(self, v, dt):
        """Lleva el coche a la velocidad fija. True si la lleva (y no rueda suelto)."""
        if not self.crucero_activo():
            return False
        from . import sistemas
        mo = v.modelo
        if v.vel < self._crucero:
            v.vel = min(self._crucero, v.vel + mo["acel"] * sistemas.factor_aceleracion(v) * dt)
        else:
            v.vel = max(self._crucero, v.vel - mo["freno"] * AJ("crucero_freno") * dt)
        return True

    # ------------------------------------------------------------------ el disparo con una pulsación
    def pulsar_disparo(self):
        """Espacio a pie o Control al volante. Con la opción y un arma automática, una pulsación empieza la ráfaga y otra la para."""
        a = self.arma()
        if not (self.cfg["disparo_alterno"] and a.get("automatica")):
            self.atacar()
            return
        if self._rafaga is not None:
            self._rafaga = None
            self.app.son("crucero_soltar", cat="interfaz", vol=0.6)
            self.decir(AJ.frase("frases_rafaga_para"))
            return
        self._rafaga = {"arma": self.j.arma, "veh": self.j.veh is not None}
        self.decir(AJ.frase("frases_rafaga_empieza"))
        self.atacar()

    def rafaga_activa(self, al_volante):
        r = getattr(self, "_rafaga", None)
        if r is None:
            return False
        j = self.j
        a = self.arma()
        m = j.armas.get(j.arma) or {}
        if (not self.cfg["disparo_alterno"] or r["arma"] != j.arma or r["veh"] != (j.veh is not None) or not a.get("automatica")
                or self.transicion or getattr(self, "rendido", None) or (m.get("cargador", 1) <= 0 and m.get("reserva", 1) <= 0 and not self.truco_municion(a))):
            self._rafaga = None
            return False
        return r["veh"] == al_volante

    # ------------------------------------------------------------------ cómo va el enemigo fijado
    def fijado_txt(self, o, corto=False):
        partes = [AJ.frase("frases_" + grado(o))] if hasattr(o, "salud") else []     # de otro jugador no se sabe
        if getattr(o, "estado", None) == "huye":
            partes.append(AJ.frase("frases_huyendo"))
        x, y = self.pos()
        partes.append(tr("a {m}").format(m=M.metros(o.dist(x, y))))
        t = ", ".join(partes)
        from . import policia_personal
        return t if corto else f"{policia_personal.nombre(o, o.nombre)}: {t}."

    def fijado_extra(self, o):
        """Lo que se añade al fijar con la Q."""
        if self.cfg["fijado_estado"] == "nada" or o is None or not hasattr(o, "salud"):
            return ""
        self._fijado_grado = (id(o), grado(o), getattr(o, "estado", None) == "huye")
        return " " + tr("Está {estado}.").format(estado=AJ.frase("frases_" + grado(o)) + (", " + AJ.frase("frases_huyendo") if getattr(o, "estado", None) == "huye" else ""))

    def fijado_decir(self):
        """Inicio: cómo va el que tienes fijado."""
        o = self.objetivo
        if o is None or getattr(o, "muerto", False):
            self.app.son("error")
            self.decir(tr("No tienes a nadie fijado. La Q fija al enemigo más cercano."), True)
            return
        self.decir(self.fijado_txt(o), True)

    def actualizar_ayudas(self, dt):
        """Si cambia cómo va el fijado, se dice (con la opción de serie)."""
        o = self.objetivo
        if o is None or getattr(o, "muerto", False) or self.cfg["fijado_estado"] != "normal" or not hasattr(o, "salud"):
            return
        ahora = (id(o), grado(o), getattr(o, "estado", None) == "huye")
        antes = getattr(self, "_fijado_grado", None)
        if antes is None or antes[0] != ahora[0]:
            self._fijado_grado = ahora
            return
        if ahora != antes:
            self._fijado_grado = ahora
            self.decir(self.fijado_txt(o, corto=True))

    def tono_acierto(self, o, dano):
        """El tono del toque de acierto: más agudo cuanto menos le queda, con su opción. Si no, el de siempre."""
        if not self.cfg["acierto_segun_vida"]:
            return 2.0
        try:
            queda = max(0.0, float(o.salud) - float(dano)) / salud_ref(o)
        except (AttributeError, TypeError, ValueError):
            return 2.0
        return AJ("tono_lleno") + (AJ("tono_vacio") - AJ("tono_lleno")) * (1.0 - min(1.0, queda))
