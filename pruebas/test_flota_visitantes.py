"""La recompensa del transeúnte se ve y se oye. No sustituye el regalo personal."""
import json

from juego import alianza_alienigena as A, flota_visitantes as F, nave_alienigena as N
from juego.entidades import Persona
from pruebas.test_nave_alienigena import _campo, _con_aliados


def civil(p, metros=8):
    x, y = p.pos()
    q = Persona("civil", x + metros, y, nombre="Eva")
    q.edad = 31
    p.personas.append(q)
    return q


def test_rescate_vuelo_aparcamiento_y_radar(robot):
    p = _campo(robot)
    p.cfg["radar_filtro"] = "vehiculos"
    q = civil(p)
    v = F.entregar(p, q)
    assert v in p.vehiculos and v.modelo["id"] == N.INODORO and not p.es_mio(v)
    assert q.veh is v and v.pasajeros == [q] and q not in p.personas and v.conductor is q
    assert F.entregar(p, q) is None
    salida = v.x, v.y
    F.paso(p, .6)
    assert v.dist(*salida) > 0 and v.alt == 0
    F.paso(p, 3)
    assert v.alt > 0 and v.fase == "vuelo" and v.canal
    assert (q.x, q.y) == (v.x, v.y)
    assert any(x[3] is v and "en marcha" in x[0] for x in p._radar_construir())
    F.paso(p, 30)
    assert v in p.vehiculos and v.alt == 0 and v.fase == "tierra" and v.dist(*salida) >= 6
    assert not v.ocupado and not v.canal and not v.pasajeros and not q.veh and p.personas.count(q) == 1
    assert F.entregar(p, q) is None and not A.estado(p) and not p.mis_vivos()
    assert any(x[3] is v for x in p._radar_construir())


def test_no_gasta_el_regalo_del_jugador_ni_cambia_su_confianza(robot):
    p = _con_aliados(robot)
    antes = json.dumps(A.estado(p), sort_keys=True)
    v = F.entregar(p, civil(p))
    assert v in p.vehiculos and not p.mis_vivos()
    assert json.dumps(A.estado(p), sort_keys=True) == antes
    w, _ = N.entregar(p, True, N.INODORO)
    assert p.mis_vivos() == [w] and w is not v and p.j.comunidad.nucleo["naves_recibidas"] == [N.INODORO]
    assert N.entregar(p, True, N.INODORO)[0] is None


def test_conductor_anterior_y_retirada(robot):
    p = _campo(robot)
    q = civil(p)
    auto = p.crear_vehiculo("sedan", q.x, q.y, 0, None)
    q.veh, auto.conductor, auto.pasajeros = auto, q, [q]
    assert F.entregar(p, q) is None
    assert auto.conductor is q and auto.pasajeros == [q] and q.veh is auto
    otra = civil(p, -8)
    v = F.entregar(p, otra)
    assert v is not None
    F.paso(p, 3)
    p.quitar_vehiculo(v)
    F.paso(p, .1)
    assert not otra.veh and p.personas.count(otra) == 1 and not v.canal
    assert p.vehiculos == [auto] and auto.conductor is q and q.veh is auto


def test_no_se_lleva_al_jugador_si_toma_el_mando(robot):
    p = _campo(robot)
    q = civil(p)
    v = F.entregar(p, q)
    assert v is not None
    F.paso(p, 3)
    p._subir(v, False, callar=True)
    antes = v.x, v.y, v.alt, v.vel, v.fase
    F.paso(p, 30)
    assert p.j.veh is v and v in p.vehiculos and (v.x, v.y, v.alt, v.vel, v.fase) == antes
    assert not q.veh and q in p.personas and q not in v.pasajeros


def test_capacidad_solo_local_y_sin_hueco(robot, monkeypatch):
    p = _campo(robot)
    q = civil(p)
    with monkeypatch.context() as m:
        m.setattr(p, "en_servidor", True)
        assert F.entregar(p, q) is None
    with monkeypatch.context() as m:
        m.setattr(p.mundo, "transitable", lambda x, y: False)
        assert F.entregar(p, q) is None
    assert q in p.personas and not p.vehiculos
    for x in (8, -8, 20, 27, -19, -25):
        F.entregar(p, civil(p, x))
    assert 1 <= len(p.vehiculos) <= 3


def test_vehiculo_de_otro_tras_recargar_no_anula_la_entrega_personal(robot):
    p = _con_aliados(robot)
    v = F.entregar(p, civil(p))
    F.paso(p, 10)
    p._subir(v, True, callar=True)
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    assert p.j.veh.modelo["id"] == N.INODORO
    p.salir_vehiculo()
    assert "naves_recibidas" not in p.j.comunidad.nucleo
    regalo, _ = N.entregar(p, True, N.INODORO)
    assert regalo in p.mis_vivos() and p.j.comunidad.nucleo["naves_recibidas"] == [N.INODORO]
