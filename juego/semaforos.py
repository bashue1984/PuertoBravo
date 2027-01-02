"""Cuánto dura cada luz de los semáforos. Opción «semaforos_duracion» (Opciones, Movimiento y conducción): corta, normal (lo
de serie) o larga. Los segundos están en los datos (evolucion.json, sección semaforos).

Todos los semáforos de un mapa van con el mismo reloj y cada cruce alterna con el de al lado: quien da la duración es el
mapa (mundo.Mundo.segundos_luz), y de ahí la leen el tráfico, el piloto, los avisos y los semáforos acústicos. En un
servidor en línea el reloj es el del servidor, el mismo para todos, así que allí va siempre la normal."""
from .ajustes import Ajustes
from .i18n import tr
from .subsistemas import Subsistema, registrar

NORMAL = 14                                                      # los segundos con los que cuenta el servidor (mundo.Mundo.segundos_luz)
AJ = Ajustes("semaforos", {"corta": 7, "normal": NORMAL, "larga": 21})
MODOS = ("corta", "normal", "larga")


def segundos(p):
    """Lo que dura ahora cada luz."""
    if p.en_servidor:
        return float(NORMAL)
    v = p.cfg["semaforos_duracion"]
    return max(4.0, AJ(v if v in MODOS else "normal"))           # menos de cuatro segundos no da para cruzar


@registrar
class Semaforos(Subsistema):
    nombre = "semaforos"

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_pasar)

    def _al_pasar(self, minutos=0, dt=0):
        self.p.mundo.segundos_luz = segundos(self.p)


def opciones(si_no, lista_p, D):
    return [lista_p("semaforos_duracion", tr("Cuánto duran los semáforos"),
                    {"corta": tr("poco, {n} segundos cada luz").format(n=AJ.entero("corta")), "normal": tr("lo normal, {n} segundos cada luz").format(n=AJ.entero("normal")),
                     "larga": tr("mucho, {n} segundos cada luz").format(n=AJ.entero("larga"))},
                    tr("Lo que tarda un semáforo en pasar de rojo a verde y de verde a rojo. Vale para todos los de la ciudad: los que esperas al volante, los que oyes a pie, los del piloto y los "
                       "del resto del tráfico. Con poco, esperas menos, pero también hay menos tiempo para cruzar en verde. En un servidor en línea van siempre con lo normal, para que sean "
                       "iguales para todos. Si te multan o no por saltártelos lo decide la opción Normas de tráfico."))]
