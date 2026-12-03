"""Las sugerencias del foro de la 1.8.3 sobre la banda, el territorio, la policía y el reloj: el mixin que las junta en
Partida, su estado guardado y sus ganchos de cada medianoche y de cada fotograma.

- El precio de la protección en tus barrios (proteccion_barrios.py).
- Prestar vehículos a tu banda para llevar mercancía a otra localidad (prestamo_vehiculos.py).
- Las tareas de la banda a varios a la vez (tareas_grupo.py, solo menús).
- El antiguo dueño de los locales tomados (antiguo_dueno.py, solo menús).
- La reserva de la policía y los avisos que suben (reserva_policia.py).
- La duración del día (duracion_dia.py).

Cada una con su opción y sus subopciones. Los datos de todas, en data/datos/foro_banda.json; en el editor, «La banda, el
territorio, la policía y el reloj». El estado se guarda en Jugador.foro_banda.
"""
from .duracion_dia import DuracionDia
from .prestamo_vehiculos import PrestamoVehiculos
from .proteccion_barrios import ProteccionBarrios
from .reserva_policia import ReservaPolicia

# Las secciones de foro_banda.json (mundo.py las carga y los mods las mezclan)
SECCIONES = ("proteccion_barrios", "niveles_proteccion", "prestamo_vehiculos", "clases_prestamo", "localidades_prestamo", "tareas_grupo",
             "antiguo_dueno", "caracteres_dueno", "reserva_policia", "encargos_especiales", "avisos_progreso", "duracion_dia")


def configurar(datos):
    from . import antiguo_dueno, prestamo_vehiculos, proteccion_barrios, reserva_policia
    proteccion_barrios.configurar(datos)
    prestamo_vehiculos.configurar(datos)
    antiguo_dueno.configurar(datos)
    reserva_policia.configurar(datos)


class ForoBanda(ProteccionBarrios, PrestamoVehiculos, ReservaPolicia, DuracionDia):
    """Mixin de Partida."""

    def foro_banda_estado(self):
        d = getattr(self.j, "foro_banda", None)
        if not isinstance(d, dict):
            d = self.j.foro_banda = {}
        return d

    def dia_foro_banda(self):
        """A medianoche, antes de que te paguen tus barrios: lo que pasa con el precio de la protección, los que vuelven
        de un viaje con tu vehículo y las llamadas de la reserva."""
        if getattr(self, "en_servidor", False):
            return
        self.dia_proteccion()
        self.dia_prestamos()
        self.dia_reserva()

    def actualizar_foro_banda(self, dt):
        if getattr(self, "en_servidor", False):
            return
        self.actualizar_reserva(dt)
