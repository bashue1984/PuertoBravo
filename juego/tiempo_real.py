"""El tiempo real (foro, mensaje 1152): un día del juego que dura un día de verdad, con la hora del ordenador y, si se
quiere, viajes que duran lo de verdad.

- **El día de verdad.** En Opciones, El tiempo, las noticias y las fiestas, «Duración del día» tiene «tiempo real»: un
  minuto del juego es un minuto de verdad (duracion_dia.py).
- **La hora del ordenador** (opción reloj_sistema, con el tiempo real). Al empezar una partida nueva, el reloj del juego
  se pone en la hora del ordenador. Al cargar una, el reloj solo avanza, hasta la hora del ordenador, pasando esas horas
  como al esperar (Partida.pasar_horas): nunca va hacia atrás. Mientras juegas no se ata: dormir, la cárcel o el hospital
  siguen pasando horas de golpe, y el juego se pararía en cada menú.
- **Viajes reales** (opción viajes_reales, con el tiempo real): la carretera entre localidades se conduce a escala real
  (sin la compresión de carretera.py) y los trayectos en taxi, autobús, tren o avión duran más; Intro sigue llegando ya.

Lo que no se hace, y por qué: atar el reloj al del sistema siempre (lo de arriba); la fecha del calendario de verdad (el
año del juego es corto, y de él cuelgan las fiestas, las estaciones, las ligas y los alquileres); andar a escala real
dentro de una localidad (los mapas son más pequeños que una ciudad de verdad, y de su tamaño dependen la física, los
plazos de las misiones y la huella del mundo de los servidores); y en un servidor, donde el reloj es del servidor.

Subsistema p.sis.tiempo_real: en la primera vuelta del reloj de cada partida pone o adelanta la hora. Los minutos del día
de verdad están en data/datos/foro_banda.json (duracion_dia); lo demás, en data/datos/suenos_noche.json
(ajuste_tiempo_real), con el editor.
"""
import time

from . import registro
from .ajustes import Ajustes
from .i18n import tr
from .subsistemas import Subsistema, registrar

AJ = Ajustes("ajuste_tiempo_real", {"viaje_factor": 6, "minimos_juego": 5}, {})


def dia_real(cfg, en_servidor=False):
    """¿Dura el día lo de verdad?"""
    try:
        return not en_servidor and cfg["duracion_dia"] == "tiempo_real"
    except (KeyError, TypeError):
        return False


def viajes_reales(cfg, en_servidor=False):
    try:
        return dia_real(cfg, en_servidor) and bool(cfg["viajes_reales"])
    except (KeyError, TypeError):
        return False


def compresion(cfg, normal, en_servidor=False):
    """Los segundos de carretera por cada segundo de juego: con los viajes reales, uno; si no, los de siempre."""
    return 1.0 if viajes_reales(cfg, en_servidor) else normal


def segundos_viaje(cfg, segundos):
    """Lo que dura un trayecto en taxi, autobús, tren o avión: con los viajes reales, más."""
    return segundos * AJ("viaje_factor") if viajes_reales(cfg) else segundos


def minutos_ordenador(ahora=None):
    t = time.localtime(ahora if ahora is not None else time.time())
    return t.tm_hour * 60 + t.tm_min + t.tm_sec / 60.0


@registrar
class TiempoReal(Subsistema):
    nombre = "tiempo_real"

    def __init__(self, p):
        super().__init__(p)
        self.hecho = False

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)

    def activo(self):
        p = self.p
        return dia_real(p.cfg, getattr(p, "en_servidor", False)) and bool(p.cfg["reloj_sistema"]) and getattr(p.app, "sueno_mundo", None) is None

    def _al_tiempo(self, minutos, dt):
        if self.hecho:
            return
        self.hecho = True
        if self.activo():
            self.poner_hora()

    def poner_hora(self, ahora=None):
        """Pone el reloj en la hora del ordenador: de golpe en una partida recién empezada, y hacia delante en una cargada.
        Devuelve los minutos que ha avanzado."""
        p = self.p
        self.hecho = True                 # pasar_horas emite tiempo: no sincronizar otra vez dentro del avance
        objetivo = minutos_ordenador(ahora)
        nueva = float(p.j.stats.get("tiempo", 0) or 0) < AJ("minimos_juego")
        if nueva:
            p.reloj = objetivo
            registro.info("tiempo_real", "Reloj puesto en la hora del ordenador")
            return 0.0
        falta = (objetivo - p.reloj) % 1440.0
        if falta >= 1.0:
            p.pasar_horas(falta / 60.0)
            registro.info("tiempo_real", "Reloj adelantado hasta la hora del ordenador", minutos=round(falta))
        return falta


def ayuda_duracion():
    """Lo que añade el tiempo real a la ayuda de «Duración del día»."""
    return " " + tr("Con tiempo real, un día del juego dura un día de verdad: un minuto, un minuto. Debajo puedes poner la hora del ordenador y que los viajes duren lo de verdad.")


def opciones(si_no, D):
    """Las de la hora del ordenador y los viajes reales, debajo de la duración del día (menus_opciones.py)."""
    dep = D("duracion_dia", cuando=lambda c: c["duracion_dia"] == "tiempo_real")
    return [
        si_no("reloj_sistema", tr("Con el tiempo real, la hora del ordenador"),
              tr("Con sí, que es lo de serie, al empezar una partida el reloj del juego se pone en la hora de tu ordenador, y al cargar una el reloj avanza hasta ella, "
                 "pasando esas horas como al esperar: nunca va hacia atrás. Mientras juegas no se ata: dormir, la cárcel o el hospital pasan horas de golpe, y en los menús "
                 "el juego se para. La fecha no cambia: el año del juego es el suyo. Con no, el reloj sigue donde lo dejaste. En un servidor en línea manda su reloj."), depende=dep),
        si_no("viajes_reales", tr("Con el tiempo real, viajes que duran lo de verdad"),
              tr("Con sí, la carretera entre localidades se conduce a escala real, sin acortarla, y los trayectos en taxi, autobús, tren o avión duran bastante más. "
                 "Intro sigue llegando ya. Dentro de una localidad todo va como siempre: sus calles son más cortas que las de una ciudad de verdad. Con no, que es lo de serie, "
                 "los viajes duran lo de siempre."), depende=dep),
    ]
