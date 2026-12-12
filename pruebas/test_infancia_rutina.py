"""La rutina visible espera la siguiente oportunidad, no el siguiente cumpleaños."""
import copy

import pytest

from juego import ciclo_vida as C, infancia_actividades as A
from test_infancia_estado import _base


def test_rutina_detiene_el_calendario_al_siguiente_dia(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    s.iniciar()
    C.cuerpo(p)["edad_dias"] = 10 * C.ANIO
    p.reloj = 14 * 60
    assert s.programar_rutina()
    assert s.datos["avance"]["restante"] == 10 * 60
    assert s.paso_avance()
    assert not s.avanzando and p.dia == 2 and p.reloj == 0
    assert s.edad == pytest.approx(10 + 1 / C.ANIO)
    assert s.datos["asistencias"] == 0


def test_la_rutina_no_salta_el_fin_de_semana(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch)
    s.iniciar()
    C.cuerpo(p)["edad_dias"] = 10 * C.ANIO
    p.dia, p.reloj = 5, 20 * 60
    C.estado(p)["dia"] = p.dia
    assert s.programar_rutina() and s.paso_avance()
    assert p.dia == 6 and p.reloj == 0
    assert s.datos["asistencias"] == 0


@pytest.mark.parametrize("primera", [3, 6, 17])
def test_sin_actividades_se_detiene_en_el_primer_desbloqueo(monkeypatch, primera):
    p, s, _, _, _ = _base(monkeypatch, velocidad=365)
    s.iniciar()
    s.reglas = A.Reglas([
        dict(id="primera", edad_min=primera, edad_max=18, minutos=60),
        dict(id="segunda", edad_min=primera + .5, edad_max=18, minutos=60)])
    assert s.programar_rutina()
    for _ in range(primera + 1):
        if not s.avanzando:
            break
        assert s.paso_avance()
    assert not s.avanzando
    assert s.edad == primera
    assert [a["id"] for a in s.reglas.opciones(s.edad)] == ["primera"]


def test_sin_catalogo_la_rutina_no_pasa_de_la_entrada_adulta(monkeypatch):
    p, s, _, _, _ = _base(monkeypatch, velocidad=365)
    s.iniciar()
    s.reglas = A.Reglas([])
    assert s.programar_rutina()
    for _ in range(19):
        if not s.avanzando:
            break
        assert s.paso_avance()
    assert s.edad == 18 and s.datos["fase"] == "transicion"
    assert not s.avanzando


def test_marmota_no_programa_una_rutina_que_no_puede_avanzar(monkeypatch):
    p, s, activos, _, _ = _base(monkeypatch)
    s.iniciar()
    activos.add("dia_marmota")
    antes = copy.deepcopy(s.datos)
    assert not s.programar_rutina()
    assert s.datos == antes
