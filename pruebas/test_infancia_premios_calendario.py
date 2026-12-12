"""Los premios infantiles siguen la fecha del mundo sin impedir volver a jugar."""
import copy

import pytest

from juego import ciclo_vida as C, menus_infancia as MI
from test_infancia_integracion import elegir, nueva


def preparar(robot, monkeypatch):
    p = nueva(robot)
    C.cuerpo(p)["edad_dias"] = 10 * C.ANIO
    p.cfg["horarios"] = "apagado"
    p.j.hab["punteria"] = 0
    monkeypatch.setattr(MI, "pregunta", lambda *a: ("Blanco a la izquierda", ["izquierda", "derecha"], 0))
    p.app.pila[-1].refrescar(False)
    return p


def jugar(p):
    elegir(p.app, "Jugar al láser tag supervisado")
    assert p.app.pila[-1].titulo == "Blanco a la izquierda"
    elegir(p.app, "izquierda")
    assert isinstance(p.app.pila[-1], MI.MenuInfancia)


@pytest.mark.parametrize("avance", ["dia", "anio", "dia_guardado"])
def test_el_premio_vuelve_despues_de_avanzar_la_fecha(robot, monkeypatch, avance):
    p = preparar(robot, monkeypatch)
    jugar(p)
    assert p.j.infancia.datos["vales"] == 4
    dia, edad = p.dia, p.sis.infancia.edad
    if avance == "anio":
        menu = p.app.pila[-1]
        elegir(p.app, "Avanzar la rutina familiar")
        assert p.sis.infancia.avanzando
        for _ in range(365):
            menu.actualizar(.05)
        assert not p.sis.infancia.avanzando
        assert p.dia == dia + 365 and p.sis.infancia.edad == edad + 1
    else:
        assert p.sis.infancia.avanzar(1440)
        assert p.dia == dia + 1
    if avance == "dia_guardado":
        p.app.empezar_partida(copy.deepcopy(p.a_dict()))
        p = p.app.partida
    jugar(p)
    assert p.j.infancia.datos["vales"] == 8
    assert p.j.infancia.datos["actividad_dia"] == p.dia
    assert p.j.hab["punteria"] == 6


def test_repetir_y_recargar_el_mismo_dia_juega_sin_duplicar_premios(robot, monkeypatch):
    p = preparar(robot, monkeypatch)
    jugar(p)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = p.app.partida
    dia, reloj = p.dia, p.reloj
    jugar(p)
    assert (p.dia, p.reloj) == (dia, reloj + 90)
    assert p.j.infancia.datos["vales"] == 4
    assert p.j.hab["punteria"] == 3
    assert "práctica" in robot.dicho()


def test_marmota_repite_la_actividad_pero_conserva_la_fecha_y_el_limite(robot, monkeypatch):
    p = preparar(robot, monkeypatch)
    jugar(p)
    truco = p.truco
    monkeypatch.setattr(p, "truco", lambda ident: ident == "dia_marmota" or truco(ident))
    dia, edad = p.dia, p.sis.infancia.edad
    assert p.sis.infancia.avanzar(1440)
    assert p.dia == dia and p.sis.infancia.edad == edad
    reloj = p.reloj
    jugar(p)
    assert p.reloj == reloj + 90 and p.dia == dia
    assert p.j.infancia.datos["vales"] == 4
    assert p.j.hab["punteria"] == 3


def test_otro_juego_comparte_el_premio_pero_no_bloquea_el_laser(robot, monkeypatch):
    p = preparar(robot, monkeypatch)
    premio = p.sis.infancia.realizar("recreativos")
    assert premio["ok"] and premio["premios"] > 0
    vales, experiencia, reloj = p.j.infancia.datos["vales"], p.j.hab["punteria"], p.reloj
    jugar(p)
    assert p.j.infancia.datos["vales"] == vales and p.j.hab["punteria"] == experiencia
    assert p.reloj == reloj + 90
    assert "práctica" in robot.dicho()


def test_respuesta_antigua_no_cobra_en_otra_fecha_y_un_reto_nuevo_si(robot, monkeypatch):
    p = preparar(robot, monkeypatch)
    jugar(p)
    elegir(p.app, "Jugar al láser tag supervisado")
    responder = p.app.pila[-1].opciones[0].accion
    assert p.sis.infancia.avanzar(1440)
    antes = p.dia, p.reloj, p.j.infancia.datos["vales"], p.j.hab["punteria"]
    responder()
    assert (p.dia, p.reloj, p.j.infancia.datos["vales"], p.j.hab["punteria"]) == antes
    assert isinstance(p.app.pila[-1], MI.MenuInfancia)
    jugar(p)
    assert p.j.infancia.datos["vales"] == 8 and p.j.hab["punteria"] == 6
