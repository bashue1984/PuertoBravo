"""Aeronaves civiles reales, despacho exclusivo y oficio nativo de ambulancia."""
import copy

import pygame
import pytest

from juego import air_services as A, trucos_mundo as TM
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner


def _hospital(robot):
    p = _partida(robot)
    h = next(l for l in p.mundo.lugares.values() if l.tipo == "hospital")
    p.j.x, p.j.y = p.mundo.punto_libre(h.x, h.y)
    p.personas.clear()
    p.app.vuelo_en_pruebas = True
    p.cfg["vuelo_real"] = True
    return p, h


def _step(p, dt):
    p.t += dt
    A.step(p, dt)


def _choose(robot, text):
    m = robot.app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto == text)
    robot.tecla(pygame.K_RETURN)


def test_servicios_aereos_opciones_independientes_y_limites_de_red(robot, monkeypatch):
    p, h = _hospital(robot)
    shared = copy.deepcopy(p.app.datos["vehiculos"])
    _step(p, .1)
    assert not A._state(p)["flights"]
    _poner(p, "helicopteros_medicos")
    _step(p, .1)
    assert set(A._state(p)["flights"]) == {A.MEDICAL}
    assert p.app.datos["vehiculos"] == shared
    monkeypatch.setattr(p.app, "enlace", object())
    _step(p, .1)
    assert not A._state(p)["flights"] and not A.alert_medical(p, h.x, h.y)
    assert A.MODELS[A.MEDICAL] not in p.modelos
    monkeypatch.setattr(p.app, "enlace", None)
    monkeypatch.setattr(p, "online_activo", lambda: True)
    assert not A.alert_medical(p, h.x, h.y)
    monkeypatch.setattr(p, "online_activo", lambda: False)
    monkeypatch.setattr(p, "en_servidor", True)
    assert not A.ensure_models(p) and p.app.datos["vehiculos"] == shared


def test_prensa_vehiculo_fisico_sin_ataque_localizacion_ni_duplicacion(robot):
    p, _ = _hospital(robot)
    _poner(p, "helicopteros_prensa")
    p.poner_busqueda(3)
    robot.frames(2)
    v = A._state(p)["flights"][A.NEWS]["veh"]
    assert v in p.vehiculos and v.modelo["vuela"] and v.alt > 0 and not v.hostil
    assert p.tr_prensa["veh"] is v and p.heli is None
    before = v.x, v.y
    _step(p, 1)
    assert (v.x, v.y) != before and not v.hostil
    assert sum(A.role(q) == A.NEWS for q in p.vehiculos) == 1
    p.limpiar_busqueda(hablar=False)
    robot.frames(2)
    assert v.muerto and v not in p.vehiculos and p.tr_prensa is None
    assert p.tru().get("noticias")


def test_medico_reclama_una_vez_y_respeta_ambulancia_ya_asignada(robot):
    p, h = _hospital(robot)
    _poner(p, "helicopteros_medicos")
    p.cfg["ambulancias"] = False
    p.aviso_ambulancia(h.x, h.y)
    request = A._state(p)["medical_request"]
    assert request is not None and p.ambulancia is None
    p.aviso_ambulancia(h.x, h.y)
    assert A._state(p)["medical_request"] is request
    p.j.estrellas = 3
    _step(p, 1)
    assert request["wait"] == 12
    A.reset(p)
    ground = {"estado": "espera", "x": h.x, "y": h.y, "veh": None}
    p.ambulancia = ground
    assert not A.alert_medical(p, h.x, h.y) and p.ambulancia is ground


def test_medico_aterriza_atencion_finita_sin_resucitar_ni_quitar_pacientes_de_mision(robot):
    p, h = _hospital(robot)
    _poner(p, "helicopteros_medicos")
    dead, story, alive = (Persona("civil", p.j.x, p.j.y) for _ in range(3))
    dead.muerto = story.muerto = True
    story.tag = "paciente_mision"
    p.personas.extend((dead, story, alive))
    assert A.alert_medical(p, p.j.x, p.j.y)
    _step(p, 13)
    flight = A._state(p)["flights"][A.MEDICAL]
    v = flight["veh"]
    v.x, v.y = flight["destination"]
    _step(p, .1)
    _step(p, 5)
    assert flight["phase"] == "attend" and v.alt == 0 and not v.volando
    _step(p, flight["attend"] + .1)
    assert dead not in p.personas and dead.muerto and story in p.personas and alive in p.personas
    assert flight["phase"] == "leave" and not v.hostil
    _step(p, 13)
    assert v.muerto and v not in p.vehiculos and p.ambulancia is None


@pytest.mark.parametrize("camilla", [True, False])
def test_ambulancia_aerea_j_recogida_entrega_pago_y_contrato_reales(robot, camilla):
    p, h = _hospital(robot)
    p.cfg["ambulancia_camilla"] = camilla
    _poner(p, "helicopteros_medicos")
    robot.frames(2)
    v = A._state(p)["flights"][A.MEDICAL]["veh"]
    assert not v.ocupado and v.alt == 0 and not v.cerrado
    p.j.x, p.j.y = v.x, v.y
    p._subir(v, False)
    p.j.ciudadania = 100
    assert p.hon_firmar(p.hon_empleo("emergencias"))
    robot.tecla(pygame.K_j)
    _choose(robot, "Empezar el trabajo de este vehículo")
    job = p.trabajo
    assert job["tipo"] == "ambulancia" and job["veh"] is v and A.MEDICAL not in A._state(p)["flights"]
    target = job["lugar"]
    v.x, v.y = p.mundo.punto_libre(target.x, target.y)
    v.alt, v.fase, v.vel = 12., "vuelo", 0.
    p.actualizar_trabajo(.05)
    assert job["fase"] == "recoger"
    assert p.vuelo_aterrizar(v)
    p._vuelo_toca_tierra(v)
    assert p.j.veh is v and p.trabajo is job
    p.actualizar_trabajo(.05)
    if camilla:
        assert job["fase"] == "recoger" and job.get("camilla") is None
        assert p._parado_en(target)
        robot.tecla(pygame.K_x)
        assert job["fase"] == "recoger" and job["camilla"] == "fuera"
        restante = job["t_camilla"]
        assert restante > 0
        robot.tecla(pygame.K_x)
        assert job["fase"] == "recoger" and job["camilla"] == "fuera"
        assert job["t_camilla"] == restante
        p.actualizar_trabajo(restante + .05)
        assert job["fase"] == "recoger" and job["camilla"] == "lista"
        robot.tecla(pygame.K_x)
        assert job["camilla"] is None
    assert job["fase"] == "llevar"
    hospital = job["lugar"]
    v.x, v.y = hospital.x, hospital.y
    money = p.j.dinero
    services = p.j.stats.get("serv_ambulancia", 0)
    p.actualizar_trabajo(.05)
    if camilla:
        assert job["fase"] == "llevar" and job.get("camilla") is None
        assert p._parado_en(hospital)
        assert p.j.dinero == money and p.j.stats.get("serv_ambulancia", 0) == services
        robot.tecla(pygame.K_x)
        assert job["fase"] == "llevar" and job["camilla"] == "fuera"
        restante = job["t_camilla"]
        assert restante > 0
        p.actualizar_trabajo(restante + .05)
        assert job["fase"] == "llevar" and job["camilla"] == "lista"
        assert p.j.dinero == money and p.j.stats.get("serv_ambulancia", 0) == services
        robot.tecla(pygame.K_x)
    assert p.j.dinero > money and p.j.stats["serv_ambulancia"] == services + 1
    assert p.j.contrato["servicios"] == 1 and job["fase"] == "recoger"
    paid = p.j.dinero
    p.actualizar_trabajo(.05)
    assert p.j.dinero == paid
    saved = p.a_dict()
    p.app.empezar_partida(saved)
    q = robot.p
    assert q.j.veh.modelo["id"] == A.MODELS[A.MEDICAL] and q.j.veh.modelo["trabajo"] == "ambulancia"
    assert q.j.contrato["servicios"] == 1


def test_apagado_y_cambio_de_mapa_conservan_aparato_ocupado_y_altura(robot):
    p, _ = _hospital(robot)
    _poner(p, "helicopteros_prensa")
    p.j.estrellas = 3
    _step(p, .1)
    v = A._state(p)["flights"][A.NEWS]["veh"]
    p._subir(v, True, callar=True)
    before = v.x, v.y, v.alt, v.salud
    p.truco_alternar("helicopteros_prensa")
    A.reset(p)
    _step(p, 1)
    assert p.j.veh is v and v in p.vehiculos and not v.muerto and v.ia is None
    assert (v.x, v.y, v.alt, v.salud) == before and v.alt > 0
    assert A.network_model_id(p, v) == "helicoptero"


def test_dano_civil_usa_incendio_y_explosion_nativos_sin_represalia_policial(robot):
    p, _ = _hospital(robot)
    _poner(p, "helicopteros_prensa")
    p.j.estrellas = 3
    _step(p, .1)
    v = A._state(p)["flights"][A.NEWS]["veh"]
    cargos = p.j.cargos_helicoptero
    p.danar_vehiculo(v, 10, responsable=True)
    assert v.salud == v.salud_max - 10 and not v.hostil
    p.danar_vehiculo(v, v.salud, responsable=True)
    assert v.salud == 0 and v.ardiendo > 0
    _step(p, .1)
    p.actualizar_vehiculos(5)
    assert v.muerto and p.j.cargos_helicoptero == cargos and not v.hostil
    _step(p, .1)
    assert A.NEWS not in A._state(p)["flights"]


def test_servicios_cero_y_colision_de_modelo_no_inventan_naves(robot):
    p, _ = _hospital(robot)
    _poner(p, "helicopteros_medicos")
    assert A.alert_medical(p, *p.pos())
    before = copy.deepcopy(A._state(p)["medical_request"])
    A.step(p, 0)
    assert A._state(p)["medical_request"] == before and not A._state(p)["flights"]
    A.reset(p)
    foreign = dict(p.modelos["helicoptero"], id=A.MODELS[A.MEDICAL], nombre="Modelo de mod")
    p.modelos[A.MODELS[A.MEDICAL]] = foreign
    assert A.ensure_models(p) and p.modelos[A.MODELS[A.MEDICAL]] is foreign
    _step(p, .1)
    assert not A._state(p)["flights"] and not A.alert_medical(p, *p.pos())


def test_prensa_combustible_real_y_pausa_mundial_sin_proteccion_personal_a_npc(robot):
    p, _ = _hospital(robot)
    _poner(p, "helicopteros_prensa")
    p.cfg["vuelo_combustible"] = True
    p.poner_busqueda(3)
    robot.frames(2)
    v = A._state(p)["flights"][A.NEWS]["veh"]
    v.queroseno = 50.
    robot.frames(6, dt=.05)
    assert 0 < v.queroseno < 50
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = 0
    before = v.x, v.y, v.alt, v.queroseno
    robot.frames(5, dt=.05)
    assert (v.x, v.y, v.alt, v.queroseno) == before
    p.truco_alternar("velocidad_mundo")
    _poner(p, "combustible_infinito")
    v.queroseno = 0
    altitude = v.alt
    robot.frames(2, dt=.05)
    assert v.queroseno == 0 and v.alt < altitude
