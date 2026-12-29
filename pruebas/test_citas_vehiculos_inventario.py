"""La procedencia del vehículo no cambia las reglas de las citas ni de la charla."""
import pygame
import pytest

from juego import charla, encuentros_viaje, menus_adultos, misvehiculos, noches, sistemas
from pruebas.test_180_noches import _adultos, _cerrar_hasta, _elegir, _lucia
from pruebas.test_comunidades import elegir, fila
from pruebas.test_hablar_vehiculos import _subir
from pruebas.test_vehiculos_inventario import _coche, _guardar, _montar


PROPUESTA = "Proponer un encuentro a bordo"
NUMERO = "Intercambiar números para una cita"


def _sacar_de_nuevo(robot, modelo="sedan"):
    p = robot.p
    _coche(p, modelo)
    _guardar(robot)
    anterior = _montar(robot)
    robot.tecla(pygame.K_f)
    assert p.j.veh is None and anterior not in p.vehiculos
    v = _montar(robot)
    assert v is not anterior and v.vehiculo_inventario == modelo
    return v


def _pasajera(v):
    q = _subir(v, "Sara")
    q.edad = 31
    charla.ficha(q).update(edad=31, genero="m", nombre="Sara", caracter="amable", confianza=90,
                           disponible=True, interes=False, le_atraen="hm")
    return q


def test_cita_con_acompanante_tras_recoger_y_sacar_el_coche(robot):
    with _adultos(robot, vida_en_persona=True, horarios="apagado") as p:
        _lucia(robot, p)
        _cerrar_hasta(robot, p)
        pers = p.persona_social("lucia")
        assert sistemas.empezar_paseo(p, pers)
        v = _sacar_de_nuevo(robot)
        assert p.acompanante["pid"] == "lucia" and noches.presencia_actual(p, pers=pers)
        antes = p.j.dinero, p.mundo, p.pos()
        menus_adultos.vida_social(p, directo="lucia")
        _elegir(robot, "Pasar un rato juntos aquí")
        _elegir(robot, "noche romántica")
        robot.saltar_dialogos()
        assert p.j.stats["noches"] == 1 and p.j.veh is v
        assert (p.j.dinero, p.mundo, p.pos()) == antes


@pytest.mark.parametrize("accion", ["numero", "aceptar", "cancelar", "retirar_interes"])
def test_j_respeta_lo_que_decide_la_pasajera_del_inventario(robot, accion):
    with _adultos(robot, atraccion="todos", interiores_transporte=True) as p:
        v = _sacar_de_nuevo(robot)
        q = _pasajera(v)
        p.j.intimos["preservativos"] = 1
        robot.tecla(pygame.K_j)
        m = p.app.pila[-1]
        assert not any(o.texto.startswith((PROPUESTA, NUMERO)) for o in m.opciones)
        elegir(robot, "Coquetear")
        assert fila(p, NUMERO) and fila(p, PROPUESTA)
        if accion == "numero":
            elegir(robot, NUMERO)
            assert q.ficha["contacto_id"] == q._vida_social_id and q._vida_social_id in p.j.relaciones
            return
        antes = p.j.dinero, p.dia, p.reloj, p.pos()
        n = p.j.stats.get("aventuras", 0)
        elegir(robot, PROPUESTA)
        if accion == "retirar_interes":
            q.ficha["interes"] = False
        elegir(robot, "Dejarlo para otro día" if accion == "cancelar" else "Aceptar la invitación")
        assert p.j.stats.get("aventuras", 0) == n + int(accion == "aceptar")
        assert p.j.intimos["preservativos"] == int(accion != "aceptar")
        assert (p.j.dinero, p.dia, p.reloj, p.pos()) == antes
        assert p.app.pila[-1] is m and p.j.veh is v and v.pasajeros == [q]
        if accion == "aceptar":
            assert not encuentros_viaje.opciones(p, [q], v, conduciendo=True)


@pytest.mark.parametrize("modelo", ["autobus", "fl_titanic"])
def test_j_en_el_interior_de_un_vehiculo_retirado_del_inventario(robot, modelo):
    with _adultos(robot, atraccion="todos", interiores_transporte=True) as p:
        v = _sacar_de_nuevo(robot, modelo)
        misvehiculos.menu_mis_vehiculos(p)
        elegir(robot, "Recorrer el interior")
        s = p._combate_interior
        assert s.vehiculo is v and s.control_valido()
        q = s.estado["equipo"]["pasaje"]
        q.edad = 31
        charla.ficha(q).update(edad=31, genero="m", caracter="amable", confianza=90,
                               disponible=True, interes=False, le_atraen="hm")
        s.xy = s.posiciones[q]
        robot.tecla(pygame.K_j)
        elegir(robot, "Coquetear")
        assert q.ficha["interes"] and fila(p, NUMERO)
        elegir(robot, PROPUESTA)
        elegir(robot, "Dejarlo para otro día")
        assert q.ficha.get("encuentro_viaje") is None
        _cerrar_hasta(robot, s)
        robot.tecla(pygame.K_f)
        assert p.j.veh is v and not p._combate_interior
