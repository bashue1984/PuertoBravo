"""El patrocinio de la liga pertenece a los clubes, no a quien escucha o apuesta."""
import copy
import json

from juego import estadio, ingresos_juegos
from juego.entidades import Jugador
from pruebas.test_181_estadio_universidad import _partida


def _empezar(robot):
    p = _partida(robot, patrocinios_juegos="todos", vida_estadio=True)
    p.j.semilla = 20261215
    p._est_cache.clear()
    p.est()
    return p


def _resultados(p):
    return ingresos_juegos._archivo(p)


def _eventos(p):
    return _resultados(p).get("totales", {}).get("eventos", 0)


def _final(p, k):
    p.dia = p.est_dia(k)
    p.reloj = p.est_minuto() + estadio.AJ("duracion_minutos")


def test_solo_al_acabar_marcador_y_dos_clubes_sin_pagar_al_espectador(robot):
    p = _empezar(robot)
    caja = p.j.dinero
    _final(p, 0)
    p.reloj -= .01
    p.est_resolver()
    assert not _eventos(p)
    _final(p, 0)
    p.est_titular()
    p.est_noticias()
    assert not _eventos(p)
    p.est_resolver()
    registro = _resultados(p)
    emparejamientos = p.est_calendario()[0]
    assert len(registro["deportes"]) == _eventos(p) == len(emparejamientos)
    for (a, b), noticia in zip(emparejamientos, reversed(registro["deportes"])):
        ga, gb = p.est_resultado(0, a, b)
        assert noticia["nombre"] == p.est_marcador(a, b, ga, gb)
        assert noticia["resultado"] == ("victoria" if ga > gb else "derrota" if ga < gb else "empate")
        assert noticia["pagos"]["jugador"] == 0
        assert noticia["pagos"]["local"] == registro["equipos"][p.est_equipos()[a]["nombre"]]
        assert noticia["pagos"]["rival"] == registro["equipos"][p.est_equipos()[b]["nombre"]]
    assert p.j.dinero == caja and registro["sedes"][p.alc_pb()]["eventos"] == len(emparejamientos)
    antes = copy.deepcopy(registro)
    p.est_resolver(decir=False)
    p.dia_estadio()
    p.est_noticias()
    p.est_titular()
    ingresos_juegos.boletines(p, "noticias")
    assert _resultados(p) == antes


def test_cambio_de_temporada_salto_y_partida_guardada(robot):
    p = _empezar(robot)
    n = p.est_jornadas()
    jornada = len(p.est_calendario()[0])
    _final(p, 2)
    p.dia_estadio()
    assert _eventos(p) == 3 * jornada
    guardado = Jugador()
    guardado.de_dict(json.loads(json.dumps(p.j.a_dict())))
    p.j.estadio = guardado.estadio
    _final(p, 0)
    p.est_resolver()
    _final(p, 2)
    p.est_resolver()
    assert _eventos(p) == 3 * jornada
    _final(p, n - 1)
    p.est_resolver()
    assert p.est()["temporada"] == 2 and _eventos(p) == n * jornada
    _final(p, 0)
    p.est_resolver()
    assert _eventos(p) == n * jornada + len(p.est_calendario()[0])


def test_antigua_no_genera_pagos_atrasados(robot):
    p = _empezar(robot)
    p.est().pop("proxima_jornada_patrocinio")
    _final(p, 3)
    p.est_resolver()
    assert not _eventos(p)
    _final(p, 4)
    p.est_resolver()
    assert _eventos(p) == len(p.est_calendario()[4])


def test_antigua_con_varias_temporadas_aun_sin_cerrar(robot):
    p = _empezar(robot)
    p.est().pop("proxima_jornada_patrocinio")
    p.dia += 365
    p.est_resolver()
    assert p.est()["temporada"] > 2 and not _eventos(p)
    proxima = p.est()["proxima_jornada_patrocinio"]
    partidos = len(p.est_calendario()[proxima])
    _final(p, proxima)
    p.est_resolver()
    assert _eventos(p) == partidos


def test_sin_patrocinio_o_en_linea_no_se_pagaran_despues(robot):
    p = _empezar(robot)
    p.cfg["patrocinios_juegos"] = "festival"
    _final(p, 0)
    p.est_resolver()
    p.cfg["patrocinios_juegos"] = "todos"
    p.en_servidor = True
    try:
        _final(p, 1)
        p.est_resolver()
    finally:
        p.en_servidor = False
    p.est_resolver()
    assert not _eventos(p)
    _final(p, 2)
    p.est_resolver()
    assert _eventos(p) == len(p.est_calendario()[2])
