"""El paso por el hielo no mata, borra pertenencias ni convierte un recuerdo en otro rescate."""
import json

import pygame
import pytest

from juego import ciclo_vida as C, combate_espiritus as B, espiritu_estado as E, fuego_creacion as F
from juego import karma_vidas as K, ultratumba as U
from juego.menus import Dialogo
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_182_trucos import _poner
from pruebas.test_ultratumba import _abrir, _ir


def _frase(robot, nombre):
    return next(o for o in robot.app.pila[-1].opciones if o.texto.startswith(nombre))


@pytest.mark.parametrize("proteccion", ["ninguna", "invencible", "invulnerable"])
def test_paso_con_y_sin_proteccion(robot, proteccion):
    p, s = _abrir(robot, con_trucos=proteccion == "invencible")
    if proteccion == "invencible":
        _poner(p, "invencible")
    p.cfg["invulnerable"] = proteccion == "invulnerable"
    antes = C.cuerpo(p)["id"], E.en_espiritu(p), p.mundo, p.pos(), p.j.salud, p.j.dinero, p.j.estrellas
    for _ in range(10):
        K.registrar(p, acto="muerte")
        K.registrar(p, acto="ayuda")
        K.avanzar(p, 365)
    assert K.destino(p) == "infierno" and K.riesgo(p)
    e = U.consultar(p)
    e["influencia"] = "emocional"
    p.mv()["estres"] = 90
    p.mv()["secuelas"].update(temblor=80, insomnio=80, sangre_fria=80)
    _ir(robot, s, 9)
    assert not e.get("visitante")
    antigua = _frase(robot, "Entrar en los Yermos")
    antigua.accion()
    assert isinstance(robot.app.pila[-1], Dialogo)
    assert s.reino == "cielo" and s.pos == s.puntos[9]
    visitante = e["visitante"]
    r = visitante["creacion"]
    assert visitante["fuerza"] == 100 and r["deuda"] == 30
    if proteccion == "ninguna":
        assert r["inicio"] > r["hielo"] > r["fuego"] > 0
    else:
        assert r["inicio"] == r["hielo"] == r["fuego"] == 100
    assert K.balance(p) == 10 and K.riesgo(p) == 0 and K.destino(p) != "infierno"
    assert "influencia" not in e and p.mv()["estres"] == 0
    assert p.mv()["secuelas"] == {"sangre_fria": 80}
    assert e["auxilios"] == 0 and not e.get("bajas")
    for _ in range(4):
        robot.tecla(pygame.K_RETURN)
    assert "patada" in robot.dicho() and "puerta trasera" in robot.dicho()
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is s
    K.registrar(p, acto="robo")
    assert K.balance(p) == 8
    antigua.accion()
    robot.tecla(pygame.K_j)
    _elegir(robot, "Recordar el paso")
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    assert K.balance(p) == 8 and p.app.pila[-1] is s
    robot.tecla(pygame.K_m)
    _elegir(robot, "Regresar al mundo")
    assert (C.cuerpo(p)["id"], E.en_espiritu(p), p.mundo, p.pos(), p.j.salud, p.j.dinero, p.j.estrellas) == antes
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    assert U.consultar(p)["visitante"]["creacion"] == r and K.balance(p) == 8 and not K.riesgo(p)


def test_testigo_y_acompanante_no_cobran_dos_veces(robot):
    p, s = _abrir(robot)
    e = U.consultar(p)
    a = e["almas"]["eco:cristiana"]
    a.update(enemiga=True, rebelde=True, prefiere_paz=False)
    b = e["almas"]["eco:musulmana"]
    b["rebelde"] = False
    assert U.auxilio(p, "eco:musulmana", "escuchar")
    assert U.influye(p, "eco:cristiana")
    e["influencia"] = "espiritual"
    _ir(robot, s, 9)
    _elegir(robot, "Presenciar la entrada voluntaria de Alba")
    robot.tecla(pygame.K_ESCAPE)
    assert a["reino"] == "cielo" and not a["enemiga"] and not a["rebelde"]
    assert a["fuerza"] == 100 and not U.influye(p, "eco:cristiana")
    assert e["influencia"] == "espiritual" and not e["auxilios"] and K.balance(p) == 0
    assert s.reino == "infierno" and s.pos == s.puntos[9]
    robot.tecla(pygame.K_j)
    assert not any("Alba" in t for t in _textos(robot))
    _elegir(robot, "Acompañar a Joel")
    robot.tecla(pygame.K_ESCAPE)
    assert not F.atravesar(p, "eco:musulmana")
    assert b["reino"] == "cielo" and b["creacion"] and e["auxilios"] == 1 and K.balance(p) == 2
    robot.tecla(pygame.K_m)
    _elegir(robot, "Viajar al Cielo")
    _ir(robot, s, 9)
    _elegir(robot, "Seguir las huellas de Alba")
    assert s.destino == 1
    _ir(robot, s, 1)
    _elegir(robot, "Preguntar a Alba")
    assert a["reino"] == "espera"


def test_volver_del_borde_y_saltar_el_relato(robot):
    p, s = _abrir(robot)
    e = U.consultar(p)
    _ir(robot, s, 9)
    antigua = _frase(robot, "Entrar en los Yermos")
    robot.tecla(pygame.K_ESCAPE)
    antigua.accion()
    assert not e.get("visitante") and s.reino == "infierno"
    robot.tecla(pygame.K_j)
    _elegir(robot, "Entrar en los Yermos")
    robot.tecla(pygame.K_ESCAPE)
    assert s.reino == "cielo" and robot.app.pila[-1] is s
    robot.tecla(pygame.K_m)
    _elegir(robot, "Reencarnar desde aquí")
    _elegir(robot, "Sí, reencarnar")
    assert C.edad(p) == 18 and U.consultar(p)["visitante"]["creacion"]


@pytest.mark.parametrize("reino", ["cielo", "infierno"])
def test_ninguna_manifestacion_divina_es_un_blanco(robot, reino):
    p, s = _abrir(robot, reino, con_trucos=True)
    _poner(p, "todos_hechizos")
    e = U.consultar(p)
    antes = json.dumps(e["almas"], sort_keys=True), list(p.personas), p.j.salud
    _ir(robot, s, 7)
    if reino == "cielo":
        _elegir(robot, "Hablar con la Diosa")
        _elegir(robot, "Hablar con Dios Padre")
    else:
        _elegir(robot, "Escuchar a la serpiente")
    _elegir(robot, "Preguntar por el propósito")
    assert not any(t.startswith("Combatir") for t in _textos(robot))
    for ident in ("testamento", "serpiente", "madre", "padre", "trono"):
        assert not B.atacar(p, ident) and not F.atravesar(p, ident)
    assert (json.dumps(e["almas"], sort_keys=True), list(p.personas), p.j.salud) == antes
    _elegir(robot, "Pedir que te lleven")
    assert s.reino == "infierno" and s.pos == s.puntos[9] and "visitante" not in e
    robot.tecla(pygame.K_j)
    _elegir(robot, "Entrar en los Yermos")
    robot.tecla(pygame.K_ESCAPE)
    assert s.reino == "cielo" and s.pos == s.puntos[9] and not e.get("bajas")
