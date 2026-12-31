"""Peticiones por necesidades físicas, de salud y de apoyo cotidiano."""
import pygame

from juego import ayuda_bano as AB, ciclo_vida as C, discapacidad, estres_personas as EP, necesidades_npc as N
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_ayuda_bano import _calle, _pedir, _jugador
from pruebas.test_encuentros_bano import _taberna, VERA


def _abrir(robot):
    robot.tecla(pygame.K_i)
    _elegir(robot, "Peticiones de ayuda")


def test_grupo_con_banos_apagados_y_salud_sin_recuperar_dano_de_combate(robot):
    p = _calle(robot)
    p.cfg["ir_al_bano"], p.cfg["estres"] = "no", "fuerte"
    antes = _jugador(p)
    q = _pedir(p, "Pilar", 60)
    b = _pedir(p, "Berta", 70)
    q.hambre, q.sed, b.sueno, b.suciedad = 93, 51, 80, 71
    q.caida_cotidiana = {"tipo": "caida", "resta": 90, "espera": 1440}
    q.salud = 23
    EP.estado(p, q)["estres"] = 80
    p.sis.salud_social.enfermar("artritis", q)
    C.infectar(p, q, grave=True)
    _abrir(robot)
    texto = " ".join(_textos(robot))
    for palabra in ("hambre", "sed", "cansancio", "higiene", "estrés", "atención médica", "lesión"):
        assert palabra in texto
    _elegir(robot, "Ayudar a todos")
    assert q.hambre == q.sed == b.sueno == b.suciedad == 0
    assert (q.ganas_bano, b.ganas_bano) == (60, 70)
    assert q.salud == 23 and q.caida_cotidiana["resta"] == 0
    assert EP.estado(p, q)["estres"] < 80
    assert not C.cuerpo(p, q).get("enfermedad")
    assert p.sis.salud_social.afecciones(q)["artritis"]["medicada"] >= p.dia
    assert _jugador(p) == antes


def test_apoyo_solo_por_hoy_no_borra_la_discapacidad(robot):
    p = _calle(robot)
    p.cfg["discapacidades"] = True
    q = _pedir(p, "Pedro", 0)
    c = C.cuerpo(p, q)
    c["discapacidad"] = {"fisica": {"nivel": 3}, "mental": {"nivel": 2}}
    v, e = discapacidad.movilidad(p, q), discapacidad.factor_estres(p, q)
    _abrir(robot)
    _elegir(robot, "Pedro")
    assert discapacidad.movilidad(p, q) > v and discapacidad.factor_estres(p, q) < e
    assert not AB.peticiones(p)
    assert c["discapacidad"]["mental"]["nivel"] == 2
    c["apoyo_comunitario_dia"] -= 1
    assert len(AB.peticiones(p)) == 1 and discapacidad.movilidad(p, q) == v


def test_no_atiende_una_nueva_necesidad_ni_a_quien_ya_no_esta(robot):
    p = _calle(robot)
    a, b = _pedir(p, "Paz", 0), _pedir(p, "Lucas", 0)
    a.hambre = b.sed = 80
    _abrir(robot)
    a.sed, b.salud = 90, 0
    _elegir(robot, "Ayudar a todos")
    assert (a.hambre, a.sed, b.sed) == (0, 90, 80)


def test_contacto_sin_actor_come_en_el_local(robot):
    p, l = _taberna(robot)
    p.cfg["vida_realista"], p.cfg["ritmo_necesidades"] = True, "realista"
    c = C.social(p, VERA)["cuerpo"]
    c["hambre"] = 73
    N.avanzar(p, 1)
    assert c["hambre"] > 73
    _elegir(robot, "Peticiones de ayuda")
    _elegir(robot, "Vera")
    assert c["hambre"] == 0 and p._local is l
