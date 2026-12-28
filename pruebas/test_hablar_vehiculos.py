"""La J conserva la identidad del ocupante y los controles de trabajo."""
import pygame
import pytest

from juego import delitos_peatones, seleccion_robo
from juego.entidades import Persona
from pruebas.ayudas import elegir
from pruebas.test_180_vehiculos import _coche
from pruebas.test_183_foro_c import _en_su_coche
from pruebas.test_185_foro976_ventanillas import _oir, _partida


def _calle(robot):
    p = _partida(robot)
    p.vehiculos = []
    return p


def _otro(p):
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x + 3, y, 0, "trafico")
    v.ocupado = True
    return v


def _subir(v, nombre):
    q = Persona("civil", v.x, v.y, nombre)
    q.veh = v
    v.pasajeros = [*getattr(v, "pasajeros", ()), q]
    return q


def test_j_a_pie_da_identidad_una_sola_vez_al_conductor_del_trafico(robot):
    p = _calle(robot)
    v = _otro(p)
    antes = p.j.stats.get("charlas", 0)
    for _ in range(2):
        robot.tecla(pygame.K_j)
        assert robot.app.pila[-1] is not p
        assert len(v.pasajeros) == 1 and v.conductor is v.pasajeros[0]
        assert v.conductor.ficha["presentado"] and v.conductor not in p.personas
        assert p.j.stats["charlas"] == antes + 1
        robot.tecla(pygame.K_ESCAPE)
    q = v.conductor
    assert delitos_peatones.desembarcar(p, v) is q
    assert p.personas.count(q) == 1 and q.veh is None and not v.pasajeros


def test_j_el_peaton_mas_cercano_conserva_prioridad_salvo_seleccion(robot):
    p = _calle(robot)
    v = _otro(p)
    q = _subir(v, "Eva")
    otro = Persona("civil", p.j.x + 1, p.j.y, "Luis")
    p.personas.append(otro)
    robot.tecla(pygame.K_j)
    assert otro.ficha["presentado"] and not getattr(q, "ficha", None)
    robot.tecla(pygame.K_ESCAPE)
    seleccion_robo.anotar(p, v, "q")
    robot.tecla(pygame.K_j)
    assert q.ficha["presentado"] and q.veh is v


def test_j_entre_coches_por_la_ventanilla_se_dirige_al_pasajero_elegido(robot):
    p = _calle(robot)
    mio = _coche(robot, p)
    v = _otro(p)
    v.conductor = _subir(v, "Juan")
    q = _subir(v, "Marta")
    seleccion_robo.anotar(p, q, "radar")
    _oir(robot)
    robot.tecla(pygame.K_j)
    assert "Mayúsculas P" in _oir(robot) and robot.app.pila[-1] is p
    robot.tecla(pygame.K_p, pygame.KMOD_SHIFT)
    robot.tecla(pygame.K_j)
    assert q.ficha["presentado"] and not getattr(v.conductor, "ficha", None)
    assert p.j.veh is mio and q.veh is v


def test_j_permite_elegir_un_pasajero_y_comprueba_que_sigue_ahi(robot):
    p = _calle(robot)
    v = _otro(p)
    v.conductor = _subir(v, "Juan")
    q = _subir(v, "Ana")
    robot.tecla(pygame.K_j)
    assert robot.app.pila[-1] is not p
    robot.tecla(pygame.K_DOWN)
    v.pasajeros.remove(q)
    robot.tecla(pygame.K_RETURN)
    assert robot.app.pila[-1] is p and not getattr(q, "ficha", None)
    assert not getattr(v.conductor, "ficha", None)


def test_j_pasajero_propio_con_las_ventanillas_subidas(robot):
    p = _calle(robot)
    mio = _coche(robot, p)
    q = _subir(mio, "Eva")
    robot.tecla(pygame.K_j)
    assert q.ficha["presentado"] and p.j.veh is mio


def test_j_viajando_con_tu_pareja_ofrece_la_conversacion_social(robot):
    p = _calle(robot)
    pareja, _, _, _, mio = _en_su_coche(robot, p)
    robot.tecla(pygame.K_j)
    elegir(robot, "Hablar con " + pareja["nombre"])
    assert robot.app.pila[-1].titulo == pareja["nombre"] and p.j.veh is mio


def test_j_desde_moto_sin_ventanillas_puede_elegir_otro_pasajero(robot):
    p = _calle(robot)
    mio = _coche(robot, p, "moto")
    v = _otro(p)
    v.conductor = _subir(v, "Eva")
    q = _subir(v, "Carlos")
    seleccion_robo.anotar(p, v, "radar")      # la Moto Avispa tiene un trabajo de paquetería
    robot.tecla(pygame.K_j)
    elegir(robot, "Hablar con Carlos, asiento 2")
    assert q.ficha["presentado"] and not getattr(v.conductor, "ficha", None)
    assert p.j.veh is mio and q.veh is v


def test_j_no_pierde_el_trabajo_del_taxi(robot, monkeypatch):
    p = _calle(robot)
    mio = _coche(robot, p, "taxi")
    mio.ventanillas = True
    v = _otro(p)
    q = _subir(v, "Eva")
    llamadas = []
    monkeypatch.setattr(p, "alternar_trabajo", lambda: llamadas.append(1))
    robot.tecla(pygame.K_j)
    assert llamadas == [1] and not getattr(q, "ficha", None)
    seleccion_robo.anotar(p, v, "q")
    robot.tecla(pygame.K_j)
    robot.tecla(pygame.K_DOWN)
    robot.tecla(pygame.K_RETURN)
    assert llamadas == [1, 1] and not getattr(q, "ficha", None)
    robot.tecla(pygame.K_j)
    robot.tecla(pygame.K_RETURN)
    assert llamadas == [1, 1] and q.ficha["presentado"]


@pytest.mark.parametrize("cambio", [{"vel": 12}, {"alt": 90}, {"ocupado": False},
                                     {"ia": "aparcado"}, {"hostil": True}, {"id_red": 7}])
def test_j_no_inventa_conductores_ni_habla_a_distancia(robot, cambio):
    p = _calle(robot)
    v = _otro(p)
    vars(v).update(cambio)
    robot.tecla(pygame.K_j)
    assert robot.app.pila[-1] is p and not getattr(v, "pasajeros", None)


@pytest.mark.parametrize("cambio", [{"salud": 0}, {"hostil": True}, {"equipo_especial": {"dormido": 30}}])
def test_j_no_sustituye_al_ocupante_no_disponible(robot, cambio):
    p = _calle(robot)
    v = _otro(p)
    q = _subir(v, "Eva")
    vars(q).update(cambio)
    robot.tecla(pygame.K_j)
    assert robot.app.pila[-1] is p and v.pasajeros == [q] and not getattr(q, "ficha", None)
