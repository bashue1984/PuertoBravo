"""El encuentro entrega una aeronave de la partida con los mandos normales y sin trucos."""
import json

import pygame

from juego import air_services, nave_alienigena as N, vuelo
from pruebas.test_171_calle import _al_descubierto
from pruebas.test_182_trucos import _partida


def _campo(robot):
    p = _partida(robot, trucos=False, vuelo_real=True, motor_al_subir=True, piloto_gps=False)
    robot.app.vuelo_en_pruebas = True
    _al_descubierto(p)
    return p


def test_sin_amistad_en_red_o_sin_hueco_no_hay_entrega(robot, monkeypatch):
    p = _campo(robot)
    assert N.entregar(p, False)[0] is None
    with monkeypatch.context() as m:
        m.setattr(p, "en_servidor", True)
        assert N.entregar(p, True)[0] is None
    with monkeypatch.context() as m:
        m.setattr(p.mundo, "transitable", lambda x, y: False)
        assert N.entregar(p, True)[0] is None
    assert not p.vehiculos and not p.mis_vivos()


def test_entrega_fuera_de_catalogos_subir_despegar_y_recargar_en_vuelo(robot):
    p = _campo(robot)
    ids = set(p.modelos)
    v, aviso = N.entregar(p, True)
    assert v in p.mis_vivos() and v.propio and not v.cerrado and v.nombre in aviso
    assert p.j.veh is None and v.dist(*p.pos()) <= 5.5 and v.fase == "tierra"
    assert N.entregar(p, True)[0] is None and p.mis_vivos() == [v]
    assert N.ID not in ids and set(p.modelos) == ids
    assert all(m["id"] != N.ID for m in p.datos["vehiculos"])
    assert p.modelos[N.ID] is v.modelo and not vuelo.aeronave(v.modelo)["pista"]
    assert air_services.network_model_id(p, v) == "helicoptero"
    robot.tecla(pygame.K_f)
    assert p.j.veh is v and not v.motor_apagado
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert v.fase == "despegue" and v.alt > 0 and not v.vel
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = robot.p
    w = q.j.veh
    assert q.es_mio(w) and w.modelo["id"] == N.ID and w.fase == "despegue"
    altura = w.alt
    robot.frames(1)
    assert w.alt > altura


def test_una_sola_nave_entre_calle_hangar_y_otras_localidades(robot):
    p = _campo(robot)
    v, _ = N.entregar(p, True)
    v.nombre, v.queroseno = "Estrella", 62
    aeropuerto = p.lug("puerto_bravo_aeropuerto")
    p.hangar(aeropuerto, crear=True)
    v.x, v.y = aeropuerto.x, aeropuerto.y
    assert p.hangar_guardar(aeropuerto, v, callar=True)
    assert v not in p.vehiculos and N.entregar(p, True)[0] is None
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = robot.p
    (lugar, _, ficha), = q.hangares_naves()
    assert ficha["modelo"] == N.ID and N.entregar(q, True)[0] is None
    w = q.hangar_sacar(lugar, ficha)
    assert q.es_mio(w) and w.modelo["id"] == N.ID and w.modelo["vuela"]
    assert w.nombre == "Estrella" and w.queroseno == 62
    q.mis_al_cambiar_mapa()
    q.quitar_vehiculo(w)
    assert any(d["modelo"] == N.ID for d in q.mis_lejos)
    assert N.entregar(q, True)[0] is None
