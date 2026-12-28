"""Los refuerzos acuden al perímetro. No duplican el módulo ni adelantan el reloj."""
import copy

import pygame
import pytest

from juego import combate, policia_mapa as PM, refuerzos_penal as R
from pruebas.test_182_trucos import _elegir, _poner
from pruebas.test_vinculos_encuentros import _social
from pruebas.test_poblacion_prision import entrar_modulo, guardias


def penal(robot):
    p, s = entrar_modulo(robot)
    p.cfg["sin_policia"] = False
    p.cfg["unidades_especiales"] = True
    p.cfg["permitir_trucos"] = False
    p.cfg["dificultad"] = "normal"
    return p, s, guardias(s)[0]


@pytest.mark.parametrize("en_plano", [False, True])
def test_cerco_real_en_la_calle_sin_duplicar_ni_alterar_la_condena(robot, en_plano):
    p, s, g = penal(robot)
    reloj = (p.dia, p.reloj, p.t)
    ingreso = copy.deepcopy(p.jus_preso())
    interior = list(s.gente)
    exteriores = list(p.personas)
    pos = p.pos()
    if en_plano:
        with s.contexto():
            assert R.permitido(p)
            mensaje = R.movilizar(p, g.prision_id)
            assert p.mundo is s.mundo and p.personas == interior
            assert not p.vehiculos
    else:
        mensaje = R.movilizar(p, g.prision_id)
    assert g.nombre in mensaje and "militar" in mensaje
    assert (p.dia, p.reloj, p.t) == reloj and p.pos() == pos
    assert p.jus_preso() == ingreso and s.gente == interior and p.personas == exteriores
    assert p.j.estrellas == PM.tope_nivel(p.mundo)
    cerco = [v for v in p.vehiculos if v.ia == "policia" and v.hostil]
    assert len(cerco) >= PM.con_densidad(p.mundo, combate.PATRULLAS[p.j.estrellas])
    ejercito = [v for v in cerco if getattr(v, "refuerzo_penal", False)]
    assert len(ejercito) == 1
    v = ejercito[0]
    assert v.agentes["arma"] in p.armas_d
    assert v.modelo["id"] == "fs_blindado" and v.agentes["arma"] == "fs_fusil"
    anteriores = list(p.vehiculos)
    R.movilizar(p, guardias(s)[1].prision_id)
    assert p.vehiculos == anteriores
    # El transporte realmente desembarca una patrulla ante una fuga, no es decoración.
    v.x, v.y = p.pos()
    v.vel = 0.
    p._ia_patrulla(v, 0., .1)
    soldados = [q for q in p.personas if getattr(q, "coche", None) is v]
    assert len(soldados) == v.agentes["ocupantes"]
    assert all(q.hostil and q.arma == "fs_fusil" and q not in s.gente for q in soldados)


@pytest.mark.parametrize("opcion", ["sin_policia", "sin_busqueda", "en_servidor", "sin_jurisdiccion"])
def test_no_se_salta_exenciones(robot, opcion):
    p, s, g = penal(robot)
    if opcion == "sin_policia":
        p.cfg["sin_policia"] = True
    elif opcion == "sin_busqueda":
        p.cfg["permitir_trucos"] = True
        _poner(p, "sin_busqueda")
    elif opcion == "en_servidor":
        p.en_servidor = True
    else:
        p.mundo.perfil_policia = PM.perfil(False)
    antes = list(p.vehiculos)
    assert not R.permitido(p)
    assert R.movilizar(p, g.prision_id)
    assert p.vehiculos == antes and not p.j.puntos_busqueda and not p.j.estrellas


def test_no_suplanta_guardias_ni_impone_unidades_especiales(robot):
    p, s, g = penal(robot)
    assert R.movilizar(p, next(q.prision_id for q in s.gente if not q.prision_guardia))
    assert not p.j.puntos_busqueda
    p.cfg["unidades_especiales"] = False
    p.cfg["permitir_trucos"] = True
    _poner(p, "armas_limpias")
    assert R.permitido(p)
    R.movilizar(p, g.prision_id)
    assert p.j.estrellas and any(v.hostil for v in p.vehiculos if v.ia == "policia")
    assert not any(getattr(v, "refuerzo_penal", False) for v in p.vehiculos)


def test_reintenta_accesos_a_la_calzada_sin_perder_patrullas(robot, monkeypatch):
    p, s, g = penal(robot)
    llegar = p._punto_llegada
    tope = PM.con_densidad(p.mundo, combate.PATRULLAS[PM.tope_nivel(p.mundo)])
    llamadas = []

    def acceso(x, y):
        llamadas.append(1)
        if len(llamadas) in (1, tope + 2):
            return None
        return llegar(x, y)

    monkeypatch.setattr(p, "_punto_llegada", acceso)
    R.movilizar(p, g.prision_id)
    assert len([v for v in p.vehiculos if v.ia == "policia" and v.hostil]) == tope + 1


def test_guardia_retirado_y_reanudacion_no_crean_copias(robot):
    p, s, g = penal(robot)
    s.gente.remove(g)
    R.movilizar(p, g.prision_id)
    assert not p.j.puntos_busqueda
    ident = guardias(s)[0].prision_id
    R.movilizar(p, ident)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    s = p.app.pila[-1]
    R.movilizar(p, ident)
    R.movilizar(p, ident)
    assert len([v for v in p.vehiculos if getattr(v, "refuerzo_penal", None)]) == 1
    assert len({q.prision_id for q in s.gente}) == len(s.gente)
    assert not any(q in p.personas for q in s.gente)


def test_alarma_real_desde_la_puerta_bloquea_antes_de_gastar(robot):
    p, s, g = penal(robot)
    _social(p)
    s.ronda = False
    p.j.objetos["ganzua"] = 2
    p.relacion("prision:" + g.prision_id).update(afinidad=78, vinculo_penal="despecho")
    puerta = s.mundo.plano.por_id["principal"]
    s.xy = puerta["x"], puerta["y"]
    robot.tecla(pygame.K_RETURN)
    assert not p.j.estrellas and not any(q.hostil for q in guardias(s))
    _elegir(robot, "Forzar la cerradura")
    assert p.j.objetos["ganzua"] == 2 and not s.ingreso.get("puerta_forzada")
    assert p.app.pila[-1] is s and p.jus_preso() is s.ingreso
    assert all(q.hostil for q in guardias(s))
    assert p.j.estrellas == 5
    assert len([v for v in p.vehiculos if getattr(v, "refuerzo_penal", None)]) == 1
