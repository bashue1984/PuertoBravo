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


@pytest.mark.parametrize("avance", ["dia", "turno", "anio_guardado"])
def test_solo_el_siguiente_anio_devuelve_el_premio(robot, monkeypatch, avance):
    p = preparar(robot, monkeypatch)
    # Próximo al fin de año para probar la frontera nativa sin simular meses ajenos.
    p.dia, p.reloj = 364, 9 * 60
    C.estado(p)["dia"] = p.dia
    jugar(p)
    assert p.j.infancia.datos["vales"] == 4
    if avance == "turno":
        elegir(p.app, "Terminar turno")
        while p.sis.infancia.avanzando:
            p.app.pila[-1].actualizar(.05)
        assert p.dia == 366 and p.reloj == 0
    else:
        assert p.sis.infancia.avanzar((1 if avance == "dia" else 2) * 1440)
    if avance == "anio_guardado":
        p.app.empezar_partida(copy.deepcopy(p.a_dict()))
        p = p.app.partida
    jugar(p)
    premio = 4 if avance == "dia" else 8
    assert p.j.infancia.datos["vales"] == premio
    assert p.j.hab["punteria"] == (3 if avance == "dia" else 6)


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


def test_otro_juego_conserva_el_premio_independiente_del_laser(robot, monkeypatch):
    p = preparar(robot, monkeypatch)
    premio = p.sis.infancia.realizar("recreativos")
    assert premio["ok"] and premio["premios"] > 0
    vales, experiencia, reloj = p.j.infancia.datos["vales"], p.j.hab["punteria"], p.reloj
    jugar(p)
    assert p.j.infancia.datos["vales"] == vales + 4 and p.j.hab["punteria"] == experiencia + 3
    assert p.reloj == reloj + 90
    assert "vales" in robot.dicho()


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
    assert p.j.infancia.datos["vales"] == 4 and p.j.hab["punteria"] == 3

def test_faltar_clase_no_quita_progreso_y_las_salidas_vuelven_manana(robot, monkeypatch):
    p = preparar(robot, monkeypatch)
    p.j.infancia.datos["amistad"] = 21
    habilidades = copy.deepcopy(p.j.hab)
    reloj, dia = p.reloj, p.dia
    resultado = p.sis.infancia.realizar("faltar_clase")
    assert resultado["ok"] and p.reloj == reloj + 360
    assert p.j.infancia.datos["faltas"] == 1
    assert p.j.hab == habilidades and p.j.infancia.datos["amistad"] == 21
    assert p.sis.infancia.realizar("laser_tag")["motivo"] == "sin_salidas"
    assert p.sis.infancia.realizar("colegio")["ok"]
    assert p.sis.infancia.realizar("alimentacion")["ok"]
    assert p.sis.infancia.avanzar(1440 - p.reloj)
    assert p.dia == dia + 1 and not p.sis.infancia.avanzando
    assert p.j.infancia.datos["asistencias"] == 1
    jugar(p)
    assert p.j.infancia.datos["vales"] == 4


def test_ayuda_indica_pendiente_completada_y_cuidado_sin_bloquear_otros(robot, monkeypatch):
    p = preparar(robot, monkeypatch)
    menu = p.app.pila[-1]
    laser = lambda: next(o for o in menu.opciones if o.texto == "Jugar al láser tag supervisado")
    assert "Pendiente este año" in laser().ayuda
    jugar(p)
    assert "Completada este año" in laser().ayuda
    otra = next(o for o in menu.opciones if o.texto == "Ir a los recreativos con tu familiar")
    assert "Pendiente este año" in otra.ayuda
    assert any("Cuidado disponible siempre." in o.ayuda for o in menu.opciones if o.ayuda)
    assert any(o.texto == "Terminar turno" for o in menu.opciones)
    assert all(o.texto != "Avanzar la rutina familiar" for o in menu.opciones)


def test_los_parques_mejoran_forma_solo_al_completar_cada_actividad(robot, monkeypatch):
    p = preparar(robot, monkeypatch)
    p.j.vida_protagonista["forma"] = 10
    p.j.hab["resistencia"] = 0
    for actividad in ("parque", "parque_infantil"):
        r = p.sis.infancia.realizar(actividad, acierto=False)
        assert r["practica"] and p.j.vida_protagonista["forma"] == 10 + p.j.hab["resistencia"]
        assert p.sis.infancia.realizar(actividad)["forma"] == 2
        forma = p.j.vida_protagonista["forma"]
        assert p.sis.infancia.realizar(actividad)["forma"] == 0
        assert p.j.vida_protagonista["forma"] == forma
    assert p.j.vida_protagonista["forma"] == 14 and p.j.hab["resistencia"] == 4
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = p.app.partida
    assert q.j.vida_protagonista["forma"] == 14
    assert q.sis.infancia.realizar("parque_infantil")["forma"] == 0


def test_forma_no_se_concede_si_la_actividad_se_interrumpe_a_los_dieciocho(robot, monkeypatch):
    p = preparar(robot, monkeypatch)
    p.j.vida_protagonista["forma"] = 20
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO - 1
    p.reloj = 1430
    r = p.sis.infancia.realizar("parque")
    assert r["motivo"] == "interrumpida" and p.j.vida_protagonista["forma"] == 20
