"""Esperas explícitas al horario nativo sin gastar premios ni saltar el año."""
import copy

import pytest

from juego import ciclo_vida as C, encuentros as E, menus_infancia as MI
from test_infancia_integracion import nueva, elegir


def preparar(robot, edad=10, dia=1, reloj=0):
    p = nueva(robot)
    C.cuerpo(p)["edad_dias"] = edad * C.ANIO
    p.dia, p.reloj = dia, reloj
    C.estado(p)["dia"] = dia
    p.cfg["horarios"] = "todo"
    p.app.pila[-1].refrescar(False)
    return p


def completar_espera(p):
    for _ in range(9):
        if not p.sis.infancia.avanzando:
            return
        p.app.pila[-1].actualizar(.05)
    raise AssertionError("La espera no terminó en una semana")


def test_fin_de_semana_ofrece_espera_y_no_asiste_hasta_elegir_la_clase(robot):
    p = preparar(robot, dia=6)
    menu = p.app.pila[-1]
    antes = copy.deepcopy((p.dia, p.reloj, p.j.infancia.datos, p.j.hab))
    elegir(p.app, "Ir al colegio")
    espera = p.app.pila[-1]
    assert espera is not menu
    assert (p.dia, p.reloj, p.j.infancia.datos, p.j.hab) == antes
    elegir(p.app, "Esperar a que esta actividad esté disponible")
    assert p.sis.infancia.datos["avance"]["restante"] == 2 * 1440
    completar_espera(p)
    assert (p.dia, p.reloj) == (8, 0) and p.app.pila[-1] is menu
    assert p.j.infancia.datos["asistencias"] == 0 and p.j.infancia.datos["vales"] == 0
    assert p.j.hambre == p.j.sed == p.j.sueno == 0
    assert p.sis.infancia.realizar("colegio")["ok"]
    assert p.j.infancia.datos["asistencias"] == 1


def test_local_cerrado_espera_apertura_real_sin_completar_juego(robot, monkeypatch):
    p = preparar(robot, edad=12)
    menu = p.app.pila[-1]
    abre = E.horario_local(p, p.lugares["centro_civico"])[0] * 60
    assert abre > 0
    elegir(p.app, "Jugar a la memoria")
    assert p.app.pila[-1] is not menu and p.reloj == 0
    elegir(p.app, "Esperar a que esta actividad esté disponible")
    completar_espera(p)
    assert p.reloj == abre and p.dia == 1
    assert p.j.infancia.datos["vales"] == 0
    assert "club_juvenil" not in p.j.infancia.datos.get("actividades_anuales", {})
    monkeypatch.setattr(MI, "pregunta", lambda *a: ("Prueba", ["correcta", "incorrecta"], 0))
    elegir(p.app, "Jugar a la memoria")
    elegir(p.app, "correcta")
    assert p.j.infancia.datos["vales"] == 2


def test_espera_sesion_completa_despues_del_cierre_y_fin_de_semana(robot):
    p = preparar(robot, edad=12, dia=5)
    lugar = p.lugares["centro_civico"]
    _, cierra, _ = E.horario_local(p, lugar)
    p.reloj = cierra * 60 - 30
    assert p.sis.infancia.motivo_lugar("club_juvenil") == "lugar_sin_tiempo"
    assert p.sis.infancia.programar_espera_actividad("club_juvenil")
    completar_espera(p)
    assert p.dia == 8 and E.local_abierto(p, lugar)[0]
    assert p.sis.infancia.motivo_lugar("club_juvenil") == ""
    assert p.j.infancia.datos["vales"] == 0


@pytest.mark.parametrize("caso", ["fin_anio", "edad", "marmota", "sin_lugar"])
def test_espera_no_evade_anio_edad_marmota_ni_lugar_ausente(robot, monkeypatch, caso):
    p = preparar(robot, edad=12, dia=6)
    if caso == "fin_anio":
        p.dia, p.reloj = 365, 1439
        C.estado(p)["dia"] = p.dia
    elif caso == "edad":
        C.cuerpo(p)["edad_dias"] = 18 * C.ANIO - 1
    elif caso == "marmota":
        anterior = p.truco
        monkeypatch.setattr(p, "truco", lambda ident: ident == "dia_marmota" or anterior(ident))
    else:
        p.lugares.pop("centro_civico")
    antes = copy.deepcopy((p.dia, p.reloj, p.j.infancia.datos, p.j.hab))
    assert p.sis.infancia.minutos_hasta_actividad("club_juvenil") is None
    assert not p.sis.infancia.programar_espera_actividad("club_juvenil")
    assert (p.dia, p.reloj, p.j.infancia.datos, p.j.hab) == antes


def test_volver_y_callback_antiguo_no_inician_esperas(robot):
    p = preparar(robot, edad=12)
    menu = p.app.pila[-1]
    elegir(p.app, "Jugar a la memoria")
    callback = p.app.pila[-1].opciones[0].accion
    elegir(p.app, "Volver a tu infancia")
    callback()
    assert p.app.pila[-1] is menu and p.reloj == 0 and not p.sis.infancia.avanzando


def test_espera_guardada_se_reanuda_sin_repetir_los_dias(robot):
    p = preparar(robot, edad=12, dia=6)
    assert p.sis.infancia.programar_espera_actividad("club_juvenil")
    assert p.sis.infancia.paso_avance() and p.sis.infancia.cancelar_avance()
    dia, reloj, edad = p.dia, p.reloj, p.sis.infancia.edad
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = p.app.partida
    assert (q.dia, q.reloj, q.sis.infancia.edad) == (dia, reloj, edad)
    assert q.sis.infancia.datos["avance"]["pausado"]
    elegir(q.app, "Reanudar el avance")
    completar_espera(q)
    assert q.dia == 8 and q.sis.infancia.motivo_lugar("club_juvenil") == ""
    assert q.j.infancia.datos["vales"] == 0 and q.j.infancia.datos["asistencias"] == 0


def test_una_apertura_ya_vigente_no_espera_otra_hora(robot):
    p = preparar(robot, edad=12)
    menu = p.app.pila[-1]
    elegir(p.app, "Jugar a la memoria")
    p.cfg["horarios"] = "apagado"
    antes = p.dia, p.reloj, p.sis.infancia.edad
    elegir(p.app, "Esperar a que esta actividad esté disponible")
    assert p.app.pila[-1] is menu and not p.sis.infancia.avanzando
    assert (p.dia, p.reloj, p.sis.infancia.edad) == antes
    assert p.sis.infancia.minutos_hasta_actividad("club_juvenil") == 0
    assert not p.sis.infancia.programar_espera_actividad("club_juvenil")
