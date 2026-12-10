"""Las partidas comunitarias conservan sus datos al usar los estados de Jugador."""
import json

from juego.entidades import Jugador
from juego.subsistemas import Estado


def test_partida_anterior_carga_y_guarda_las_mismas_claves():
    anterior = {
        "herencia_personaje": {"nombre": "Ada", "adulto": True},
        "ciclo_vida": {"edad": 46, "familia": [{"edad": 22}]},
        "equipo_especial": {"mascara": True},
        "rehabilitaciones": {"fabrica": {"restaurada": True}},
    }
    j = Jugador()
    j.de_dict(json.loads(json.dumps(anterior)))
    assert isinstance(j.comunidad, Estado)
    for clave, valor in anterior.items():
        assert getattr(j, clave) == valor
        assert clave not in vars(j)
    j.ciclo_vida["edad"] += 1
    j.equipo_especial = {"tapones": True}
    esperado = dict(anterior, ciclo_vida={"edad": 47, "familia": [{"edad": 22}]}, equipo_especial={"tapones": True})
    guardado = json.loads(json.dumps(j.a_dict()))
    assert "comunidad" not in guardado
    assert {k: guardado[k] for k in esperado} == esperado
    otro = Jugador()
    otro.de_dict(guardado)
    assert {k: getattr(otro, k) for k in esperado} == esperado


def test_los_personajes_nuevos_no_comparten_estado():
    uno, otro = Jugador(), Jugador()
    uno.ciclo_vida["edad"] = 80
    uno.herencia_personaje["nombre"] = "Ada"
    uno.rehabilitaciones["fabrica"] = True
    uno.equipo_especial["mascara"] = True
    assert otro.ciclo_vida == otro.herencia_personaje == otro.rehabilitaciones == otro.equipo_especial == {}
