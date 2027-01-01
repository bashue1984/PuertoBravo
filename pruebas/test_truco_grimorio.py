"""El interruptor presta fórmulas sin escribirlas en el grimorio personal."""
import copy
import json

import pygame

from juego import ciclo_vida as C, magia, trucos
from pruebas.test_182_trucos import _cerrar, _poner
from pruebas.test_comunidades import elegir, fila
from pruebas.test_cronicas_mundo import tomo
from pruebas.test_historica import partida, pasado


TRUCO = "todos_hechizos"


def _recargar(robot, datos):
    robot.p.app.empezar_partida(json.loads(json.dumps(datos, allow_nan=False)))
    p = robot.p
    p.app.pila[:] = [p]
    return p


def test_interruptor_del_movil_y_recarga_sin_aprender(robot):
    p = partida(robot)
    pasado(p)
    assert not magia.aprendidos(p)
    assert trucos.TIPOS[TRUCO] == ("interruptor", "solo")
    robot.tecla(pygame.K_m)
    elegir(robot, "Trucos")
    elegir(robot, "Sí, ver los trucos")
    elegir(robot, "Dinero y objetos")
    assert fila(p, "Todos los hechizos").ayuda
    elegir(robot, "Todos los hechizos")
    _cerrar(robot)
    assert p.trucos_marcada() and magia.aprendidos(p) == list(magia.IDS)
    robot.tecla(pygame.K_i)
    elegir(robot, "Armas")
    elegir(robot, "Hechizos")
    elegir(robot, "Sutura de luz")
    p.j.salud = 50
    robot.tecla(pygame.K_SPACE)
    assert p.j.salud > 50 and "magia" not in C.cuerpo(p)
    assert not set(magia.IDS).intersection(p.j.armas)
    datos = p.a_dict()
    q = _recargar(robot, datos)
    assert q.truco(TRUCO) and q.j.arma == magia.SUTURA and "magia" not in C.cuerpo(q)
    q.truco_alternar(TRUCO)
    assert not magia.aprendidos(q) and q.j.arma == "punos"
    datos["jugador"]["trucos"]["activos"].remove(TRUCO)
    r = _recargar(robot, datos)
    assert r.j.arma == "punos" and not magia.aprendidos(r) and "magia" not in C.cuerpo(r)


def test_no_borra_conocimientos_ni_cambia_armas_fisicas(robot):
    p = partida(robot)
    pasado(p)
    oficio = dict(v=1, oficio="mago", hechizos=[magia.SUTURA])
    C.cuerpo(p)["magia"] = copy.deepcopy(oficio)
    _poner(p, TRUCO)
    p.elegir_arma(magia.PASO)
    robot.tecla(pygame.K_0)
    assert p.j.arma_guardada == magia.PASO
    p.elegir_arma(magia.SUTURA)
    p.truco_alternar(TRUCO)
    assert p.j.arma == magia.SUTURA and p.j.arma_guardada == ""
    assert magia.aprendidos(p) == [magia.SUTURA] and C.cuerpo(p)["magia"] == oficio
    p.dar_arma("pistola", 12)
    robot.tecla(pygame.K_0)
    _poner(p, TRUCO)
    p.elegir_arma(magia.RAYO)
    p.truco_alternar(TRUCO)
    assert p.j.arma == "punos" and p.j.arma_guardada == "pistola"
    robot.tecla(pygame.K_0)
    assert p.j.arma == "pistola" and C.cuerpo(p)["magia"] == oficio


def test_se_respetan_edad_epoca_red_y_pacifismo(robot):
    p = partida(robot)
    _poner(p, TRUCO)
    assert not magia.aprendidos(p)
    _poner(p, "legado_epocas")
    assert magia.aprendidos(p) == list(magia.IDS)
    p.cfg["pacifismo"] = True
    assert magia.aprendidos(p) == [magia.SUTURA, magia.PASO, magia.COSECHA, magia.CIRCULO]
    c = C.cuerpo(p)
    c["edad_dias"] = 15 * C.ANIO
    assert not magia.aprendidos(p) and not magia.paso_en_relato(p)
    c["edad_dias"] = 30 * C.ANIO
    p.en_servidor = True
    try:
        assert not p.truco(TRUCO) and not magia.aprendidos(p) and not magia.paso_en_relato(p)
    finally:
        p.en_servidor = False
    p.cfg["epoca_magia"] = False
    assert not magia.aprendidos(p) and not magia.paso_en_relato(p)
    assert "magia" not in c


def test_el_paso_prestado_en_una_cronica_no_da_la_inscripcion(robot):
    p = tomo(robot)
    elegir(robot, "Edad de Piedra")
    _poner(p, TRUCO)
    elegir(robot, "Explorar el mapa")
    recorrido = p.app.pila[-1]
    robot.tecla(pygame.K_COMMA)
    robot.tecla(pygame.K_SPACE)
    assert recorrido.pos == recorrido.puntos[1]
    p.truco_alternar(TRUCO)
    assert magia.paso_en_relato(p) and magia.dominio(p, magia.PASO) == 0 and "magia" not in C.cuerpo(p)


def test_desactivar_trucos_invalida_ordenes_y_la_seleccion_temporal(robot):
    p = partida(robot)
    pasado(p)
    _poner(p, TRUCO)
    robot.tecla(pygame.K_i)
    elegir(robot, "Armas")
    elegir(robot, "Hechizos")
    elegir_sutura = fila(p, "Sutura de luz").accion
    p.truco_alternar(TRUCO)
    elegir_sutura()
    assert p.j.arma == "punos" and fila(p, "Sutura de luz")
    _cerrar(robot)
    _poner(p, TRUCO)
    p.elegir_arma(magia.SUTURA)
    p.j.salud = 50
    p.cfg["permitir_trucos"] = False
    robot.tecla(pygame.K_SPACE)
    assert p.j.salud == 50 and not magia.aprendidos(p)
    p.actualizar_trucos(.05)
    assert p.j.arma == "punos" and "magia" not in C.cuerpo(p)
