"""El piloto del GPS en el mar encuentra la ruta sin parar el juego: entre cualquier pareja de sitios del mar hay camino, se
halla mirando pocos puntos, y cuando no lo hay no se busca una y otra vez desde el mismo sitio. Se cuenta cuántas veces se
mira el mapa, no cuánto se tarda, para que no dependa de lo cargada que esté la máquina."""
import math
from types import SimpleNamespace

from juego import mundo, piloto_vehiculos as PV, trucos_mundo as TM

MIRADAS = 60000             # mirar el mapa sesenta mil veces son unos 30 milisegundos en un equipo de ahora


class MarContado:
    """El mar del juego, que cuenta cuántas veces se le pregunta si se puede pasar por un punto."""
    tipo, id = "mar", "mar"

    def __init__(self):
        d = mundo._ULTIMOS_DEL_JUEGO
        self.mar = mundo.Mar(next(m for m in d["mapas"] if m["id"] == "mar"))
        self.miradas = 0

    def transitable(self, x, y):
        self.miradas += 1
        return self.mar.transitable(x, y)

    def __getattr__(self, nombre):
        return getattr(self.mar, nombre)


def _piloto(m, desde, hasta):
    """Busca la ruta como al marcar el destino: devuelve el piloto, el barco y la partida de mentira."""
    pil = PV.Piloto()
    pil.destino = (float(hasta[0]), float(hasta[1]))
    p, v = SimpleNamespace(mundo=m), SimpleNamespace(x=desde[0], y=desde[1])
    PV._calcular(p, v, pil, False, TM._ruta_agua)
    return pil, v, p


def test_entre_todos_los_sitios_del_mar_hay_ruta_corta_y_se_encuentra_pronto():
    m = MarContado()
    sitios = list(m.mar.lugares.values())
    assert len(sitios) > 10
    for a in sitios:
        for b in sitios[sitios.index(a):]:
            if a is b:
                continue
            desde = m.mar.punto_libre(a.x, a.y)
            m.miradas = 0
            pil, _v, _p = _piloto(m, desde, (b.x, b.y))
            assert pil.ruta and pil.ruta[-1] == (b.x, b.y), (a.id, b.id)
            assert m.miradas <= MIRADAS, (a.id, b.id, m.miradas)
            largo, antes = 0.0, desde
            for punto in pil.ruta:
                assert punto == pil.ruta[-1] or PV._paso_libre(m.mar, False, *antes, *punto), (a.id, b.id, antes, punto)
                largo += math.hypot(punto[0] - antes[0], punto[1] - antes[1])
                antes = punto
            assert largo <= 1.15 * math.hypot(b.x - desde[0], b.y - desde[1]) + 12, (a.id, b.id, largo)


def test_sin_camino_no_se_busca_otra_vez_desde_el_mismo_sitio_y_al_moverse_si():
    m = MarContado()
    isla = max(m.mar.islas, key=lambda i: i["r"])
    desde = m.mar.punto_libre(300, 1000)
    pil, v, p = _piloto(m, desde, (isla["x"], isla["y"]))        # el centro de la isla: no hay agua hasta allí
    assert pil.ruta == [] and m.miradas > 0
    m.miradas = 0
    for _ in range(20):
        assert not PV._calcular(p, v, pil, False, TM._ruta_agua)
    assert m.miradas == 0
    v.x += 10
    assert not PV._calcular(p, v, pil, False, TM._ruta_agua) and m.miradas > 0
    pil.destino = (v.x + 50.0, v.y)                              # otro destino, con agua por medio
    assert PV._calcular(p, v, pil, False, TM._ruta_agua) and pil.ruta == [pil.destino]
