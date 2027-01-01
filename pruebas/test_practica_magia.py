"""El dominio queda junto a cada fórmula personal y solo avanza tras un lanzamiento."""
import json

import pygame
import pytest

from juego import ciclo_vida as C, magia as M, menus_juego
from pruebas.test_182_trucos import _enemigo, _poner
from pruebas.test_comunidades import elegir, fila
from pruebas.test_laboratorio_orbital import accion
from pruebas.test_magia_mayor import _calle, _lanzar
from pruebas.test_historica import partida, pasado
from pruebas.test_combate_interiores import abrir, preparar
from pruebas.test_orbita import embarcar


def aprendiz(robot, grado=0):
    p = _calle(robot)
    p.truco_alternar("todos_hechizos")
    C.cuerpo(p)["magia"] = dict(v=1, oficio="mago", hechizos=list(M.IDS), dominio={k: grado for k in M.IDS})
    return p


def test_progreso_individual_por_uso_real_y_recarga(robot, monkeypatch):
    p = aprendiz(robot)
    _poner(p, "concentracion_infinita")
    monkeypatch.setattr(M._AZAR, "random", lambda: .99)
    _lanzar(robot, M.SUTURA)
    assert M.dominio(p, M.SUTURA) == 0
    p.j.salud = 33
    _lanzar(robot, M.SUTURA)
    assert p.j.salud == 34 and M.dominio(p, M.SUTURA) == 5 and M.dominio(p, M.RAYO) == 0
    robot.tecla(pygame.K_SPACE)
    assert M.dominio(p, M.SUTURA) == 5
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    p = robot.p
    p.app.pila[:] = [p]
    assert M.dominio(p, M.SUTURA) == 5
    for i in range(19):
        p.j.salud = 30
        _lanzar(robot, M.SUTURA)
        assert M.dominio(p, M.SUTURA) == (i + 2) * 5
    assert 34 < p.j.salud < p.j.salud_max
    _lanzar(robot, M.SUTURA)
    assert p.j.salud == p.j.salud_max and M.dominio(p, M.SUTURA) == 100


def test_el_riesgo_crece_y_desaparece_al_dominar(robot, monkeypatch):
    p = aprendiz(robot, 20)
    monkeypatch.setattr(M._AZAR, "random", lambda: .1)
    assert not M.intento(p, M.SUTURA).percance
    C.cuerpo(p)["magia"]["dominio"][M.SUTURA] = 95
    p.j.salud = 25
    _lanzar(robot, M.SUTURA)
    assert p.j.salud == 36 and p.j.t_ataque == 6 and M.dominio(p, M.SUTURA) == 100
    monkeypatch.setattr(M._AZAR, "random", lambda: pytest.fail("No se hacen sorteos al dominar el hechizo"))
    _lanzar(robot, M.SUTURA)
    assert p.j.salud == p.j.salud_max and p.j.t_ataque == 3


def test_fallo_deliberado_solo_una_vez_y_prestamo_sin_borrar_practica(robot):
    p = aprendiz(robot, 35)
    _poner(p, "todos_hechizos")
    menus_juego.menu_armas(p)
    elegir(robot, "Hechizos")
    assert "Dominio, 100" in fila(p, "Sutura").ayuda
    robot.tecla(pygame.K_RIGHT)
    assert "fallo deliberado" in fila(p, "Sutura").texto
    robot.tecla(pygame.K_RETURN)
    p.j.salud = 10
    robot.tecla(pygame.K_SPACE)
    assert p.j.salud == 22 and p.j.t_ataque == 6
    p.j.t_ataque = 0
    robot.tecla(pygame.K_SPACE)
    assert p.j.salud == p.j.salud_max and p.j.t_ataque == 3
    p.truco_alternar("todos_hechizos")
    assert M.dominio(p, M.SUTURA) == 35


def test_maestria_rayo_un_blanco_y_cataclismo_solo_enemigos_del_mapa(robot, monkeypatch):
    p = aprendiz(robot, 100)
    p.objetivo = uno = _enemigo(p, 16, 0, 3000)
    lejos = [_enemigo(p, 120 + i, 0, 3000) for i in range(15)]
    civil = _enemigo(p, 18, 0, 3000, "civil")
    otro = _enemigo(p, 17, 0, 3000)
    otro.mapa = "otro"
    protegido = _enemigo(p, 20, 0, 3000)
    protegido.protegido = True
    monkeypatch.setattr(M._AZAR, "random", lambda: pytest.fail("No se hacen sorteos al dominar el hechizo"))
    _lanzar(robot, M.RAYO)
    assert uno.muerto and not any(q.muerto for q in lejos)
    p.objetivo = None
    _lanzar(robot, M.CATACLISMO)
    assert all(q.muerto for q in lejos)
    assert civil.salud == otro.salud == protegido.salud == 3000


def test_legado_une_sin_rebajar_ni_alias():
    def ficha(grado):
        return {"ciclo_vida": {"jugador": {"id": "x", "magia": {
            "v": 1, "oficio": "bruja", "hechizos": list(grado), "dominio": grado}}}}
    a = ficha({M.SUTURA: 45, M.RAYO: 25})
    b = ficha({M.RAYO: 85, M.COSECHA: 100})
    M.heredar(a, b)
    d = b["ciclo_vida"]["jugador"]["magia"]["dominio"]
    assert d == {M.SUTURA: 45, M.RAYO: 85, M.COSECHA: 100}
    d[M.SUTURA] = 80
    assert a["ciclo_vida"]["jugador"]["magia"]["dominio"][M.SUTURA] == 45


def test_guardia_dominada_respeta_aliados_y_consumo_unico(robot):
    p = aprendiz(robot, 100)
    q = _enemigo(p, 17, 0, 0)
    q.muerto = True
    otro = _enemigo(p, 18, 0, 800)
    inocente = _enemigo(p, 16, 0, 50, "civil")
    _lanzar(robot, M.GUARDIA)
    p.eventos.emitir("tiempo", minutos=1, dt=M.ficha(p, M.GUARDIA)["intervalo"])
    assert otro.muerto and inocente.salud == 50
    assert q in p.sis.sombras.invocados


def test_hechizos_orbitales_y_tecnologia_son_independientes(robot):
    p = partida(robot)
    _poner(p, "legado_epocas", "concentracion_infinita", "baterias_infinitas")
    C.cuerpo(p)["magia"] = dict(v=1, oficio="bruja", hechizos=[M.CIRCULO])
    s = embarcar(robot)
    s.d["salud"] = 10
    accion(robot, "Círculo de vida")
    assert s.d["salud"] == 11 and M.dominio(p, M.CIRCULO) == 5
    accion(robot, "Reparación celular")
    assert s.d["salud"] > 12 and M.dominio(p, M.CIRCULO) == 5
    _poner(p, "todos_hechizos")
    accion(robot, "Círculo de vida")
    assert s.d["salud"] == 100

@pytest.mark.parametrize("era", ("presente", "1929"))
def test_veinte_usos_reales_sin_libro_ni_clases_y_recarga(robot, era):
    p = partida(robot, trucos=False)
    if era == "1929":
        pasado(p)
    k = M.SUTURA
    assert k in M.disponibles(p) and not M.aprendidos(p)
    assert M.dominio(p, k) == 0 and "magia" not in C.cuerpo(p)
    p.j.salud = p.j.salud_max
    _lanzar(robot, k)
    assert "magia" not in C.cuerpo(p) and not p.j.t_ataque
    p.j.salud, p.j.foco = 30, 0
    _lanzar(robot, k)
    assert p.j.salud == 30 and "magia" not in C.cuerpo(p)
    for n in range(1, 21):
        p.j.salud, p.j.foco = 30, 100
        _lanzar(robot, k)
        assert p.j.salud > 30 and M.dominio(p, k) == 5 * n
        assert not p.trucos_marcada() and M.aprendidos(p) == [k]
        assert not C.cuerpo(p)["magia"].get("libro_marli") and M.dominio(p, M.RAYO) == 0
        if n in (1, 20):
            p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
            p = robot.p
            p.app.pila[:] = [p]
            assert p.j.arma == k and M.dominio(p, k) == 5 * n
    p.j.salud, p.j.foco = 1, 100
    _lanzar(robot, k)
    assert p.j.salud == p.j.salud_max and M.dominio(p, k) == 100


def test_primer_ensayo_en_un_edificio_sin_libro(robot):
    p, l = preparar(robot)
    p.cfg["permitir_trucos"] = False
    sala = abrir(p, l)
    assert "magia" not in C.cuerpo(p)
    robot.tecla(pygame.K_i)
    elegir(robot, "Armas")
    elegir(robot, "Hechizos")
    elegir(robot, "Sutura de luz")
    assert p.j.arma == M.SUTURA and p.app.pila[-1] is sala
    p.j.salud = 32
    robot.tecla(pygame.K_SPACE)
    assert p.j.salud == 33 and M.dominio(p, M.SUTURA) == 5


def test_ensayo_en_el_presente_no_convierte_el_truco_en_maestria(robot):
    p = partida(robot)
    _poner(p, "todos_hechizos")
    assert not M.aprendidos(p) and all(M.dominio(p, k) == 0 for k in M.IDS)
    p.j.salud = 20
    _lanzar(robot, M.SUTURA)
    assert p.j.salud == 21 and M.dominio(p, M.SUTURA) == 5
    _poner(p, "legado_epocas")
    assert M.dominio(p, M.SUTURA) == M.dominio(p, M.RAYO) == 100
    p.truco_alternar("legado_epocas")
    assert M.dominio(p, M.SUTURA) == 5 and M.dominio(p, M.RAYO) == 0
