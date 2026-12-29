"""El encuentro entrega una aeronave de la partida con los mandos normales y sin trucos."""
import json

import pygame
import pytest

from juego import air_services, alianza_alienigena as A, nave_alienigena as N, vuelo
from pruebas.test_171_calle import _al_descubierto
from pruebas.test_182_trucos import _partida, _elegir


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


def _con_aliados(robot):
    p = _campo(robot)
    x, y = p.pos()
    A.conversion(p)
    assert not N.opciones_flota(p)
    assert N.entregar(p, True, N.PLATILLO)[0] is None
    l = p.lugares["mirador_puerto"]
    p.teletransportar(l.x, l.y)
    assert A.rescatar(p, l.id)
    p.teletransportar(x, y)
    p.app.pila[:] = [p]
    assert len(N.opciones_flota(p)) == len(N.FLOTA)
    return p


@pytest.mark.parametrize("modelo, texto, pista", [
    (N.PLATILLO, "Pedir el platillo volante Centella", False),
    (N.LANZADERA, "Pedir la lanzadera Horizonte", True),
])
def test_flota_despegue_y_carga_con_perfiles_propios(robot, modelo, texto, pista):
    p = _con_aliados(robot)
    A.menu(p)
    _elegir(robot, texto)
    v, = p.mis_vivos()
    assert v.modelo["id"] == modelo and v.modelo is p.modelos[modelo]
    assert not set(N.FLOTA).intersection(p.modelos.keys())
    assert not set(N.FLOTA).intersection(m["id"] for m in p.datos["vehiculos"])
    perfil = vuelo.aeronave(v.modelo)
    assert perfil["pista"] is pista
    assert air_services.network_model_id(p, v) == ("avioneta" if pista else "helicoptero")
    if pista:
        assert perfil["autonomia"] > 1000 and perfil["techo"] > 3000
    else:
        assert perfil["ascenso"] > 20 and perfil["crucero"] > 400
    robot.tecla(pygame.K_f)
    assert p.j.veh is v and not v.motor_apagado
    robot.tecla(pygame.K_d)
    robot.frames(1)
    assert v.fase == "despegue" and v.alt > 0
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = robot.p
    w = q.j.veh
    assert q.es_mio(w) and w.modelo["id"] == modelo and vuelo.aeronave(w.modelo) == perfil
    assert q.j.comunidad.nucleo["naves_recibidas"] == [modelo]
    antes = w.alt
    robot.frames(1)
    assert w.alt > antes


def test_un_regalo_por_modelo_incluso_despues_de_perderlo_y_recargar(robot, monkeypatch):
    p = _con_aliados(robot)
    with monkeypatch.context() as m:
        m.setattr(p, "hacer_mio", lambda *args, **kw: False)
        assert N.entregar(p, True, N.PLATILLO)[0] is None
    assert not p.vehiculos and "naves_recibidas" not in p.j.comunidad.nucleo
    for modelo in N.FLOTA:
        v, _ = N.entregar(p, True, modelo)
        assert v in p.mis_vivos()
        assert N.entregar(p, True, modelo)[0] is None
        p.quitar_vehiculo(v)
        assert N.entregar(p, True, modelo)[0] is None
    assert not p.vehiculos
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = robot.p
    assert q.j.comunidad.nucleo["naves_recibidas"] == list(N.FLOTA)
    for modelo in N.FLOTA:
        assert N.entregar(q, True, modelo)[0] is None
    assert not q.mis_vivos()


def test_pedido_caducado_o_sin_confianza_no_genera_naves_y_la_aurora_sigue_disponible(robot):
    p = _con_aliados(robot)
    a = A.estado(p)
    A.menu(p)
    anterior = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Pedir el platillo volante"))
    a["confianza"] = 50
    _elegir(robot, "Pedir el platillo volante")
    assert not p.mis_vivos()
    a["confianza"] = 100
    anterior.accion()
    assert not p.mis_vivos()
    a["confianza"] = 50
    assert [o.texto for o in N.opciones_flota(p)] == ["Pedir la nave Aurora"]
    assert N.entregar(p, True, N.LANZADERA)[0] is None
    assert N.entregar(p, True, N.ID)[0] is not None
    a["miembros"].clear()
    assert not N.opciones_flota(p)
