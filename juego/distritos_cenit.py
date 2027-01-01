"""Cénit. Desde la llegada (0) se puede ir al trabajo, al servicio, al café y al enlace (1 a 4)."""
from .i18n import tr


def _distrito(ident, nombre, vida, tripulante, paradas, filas):
    return dict(id=ident, nombre=nombre, vida=vida, mision=vida, tripulante=tripulante,
                enemigos=0, paradas=paradas, filas=filas)


def planos():
    return {
        "muelle": _distrito(
            "muelle", tr("Muelle de la Marea"),
            tr("Cada ola hace sonar la boya de latón y los pasajeros responden con dos silbidos."),
            "Narel",
            [tr("Boya de señales del muelle de pasajeros"), tr("Estación de servicio del muelle"),
             tr("Café de las Anclas"), tr("Terminal de los transbordadores")],
            [
                "#####################",
                "##.....#######....1.#",
                "##.###.##...##.####.#",
                "##.###2##.#.##.####.#",
                "##.###.##.#.##.####.#",
                "#...................#",
                "#.###.####.####.###4#",
                "#.###.####.####.###.#",
                "#...................#",
                "#.###.##.###.###.##.#",
                "#0###.##.###.###.##.#",
                "#........###..3.....#",
                "#####################",
            ]),
        "jardin": _distrito(
            "jardin", tr("Jardín suspendido"),
            tr("El agua gotea de las raíces sobre los toldos y el viento hace vibrar los puentes."),
            "Iralú",
            [tr("Invernadero celeste"), tr("Estación de servicio del jardín"),
             tr("Café del Helecho"), tr("Andén del funicular")],
            [
                "#####################",
                "####.............####",
                "####.###.###.###.####",
                "#....###..1..###....#",
                "#.###....#.#....###.#",
                "#2###.####.####.###.#",
                "#.........4.........#",
                "#.###.####.####.###3#",
                "#.###....#.#....###.#",
                "#....###.....###....#",
                "####.###.###.###.####",
                "####......0......####",
                "#####################",
            ]),
        "observatorio": _distrito(
            "observatorio", tr("Observatorio del Arco"),
            tr("Los engranajes giran bajo tus pies y la cúpula se abre con un largo suspiro."),
            "Samirén",
            [tr("Telescopio del observatorio"), tr("Estación de servicio de la cúpula"),
             tr("Café del Eclipse"), tr("Intercambiador de la cima")],
            [
                "#####################",
                "###............4#####",
                "###.##.########.#####",
                "###..........##.....#",
                "###2#####.##.##.###.#",
                "###.#####.##.##.###.#",
                "#......##.1.....###.#",
                "#.#.##.#####.##.###.#",
                "#.#.##.......##.....#",
                "#.#......###.##.###.#",
                "#3######.###.##.###.#",
                "#.................0.#",
                "#####################",
            ]),
    }
