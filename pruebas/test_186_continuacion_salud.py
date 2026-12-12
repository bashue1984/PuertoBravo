"""Integracion nativa de salud 1.8.6 con cuerpos, inmunidad y continuidad."""
import copy
import random

import pytest

from juego import ciclo_vida as C, continuacion_vida as V, espiritu as E
from pruebas.test_182_trucos import _poner, _enemigo
from pruebas.test_continuacion_vida import preparar
from pruebas.test_herencia_personaje import hijo, elegir


@pytest.mark.parametrize("proteccion", ["invencible", "espiritu"])
def test_hemorragia_existente_no_dana_cuerpo_protegido(robot, proteccion):
    p = preparar(robot)
    p.j.salud = 60
    p.j.heridas.sangra = 20
    p.j.heridas.zonas = {"pierna": p.dia * 1440 + p.reloj}
    if proteccion == "espiritu":
        p.sis.espiritu.desbloquear_1929()
        assert p.sis.espiritu.entrar()
        assert p.sis.heridas.factor_velocidad() == 1
    else:
        _poner(p, proteccion)
    p.sis.heridas._al_tiempo(1, dt=2)
    assert p.j.salud == 60 and p.j.heridas.sangra == 18
    antes = copy.deepcopy(p.j.heridas.zonas)
    assert p.sis.heridas.al_herido(500, p.pos(), random.Random(1)) == 0
    assert p.j.heridas.zonas == antes


@pytest.mark.parametrize("proteccion", ["inmortal", "inmunidad_enfermedades", "espiritu"])
def test_enfermedad_comun_respeta_inmunidad_personal_sin_curar_a_la_familia(robot, proteccion):
    p = preparar(robot)
    sa = p.sis.salud
    assert sa.enfermar("gripe")
    if proteccion == "espiritu":
        p.sis.espiritu.desbloquear_1929()
        assert p.sis.espiritu.entrar()
    else:
        _poner(p, proteccion)
    p.j.familia = {"hijos": [{"nombre": "Elena", "genero": "m", "enfermo": p.dia + 10}]}
    sa._al_dia(p.dia, random.Random(1))
    assert sa.actual() is None and not p.j.salud_vida.enferma
    assert p.j.familia["hijos"][0]["enfermo"] == p.dia + 10
    assert not sa.enfermar("intoxicacion")
    p.dia += 10
    sa._al_dia(p.dia, random.Random(1))
    assert not p.j.familia["hijos"][0].get("enfermo")


@pytest.mark.parametrize("premio", [False, True])
def test_cuerpo_nuevo_limpia_salud_186_y_conserva_seguro_e_historia(robot, premio):
    p = preparar(robot)
    anterior = C.cuerpo(p)["id"]
    p.j.heridas.zonas = {"pierna": 1}
    p.j.heridas.sangra, p.j.heridas.shock = 30, True
    p.j.salud_vida.enferma = {"id": "gripe", "hasta": p.dia + 10}
    p.j.salud_vida.muletas = p.dia + 5
    p.j.salud_vida.seguro = True
    p.j.salud_vida.cicatrices = ["en el brazo"]
    p.j.salud_vida.receta = "gripe"
    p.j.dinero = 4321
    if premio:
        p.sis.espiritu.desbloquear_1929()
        assert p.sis.espiritu.entrar()
        assert p.sis.espiritu.reencarnar()
    else:
        assert p.sis.espiritu.renacer_hospital()
    assert C.cuerpo(p)["id"] != anterior and C.edad(p) == 18
    assert not p.j.heridas.zonas and not p.j.heridas.sangra and not p.j.heridas.shock
    assert not p.j.salud_vida.enferma and not p.j.salud_vida.muletas
    assert p.j.salud_vida.seguro and p.j.salud_vida.cicatrices == ["en el brazo"]
    assert p.j.salud_vida.receta == "gripe" and p.j.dinero == 4321


@pytest.mark.parametrize("letal", [False, True])
def test_noqueo_nativo_y_espiritu_letal_son_compatibles(robot, letal):
    p = preparar(robot)
    p.cfg["noquear"] = "todos"
    q = _enemigo(p, p.j.x + 1, p.j.y, 20)
    q.tag = None
    p.sis.noqueo.golpe = p.armas_d["punos"]
    assert p.sis.noqueo.golpe["noquea"]
    if letal:
        _poner(p, "espiritu_letal")
        p.tru()["espiritu"] = 100
    p.danar_persona(q, 200)
    assert q.muerto is letal
    assert (getattr(q, "ko", 0) > 0) is not letal


def test_espiritu_no_es_detenido_por_entrada_directa(robot):
    p = preparar(robot)
    p.sis.espiritu.desbloquear_1929()
    assert p.sis.espiritu.entrar()
    p.j.estrellas, p.j.puntos_busqueda = 5, 100
    antes = p.j.dinero, p.j.stats["detenciones"], p.pos()
    p.detener(sin_trato=True)
    assert (p.j.dinero, p.j.stats["detenciones"], p.pos()) == antes
    assert E.en_espiritu(p) and not p.transicion


def test_muerte_natural_en_sueno_despierta_sin_renovar_cuerpo_real(robot):
    p = preparar(robot, suenos_huella="nada")
    ident = C.cuerpo(p)["id"]
    p.j.dinero = 5678
    assert p.sis.suenos_noche.sonar("tiroteo_plaza", modo="jugar")
    s = robot.p
    assert s is not p
    s.j.salud = 0
    assert V.natural(s)
    robot.frames(3)
    r = robot.p
    assert r is not s and C.cuerpo(r)["id"] == ident and r.j.dinero == 5678
    assert r.j.stats["muertes"] == 0


def test_heredero_no_hereda_enfermedad_heridas_ni_muletas_186(robot):
    p = preparar(robot)
    hijo(p)
    p.j.heridas.zonas = {"pierna": 1}
    p.j.heridas.sangra = 30
    p.j.salud_vida.enferma = {"id": "gripe", "hasta": p.dia + 10}
    p.j.salud_vida.muletas = p.dia + 5
    p.j.salud = 0
    p.morir()
    elegir(robot, "Continuar como Elena")
    robot.saltar_dialogos()
    assert p.j.nombre == "Elena" and not p.j.heridas.zonas and not p.j.heridas.sangra
    assert not p.j.salud_vida.enferma and not p.j.salud_vida.muletas


def test_observador_no_escala_golpe_al_intentar_atacar_rendido(robot):
    p = preparar(robot)
    p.sis.espiritu.desbloquear_1929()
    assert p.sis.espiritu.entrar()
    p.j.estrellas, p.j.puntos_busqueda = 3, 50
    pd = p._pd_empezar(None)
    p.rendido = True
    p.atacar()
    assert pd["letal"] is None and not p.j.stats.get("golpes_letales")
