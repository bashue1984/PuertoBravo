"""Cuánto duran los semáforos: la opción, el reloj del mapa y quien lo lee, los datos y el editor, y fijo en un servidor."""
from juego import semaforos as S, tactica
from ayudas import partida
from ayudas.menus import cambiar_opcion


def _cambios(m, segundos):
    """Cuántas veces cambia un cruce en ese tiempo."""
    luces = [m.verde_vertical(1, 1, t / 10) for t in range(int(segundos * 10))]
    return sum(1 for a, b in zip(luces, luces[1:]) if a != b)


def test_la_opcion_cambia_lo_que_dura_cada_luz(robot):
    p = partida(robot)
    c = cambiar_opcion(robot, "semaforos_duracion")
    assert "Movimiento" in c.seccion and "Normas de tráfico" in c.ayuda
    veces = {}
    for modo in S.MODOS:
        p.cfg["semaforos_duracion"] = modo
        p._tiempo(0.05)
        assert p.mundo.segundos_luz == S.AJ(modo)
        veces[modo] = _cambios(p.mundo, 85)
    assert veces == {"corta": 12, "normal": 6, "larga": 4}


def test_el_piloto_y_la_tactica_leen_el_mismo_reloj(robot):
    p = partida(robot, semaforos_duracion="larga")
    p._tiempo(0.05)
    m = p.mundo
    falta = tactica.segundos_cambio(m, p.t)
    assert 0 < falta <= 21
    ahora = m.verde_vertical(2, 2, p.t)
    assert m.verde_vertical(2, 2, p.t + falta - 0.05) is ahora and m.verde_vertical(2, 2, p.t + falta + 0.05) is not ahora


def test_en_un_servidor_van_como_los_suyos(robot):
    p = partida(robot, semaforos_duracion="corta")
    p._tiempo(0.05)
    assert p.mundo.segundos_luz == 7
    p.en_servidor = True
    try:
        assert S.segundos(p) == 14
    finally:
        p.en_servidor = False


def test_los_datos_y_el_editor():
    import json
    import os
    from editor import esquema
    from juego import rutas
    with open(os.path.join(rutas.DATOS, "evolucion.json"), encoding="utf-8") as f:
        d = json.load(f)["semaforos"][0]
    assert set(d) == {cp["k"] for cp in esquema.ESQUEMAS["ajuste_semaforos"]["campos"]}
