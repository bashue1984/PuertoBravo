"""La recogida manual usa la identidad y la distancia de la sala incluso en una puerta."""
import pygame
import pytest

from juego import seleccion_robo
from juego.entidades import Objeto
from pruebas.test_182_trucos import _poner
from pruebas.test_interiores_fisicos import preparar, abrir
from pruebas.test_paseo_recinto import recorrer, elegir
from pruebas.test_prision_prologo import entrar
from pruebas.test_radar_recinto import _tab
from pruebas.test_regreso_monteferro import escapar, visitar


def placa(s, x=50, y=36, persona="Julia"):
    o = Objeto("placa_policia", "Placa", x, y)
    o.tag = {"agente": persona, "g": "m", "culpa": False}
    s.objetos.append(o)
    return o


def marcar(robot, s, objetivo):
    for _ in range(len(s.mundo.plano.puntos) + len(s.gente) + len(s.visitantes) + len(s.objetos) + 1):
        if _tab(robot, s) is objetivo:
            return
    pytest.fail("La placa no aparece en el radar del recinto")


def preparar_regreso(robot, *trucos):
    p, l = escapar(robot)
    p.cfg["sin_policia"], p.cfg["placa_policia"] = False, "normal"
    _poner(p, "conservar_placas", *trucos)
    s = visitar(robot, p, l)
    assert s.visita is not None
    return p, s


def test_regreso_placa_en_entrada_con_recogida_excluida(robot):
    p, s = preparar_regreso(robot, "recoger_todo", "excluir_placas")
    o = placa(s)
    robot.frames(3)
    assert o in s.objetos and not p.sup_tiene_placa()
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is s and o not in s.objetos
    assert p.sup()["placa"]["agente"] == "Julia"
    assert p.j.stats["placas_encontradas"] == 1 and not p.jus_preso()
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is not s and p.j.stats["placas_encontradas"] == 1


@pytest.mark.parametrize("tecla", [pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_BACKQUOTE, pygame.K_u])
def test_q_elige_la_placa_original_y_no_toca_la_calle(robot, tecla):
    p, s = preparar_regreso(robot, "teletransporte_u", "categorias_objetivo")
    p.tru()["cat_objetivo"] = "objetos"
    gps = p.gps = {"dest": (120., 225.)}
    seleccion_robo.anotar(p, s.l, "q")
    calle = p.pos(), p.mundo, p._seleccion_explicita, p.j.dinero, p.j.estrellas
    s.xy = (50, 50)
    elegir(robot, s, "taller")
    o = placa(s)
    robot.tecla(pygame.K_q)
    assert s._eleccion["objetivo"] is o and not s.destino
    otro = placa(s, *s.xy, persona="Otra")
    robot.tecla(tecla, pygame.KMOD_SHIFT if tecla == pygame.K_u else 0)
    if tecla in (pygame.K_BACKQUOTE, pygame.K_u):
        assert o in s.objetos and s.xy == (50, 36) and not p.sup_tiene_placa()
        robot.tecla(pygame.K_RETURN)
    assert o not in s.objetos and o.recogido and otro in s.objetos
    assert s.xy == (50, 36) and s._eleccion is None and p.sup()["placa"]["agente"] == "Julia"
    assert p.gps is gps and (p.pos(), p.mundo, p._seleccion_explicita, p.j.dinero, p.j.estrellas) == calle


def test_tab_distancia_sin_salto_y_paseo_hasta_la_placa(robot):
    p, s = preparar_regreso(robot)
    o = placa(s, 50, 47)
    otro = placa(s, *s.xy, persona="Otra")
    marcar(robot, s, o)
    inicio = s.xy
    robot.tecla(pygame.K_BACKQUOTE)
    robot.tecla(pygame.K_RETURN)
    assert not p.sup_tiene_placa() and s.xy == inicio and p.app.pila[-1] is s
    recorrer(robot, s, (o.x, o.y))
    robot.tecla(pygame.K_RETURN)
    assert p.sup()["placa"]["agente"] == "Julia" and otro in s.objetos
    assert not s.paseo.activo and not s.destino and s._eleccion is None


def test_en_la_cancela_intro_recoge_antes_de_salir(robot):
    p, s = preparar_regreso(robot)
    s.xy = (40, 32)
    o = placa(s, *s.xy)
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is s and o not in s.objetos
    robot.tecla(pygame.K_RETURN)
    assert s.terminada and p.sup()["placa"]["cantidad"] == 1


def test_si_se_llevan_la_placa_el_paseo_no_persigue_a_otra(robot):
    p, s = preparar_regreso(robot)
    o = placa(s, 50, 47)
    marcar(robot, s, o)
    robot.tecla(pygame.K_u)
    robot.frames(2)
    assert s.paseo.activo
    antes = s.xy
    s.objetos.remove(o)
    otra = placa(s, o.x, o.y)
    robot.frames(2)
    assert s.xy == antes and not s.paseo.activo and not s.destino and not s._eleccion
    assert otra in s.objetos and not p.sup_tiene_placa() and not any(f[3] is o for f in s._radar)


def test_caducada_no_sustituye_la_eleccion_ni_sale_por_la_puerta(robot):
    p, s = preparar_regreso(robot, "teletransporte_u")
    s.xy = (40, 32)
    o = placa(s)
    marcar(robot, s, o)
    s.objetos.remove(o)
    otra = placa(s, *s.xy)
    robot.tecla(pygame.K_RETURN)
    assert s.xy == (40, 32) and s._eleccion is None and p.app.pila[-1] is s
    assert otra in s.objetos and not p.sup_tiene_placa() and not any(f[3] is o for f in s._radar)
    marcar(robot, s, otra)
    s.objetos.remove(otra)
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == (40, 32) and s._eleccion is None


def test_no_cruzar_cancela_cerrada_y_prioridad_de_la_guia(robot):
    p, s = entrar(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "teletransporte_u", "conservar_placas", "categorias_objetivo")
    p.tru()["cat_objetivo"] = "objetos"
    o = placa(s, 40, 32)
    inicio = s.xy
    robot.tecla(pygame.K_q)
    for k in (pygame.K_RETURN, pygame.K_BACKQUOTE, pygame.K_u):
        robot.tecla(k)
        assert s.xy == inicio and not s.paseo.activo and not p.sup_tiene_placa()
    fin = elegir(robot, s, "taller")
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == fin and o in s.objetos and not s._eleccion


def test_placa_en_una_tienda_tiene_prioridad_sobre_el_mostrador(robot):
    p, l = preparar(robot)
    s = abrir(robot, p, l)
    p.cfg["permitir_trucos"] = True
    _poner(p, "teletransporte_u", "conservar_placas")
    o = placa(s, *s.plano.entrada)
    marcar(robot, s, o)
    s.xy = s.mundo.punto_libre(50., 50.)
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is s and o not in s.objetos and p.sup()["placa"]["cantidad"] == 1
