"""Terminar turno vive el resto del año nativo con cuidados, sin premios gratuitos."""
import copy

import pytest

from juego import ciclo_vida as C, infancia_actividades as A
from juego.estado_infancia import EstadoInfancia
from test_infancia_estado import _base


def terminar(s):
    for _ in range(366):
        if not s.avanzando:
            return
        assert s.paso_avance()
    raise AssertionError("El turno no terminó en un año")


@pytest.mark.parametrize("dia,reloj,siguiente", [(1, 840, 366), (100, 1200, 366),
                                              (365, 1430, 366), (366, 0, 731)])
def test_terminar_turno_llega_al_siguiente_anio_y_cuida(monkeypatch, dia, reloj, siguiente):
    p, s, _, npc, _ = _base(monkeypatch)
    s.iniciar()
    C.cuerpo(p)["edad_dias"] = 10 * C.ANIO
    p.dia, p.reloj = dia, reloj
    C.estado(p)["dia"] = dia
    assert A.DIAS_ANIO == C.ANIO
    assert s.programar_rutina()
    assert s.datos["avance"]["restante"] == (siguiente - dia) * 1440 - reloj
    assert s.datos["avance"]["cuidado"] and not s.datos["avance"]["rutina"]
    terminar(s)
    assert (p.dia, p.reloj) == (siguiente, 0)
    assert s.edad == pytest.approx(10 + (siguiente - dia) / C.ANIO)
    assert npc["edad_dias"] == 30 * C.ANIO + siguiente - dia
    assert s.datos["asistencias"] == 0 and s.datos["vales"] == 0
    assert p.j.hambre == p.j.sed == p.j.sueno == 0
    assert s.datos["dias_cuidados"] == siguiente - dia
    assert not s.datos.get("actividades_anuales")


@pytest.mark.parametrize("velocidad", [.1, 1, 12])
def test_turno_respeta_la_velocidad_y_se_detiene_a_los_dieciocho(monkeypatch, velocidad):
    p, s, _, npc, _ = _base(monkeypatch, velocidad=velocidad)
    s.iniciar()
    C.cuerpo(p)["edad_dias"] = 17 * C.ANIO
    assert s.programar_rutina()
    terminar(s)
    dias = p.dia - 1
    assert s.edad == pytest.approx(min(18, 17 + dias * velocidad / C.ANIO))
    assert npc["edad_dias"] == pytest.approx(30 * C.ANIO + dias * velocidad)
    assert p.dia <= 366 and not s.avanzando
    assert s.datos["fase"] == ("transicion" if velocidad >= 1 else "infancia")


def test_pausar_guardar_y_reanudar_el_turno_no_repite_tiempo(monkeypatch):
    p, s, activos, npc, _ = _base(monkeypatch)
    s.iniciar()
    assert s.programar_rutina() and s.paso_avance()
    restante, dia, reloj, edad = s.datos["avance"]["restante"], p.dia, p.reloj, s.edad
    assert s.cancelar_avance() and not s.paso_avance()
    guardado = EstadoInfancia()
    guardado.de_dict(copy.deepcopy(p.j.infancia.a_dict()))
    p.j.infancia = guardado
    assert s.datos["avance"]["pausado"] and s.datos["avance"]["restante"] == restante
    assert (p.dia, p.reloj, s.edad) == (dia, reloj, edad)
    s.datos["avance"]["pausado"] = False
    terminar(s)
    assert p.dia == 366 and p.reloj == 0 and s.edad == 1
    assert npc["edad_dias"] == 31 * C.ANIO and s.datos["dias_cuidados"] == 365


def test_marmota_no_programa_y_pausa_un_turno_en_curso(monkeypatch):
    p, s, activos, _, _ = _base(monkeypatch)
    s.iniciar()
    activos.add("dia_marmota")
    antes = copy.deepcopy(s.datos)
    assert not s.programar_rutina() and s.datos == antes
    activos.clear()
    assert s.programar_rutina() and s.paso_avance()
    antes = p.dia, p.reloj, s.edad, s.datos["avance"]["restante"]
    activos.add("dia_marmota")
    assert not s.paso_avance() and s.datos["avance"]["pausado"]
    assert (p.dia, p.reloj, s.edad, s.datos["avance"]["restante"]) == antes


def test_el_turno_se_interrumpe_por_muerte_y_conserva_tiempo_pendiente(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    s.iniciar()
    C.cuerpo(p)["agonia"] = {"causa": "vejez", "restante": 2, "sonido": -1}
    assert s.programar_rutina() and s.paso_avance()
    assert C.cuerpo(p)["muerto"] and p.reloj == 542
    assert s.datos["avance"]["pausado"] and not s.paso_avance()
