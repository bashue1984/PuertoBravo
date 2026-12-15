"""El tiempo real al abrir una partida guardada (tiempo_real.py; aviso en el foro, 1.8.6).

Con el día de tiempo real y la hora del ordenador, se cerraba el juego a las 18:00 del día 60 y, al abrirlo unos segundos
después, eran las 21:15 del día 61. El reloj solo avanzaba hasta la hora del ordenador, sin mirar cuánto había pasado de
verdad: si el reloj del juego iba un poco por delante del ordenador (un instante, o las horas de dormir), daba la vuelta
entera hasta la misma hora del día siguiente. Ahora, al abrir, la hora es la del ordenador y el día avanza los días que
han pasado de verdad desde que se guardó, ni uno más; se dice una vez; y si el juego iba por delante, no vuelve atrás ni
salta un día: se queda y lo dice.

La hora del ordenador se cambia con tiempo_real.ahora, que es de donde la lee el juego."""
import json
import time

import pytest

from juego import tiempo_real
from ayudas import partida


def _lunes(h, m=0, s=0, dias=0):
    """Un instante del lunes 7 de diciembre de 2026 (o de unos días después), en la hora del ordenador."""
    return time.mktime((2026, 12, 7 + dias, h, m, s, 0, 0, -1))


@pytest.fixture
def ordenador(monkeypatch):
    """La hora del ordenador, a mano: reloj["s"] son sus segundos."""
    reloj = {"s": _lunes(18)}
    monkeypatch.setattr(tiempo_real, "ahora", lambda: reloj["s"])
    return reloj


def _guardada(robot, ordenador, reloj_juego, dia, guardada_en):
    """La partida guardada en el día `dia` a las `reloj_juego` (minutos), cuando el ordenador marcaba `guardada_en`."""
    ordenador["s"] = guardada_en
    p = partida(robot, duracion_dia="tiempo_real", reloj_sistema=True)
    p.sis.tiempo_real.hecho = True                                 # la de la prueba ya está en hora: se guarda como se pide
    p.j.stats["tiempo"] = 3600
    p.reloj, p.dia = float(reloj_juego), dia
    d = json.loads(json.dumps(p.a_dict(), default=str))
    d["momento"] = guardada_en
    return d


def _abrir(robot, ordenador, d, cuando):
    ordenador["s"] = cuando
    robot.app.voz.registro.clear()
    robot.app.empezar_partida(d)
    q = robot.app.partida
    cargada = next(t for t in robot.app.voz.registro if t.startswith("Partida cargada"))
    robot.frames(3)
    return q, cargada


def test_abrir_unos_segundos_despues_no_salta_un_dia(robot, ordenador):
    """Lo del foro: guardada a las 18:00 del día 60 con el reloj del juego diez segundos por delante del ordenador; al
    abrir cinco segundos después, sigue siendo el día 60 a las 18:00, sin decir nada."""
    d = _guardada(robot, ordenador, 18 * 60, 60, _lunes(17, 59, 50))
    q, cargada = _abrir(robot, ordenador, d, _lunes(17, 59, 55))
    assert q.dia == 60 and abs(q.reloj - 18 * 60) < 1, (q.dia, q.reloj)
    assert "Son las 6 en punto de la tarde" in cargada
    assert "por delante" not in robot.dicho() and "han pasado" not in robot.dicho()


def test_abrir_horas_despues_pone_la_hora_del_ordenador_y_lo_dice(robot, ordenador):
    d = _guardada(robot, ordenador, 18 * 60, 60, _lunes(18))
    q, cargada = _abrir(robot, ordenador, d, _lunes(21, 15))
    assert q.dia == 60 and abs(q.reloj - (21 * 60 + 15)) < 0.1, (q.dia, q.reloj)
    assert "Son las 9 y 15 de la noche" in cargada                 # «Partida cargada» ya dice la hora buena
    assert "en el juego han pasado 3 horas y 15 minutos desde que guardaste: son las 9 y 15 de la noche del día 60" in robot.dicho()


def test_tras_dias_sin_jugar_pasan_esos_dias_y_el_cuerpo_como_mucho_un_dia(robot, ordenador, monkeypatch):
    d = _guardada(robot, ordenador, 18 * 60, 60, _lunes(18))
    horas = []
    original = type(robot.app.partida).pasar_horas
    monkeypatch.setattr(type(robot.app.partida), "pasar_horas", lambda self, h, dormir=False: (horas.append(h), original(self, h, dormir))[1])
    q, cargada = _abrir(robot, ordenador, d, _lunes(9, dias=3))     # el jueves a las 9 de la mañana
    assert q.dia == 63 and abs(q.reloj - 9 * 60) < 0.1, (q.dia, q.reloj)
    assert "Son las 9 en punto de la mañana" in cargada
    assert "han pasado 2 días y 15 horas desde que guardaste: son las 9 en punto de la mañana del día 63" in robot.dicho()
    assert horas == [tiempo_real.AJ("horas_cuerpo_max")]


def test_tras_dormir_no_vuelve_atras_ni_salta_y_luego_se_pone_en_hora(robot, ordenador):
    """A las 22:00 del día 61 se duerme y se despierta a las 6:00 del día 62, con el ordenador aún a las 22:00: el juego va
    ocho horas por delante. Al abrir enseguida, se queda donde estaba y se dice; al abrir a la mañana siguiente, la hora
    vuelve a ser la del ordenador, en el mismo día 62."""
    d = _guardada(robot, ordenador, 22 * 60, 61, _lunes(22))
    q, _ = _abrir(robot, ordenador, d, _lunes(22))
    q.pasar_horas(8, dormir=True)
    assert q.dia == 62 and abs(q.reloj - 6 * 60) < 0.1               # dormir sigue pasando las ocho horas
    d = json.loads(json.dumps(q.a_dict(), default=str))
    d["momento"] = _lunes(22, 1)
    q, cargada = _abrir(robot, ordenador, d, _lunes(22, 2))
    assert q.dia == 62 and abs(q.reloj - 6 * 60) < 0.1, (q.dia, q.reloj)
    assert "Son las 6 en punto de la mañana" in cargada
    assert "va 7 horas y 58 minutos por delante del de tu ordenador" in robot.dicho()      # guardada a las 22:01, abierta a las 22:02
    d = json.loads(json.dumps(q.a_dict(), default=str))
    d["momento"] = _lunes(22, 3)
    q, cargada = _abrir(robot, ordenador, d, _lunes(9, dias=1))      # el martes a las 9: once horas después
    assert q.dia == 62 and abs(q.reloj - 9 * 60) < 0.1, (q.dia, q.reloj)
    assert "Son las 9 en punto de la mañana" in cargada


def test_avance_y_tiempo_dicho():
    av = tiempo_real.avance
    assert abs(av(18 * 60, 17 * 60 + 59, 0.1) + 1) < 1e-6            # un minuto por delante: no da la vuelta al día
    assert av(18 * 60, 21 * 60 + 15, 0.2) == 195                     # el reloj del juego iba atrasado (los menús lo paran)
    assert av(18 * 60, 18 * 60, 3 * 1440 + 2) == 3 * 1440            # tres días después, a la misma hora: tres días
    assert av(18 * 60, 17 * 60, None) == -60                          # sin saber cuándo se guardó: nunca un día de más
    assert av(18 * 60, 17 * 60, -500) == -60                          # el ordenador con la hora atrasada desde entonces
    t = tiempo_real.tiempo_txt
    assert [t(1), t(40), t(60), t(75), t(195), t(1440), t(1500), t(2 * 1440 + 900)] == [
        "1 minuto", "40 minutos", "1 hora", "1 hora y 15 minutos", "3 horas y 15 minutos", "1 día", "1 día y 1 hora", "2 días y 15 horas"]


def test_sin_la_hora_del_ordenador_el_reloj_sigue_donde_estaba(robot, ordenador):
    d = _guardada(robot, ordenador, 18 * 60, 60, _lunes(18))
    robot.app.cfg["reloj_sistema"] = False
    q, _ = _abrir(robot, ordenador, d, _lunes(9, dias=3))
    assert q.dia == 60 and abs(q.reloj - 18 * 60) < 1
