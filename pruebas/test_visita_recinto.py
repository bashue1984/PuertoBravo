"""De la calle a un plano real y de vuelta, sin perder la flota ni el menú del lugar."""
import pygame

from ayudas import elegir
from juego import combate_interiores as CI, menus_lugar as ML, vehiculos_inventario as VI
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_vehiculos_inventario import _coche, _guardar


def puerta(robot, ident, vehiculo=False):
    p = _partida(robot, horarios="apagado", vida_realista=False)
    p.mision = p.trabajo = None
    p.app.pila[:] = [p]
    l = p.lugares[ident]
    p.j.x, p.j.y = l.x, l.y
    p.reloj = 720
    if vehiculo:
        _coche(p)
    else:
        _coche(p)
        _guardar(robot)
        p.j.x, p.j.y = l.x, l.y
    ML.lugar(p, l)
    return p, l, p.app.pila[-1]


def entrar(robot):
    elegir(robot, "Combatir dentro del edificio")
    s = robot.p.app.pila[-1]
    assert isinstance(s, CI.Escena) and s.plano and s.plano.datos["fachada"]
    return s


def test_fachada_pausa_y_regreso_al_mismo_menu(robot):
    p, l, menu = puerta(robot, "faro")
    s = entrar(robot)
    xy = s.xy
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1].titulo == "Pausa"
    elegir(robot, "Reanudar")
    assert p.app.pila[-1] is s and s.xy == xy
    robot.tecla(pygame.K_l)
    assert len(p.app.pila[-1].opciones) >= 4
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Volver a la entrada")
    assert p.app.pila[-1] is menu and p._combate_interior is None
    assert p.pos() == (l.x, l.y)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p


def test_inventario_dentro_y_salida_sin_duplicar(robot):
    p, l, menu = puerta(robot, "pb_recambios_lozano")
    _poner(p, "edificios_desde_vehiculo")
    s = entrar(robot)
    antes = p.pos()
    robot.tecla(pygame.K_i)
    elegir(robot, "Vehículos")
    elegir(robot, "Lucero")
    v = p.j.veh
    assert v and v.vehiculo_inventario == "sedan" and s.vehiculo_visita is v
    assert s.control_valido() and p.app.pila[-1] is s and v in p.vehiculos
    xy = s.xy
    robot.tecla(pygame.K_UP)
    assert s.xy != xy and p.pos() == antes
    with s.contexto():
        assert p.j.veh is v and p.vehiculos == [v] and p.pos() == s.xy
    robot.tecla(pygame.K_f)
    assert p.j.veh is None and not s.vehiculo_visita and v not in p.vehiculos
    assert p.pos() == antes and list(VI.registros(p)) == ["sedan"]
    robot.tecla(pygame.K_ESCAPE, pygame.KMOD_SHIFT)
    assert p.app.pila[-1] is menu and p.pos() == antes


def test_pista_en_coche_y_vuelta_por_orden(robot):
    p, l, menu = puerta(robot, "recta", True)
    v = p.j.veh
    p.cfg["permitir_trucos"] = False
    s = entrar(robot)
    assert p.j.veh is v and s.control_valido()
    antes = p.pos()
    puntos = s.plano.datos["circuito"]
    assert len(puntos) == 4
    s.xy = puntos[0]
    robot.frames(2)
    assert s.ensayo.indice == 1
    s.xy = puntos[-1]
    robot.frames(2)
    assert s.ensayo.indice == 1 and not s.ensayo.vueltas
    for punto in puntos[1:] + puntos[:1]:
        s.xy = punto
        robot.frames(2)
    assert s.ensayo.vueltas == 1 and not p.trabajo and p.pos() == antes
    robot.tecla(pygame.K_ESCAPE, pygame.KMOD_SHIFT)
    assert p.app.pila[-1] is menu and p.j.veh is v and p.pos() == antes


def test_piloto_da_una_vuelta_sin_mover_al_espectador(robot):
    p, l, menu = puerta(robot, "recta")
    s = entrar(robot)
    antes, dentro = p.pos(), s.xy
    with s.contexto():
        for _ in range(580):
            s.ensayo.exhibicion(.05)
        assert s.ensayo.exhibiciones >= 1
        assert p.pos() == dentro
    assert s.xy == dentro and p.pos() == antes and not p.trabajo
