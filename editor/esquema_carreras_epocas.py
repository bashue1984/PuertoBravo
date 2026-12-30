"""Cada prueba define su circuito, la señal de paso y el premio de la primera victoria."""
from juego.i18n import tr


def agregar(esquemas, secciones):
    titulo = tr("Circuitos de las épocas")
    esquemas["circuito_epoca"] = dict(titulo=titulo, campos=[
        dict(k="id", e=tr("Identificador"), t="texto", req=True,
             ayuda=tr("Usa el identificador del modelo para competir con tu propio vehículo.")),
        dict(k="nombre", e=tr("Categoría de carrera"), t="texto", req=True),
        dict(k="grupo", e=tr("Campeonato"), t="opcion", req=True, ops=[
            ("tierra", tr("Monturas y carros")), ("aire", tr("Copa aérea")), ("orbita", tr("Copa orbital"))]),
        dict(k="pista", e=tr("Nombre de la pista"), t="texto", req=True),
        dict(k="tramos", e=tr("Tres puntos de referencia"), t="textos", req=True,
             ayuda=tr("Tres líneas en orden. Una curva, un paso estrecho y una recta.")),
        dict(k="sonido", e=tr("Señal de paso"), t="texto", req=True,
             ayuda=tr("Nombre de un sonido ya instalado. Indica la dirección de la siguiente puerta.")),
        dict(k="ritmo", e=tr("Tiempo base por tramo en décimas"), t="entero", minimo=30, maximo=3000, defecto=100, req=True),
        dict(k="reserva", e=tr("Reserva de salida"), t="entero", minimo=2, maximo=6, defecto=2, req=True),
        dict(k="premio", e=tr("Primer premio en euros"), t="entero", minimo=1, maximo=1000000, defecto=120, req=True),
    ])
    secciones.append(("carreras_epocas", titulo, "circuito_epoca"))
