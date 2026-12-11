"""La inmortalidad permite crecer hasta la adultez sin acumular edad pendiente."""
from types import SimpleNamespace

import pytest

from juego import ciclo_vida as C


def _partida(edad=0, inmortal=True):
    activos = {"inmortal"} if inmortal else set()
    p = SimpleNamespace(
        dia=1, j=SimpleNamespace(ciclo_vida={}),
        cfg={"vida_realista": True, "velocidad_edad": 1.0,
             "brotes_ficticios": False, "brotes_delictivos": False},
        app=SimpleNamespace(enlace=None), en_servidor=False,
        online_activo=lambda: False, es_anfitrion=lambda: False,
        truco=lambda nombre: nombre in activos,
    )
    e = C.estado(p)
    e["jugador"].update(edad_dias=edad * C.ANIO, limite_dias=200 * C.ANIO)
    return p, activos, e["jugador"]


def _avanzar_cuerpo(p, cuerpo, dias, jugador=True):
    e = C.estado(p)
    e["tiempo_edad"] += dias
    e["tiempo_salud"] += dias
    C._edad_dia(p, cuerpo, dias, jugador=jugador)


@pytest.mark.parametrize("edad,dias,esperada", [
    (0, 1, 1 / C.ANIO),
    (12, C.ANIO, 13),
    (17.5, C.ANIO, 18),
    (0, 100 * C.ANIO, 18),
    (18, C.ANIO, 18),
    (37, 100 * C.ANIO, 37),
    (92, 100 * C.ANIO, 92),
])
def test_inmortal_crece_hasta_dieciocho_sin_rejuvenecer(edad, dias, esperada):
    p, _, c = _partida(edad)
    _avanzar_cuerpo(p, c, dias)
    assert c["edad_dias"] == pytest.approx(esperada * C.ANIO)
    assert c["marca"] == C.estado(p)["tiempo_edad"]
    assert c["marca_salud"] == C.estado(p)["tiempo_salud"]
    assert not c.get("agonia") and not c["muerto"]
    # Procesar de nuevo el mismo instante no vuelve a añadir el intervalo.
    C._edad_dia(p, c, dias, jugador=True)
    assert c["edad_dias"] == pytest.approx(esperada * C.ANIO)


@pytest.mark.parametrize("edad", [0, 17, 18, 45])
def test_crecer_inmortal_conserva_la_proteccion_de_enfermedad_y_muerte(edad):
    p, _, c = _partida(edad)
    c.update(enfermedad={"grave": True, "dias": 20, "duracion": 1},
             agonia={"causa": "enfermedad", "restante": 1}, limite_dias=1)
    _avanzar_cuerpo(p, c, 10 * C.ANIO)
    assert c["enfermedad"] == {}
    assert "agonia" not in c
    assert not c["muerto"]


def test_activar_inmortalidad_no_resucita_un_cuerpo_muerto():
    p, _, c = _partida(10)
    c["muerto"] = True
    _avanzar_cuerpo(p, c, C.ANIO)
    assert c["muerto"]
    assert c["edad_dias"] == 10 * C.ANIO


def test_desactivar_inmortalidad_no_recupera_los_anios_descartados(monkeypatch):
    monkeypatch.setattr(C.random, "random", lambda: 1.0)
    p, activos, c = _partida(17)
    _avanzar_cuerpo(p, c, 20 * C.ANIO)
    assert c["edad_dias"] == 18 * C.ANIO
    activos.clear()
    _avanzar_cuerpo(p, c, 1)
    assert c["edad_dias"] == 18 * C.ANIO + 1


def test_sin_inmortalidad_el_crecimiento_no_se_limita_a_dieciocho(monkeypatch):
    monkeypatch.setattr(C.random, "random", lambda: 1.0)
    p, _, c = _partida(17, inmortal=False)
    _avanzar_cuerpo(p, c, 3 * C.ANIO)
    assert c["edad_dias"] == 20 * C.ANIO


def test_inmortalidad_del_jugador_no_congela_la_edad_de_otras_personas(monkeypatch):
    monkeypatch.setattr(C.random, "random", lambda: 1.0)
    p, _, _ = _partida(15)
    c = C.nuevo_cuerpo(p, edad=17)
    _avanzar_cuerpo(p, c, 3 * C.ANIO, jugador=False)
    assert c["edad_dias"] == 20 * C.ANIO


def test_calendario_inmortal_respeta_velocidad_y_apagado_sin_atrasos(monkeypatch):
    p, _, c = _partida(12)
    monkeypatch.setattr(C, "_registros", lambda partida: [(None, c, None)])
    monkeypatch.setattr(C.random, "random", lambda: 1.0)
    p.cfg["velocidad_edad"] = 12
    p.dia += 1
    C.dia(p)
    assert c["edad_dias"] == 12 * C.ANIO + 12
    p.cfg["vida_realista"] = False
    p.dia += 365
    C.dia(p)
    assert c["edad_dias"] == 12 * C.ANIO + 12
    p.cfg["vida_realista"] = True
    p.dia += 1
    C.dia(p)
    assert c["edad_dias"] == 12 * C.ANIO + 24


def test_marmota_conserva_la_edad_inmortal_mientras_el_dia_no_cambia(monkeypatch):
    p, activos, c = _partida(17)
    monkeypatch.setattr(C, "_registros", lambda partida: [(None, c, None)])
    monkeypatch.setattr(C.random, "random", lambda: 1.0)
    activos.add("dia_marmota")
    for _ in range(3):
        C.dia(p)
    assert c["edad_dias"] == 17 * C.ANIO
    activos.remove("dia_marmota")
    p.dia += 1
    C.dia(p)
    assert c["edad_dias"] == 17 * C.ANIO + 1
