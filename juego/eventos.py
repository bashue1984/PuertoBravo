"""Un bus de eventos sencillo, para que una mecánica reaccione a otra sin llamarla directamente (issue 102, 1.8.5).

Cada partida tiene el suyo, en p.eventos. Quien quiere enterarse de algo se apunta con escuchar(), y quien lo provoca lo
avisa con emitir(). Así, por ejemplo, la lotería no necesita que el reloj sepa que existe: escucha «tiempo» y ya está.

Los eventos que emite la partida (añade aquí los nuevos, con lo que llevan):

    tiempo       cada vuelta del reloj del mundo, con minutos= (los minutos del juego que han pasado) y dt= (los
                 segundos de simulación del mundo; cero al adelantar horas). No se emite con el mundo parado.
    jugador      cada fotograma del jugador, con dt= (sus segundos, también con el mundo lento o parado). Solo para
                 mandos y presentación: no adelanta a los NPC ni sus sucesos.
    dia_nuevo    al pasar la medianoche, también durmiendo y en un servidor, con dia= (el día que empieza).
    espiritu_entrando antes de dejar el cuerpo, con motivo=; cancela acciones físicas pendientes.
    espiritu_cambia después de cambiar modo o cuerpo, con antes=, despues= y motivo=.
    nucleo_espiritu_cambia después de confirmar la forma de un miembro del núcleo, con miembro= (identidad estable),
                 cuerpo= (cuerpo actual), recibo= (transición única) y forma= (espiritu o fisica). Invalida ofertas pendientes.
    mision_completada después de completar una misión, con ident=; no se emite al saltarla.
    antes_guardar prepara el estado persistente del mundo, sin argumentos.
    antes_cambiar_mapa conserva actores antes de abandonar el mapa, sin argumentos.
    mapa_cargado restaura actores propios después de un cambio de mapa, sin argumentos.
    antes_cambiar_vista_actor antes de guardar la custodia de la localidad que abandona un cuerpo poseído,
                 con actor= (persona canónica), origen=, destino= (identificadores de mapa) y recibo= (traslado único).
    vista_actor_cargada después de restaurar la custodia de la localidad de destino del cuerpo poseído,
                 con actor=, origen=, destino= y recibo= del mismo traslado; no cambia el perfil del alma.
    pasar_horas  al pasar horas de golpe sin jugar (dormir, esperar, comer, el hospital...), con horas= y dormir=; solo
                 sin conexión, porque en un servidor el reloj es de todos (Partida.pasar_horas).
    viaje_temporal_preparar antes de guardar el perfil y salir del vehículo, con viaje= (id, numero, linea,
                 origen, destino, cuerpo_id y dia). salida_vigente comprueba el registro de salida.
    viaje_temporal_completado después de activar el cuerpo de destino, con viaje= (los datos anteriores y
                 cuerpo_destino). vigente comprueba la llegada; cada oyente conserva su recibo de aplicación.
    epoca_cambia al cruzar de una época a otra (epocas.al_cambiar_mapa), con antes= y despues= (el año, o None para hoy) y
                 textos= (la lista de lo que dirá la voz al llegar, a la que se puede añadir una frase).
    dicho        cada frase que dice la voz, también en los menús, con texto= (tal como se dice). Lo emite movil_vivo.py.
    claxon       al tocar el claxon al volante (la H), con veh= (el vehículo).
    evento       cada evento público del vigía (vigia.py, 1.8.6), con cual= (su nombre: hora, llueve, entra_lugar, detenido...,
                 la lista entera en vigia.EVENTOS) y datos= (lo que lleva). Lo escuchan las reglas del mundo (reglas.py), que
                 también lanzan los suyos propios por aquí. Cada evento público se emite además con su propio nombre.

Un error en quien escucha no se esconde: sale igual que si se le hubiera llamado directamente.
"""


class Eventos:
    def __init__(self):
        self._oyentes = {}

    def escuchar(self, nombre, funcion):
        """Apunta `funcion` al evento `nombre`. Se la llama con los datos del evento como argumentos con nombre."""
        lista = self._oyentes.setdefault(nombre, [])
        if funcion not in lista:
            lista.append(funcion)

    def dejar(self, nombre, funcion):
        """Deja de escuchar."""
        lista = self._oyentes.get(nombre) or []
        if funcion in lista:
            lista.remove(funcion)

    def oyentes(self, nombre):
        return list(self._oyentes.get(nombre) or [])

    def emitir(self, nombre, **datos):
        """Avisa a todos los que escuchan `nombre`, en el orden en que se apuntaron."""
        for funcion in list(self._oyentes.get(nombre) or []):
            funcion(**datos)
