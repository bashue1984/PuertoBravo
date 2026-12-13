"""Lo que dura un día del juego (1.8.3, lo que pidieron en el foro). Opción: Opciones, El tiempo, las noticias y las
fiestas, «Duración del día», con su subopción de minutos a tu gusto.

Hasta ahora el reloj iba fijo: un minuto del juego eran dos segundos reales, y el día entero, 48 minutos. Ahora se
elige: más corto (36), normal (48, de serie), largo (72), muy largo (96), a tu gusto (de 20 a 240 minutos reales) o
tiempo real (1440: un día del juego, un día de verdad; con la hora del ordenador y los viajes reales, tiempo_real.py).

Lo que se cuenta en minutos u horas del juego sigue igual en el juego: el hambre, la sed y el sueño, el perro, los
plazos de los asaltos a tus barrios, las horas que pasan al dormir o al trabajar de golpe, los horarios de las tiendas,
el tráfico de cada hora, los días de las plantas, la pesca o los préstamos. Con el día más largo, todo eso tarda más en
tiempo real, y es lo que se pide. Lo que se cuenta en segundos reales (el plazo para llegar a un aviso, una persecución,
el gasto de gasolina al conducir, el efecto de una sustancia mientras juegas) sigue igual en segundos reales. Al dormir
o al pasar horas de golpe, el efecto de las sustancias se gasta con los segundos que dura esa hora con el día que hayas
elegido.

En un servidor en línea el reloj lo lleva el servidor para todos: allí el día dura lo que diga el servidor y esta
opción no cambia nada. Los minutos de cada duración están en data/datos/foro_banda.json (duracion_dia).
"""
from .ajustes import Ajustes

AJ = Ajustes("duracion_dia", {"corto": 36, "normal": 48, "largo": 72, "muy_largo": 96, "minimo": 20, "maximo": 240, "tiempo_real": 1440})

DURACIONES = ("normal", "corto", "largo", "muy_largo", "a_tu_gusto", "tiempo_real")
NORMAL_SERVIDOR = 48.0                     # el día de un servidor: un minuto del juego, dos segundos reales


def _valor(cfg, k, serie):
    """Una opción, sea de la configuración del juego o de un diccionario (las pruebas, el servidor)."""
    try:
        return cfg[k]
    except (KeyError, TypeError, IndexError):
        return serie


def minutos_dia(cfg, en_servidor=False):
    """Los minutos reales que dura un día del juego con esas opciones."""
    if en_servidor:
        return NORMAL_SERVIDOR
    v = _valor(cfg, "duracion_dia", "normal")
    if v == "a_tu_gusto":
        try:
            n = float(_valor(cfg, "duracion_dia_minutos", 60))
        except (TypeError, ValueError):
            n = AJ("normal")
        return max(AJ("minimo"), min(AJ("maximo"), n))
    return AJ(v) if v in ("corto", "normal", "largo", "muy_largo", "tiempo_real") else AJ("normal")


def ritmo(cfg, en_servidor=False):
    """Minutos del juego por cada segundo real. Con el día de 48 minutos, 0,5."""
    return 1440.0 / (max(1.0, minutos_dia(cfg, en_servidor)) * 60.0)


class DuracionDia:
    """Mixin de Partida (por medio de foro_banda.ForoBanda)."""

    def ritmo_reloj(self):
        return ritmo(self.cfg, getattr(self, "en_servidor", False))

    def segundos_por_minuto(self):
        """Segundos reales que dura un minuto del juego (2 con el día normal)."""
        return 1.0 / self.ritmo_reloj()
