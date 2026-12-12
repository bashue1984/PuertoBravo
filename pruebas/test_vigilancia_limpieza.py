"""Ended targets release bug entries without deleting actual stored carriers."""
import pytest

from juego import vigilancia_bugs as V
from pruebas.test_cheats_vigilancia_persistencia import _inicio, _persona, _cargar
from pruebas.test_cheats_misiones_seguimiento import _inicio as _mision


@pytest.mark.parametrize("tipo", ["persona", "vehiculo"])
@pytest.mark.parametrize("fin", ["muerto", "retirado"])
def test_bug_sin_portador_desaparece_y_libera_cupo(robot, tipo, fin):
    p = _inicio(robot)
    q = _persona(p) if tipo == "persona" else p.crear_vehiculo("sedan", *p.pos(), 0, "aparcado")
    r = V.plantar_objetivo(p, q)
    assert r in V.dispositivos(p)
    if fin == "muerto":
        if tipo == "persona":
            p.herir_por_otro(q, q.salud + 1, None)
        else:
            q.muerto = True
    elif tipo == "persona":
        p.personas.remove(q)
    else:
        p.quitar_vehiculo(q)
    assert r not in V.dispositivos(p)
    assert V.fila(p, r["id"]) is None
    V.paso(p, 0)
    assert V.fila(p, r["id"]) is None


def test_bug_vehiculo_realmente_guardado_no_se_borra(robot, tmp_path):
    p = _inicio(robot)
    v = p.crear_vehiculo("sedan", *p.pos(), 0, "aparcado")
    r = V.plantar_objetivo(p, v)
    ficha = p._ficha_garaje(v)
    p.j.garajes.setdefault("prueba", []).append(ficha)
    p.quitar_vehiculo(v)
    assert r in V.dispositivos(p) and V.resolver(p, r["id"]) is None
    p.j.garajes["prueba"].remove(ficha)
    nuevo = p._veh_de_dict(ficha, *p.pos())
    assert V.resolver(p, r["id"]) is nuevo
    assert r in V.dispositivos(p)


def test_bug_en_otro_mapa_sigue_guardado_y_regresa(robot, tmp_path):
    p = _inicio(robot)
    q = _persona(p)
    r = V.plantar_objetivo(p, q)
    origen = p.mundo.id
    p.cambiar_mapa("monteferro", 100., 100.)
    assert r in V.dispositivos(p)
    V.paso(p, .1)
    p = _cargar(robot, p, tmp_path)
    assert V.fila(p, r["id"]) in V.dispositivos(p)
    p.cambiar_mapa(origen, 100., 100.)
    assert V.resolver(p, r["id"]) is not None
    assert V.fila(p, r["id"]) in V.dispositivos(p)


@pytest.mark.parametrize("fin", ["abandono", "fallo", "completada", "paso"])
def test_bug_de_seguimiento_se_retira_al_terminar_su_objetivo(robot, fin):
    p, ms, o = _mision(robot)
    paso = ms["paso"]
    p.atacar()
    r = V.existente(p, o)
    ajeno = _persona(p)
    independiente = V.plantar_objetivo(p, ajeno)
    assert r and independiente
    if fin == "abandono":
        p.abandonar_mision()
    elif fin == "fallo":
        p.fallar_mision("Prueba")
    elif fin == "paso":
        p._paso_hecho()
    else:
        for _ in range(20000):
            if p.mision is not ms or ms["paso"] != paso:
                break
            p.actualizar_mision(.5)
        robot.saltar_dialogos()
        assert p.mision is None and "eo1" in p.completadas
    assert r not in V.dispositivos(p)
    assert independiente in V.dispositivos(p)


def test_cupo_maximo_recicla_objetivo_desaparecido_antes_de_plantar(robot, monkeypatch):
    p = _inicio(robot)
    monkeypatch.setattr(V, "MAX_DISPOSITIVOS", 1)
    q = _persona(p)
    vieja = V.plantar_objetivo(p, q)
    p.personas.remove(q)
    nueva = V.plantar_objetivo(p, _persona(p))
    assert nueva and nueva["id"] != vieja["id"]
    assert V.dispositivos(p) == [nueva]
