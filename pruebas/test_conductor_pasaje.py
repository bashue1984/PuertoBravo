"""Los billetes y el conductor conservan su identidad durante el relevo."""
import pygame
import pytest

from juego import nucleo_estado as NE, pantallas, radar_recinto as RR, charla
from pruebas.test_182_trucos import _elegir, _poner, _partida
from pruebas.test_autobus_fuga import _escapar


def _puesto(robot, s):
    p = s.p
    q = s.conductor
    assert q is not None and q in s.gente
    with s.contexto():
        assert any(f[3] is q for f in RR._filas(s))
    robot.tecla(pygame.K_l)
    _elegir(robot, "Personas a bordo")
    robot.tecla(pygame.K_RETURN)
    with s.contexto():
        assert s.objetivo_radar() == (True, q)
        assert p.persona_para_hablar() is q
    return q


@pytest.mark.parametrize("conservar", [True, False, None])
def test_autobus_de_la_fuga_y_su_conductor(robot, conservar):
    p = _escapar(robot)
    p.cfg["interiores_transporte"] = p.cfg["viajes_trayecto"] = p.cfg["permitir_trucos"] = True
    p.j.estrellas, p.j.puntos_busqueda = 3, 15
    p.j.dinero = dinero = 2000000
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = 0
    _elegir(robot, "Subir al autobús")
    v = p.app.pila[-1]
    robot.tecla(pygame.K_f)
    s = p.app.pila[-1]
    robot.frames(6, dt=.05)
    assert v.t == 0
    q = _puesto(robot, s)
    if conservar is not None:
        with s.contexto():
            charla.ficha(q)["confianza"] = 100
            assert p.sis.nucleo.agregar(q)
            NE.ficha(p, q)["conservar_vehiculos"] = {p.modelos["autobus"]["nombre"]: conservar}
    robot.tecla(pygame.K_l)
    _elegir(robot, "Conducir al llegar")
    acuerdo = p.app.pila[-1]
    assert acuerdo is not s
    robot.tecla(pygame.K_ESCAPE)
    assert not v.hecho and p.j.dinero == dinero
    robot.tecla(pygame.K_l)
    _elegir(robot, "Conducir al llegar")
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and v.hecho and p.jus()["autobus_fuga"] == "usado"
    assert p.j.veh and p.j.veh.modelo["id"] == "autobus"
    assert p.j.veh.propio is (not conservar)
    assert p.es_mio(p.j.veh) is (not conservar)
    assert (p.j.dinero < dinero) is (conservar is None)
    assert p.j.estrellas == 3 and p.j.puntos_busqueda == 15
    antes = len(p.vehiculos), p.j.dinero
    acuerdo.opciones[0].accion()
    assert antes == (len(p.vehiculos), p.j.dinero)
    if conservar:
        unidad = p.j.veh
        robot.tecla(pygame.K_f)
        assert p.j.veh is None and unidad not in p.vehiculos


@pytest.mark.parametrize("medio", ["tren", "tranvia", "avion"])
def test_conductor_primero_en_la_lista(robot, medio):
    p = _partida(robot, interiores_transporte=True)
    v = pantallas.Viaje(p.app, 5, lambda: None, medio=medio)
    p.app.abrir(v)
    robot.tecla(pygame.K_f)
    s = p.app.pila[-1]
    q = _puesto(robot, s)
    robot.tecla(pygame.K_f)
    robot.tecla(pygame.K_f)
    assert p.app.pila[-1].conductor is q
