"""El tiempo real (foro, mensaje 1152): un día del juego que dura un día de verdad, con la hora del ordenador y, si se
quiere, viajes que duran lo de verdad.

- **El día de verdad.** En Opciones, El tiempo, las noticias y las fiestas, «Duración del día» tiene «tiempo real»: un
  minuto del juego es un minuto de verdad (duracion_dia.py).
- **La hora del ordenador** (opción reloj_sistema, con el tiempo real). Al empezar una partida nueva, el reloj del juego
  se pone en la hora del ordenador. Al abrir una guardada, antes de decir «Partida cargada», el reloj se pone en la hora
  del ordenador pasando las horas que hagan falta (Partida.pasar_horas), y el contador de días avanza los días que han
  pasado de verdad desde que se guardó (el «momento» de la partida guardada): ni uno más. Se dice una vez cuánto ha
  avanzado y qué hora y qué día es. Nunca va hacia atrás: si el reloj del juego va por delante del ordenador (por haber
  dormido, esperado o pasado horas en la cárcel o el hospital, que pasan horas de golpe), se queda donde estaba, se
  dice, y se pone en hora la próxima vez que pase ese tiempo sin jugar. Mientras juegas no se ata: dormir, la cárcel o el
  hospital siguen pasando horas de golpe, y el juego se para en cada menú.
- **Viajes reales** (opción viajes_reales, con el tiempo real): la carretera entre localidades se conduce a escala real
  (sin la compresión de carretera.py) y los trayectos en taxi, autobús, tren o avión duran más; Intro sigue llegando ya.

Cuánto se avanza al abrir (avance): lo que lleva el reloj hasta la hora del ordenador, más los días enteros que dejan
ese avance lo más cerca posible del tiempo de verdad que ha pasado desde que se guardó. Así, si el reloj del juego iba
unos segundos por delante del ordenador al guardar, no se salta un día entero para alcanzar la misma hora del día
siguiente, y tras tres días sin jugar pasan tres días. Lo que pasa el cuerpo (hambre, sed, sueño, el perro, las
sustancias) cuenta como mucho las horas de horas_cuerpo_max; el resto de los días solo pasa el reloj y el calendario.

Lo que no se hace, y por qué: atar el reloj al del sistema siempre (lo de arriba); la fecha del calendario de verdad (el
año del juego es corto, y de él cuelgan las fiestas, las estaciones, las ligas y los alquileres); andar a escala real
dentro de una localidad (los mapas son más pequeños que una ciudad de verdad, y de su tamaño dependen la física, los
plazos de las misiones y la huella del mundo de los servidores); y en un servidor, donde el reloj es del servidor.

Subsistema p.sis.tiempo_real: al abrir la partida (App.empezar_partida llama a al_abrir) pone o adelanta la hora; si la
partida no se abre por ahí, lo hace en la primera vuelta del reloj. Los minutos del día de verdad están en
data/datos/foro_banda.json (duracion_dia); lo demás, en data/datos/suenos_noche.json (ajuste_tiempo_real), con el editor.
"""
import time

from . import registro
from .ajustes import Ajustes
from .i18n import tr
from .subsistemas import Subsistema, registrar

AJ = Ajustes("ajuste_tiempo_real", {"viaje_factor": 6, "minimos_juego": 5, "aviso_minutos": 5, "horas_cuerpo_max": 24}, {
    "frases_al_abrir": [tr("Con la hora del ordenador, en el juego han pasado {tiempo} desde que guardaste: son las {hora} del día {dia}.")],
    "frases_adelantado": [tr("El reloj del juego va {tiempo} por delante del de tu ordenador, por las horas que pasaste de golpe durmiendo o esperando. "
                             "No vuelve atrás: sigue en las {hora} del día {dia}, y se pondrá en hora cuando pase ese tiempo sin que juegues.")],
})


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


def ahora():
    """La hora del ordenador, en segundos desde 1970 (las pruebas la cambian)."""
    return time.time()


def minutos_ordenador(segundos=None):
    """La hora del ordenador en minutos desde medianoche, con los segundos."""
    t = time.localtime(segundos if segundos is not None else ahora())
    return t.tm_hour * 60 + t.tm_min + t.tm_sec / 60.0


def avance(reloj, objetivo, transcurrido=None):
    """Los minutos del juego que hay que pasar para que el reloj (minutos desde medianoche) marque el objetivo (la hora del
    ordenador): lo que falta hasta esa hora, más los días enteros que dejan el avance lo más cerca de `transcurrido`, los
    minutos de verdad desde que se guardó. Sin saberlos (una partida guardada sin la fecha, o el ordenador con la hora
    atrasada desde entonces), como si no hubiera pasado nada: solo hasta la hora más cercana. Negativo si el reloj del
    juego va por delante del ordenador; quien llama no lo mueve hacia atrás."""
    base = (objetivo - reloj) % 1440.0
    t = transcurrido if transcurrido is not None and transcurrido >= 0 else 0.0
    return base + 1440.0 * round((t - base) / 1440.0)


def tiempo_txt(minutos):
    """«40 minutos», «3 horas y 15 minutos», «2 días y 5 horas»: lo que ha avanzado el reloj, sin cifras de más."""
    m = int(round(abs(minutos)))
    d, resto = divmod(m, 1440)
    h, mi = divmod(resto, 60)
    if d:
        if not h:
            return tr("1 día") if d == 1 else tr("{d} días").format(d=d)
        if d == 1:
            return tr("1 día y 1 hora") if h == 1 else tr("1 día y {h} horas").format(h=h)
        return tr("{d} días y 1 hora").format(d=d) if h == 1 else tr("{d} días y {h} horas").format(d=d, h=h)
    if not h:
        return tr("1 minuto") if mi == 1 else tr("{m} minutos").format(m=mi)
    if not mi:
        return tr("1 hora") if h == 1 else tr("{h} horas").format(h=h)
    return tr("1 hora y {m} minutos").format(m=mi) if h == 1 else tr("{h} horas y {m} minutos").format(h=h, m=mi)


@registrar
class TiempoReal(Subsistema):
    nombre = "tiempo_real"

    def __init__(self, p):
        super().__init__(p)
        self.hecho = False
        self.momento = None                                    # cuándo se guardó la partida abierta, en segundos del ordenador
        self.aviso = ""                                        # lo que se dice en la primera vuelta del reloj, tras «Partida cargada»

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)

    def activo(self):
        p = self.p
        return dia_real(p.cfg, getattr(p, "en_servidor", False)) and bool(p.cfg["reloj_sistema"]) and getattr(p.app, "sueno_mundo", None) is None

    def al_cargar(self, momento):
        """La partida guardada que se está leyendo se guardó en este momento (Partida.cargar_dict), o None si no lo dice."""
        self.momento = float(momento) if isinstance(momento, (int, float)) else None

    def al_abrir(self):
        """Al abrir la partida, antes de decir la hora (App.empezar_partida): el reloj, en la hora del ordenador."""
        if not self.hecho and self.activo():
            self.hecho = True
            self.poner_hora()

    def _al_tiempo(self, minutos, dt):
        if self.aviso:
            aviso, self.aviso = self.aviso, ""
            self.p.decir(aviso)
        if self.hecho:
            return
        self.hecho = True
        if self.activo():
            self.poner_hora()

    def poner_hora(self, segundos=None):
        """Pone el reloj en la hora del ordenador: de golpe en una partida recién empezada, y hacia delante en una cargada,
        con los días que han pasado de verdad desde que se guardó. Devuelve los minutos que ha avanzado (negativo si el
        reloj del juego iba por delante y se ha quedado como estaba)."""
        p = self.p
        self.hecho = True                 # pasar_horas emite tiempo: no sincronizar otra vez dentro del avance
        s = ahora() if segundos is None else segundos
        objetivo = minutos_ordenador(s)
        nueva = float(p.j.stats.get("tiempo", 0) or 0) < AJ("minimos_juego")
        if nueva:
            p.reloj = objetivo
            registro.info("tiempo_real", "Reloj puesto en la hora del ordenador")
            return 0.0
        transcurrido = (s - self.momento) / 60.0 if self.momento is not None else None
        a = avance(p.reloj, objetivo, transcurrido)
        if a >= 1.0:
            self._pasar(a)
            registro.info("tiempo_real", "Reloj adelantado hasta la hora del ordenador", minutos=round(a))
            if a >= AJ("aviso_minutos"):
                self.aviso = AJ.frase("frases_al_abrir", tiempo=tiempo_txt(a), hora=p.hora_txt(), dia=p.dia)
        elif a <= -AJ("aviso_minutos"):
            registro.info("tiempo_real", "El reloj del juego va por delante del ordenador", minutos=round(-a))
            self.aviso = AJ.frase("frases_adelantado", tiempo=tiempo_txt(a), hora=p.hora_txt(), dia=p.dia)
        return a

    def _pasar(self, minutos):
        """Pasa esos minutos: el cuerpo, como mucho las horas de horas_cuerpo_max (Partida.pasar_horas); lo de antes, solo
        el reloj y los días, cada uno con lo suyo (Partida.dia_nuevo)."""
        p = self.p
        cuerpo = min(minutos, AJ("horas_cuerpo_max") * 60.0)
        p.reloj += minutos - cuerpo
        while p.reloj >= 1440:
            p.reloj -= 1440
            p.dia_nuevo(p.dia + 1)
        p.pasar_horas(cuerpo / 60.0)


def ayuda_duracion():
    """Lo que añade el tiempo real a la ayuda de «Duración del día»."""
    return " " + tr("Con tiempo real, un día del juego dura un día de verdad: un minuto, un minuto. Debajo puedes poner la hora del ordenador y que los viajes duren lo de verdad.")


def opciones(si_no, D):
    """Las de la hora del ordenador y los viajes reales, debajo de la duración del día (menus_opciones.py)."""
    dep = D("duracion_dia", cuando=lambda c: c["duracion_dia"] == "tiempo_real")
    return [
        si_no("reloj_sistema", tr("Con el tiempo real, la hora del ordenador"),
              tr("Con sí, que es lo de serie, al empezar una partida el reloj del juego se pone en la hora de tu ordenador, y al cargar una el reloj avanza hasta ella, "
                 "pasando esas horas como al esperar, y el día avanza los días que han pasado de verdad desde que guardaste, ni uno más; se dice cuánto ha avanzado. "
                 "Nunca va hacia atrás: si el reloj del juego iba por delante del ordenador, por haber dormido o esperado, se queda donde estaba y se pone en hora cuando "
                 "pase ese tiempo sin que juegues. Mientras juegas no se ata: dormir, la cárcel o el hospital pasan horas de golpe, y en los menús el juego se para. "
                 "La fecha no cambia: el año del juego es el suyo. Con no, el reloj sigue donde lo dejaste. En un servidor en línea manda su reloj."), depende=dep),
        si_no("viajes_reales", tr("Con el tiempo real, viajes que duran lo de verdad"),
              tr("Con sí, la carretera entre localidades se conduce a escala real, sin acortarla, y los trayectos en taxi, autobús, tren o avión duran bastante más. "
                 "Intro sigue llegando ya. Dentro de una localidad todo va como siempre: sus calles son más cortas que las de una ciudad de verdad. Con no, que es lo de serie, "
                 "los viajes duran lo de siempre."), depende=dep),
    ]
